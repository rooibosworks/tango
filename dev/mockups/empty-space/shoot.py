"""The empty space at the right on Mac and iPad: how it is now, and split evenly beside the menu.
Laid over the real app. Needs `serve_acct.py 5071 owner@example.com`. Usage: shoot.py [port]"""
import json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
OUT = Path(__file__).parent / "shots"
port = sys.argv[1] if len(sys.argv) > 1 else "5071"
# The page is centred in the space beside the menu; the top bar still goes from edge to edge.
EVEN = """@media (min-width: 721px) {
  html:not(#_) body:has(> .tg-tabbar) { padding-right: 0; }
  html:not(#_) .top-bar.top-bar {
    margin-left: calc(50% - 50vw - var(--side) / 2); margin-right: calc(50% - 50vw + var(--side) / 2);
    padding-left: calc(50vw - 50% + var(--side) / 2); padding-right: calc(50vw - 50% - var(--side) / 2); }
}"""
SIZES = {"mac": (1152, 687), "ipad": (1180, 820), "ipad-tall": (820, 1180)}
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/opt/pw-browsers/chromium")
    for look, css in {"now": "", "even": EVEN}.items():
        for name, (width, height) in SIZES.items():
            ctx = browser.new_context(locale="ja-JP", service_workers="block", viewport={"width": width, "height": height}, device_scale_factor=2)
            ctx.add_init_script("sessionStorage.setItem('tango-splash-seen', '1'); let n = 7; Math.random = () => (n = n * 16807 %% 2147483647) / 2147483647; addEventListener('DOMContentLoaded', () => { const s = document.createElement('style'); s.textContent = %s; document.body.append(s); })" % json.dumps(css))
            page = ctx.new_page()
            for part, url in {"home": "/", "settings": "/settings"}.items():
                page.goto(f"http://127.0.0.1:{port}{url}"); page.wait_for_timeout(800)
                page.screenshot(path=OUT / f"{name}-{part}-{look}.png")
                # Room at the left (after the menu) and at the right of the page.
                print(look, name, part, page.evaluate("() => { const m = document.querySelector('body > main').getBoundingClientRect(), t = document.querySelector('.tg-tabbar').getBoundingClientRect(); return [Math.round(m.left - t.right), Math.round(innerWidth - m.right), 'wide ' + Math.round(m.width), 'sideways ' + (document.documentElement.scrollWidth - innerWidth)] }"))
            ctx.close()
    browser.close()
