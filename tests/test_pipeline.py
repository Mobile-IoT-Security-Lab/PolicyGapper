"""Offline checks for the scraper hand-off and failure isolation in run.sh."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from PolicyGapper.Utils import ScraperPPP


SOURCE = Path(__file__).resolve().parents[1] / "PolicyGapper"


class PipelineTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.project = self.root / "PolicyGapper"
        scraper = self.project / "google-play-scraper"
        lib = scraper / "lib"
        lib.mkdir(parents=True)
        self.script = scraper / "ScraperDSS.js"
        shutil.copy(SOURCE / "google-play-scraper/ScraperDSS.js", self.script)
        (scraper / "package.json").write_text('{"type":"module"}')
        (lib / "app.js").write_text("""
            export default async function ({ appId }) {
                if (appId === 'error.app') throw new Error('listing failed');
                if (appId === 'empty.url') return {privacyPolicy: '  '};
                if (appId === 'bad.url') return {privacyPolicy: 'file:///local'};
                if (appId === 'dss.only') return {};
                return {privacyPolicy: 'https://example.org/' + appId};
            }
        """)
        (lib / "datasafety.js").write_text("""
            export default async function ({ appId }) {
                await new Promise(resolve => setTimeout(resolve, 10));
                if (appId === 'error.dss') throw new Error('fetch failed');
                return {collectedData: [], sharedData: [],
                    privacyPolicyUrl: appId === 'dss.only' ? 'https://example.org/dss' : null};
            }
        """)
        self.dss = self.root / "DSS"

    def scrape(self, *args):
        return subprocess.run(["node", str(self.script), *args], cwd=self.project,
                              capture_output=True, text=True, timeout=10)

    def test_per_package_url_and_scraper_errors(self):
        with patch.object(ScraperPPP, "ROOT", self.root):
            self.assertEqual(self.scrape("test.first").returncode, 0)
            self.assertEqual(ScraperPPP.policy_url("test.first"), "https://example.org/test.first")
            # A file left by older versions must never be used for another package.
            (self.project / "UrlPrivacyPolicy.txt").write_text("https://example.org/test.first")
            for package in ("empty.url", "error.app", "error.dss", "bad.url"):
                with self.subTest(package=package):
                    proc = self.scrape(package)
                    self.assertNotEqual(proc.returncode, 0)
                    self.assertIn(package, proc.stderr)
                    self.assertNotIn("ReferenceError", proc.stderr)
                    self.assertFalse((self.dss / f"{package}.json").exists())
                    self.assertNotIn("Saved", proc.stdout)
            self.assertEqual(self.scrape("dss.only").returncode, 0)
            self.assertEqual(ScraperPPP.policy_url("dss.only"), "https://example.org/dss")
            for value in (None, "", " ", "javascript:alert(1)", "https://"):
                (self.dss / "empty.url.json").write_text(json.dumps({"privacyPolicyUrl": value}))
                with self.assertRaises(ValueError):
                    ScraperPPP.policy_url("empty.url")

    def test_argument_and_write_errors_exit_nonzero(self):
        self.assertNotEqual(self.scrape().returncode, 0)
        self.dss.mkdir()
        (self.dss / "error.write.json").mkdir()
        proc = self.scrape("error.write")
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("error.write", proc.stderr)
        self.assertNotIn("Saved", proc.stdout)

    def test_batch_continues_after_bad_inputs_and_stages(self):
        project = self.project
        shutil.copy(SOURCE / "run.sh", project)
        utils = project / "Utils"
        utils.mkdir()
        for path in (SOURCE / "Utils").glob("*.py"):
            shutil.copy(path, utils)
        # Run the real CLI utilities. Substitute only the remote services and PDF rendering.
        (utils / "ScraperPPP.py").rename(utils / "policy.py")
        (utils / "ScraperPPP.py").write_text("""
import sys
from pathlib import Path
from policy import policy_url
app = sys.argv[1]
Path(app + '.fetched').write_text(policy_url(app))
""")
        for stage in ("LLMPreAnalysisScripts", "LLMAnalysisScripts", "LLMPostAnalysisScipts"):
            for source in (SOURCE / stage).rglob("*.py"):
                target = project / source.relative_to(SOURCE)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text("""
import sys
from pathlib import Path
app = sys.argv[1]
script = Path(__file__).stem
activity = 'Collection' if 'Collection' in script else 'Share'
folder = Path('AnalysisResults', 'AnalysisResults' + activity)
folder.mkdir(parents=True, exist_ok=True)
if script.startswith('PreAnalysis'):
    sys.exit(1 if app == 'error.pre' else 0)
if script.startswith('PostAnalysis'):
    if app == 'error.post':
        sys.exit(1)
    data = (folder / (app + '.json')).read_text()
    path = folder / f'{app}_{activity.upper()}_VALIDATED.json'
else:
    data = {'bad.json': '{invalid', 'bad.schema': '{}'}.get(app, '{"omitted_declarations":[]}')
    path = folder / f'{app}_{script}.json'
path.write_text(data)
""")
        first = "com.huckleberry_labs.app"
        last = "com.noctuasoftware.stellarium_free"
        bad = ["empty.url", "error.dss", "error.pre", "bad.json", "bad.schema", "error.post"]
        self.dss.mkdir()
        (self.dss / "empty.url.json").write_text('{"privacyPolicyUrl":"https://stale.invalid/"}')
        (project / "input").mkdir()
        (project / "input/list.txt").write_bytes("\r\n".join([first, *bad, last]).encode())
        proc = subprocess.run(["bash", str(project / "run.sh")], cwd=self.root, text=True,
                              capture_output=True, timeout=40)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        for package in bad:
            self.assertIn(f"Pipeline failed for {package}", proc.stderr)
            self.assertNotIn(f"Pipeline completed for: {package}", proc.stdout)
        for package in ("empty.url", "error.dss"):
            self.assertFalse((project / f"{package}.fetched").exists())
        for package in (first, last):
            self.assertEqual((project / f"{package}.fetched").read_text(),
                             f"https://example.org/{package}")
            self.assertIn(f"Pipeline completed for: {package}", proc.stdout)
            for activity in ("Collection", "Share"):
                path = (project / "AnalysisResults" / f"AnalysisResults{activity}" /
                        f"{package}_{activity.upper()}_VALIDATED.json")
                self.assertEqual(json.loads(path.read_bytes()), {"omitted_declarations": []})
