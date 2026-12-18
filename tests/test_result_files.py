"""Regression tests for the collection and sharing result utilities."""
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from PolicyGapper.Utils import (
    adjustFilesCollection,
    adjustFilesShare,
    mergeResultsCollection,
    mergeResultsShare,
)


UTILS = Path(__file__).resolve().parents[1] / "PolicyGapper" / "Utils"
ENTRY = {"data_type": "Name", "policy_reference": "We collect names.", "lang": "English"}


def report(*entries):
    return {"omitted_declarations": list(entries)}


class ResultFilesTests(unittest.TestCase):
    def setUp(self):
        work = tempfile.TemporaryDirectory()
        self.addCleanup(work.cleanup)
        self.root = Path(work.name)
        self.file = self.root / "report.json"

    def test_plain_json_is_byte_identical(self):
        for module in (adjustFilesCollection, adjustFilesShare):
            for content in (b'{"omitted_declarations":[]}', b'  {\r\n"omitted_declarations": []\r\n}\r\n',
                            b'{"a":1}', b'[]', b'null'):
                with self.subTest(module=module.__name__, content=content):
                    self.file.write_bytes(content)
                    module.remove_first_last_lines(self.file)
                    self.assertEqual(self.file.read_bytes(), content)

    def test_only_outer_json_fence_is_removed(self):
        entry = dict(ENTRY, policy_reference="Prénom et nom, y compris ```.")
        body = json.dumps(report(entry), ensure_ascii=False, indent=2).encode() + b"\r\n"
        for fence in (b"```json", b"```JSON", b"```"):
            with self.subTest(fence=fence):
                self.file.write_bytes(b"\n " + fence + b"\r\n" + body + b"``` \n")
                adjustFilesCollection.remove_first_last_lines(self.file)
                adjustFilesCollection.remove_first_last_lines(self.file)
                self.assertEqual(self.file.read_bytes(), body)

    def test_malformed_input_is_not_rewritten(self):
        for content in ("", "```json\n{bad}\n```",
                        '```json\n{"omitted_declarations":[]}',
                        '```python\n{"omitted_declarations":[]}\n```',
                        'answer\n{"omitted_declarations":[]}\nend',
                        '{"omitted_declarations":[], "extra": NaN}'):
            with self.subTest(content=content):
                self.file.write_text(content, encoding="utf-8")
                with self.assertRaises(ValueError):
                    adjustFilesShare.remove_first_last_lines(self.file)
                self.assertEqual(self.file.read_text(encoding="utf-8"), content)

    def test_merge_uses_type_reference_and_language_in_input_order(self):
        different = [dict(ENTRY, data_type="Address"), dict(ENTRY, lang="French"),
                     dict(ENTRY, policy_reference="We may also ask for a surname.")]
        groups = [report(ENTRY, ENTRY), report(), report(dict(ENTRY, extra=True), *different)]
        for module in (mergeResultsCollection, mergeResultsShare):
            with self.subTest(module=module.__name__):
                self.assertEqual(module.merge_omitted_declarations(groups), report(ENTRY, *different))
                self.assertEqual(module.merge_omitted_declarations([report(), report()]), report())

    def test_placeholders_are_ignored_and_missing_fields_use_the_same_defaults(self):
        no_lang = {"data_type": "Name", "policy_reference": "We collect names."}
        no_quote = {"data_type": "Crash logs"}
        groups = [report({}, None, {"data_type": ""}, no_lang, no_quote),
                  report(dict(no_lang, lang="unknown"), dict(no_quote, policy_reference=None))]
        for module in (mergeResultsCollection, mergeResultsShare):
            with self.subTest(module=module.__name__):
                self.assertEqual(module.merge_omitted_declarations(groups), report(no_lang, no_quote))

    def test_merge_rejects_malformed_declarations(self):
        for invalid in (None, {}, {"omitted_declarations": {}}, report(dict(ENTRY, data_type=[]))):
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                mergeResultsCollection.merge_omitted_declarations([report(ENTRY), invalid])

    def run_cli(self, utility, *args, success=True):
        # A temporary project layout exercises the same paths used by run.sh.
        utils = self.root / "PolicyGapper" / "Utils"
        utils.mkdir(parents=True, exist_ok=True)
        for file in ("result_files.py", utility + ".py"):
            shutil.copyfile(UTILS / file, utils / file)
        result = subprocess.run([sys.executable, "-B", utils / (utility + ".py"), *args],
                                cwd=self.root, capture_output=True, text=True)
        self.assertEqual(result.returncode == 0, success, result.stderr)

    def test_cli_preserves_underscores_for_both_activities(self):
        package = "cn.example.my_app_one"
        for activity in ("Collection", "Share"):
            folder = self.root / "PolicyGapper" / "AnalysisResults" / ("AnalysisResults" + activity)
            folder.mkdir(parents=True)
            names = []
            for group in ("DeviceData", "PersonalInfo", "UserGeneratedData"):
                stem = f"{package}_{activity}{group}"
                payload = json.dumps(report(ENTRY))
                name = stem + ".json"
                (folder / name).write_text(f"```json\n{payload}\n```", encoding="utf-8")
                self.run_cli("adjustFiles" + activity, stem)
                self.assertEqual(json.loads((folder / name).read_bytes()), report(ENTRY))
                names.append(name)
            self.run_cli("mergeResults" + activity, *names)
            self.assertEqual(json.loads((folder / (package + ".json")).read_bytes()), report(ENTRY))
            self.assertFalse((folder / "cn.example.my.json").exists())

    def test_cli_errors_preserve_previous_output(self):
        folder = self.root / "PolicyGapper" / "AnalysisResults" / "AnalysisResultsShare"
        folder.mkdir(parents=True)
        output = folder / "org.test_app.json"
        output.write_bytes(b"previous output")
        first = folder / "org.test_app_ShareDeviceData.json"
        first.write_text(json.dumps(report(ENTRY)), encoding="utf-8")
        second = folder / "org.test_app_SharePersonalInfo.json"
        self.run_cli("mergeResultsShare", first.name, second.name, success=False)
        second.write_bytes(b"```json\n{bad}\n```")
        self.run_cli("adjustFilesShare", second.stem, success=False)
        self.assertEqual(second.read_bytes(), b"```json\n{bad}\n```")
        self.run_cli("mergeResultsShare", first.name, second.name, success=False)
        for name in ("other.app_SharePersonalInfo.json", "org.test_app_CollectionDeviceData.json",
                     "org.test_app_Unknown.json"):
            (folder / name).write_text(json.dumps(report()), encoding="utf-8")
            self.run_cli("mergeResultsShare", first.name, name, success=False)
        self.assertEqual(output.read_bytes(), b"previous output")


if __name__ == "__main__":
    unittest.main()
