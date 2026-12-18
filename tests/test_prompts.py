"""Check Appendix A structure and constraints in all ten rendered prompts."""
import json
import re
import unittest

from PolicyGapper.prompts import analysis_prompt, post_prompt, pre_prompt


ACTIVITIES = {"Collection": ("collection", "collected"), "Share": ("sharing", "shared")}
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

    def test_preprocessing(self):
        for activity, (practice, _) in ACTIVITIES.items():
            with self.subTest(activity=activity):
                prompt = pre_prompt(activity)
                self.assertIn(f"data-{practice} disclosures", prompt)
                self.assertEqual(re.findall(r"(?m)^STEP .+$", prompt), [
                    "STEP 1: Encoding and Character Preservation",
                    f"STEP 2: Data {practice.capitalize()} Definition",
                    "STEP 3: Extraction Boundaries",
                    "STEP 4: Verbatim Extraction",
                    "STEP 5: Output Rules",
                ])
                for phrase in ("UTF-8", "full paragraph", "table row with headers",
                               "PDF sequence, verbatim", "empty response"):
                    self.assertIn(phrase, prompt)
                self.assertNotIn("$", prompt)
        self.assertIn("consent-based collection", pre_prompt("Collection"))
        self.assertIn("external parties", pre_prompt("Share"))

    def test_analyzer_scopes_and_examples(self):
        for activity, (practice, declaration) in ACTIVITIES.items():
            all_types = []
            for group, expected in SCOPES.items():
                with self.subTest(activity=activity, group=group):
                    prompt = analysis_prompt(activity, group)
                    self.assertNotIn("$", prompt)
                    sections = ("INPUT:", "SUMMARY_PRIVACY_POLICY_TXT:", "DATA_SAFETY_STATEMENT (DSS) OF THE APP:",
                                "SCOPE_OF_REVIEW:", "EXCLUSION CONSTRAINTS:", "TASK:", "Important:", "Format:")
                    offsets = [prompt.index(section) for section in sections]
                    self.assertEqual(offsets, sorted(offsets))
                    self.assertIn(f"implicit or explicit references to {practice}", prompt)
                    self.assertIn(f'declared as "{declaration}"', prompt)
                    self.assertIn(f'"data" field in "{declaration}Data"', prompt)
                    self.assertIn("full, unmodified paragraph", prompt)
                    (scope,) = re.findall(r"(?m)^SCOPE_OF_REVIEW: (.+)$", prompt)
                    types = [s.strip() for s in scope.split(",")]
                    self.assertCountEqual(types, expected)
                    all_types.extend(types)
                    example = self.check_examples(prompt, "omitted_declarations")
                    for entry in example["omitted_declarations"]:
                        self.assertEqual(set(entry), {"data_type", "policy_reference", "lang"})
                        self.assertIn(entry["data_type"], expected)
                        self.assertIn(practice, entry["policy_reference"])
            self.assertEqual(len(all_types), 38)
            self.assertEqual(len(set(all_types)), 38)

    def test_postprocessing_order_duplicates_and_schema(self):
        for activity, (practice, declaration) in ACTIVITIES.items():
            with self.subTest(activity=activity):
                prompt = post_prompt(activity)
                self.assertNotIn("$", prompt)
                self.assertEqual(re.findall(r"(?m)^STEP .+$", prompt), [
                    "STEP 1: Consistency Check",
                    "STEP 2: Duplicates Removal",
                    "STEP 3: Exemption Check",
                    "STEP 4: Output Rules",
                ])
                self.assertIn("same data_type + policy_reference)", prompt)
                self.assertIn('original "lang"', prompt)
                self.assertIn(f"supports {practice}", prompt)
                self.assertIn(f"Google Play Data Safety - {declaration.capitalize()} Data", prompt)
                example = self.check_examples(prompt, "omitted_declarations", "excluded_declarations")
                common = {"data_type", "policy_reference", "lang", "justification"}
                self.assertEqual(set(example["omitted_declarations"][0]), common | {"how_to_fix"})
                self.assertEqual(set(example["excluded_declarations"][0]), common | {"reason_of_removal"})

    def test_activity_specific_constraints_shared_by_analyzer_and_postprocessing(self):
        collection = ("on-device-only", "E2EE", '"secure transmission"', "ephemeral processing")
        sharing = ("same device", "service providers", "legal obligations", "user consent")
        for activity, expected, other in (("Collection", collection, sharing), ("Share", sharing, collection)):
            for group in SCOPES:
                with self.subTest(activity=activity, group=group):
                    analysis = analysis_prompt(activity, group)
                    rules = analysis.split("EXCLUSION CONSTRAINTS:\n")[1].split("\n\nTASK:")[0]
                    self.assertIn(rules, post_prompt(activity))
                    for phrase in (*expected, "fully anonymized", "pseudonymous", "WebViews", "SDKs"):
                        self.assertIn(phrase, rules)
                    for phrase in other:
                        self.assertNotIn(phrase, rules)
