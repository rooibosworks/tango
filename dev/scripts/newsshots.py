"""ニュース screenshots (2026-12-24): list and sheet, light and dark, Japanese and English.
Needs serve_acct.py on port 5071. Jisho is faked so the word lookup can be shown."""
import json
from playwright.sync_api import sync_playwright

OUT = "/home/user/tango/dev/mockups/news/built/"
FAKE_JISHO = {"word": "", "results": [{"word": "不正", "reading": "ふせい", "exact_word": "不正", "exact_reading": "ふせい",
                                        "meaning": "injustice; unfairness; wrongdoing; dishonesty", "exact_match": True}]}

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/opt/pw-browsers/chromium")
    for locale, scheme, size in [("ja-JP", "light", (393, 852)), ("ja-JP", "dark", (393, 852)),
                                 ("en-US", "light", (393, 852)), ("ja-JP", "light", (375, 667))]:
        name = f"{locale[:2]}-{scheme}-{size[1]}"
        ctx = browser.new_context(locale=locale, service_workers="block", viewport={"width": size[0], "height": size[1]},
                                  device_scale_factor=2, has_touch=True, is_mobile=True, color_scheme=scheme)
        ctx.add_init_script("sessionStorage.setItem('tango-splash-seen','1')")
        ctx.route("**/api/vocabulary/jisho", lambda r: r.fulfill(status=200, body=json.dumps(FAKE_JISHO), content_type="application/json"))
        page = ctx.new_page()
        page.goto("http://127.0.0.1:5071/")
        page.wait_for_timeout(2500)
        page.evaluate("u => TangoNav.go(u)", "/news")
        page.wait_for_timeout(2500)
        frame = [f for f in page.frames if f.url.endswith("/news")][-1]
        over = frame.evaluate("() => document.documentElement.scrollHeight - innerHeight")
        rows = frame.evaluate("() => document.querySelectorAll('.news-row').length")
        page.screenshot(path=OUT + name + "-list.png")
        # Open the first headline and select a word in its paragraph.
        frame.locator(".news-row").first.click(timeout=5000)
        page.wait_for_timeout(600)
        frame.evaluate("""() => {
            const text = document.getElementById('sheet-text');
            const node = text.firstChild.nodeType === 3 ? text.firstChild : text.childNodes[0];
            const range = document.createRange(); range.setStart(node, 0); range.setEnd(node, 2);
            const sel = getSelection(); sel.removeAllRanges(); sel.addRange(range);
        }""")
        page.wait_for_timeout(1200)
        sheet_over = frame.evaluate("() => { const s = document.querySelector('.tg-sheet'); return s.scrollHeight - s.clientHeight; }")
        page.screenshot(path=OUT + name + "-sheet.png")
        print(name, "rows:", rows, "page overflow:", over, "sheet overflow:", sheet_over)
        ctx.close()
    browser.close()
