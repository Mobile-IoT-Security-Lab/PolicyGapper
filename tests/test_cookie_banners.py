"""Local Chromium fixtures for privacy-policy printing. No public sites are used."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PolicyGapper.Utils.ScraperPPP import _exclude_cookie_banners_from_print, save_pdf_robust

try:
    from playwright.sync_api import sync_playwright
except ImportError:
    sync_playwright = None

try:
    import pypdfium2 as pdfium
except ImportError:
    pdfium = None


FIXTURE = """
<!doctype html>
<style>.fixed { position: fixed; bottom: 0 }</style>
<main>
  <h1>Privacy policy</h1>
  <section id="cookies">CookieRetention applies for 90 days.</section>
  <section class="gdpr consent">ConsentRights</section>
  <div class="banner">PolicyBanner</div>
  <div class="overlay">PolicyOverlay</div>
  <div class="modal-backdrop">PolicyBackdrop</div>
  <div role="alertdialog">PolicyAlert</div>
  <div role="dialog" aria-label="Cookie policy">PolicyDialog</div>
  <button class="cookie-settings">COOKIE</button>
  <button id="cookie-help">OK</button>
</main>
<aside id="onetrust-banner-sdk" class="fixed">
  BannerOnlyText: We use cookies.
  <button>Accept all cookies</button>
  <button>Reject all</button>
</aside>
<script>
  window.clicks = [];
  document.addEventListener('click', event => window.clicks.push(event.target.innerText));
</script>
"""


@unittest.skipUnless(sync_playwright, "Requires Playwright and its Chromium browser")
class CookieBannerTests(unittest.TestCase):
    def test_only_confirmed_banner_is_hidden_and_only_in_print(self):
        with sync_playwright() as pw, pw.chromium.launch(headless=True) as browser:
            page = browser.new_page()
            page.set_content(FIXTURE + """
                <div class="fixed cookie-banner">
                  We use cookies. <button>OK</button>
                </div>
                <div id="cookie-banner">
                  We use cookies. <button>Accept all</button>
                </div>
                <div class="fixed overlay" role="dialog">
                  We use cookies. <button>Accept all</button>
                </div>
                <div class="fixed cookie-consent-banner">
                  <article>Cookie policy</article><button>Reject all</button>
                </div>
                <div class="fixed" id="cookie-notice">
                  We use cookies. <button hidden>Accept all</button>
                </div>
                <div class="fixed" id="cookie-consent-banner">
                  Site settings. <button>Accept all</button>
                </div>
            """)
            original = page.locator("body").inner_text()
            self.assertEqual(_exclude_cookie_banners_from_print(page), 1)
            self.assertEqual(page.locator("body").inner_text(), original)
            page.emulate_media(media="print")
            self.assertFalse(page.locator("#onetrust-banner-sdk").is_visible())
            for node in page.locator("main > *, body > div").all():
                self.assertTrue(node.is_visible(), node.inner_text())
            self.assertEqual(page.evaluate("window.clicks"), [])

    @unittest.skipUnless(pdfium, "PDF text check requires optional pypdfium2")
    def test_local_pdf_keeps_policy_sections_and_delayed_content(self):
        with tempfile.TemporaryDirectory() as work:
            source = Path(work) / "policy.html"
            target = Path(work) / "policy.pdf"
            source.write_text(FIXTURE + """
                <script>
                setTimeout(() => {
                    document.querySelector('main').append('DelayedPolicyText');
                }, 100);
                </script>
            """, encoding="utf-8")
            save_pdf_robust(source.as_uri(), str(target))
            with pdfium.PdfDocument(str(target)) as doc:
                text = " ".join(page.get_textpage().get_text_bounded() for page in doc)
            self.assertNotIn("BannerOnlyText", text)
            for token in ("CookieRetention", "ConsentRights", "PolicyBanner", "PolicyOverlay",
                          "PolicyBackdrop", "PolicyAlert", "PolicyDialog", "DelayedPolicyText"):
                self.assertIn(token, text)

    def test_http_errors_are_not_printed(self):
        for status in (403, 404, 500):
            with self.subTest(status=status), patch("playwright.sync_api.sync_playwright") as start:
                browser = start.return_value.__enter__.return_value.chromium.launch.return_value
                page = browser.new_page.return_value
                page.goto.return_value.status = status
                with self.assertRaisesRegex(RuntimeError, f"HTTP {status}"):
                    save_pdf_robust("https://example.invalid/policy", "unused.pdf")
                page.pdf.assert_not_called()
                browser.close.assert_called_once()
