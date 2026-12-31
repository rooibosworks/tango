"""Takes the same screens as they are now, with a.css, and with a.css + b.css.
Needs `serve_acct.py 5071 owner@example.com`. Usage: shoot.py now|a|b [scale] [ja-JP|en-US] [height]"""
import json, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
HERE = Path(__file__).parent
which = sys.argv[1]; scale = int(sys.argv[2]) if len(sys.argv) > 2 else 1
lang = sys.argv[3] if len(sys.argv) > 3 else "ja-JP"; height = int(sys.argv[4]) if len(sys.argv) > 4 else 793
OUT = HERE / "shots"
# The room an iPhone keeps free above its home bar.
css = ":root { --sab: 34px !important; }"
if which in "ab": css += (HERE / "a.css").read_text()
if which == "b": css += (HERE / "b.css").read_text()
ADD = "addEventListener('DOMContentLoaded', () => { const s = document.createElement('style'); s.textContent = %s; document.body.append(s); })" % json.dumps(css)
# Page overflow, text under 12px, and buttons whose tap area is under 28 high (Apple's minimum).
CHECK = """() => { const seen = e => { const b = e.getBoundingClientRect(); return b.width > 1 && b.height > 1 && b.top < innerHeight && !e.closest('.nav-stack') };
  const all = [...document.querySelectorAll('body *')].filter(seen);
  const small = all.filter(e => [...e.childNodes].some(n => n.nodeType == 3 && n.textContent.trim()) && parseFloat(getComputedStyle(e).fontSize) < 12).map(e => e.textContent.trim());
  const tap = all.filter(e => e.matches('button,a') && e.getBoundingClientRect().height < 28).map(e => e.textContent.trim());
  const bar = document.querySelector('.tg-tabbar'), top = bar && bar.offsetHeight ? bar.getBoundingClientRect().top : innerHeight;
  const last = Math.max(...[...document.querySelectorAll('main *')].filter(seen).filter(e => !e.closest('.season-decor')).map(e => e.getBoundingClientRect().bottom));
  return { over: document.scrollingElement.scrollHeight - innerHeight, small, tap, roomLeft: Math.round(top - last) } }"""
with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/opt/pw-browsers/chromium")
    ctx = browser.new_context(locale=lang, service_workers="block", viewport={"width": 393 if height > 700 else 375, "height": height}, has_touch=True, is_mobile=True, device_scale_factor=scale)
    ctx.add_init_script("sessionStorage.setItem('tango-splash-seen', '1'); let n = 7; Math.random = () => (n = n * 16807 % 2147483647) / 2147483647;" + ADD)
    page = ctx.new_page()
    # One screenshot and its measurements.
    def snap(name):
        page.wait_for_timeout(900); page.screenshot(path=OUT / f"{which}-{name}{'' if lang == 'ja-JP' and height == 793 else '-' + lang[:2] + str(height)}.png"); print(which, name, page.evaluate(CHECK))
    page.goto("http://127.0.0.1:5071/"); snap("home")
    page.tap(".tg-deck[data-deck='main']"); snap("setup")
    page.tap("#start-session"); snap("lesson")
    for name, url in {"add": "/add-vocabulary", "deck": "/deck/main", "settings": "/settings"}.items():
        page.goto("http://127.0.0.1:5071" + url); snap(name)
    browser.close()
