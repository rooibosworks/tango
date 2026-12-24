"""Mockups for a name for the splash greeting (2026-12-24), drawn on the real 設定 and Home.
Needs serve_acct.py on port 5071. Writes dev/mockups/splash-name/."""
from playwright.sync_api import sync_playwright

OUT = "/home/user/tango/dev/mockups/splash-name/"
CSS = """
.mk-name{display:flex;align-items:center;gap:6px;margin:0;font-size:17px;font-weight:700;line-height:1.3;color:var(--ink);background:none;border:0;padding:0;font-family:var(--font-jp)}
.mk-name svg{width:15px;height:15px;color:var(--ink-muted)}
.mk-name.empty{color:var(--sakura-ink);font-size:15px}
.mk-small{display:block;font-size:12px;color:var(--ink-muted);line-height:1.4;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}
.mk-row{display:flex;align-items:center;justify-content:space-between;gap:10px}
.mk-row .mk-val{color:var(--ink-muted);font-weight:600;font-size:14px}
.mk-field{display:block;width:100%;margin:12px 0 4px;padding:12px 14px;min-height:50px;border:1.5px solid var(--line);border-radius:var(--radius-md);background:var(--surface);color:var(--ink);font:inherit;font-size:17px;font-family:var(--font-jp)}
.mk-field:focus{outline:none;border-color:var(--sakura)}
.mk-preview{margin:10px 0 0;padding:12px 14px;border-radius:var(--radius-md);background:var(--surface-sunken);font-family:var(--font-jp);font-size:15px;color:var(--ink);text-align:center}
.mk-preview small{display:block;font-size:12px;color:var(--ink-muted);margin-bottom:2px;font-family:var(--font-sans)}
.mk-skip{display:block;width:100%;margin-top:6px;min-height:44px;border:0;background:none;color:var(--ink-muted);font:inherit;font-weight:600;font-size:14px}
"""
PEN = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round"><path d="M4 20h4L19 9l-4-4L4 16z"/><path d="M14 6l4 4"/></svg>'
SHEET = """<div class="tg-backdrop is-open"></div><div class="tg-sheet is-open" style="transform:none;opacity:1;bottom:calc(var(--tabbar-space) + 4px)"><div class="tg-sheet-grab"></div>
<h2>{title}</h2><p class="tg-sheet-sub">{sub}</p>
<input class="mk-field" value="{value}" placeholder="例：ロブ">
<div class="mk-preview"><small>スプラッシュの表示</small>こんばんは、{value}さん</div>
<button class="tg-btn tg-btn-primary tg-btn-block">{button}</button>{extra}</div>"""

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path="/opt/pw-browsers/chromium")
    ctx = browser.new_context(locale="ja-JP", service_workers="block", viewport={"width": 393, "height": 852},
                              device_scale_factor=2, has_touch=True, is_mobile=True)
    ctx.add_init_script("sessionStorage.setItem('tango-splash-seen','1')")
    page = ctx.new_page()
    page.goto("http://127.0.0.1:5071/")
    page.wait_for_timeout(2500)
    page.screenshot(path=OUT + "0-home-now.png")
    page.evaluate("u => TangoNav.go(u)", "/settings")
    page.wait_for_timeout(2500)
    frame = [f for f in page.frames if f.url.endswith("/settings")][-1]
    frame.add_style_tag(content=CSS)
    page.screenshot(path=OUT + "0-settings-now.png")
    original = frame.evaluate("() => document.querySelector('.account-card').innerHTML")

    # A: the name is the account card's first line; tap it to change it in a sheet.
    frame.evaluate("""([pen]) => { const box = document.querySelector('.account-row > div');
        box.innerHTML = `<button class="mk-name">ロブ ${pen}</button><span class="mk-small">owner@example.com · 同期済み</span>`; }""", [PEN])
    page.screenshot(path=OUT + "A-card.png")
    frame.evaluate("h => document.body.insertAdjacentHTML('beforeend', h)", SHEET.format(
        title="名前", sub="スプラッシュのあいさつに使います。空にすると名前なしになります。", value="ロブ", button="保存", extra=""))
    page.screenshot(path=OUT + "A-sheet.png")
    frame.evaluate("() => document.querySelectorAll('.tg-backdrop,.tg-sheet').forEach(e => e.remove())")
    frame.evaluate("([pen]) => { document.querySelector('.account-row > div').innerHTML = `<button class=\"mk-name empty\">＋ 名前を設定</button><span class=\"mk-small\">owner@example.com · 同期済み</span>`; }", [PEN])
    page.screenshot(path=OUT + "A-card-empty.png")

    # B: a 名前 row at the top of the study settings card (name on the left, value on the right).
    frame.evaluate("h => { document.querySelector('.account-card').innerHTML = h; }", original)
    frame.evaluate("""() => { const card = [...document.querySelectorAll('section.card')].find(c => c.querySelector('.segment'));
        const row = document.createElement('div'); row.className = 'mk-row';
        row.style.cssText = 'padding:8px 0 10px;border-bottom:1px solid var(--line);margin-bottom:8px';
        row.innerHTML = '<b style="font-size:15px">名前</b><span class="mk-val">ロブ ›</span>';
        card.prepend(row); }""")
    over = frame.evaluate("() => document.documentElement.scrollHeight - innerHeight")
    page.screenshot(path=OUT + "B-row.png")
    print("B overflow:", over)
    frame.evaluate("() => document.querySelector('.mk-row').remove()")

    # C: new people are asked once on Home (skippable); changed later as in A.
    page.evaluate("u => TangoNav.go(u)", "/")
    page.wait_for_timeout(1500)
    page.add_style_tag(content=CSS)
    page.evaluate("h => document.body.insertAdjacentHTML('beforeend', h)", SHEET.format(
        title="なんと呼べばいいですか？", sub="アプリを開いたときのあいさつに使います。あとで設定で変えられます。", value="ロブ", button="はじめる",
        extra='<button class="mk-skip">スキップ</button>'))
    page.screenshot(path=OUT + "C-home-ask.png")
    browser.close()
