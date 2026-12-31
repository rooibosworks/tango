"""Backgrounds to replace the dots, laid over the real app. Needs `serve_acct.py 5071 owner@example.com`.
Only Tango's own colour names are used, so dark mode follows by itself."""
import json, sys
from pathlib import Path
from urllib.parse import quote
from playwright.sync_api import sync_playwright
OUT = Path(__file__).parent / "shots"
port = sys.argv[1] if len(sys.argv) > 1 else "5071"
# A picture used as a stencil: the shape comes from the drawing, the colour from Tango's names.
def stencil(width, height, drawing, colour):
    svg = f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' height='{height}' viewBox='0 0 {width} {height}'>{drawing}</svg>"
    image = f'url("data:image/svg+xml,{quote(svg)}")'
    return f"body::before {{ content: ''; position: fixed; inset: 0; z-index: -2; pointer-events: none; background: {colour}; -webkit-mask: {image}; mask: {image}; }}"
# One sakura petal at a place, turned and sized.
def petal(x, y, turn, size):
    return f"<path transform='translate({x} {y}) rotate({turn}) scale({size})' d='M0 9C-7 4-7-5-2.5-9L0-6.5 2.5-9C7-5 7 4 0 9Z'/>"
STYLES = {
    "now": "",
    "d": "body { background-image: none !important; }",
    "b": "body { background: linear-gradient(color-mix(in srgb, var(--sakura-soft) 95%, var(--bg)), var(--bg) 62%) fixed var(--bg) !important; }",
    "c": "body { background-image: linear-gradient(90deg, var(--check) 50%, transparent 50%), linear-gradient(var(--check) 50%, transparent 50%) !important; background-size: 28px 28px !important; background-position: 0 0 !important; --check: color-mix(in srgb, var(--sakura-soft) 38%, transparent); }",
    "a": "body { background-image: none !important; }" + stencil(150, 170, petal(24, 30, 25, 1) + petal(104, 16, -50, .75) + petal(72, 78, 110, .9) + petal(132, 104, 15, 1.05) + petal(22, 130, -30, .8) + petal(88, 150, 70, .7), "color-mix(in srgb, var(--sakura-soft) 85%, var(--bg))"),
}
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/opt/pw-browsers/chromium")
    for key, css in STYLES.items():
        for scheme in ("light", "dark"):
            ctx = browser.new_context(locale="ja-JP", service_workers="block", viewport={"width": 393, "height": 793}, has_touch=True, is_mobile=True, device_scale_factor=2, color_scheme=scheme)
            add = ":root { --sab: 34px !important; }" + css
            ctx.add_init_script("sessionStorage.setItem('tango-splash-seen', '1'); let n = 7; Math.random = () => (n = n * 16807 %% 2147483647) / 2147483647; addEventListener('DOMContentLoaded', () => { const s = document.createElement('style'); s.textContent = %s; document.body.append(s); })" % json.dumps(add))
            page = ctx.new_page()
            for name, url in ({"home": "/", "search": "/vocabulary-search", "deck": "/deck/main"} if scheme == "light" else {"dark": "/"}).items():
                page.goto(f"http://127.0.0.1:{port}{url}"); page.wait_for_timeout(700)
                page.screenshot(path=OUT / f"{key}-{name}.png")
            ctx.close()
    browser.close()
