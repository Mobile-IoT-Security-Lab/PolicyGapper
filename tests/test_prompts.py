"""Check the prompts sent to Gemini without importing the executable scripts."""
import ast
import json
from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1] / "PolicyGapper"
SCOPES = {
    "DeviceData": {
        "App interactions", "In-app search history", "Installed apps", "Other user-generated content",
        "Other actions", "Web browsing history", "Crash logs", "Diagnostics", "Other app performance data",
        "Device or other IDs",
    },
    "PersonalInfo": {
        "Name", "Email address", "User IDs", "Address", "Phone number", "Race and ethnicity",
        "Political or religious beliefs", "Sexual orientation", "Other info", "User payment info",
        "Purchase history", "Credit score", "Other financial info", "Health info", "Fitness info",
        "Approximate location", "Precise location",
    },
    "UserGeneratedData": {
        "Emails", "SMS or MMS", "Other in-app messages", "Photos", "Videos", "Voice or sound recordings",
        "Music files", "Other audio files", "Files and docs", "Calendar events", "Contacts",
    },
}


def read_prompt(path):
    tree = ast.parse(path.read_text(encoding="utf-8"), filename=str(path))
    (value,) = (node.value for node in ast.walk(tree) if isinstance(node, ast.Assign)
                and any(isinstance(t, ast.Name) and t.id == "prompt" for t in node.targets))
    return ast.literal_eval(value)


def exceptions(prompt):
    rules = prompt.split("\nEXCEPTIONS\n", 1)[1].split("\n\n", 1)[0]
    return {line for line in rules.splitlines() if line.startswith("- ")}


class PromptTests(unittest.TestCase):
    def check_examples(self, prompt, *fields):
        self.assertNotRegex(prompt, r"(?im)^[ \t]*json[ \t]*$")
        decoder = json.JSONDecoder()
        examples = []
        end = 0
        for start in re.finditer(r"(?m)^\{", prompt):
            if start.start() >= end:
                obj, end = decoder.raw_decode(prompt, start.start())
                examples.append(obj)
        self.assertEqual(len(examples), 2)
        empty = {field: [] for field in fields}
        self.assertIn(empty, examples)
        examples.remove(empty)
        populated = examples[0]
        self.assertEqual(set(populated), set(fields))
        for entries in populated.values():
            self.assertIsInstance(entries, list)
            self.assertTrue(entries)
            for entry in entries:
                self.assertTrue({"data_type", "policy_reference", "lang"} <= entry.keys())
        return populated

    def test_analyzer_scopes_and_examples(self):
        for activity, field, practice in (("Collection", "collectedData", "collection"),
                                          ("Share", "sharedData", "sharing")):
            for group, expected in SCOPES.items():
                with self.subTest(activity=activity, group=group):
                    path = ROOT / "LLMAnalysisScripts" / "3Group" / activity / f"{activity}{group}.py"
                    prompt = read_prompt(path)
                    self.assertIn(field, prompt)
                    reference = next(line for line in prompt.splitlines() if '"policy_reference"' in line)
                    self.assertIn(practice, reference)
                    (scope,) = re.findall(r"(?m)^SCOPE_OF_REVIEW: (.+)$", prompt)
                    self.assertCountEqual([s.strip() for s in scope.rstrip(".").split(",")], expected)
                    example = self.check_examples(prompt, "omitted_declarations")
                    for entry in example["omitted_declarations"]:
                        self.assertIn(entry["data_type"], expected)

    def test_postprocessing_examples_and_exceptions(self):
        for activity in ("Collection", "Share"):
            with self.subTest(activity=activity):
                prompt = read_prompt(ROOT / "LLMPostAnalysisScipts" / f"PostAnalysis{activity}.py")
                example = self.check_examples(prompt, "omitted_declarations", "excluded_declarations")
                self.assertIn("how_to_fix", example["omitted_declarations"][0])
                self.assertIn("reason_of_removal", example["excluded_declarations"][0])
                rules = exceptions(prompt)
                self.assertTrue(rules)
                for group in SCOPES:
                    path = ROOT / "LLMAnalysisScripts" / "3Group" / activity / f"{activity}{group}.py"
                    self.assertEqual(exceptions(read_prompt(path)), rules)
