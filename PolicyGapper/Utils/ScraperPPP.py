import argparse
import json
from pathlib import Path
from urllib.parse import urlsplit


ROOT = Path(__file__).resolve().parents[2]


def policy_url(package):
    """Use only the policy stored with this package's Data Safety declarations."""
    if Path(package).name != package:
        raise ValueError("Invalid package name")
    path = ROOT / "DSS" / f"{package}.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    url = data.get("privacyPolicyUrl") if isinstance(data, dict) else None
    if isinstance(url, str):
        url = url.strip()
        parts = urlsplit(url)
        if parts.scheme in {"http", "https"} and parts.hostname:
            return url
    raise ValueError(f"No valid privacy policy URL for {package}")


def _exclude_cookie_banners_from_print(page):
    """Keep ambiguous content visible and never submit a consent choice."""
    return page.evaluate(
        r"""() => {
            const selectors = [
                '#onetrust-banner-sdk', '#CybotCookiebotDialog', '#cookie-law-info-bar',
                '#cookie-banner', '#cookie-consent-banner', '#cookie-notice',
                '.cookie-banner', '.cookie-consent-banner', '.cky-consent-container',
                '[role="dialog"][aria-label="Cookie consent" i]',
                '[role="alertdialog"][aria-label="Cookie consent" i]'
            ];
            const action = /^(?:(?:accept|allow|reject|decline|refuse)(?: all)?(?: cookies)?|(?:essential|necessary) cookies only)$/i;
            const content = 'html, body, main, article, h1, [role="main"], [role="article"]';
            const visible = el => el.getClientRects().length > 0 &&
                getComputedStyle(el).visibility === 'visible';
            const banners = [];
            for (const el of document.querySelectorAll(selectors.join(','))) {
                if (!visible(el) || getComputedStyle(el).position !== 'fixed') continue;
                if (el.matches(content) || el.querySelector(content)) continue;
                if (!/\bcookies?\b/i.test(el.innerText)) continue;
                const controls = el.querySelectorAll('button, [role="button"]');
                if ([...controls].some(b => visible(b) && action.test((b.innerText || '').trim()))) {
                    banners.push(el);
                }
            }
            if (!banners.length) return 0;
            // Scope the print rule to the specific nodes checked above.
            const marker = 'data-pg-banner-' + Math.random().toString(36).slice(2);
            for (const banner of banners) banner.setAttribute(marker, '');
            const sheet = new CSSStyleSheet();
            sheet.replaceSync('@media print { [' + marker + '] { display: none !important; } }');
            document.adoptedStyleSheets = [...document.adoptedStyleSheets, sheet];
            return banners.length;
        }"""
    )


def save_pdf_robust(url, output_file):
    from playwright.sync_api import sync_playwright

    # Consent extensions can click buttons or set cookies before our checks.
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(headless=True)
        try:
            page = browser.new_page()
            page.set_extra_http_headers({"User-Agent": "Mozilla/5.0"})
            response = page.goto(url, wait_until="domcontentloaded", timeout=60000)
            if response is not None and response.status >= 400:
                raise RuntimeError(f"Privacy policy request returned HTTP {response.status}")
            # Allow time for policies and notices rendered by client-side scripts.
            page.wait_for_timeout(7000)
            excluded = _exclude_cookie_banners_from_print(page)
            page.pdf(path=output_file, format="A4", print_background=True)
            print(f"PDF saved to {output_file}. Cookie banners excluded from print: {excluded}")
        finally:
            browser.close()


def main():
    parser = argparse.ArgumentParser(description="Save the privacy policy of one Google Play app.")
    parser.add_argument("package")
    args = parser.parse_args()
    try:
        url = policy_url(args.package)
    except (OSError, ValueError) as error:
        parser.error(str(error))

    from google_play_scraper import app

    result = app(args.package, lang="en", country="us")
    metadata = ROOT / "PolicyGapper" / "app_data"
    metadata.mkdir(exist_ok=True)
    (metadata / f"{args.package}.json").write_text(
        json.dumps(result, indent=4, ensure_ascii=False), encoding="utf-8"
    )
    output = ROOT / "PPP"
    output.mkdir(exist_ok=True)
    save_pdf_robust(url, output / f"{args.package}.pdf")


if __name__ == "__main__":
    main()
