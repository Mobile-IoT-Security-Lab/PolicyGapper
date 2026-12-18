"""Exercise the ten Gemini entry points offline with in-memory input files."""
from io import StringIO
import json
from pathlib import Path
import runpy
import sys
import unittest
from unittest.mock import Mock, patch, sentinel

from PolicyGapper.prompts import analysis_prompt, post_prompt, pre_prompt


ROOT = Path(__file__).resolve().parents[1] / "PolicyGapper"
RESULTS = Path("/app/PolicyGapper/AnalysisResults")
DSS = '{"collectedData": [], "sharedData": []}'


class PromptDispatchTests(unittest.TestCase):
    def check_script(self, script, *parts):
        genai = Mock()
        genai.types.Part.from_text.side_effect = lambda *, text: text
        genai.types.GenerateContentConfig.side_effect = dict
        genai.errors.ServerError = RuntimeError
        client = genai.Client.return_value
        client.files.upload.return_value = sentinel.pdf
        client.models.generate_content.return_value.text = "{}"
        modules = {"google": Mock(genai=genai), "google.genai": genai,
                   "google.genai.errors": genai.errors}

        with (self.subTest(script=script), patch.dict(sys.modules, modules),
              patch.object(sys, "argv", [script, "example.app"]),
              patch.object(sys, "path", sys.path.copy())):
            runpy.run_path(str(ROOT / script), run_name="__main__")
            client.models.generate_content.assert_called_once_with(
                model="gemini-2.5-pro", contents=list(parts), config={"temperature": 0.0})
            if sentinel.pdf in parts:
                client.files.upload.assert_called_once_with(file=Path("../PPP/example.app.pdf"))
            else:
                client.files.upload.assert_not_called()

    def test_collection_and_sharing(self):
        files = {Path("../DSS/example.app.json"): DSS}
        real_open = Path.open

        def open_fixture(file, mode="r", **kwargs):
            path = Path(file)
            if mode == "w":
                return StringIO()
            if path.is_relative_to(ROOT / "prompts"):
                return real_open(path, mode, **kwargs)
            return StringIO(files[path])

        # Fail fast if an entry point would otherwise retry a broken request forever.
        with (patch.object(Path, "open", open_fixture), patch("builtins.open", open_fixture),
              patch("builtins.print"), patch("os.makedirs"),
              patch("time.sleep", side_effect=AssertionError("unexpected retry")),
              patch.dict("os.environ", GEMINI_API_KEY="test")):
            for activity in ("Collection", "Share"):
                passages = f"{activity} policy excerpts"
                report = json.dumps({"omitted_declarations": [{"policy_reference": passages}]})
                files[RESULTS / f"PreAnalysisResults{activity}/example.app.txt"] = passages
                files[RESULTS / f"AnalysisResults{activity}/example.app.json"] = report
                self.check_script(f"LLMPreAnalysisScripts/PreAnalysis{activity}.py",
                                  pre_prompt(activity), sentinel.pdf)
                for group in ("DeviceData", "PersonalInfo", "UserGeneratedData"):
                    self.check_script(f"LLMAnalysisScripts/3Group/{activity}/{activity}{group}.py",
                                      analysis_prompt(activity, group), passages, DSS)
                self.check_script(f"LLMPostAnalysisScipts/PostAnalysis{activity}.py",
                                  post_prompt(activity), report)
