"""NHK headline mockups for the 読解 tab, injected into the real reading frame, then screenshotted."""
import sys
from playwright.sync_api import sync_playwright
OUT = "/home/user/tango/dev/mockups/news/"
DARK = len(sys.argv) > 1 and sys.argv[1] == "dark"
CSS = """
main{margin:24px auto 0 !important}
.mk-h1{margin:6px 0 2px;font-size:34px;line-height:1.1;font-weight:700;letter-spacing:-.02em;font-family:var(--font-jp)}
.mk-sub{margin:0 0 12px;color:var(--ink-muted);font-size:13px;line-height:1.5}
.mk-chips{display:flex;gap:6px;flex-wrap:nowrap;overflow:hidden;margin:0 0 12px}
.mk-chip{flex:none;border:1.5px solid var(--line);background:var(--surface);border-radius:var(--radius-pill);padding:5px 10px;font-size:13px;font-weight:600;color:var(--ink);line-height:1.4}
.mk-chip.on{border-color:var(--sakura-ink);color:var(--sakura-ink);background:var(--sakura-soft)}
.mk-list{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius-lg);box-shadow:var(--shadow-card);overflow:hidden}
.mk-row{display:block;padding:11px 16px;border-bottom:1px solid var(--line)}
.mk-row:last-child{border-bottom:0}
.mk-row b{display:block;font-family:var(--font-jp);font-size:16px;line-height:1.45;font-weight:600;color:var(--ink)}
.mk-meta{display:flex;gap:8px;align-items:center;margin-top:3px;font-size:12px;color:var(--ink-muted);line-height:1.4}
.mk-yours{background:var(--sakura-soft);color:var(--sakura-ink);border-radius:var(--radius-pill);padding:1px 8px;font-weight:700}
.mk-w{text-decoration:underline;text-decoration-style:dotted;text-decoration-color:var(--sakura-ink);text-underline-offset:4px;text-decoration-thickness:2px}
.mk-sel{background:var(--sakura-soft);border-radius:4px;padding:0 2px}
.mk-dim{position:fixed;inset:0;background:rgba(0,0,0,.28);z-index:50}
.mk-sheet{position:fixed;left:0;right:0;bottom:0;z-index:51;background:var(--surface);border-radius:22px 22px 0 0;padding:10px 20px 110px;box-shadow:0 -8px 30px rgba(0,0,0,.18)}
.mk-grab{width:38px;height:5px;border-radius:3px;background:var(--line);margin:0 auto 14px}
.mk-sheet h3{margin:0 0 4px;font-family:var(--font-jp);font-size:21px;line-height:1.45;font-weight:700;color:var(--ink)}
.mk-text{font-family:var(--font-jp);font-size:17px;line-height:2;color:var(--ink);margin:10px 0 14px}
.mk-pop{position:relative;background:var(--inverse);color:var(--on-inverse);border-radius:var(--radius-md);padding:10px 14px;margin:-4px 0 14px;font-size:14px;line-height:1.5}
.mk-pop b{font-family:var(--font-jp);font-size:17px}
.mk-pop .mk-add{float:right;margin-top:4px;background:var(--surface);color:var(--ink);border-radius:var(--radius-pill);padding:4px 12px;font-weight:700;font-size:13px}
.mk-btn{display:flex;justify-content:center;align-items:center;gap:6px;width:100%;min-height:50px;border-radius:var(--radius-pill);background:var(--inverse);color:var(--on-inverse);font-weight:700;font-size:16px}
.mk-btn.ghost{background:transparent;color:var(--ink);border:1.5px solid var(--line);margin-top:8px}
.mk-card{background:var(--surface);border:1px solid var(--line);border-radius:var(--radius-lg);box-shadow:var(--shadow-card);padding:18px 18px 16px;position:relative}
.mk-tag{display:inline-block;background:var(--surface-sunken);color:var(--ink-muted);border-radius:var(--radius-pill);padding:2px 10px;font-size:12px;font-weight:700}
.mk-card h3{margin:10px 0 0;font-family:var(--font-jp);font-size:22px;line-height:1.45;font-weight:700;color:var(--ink)}
.mk-card .mk-text{margin:10px 0 12px}
.mk-mine{font-size:13px;color:var(--ink-muted);margin:0 0 14px}
.mk-mine b{color:var(--sakura-ink)}
.mk-nav{display:flex;align-items:center;justify-content:space-between;margin:12px 4px 0;font-size:13px;color:var(--ink-muted)}
.mk-arrow{width:44px;height:44px;border-radius:50%;border:1.5px solid var(--line);display:flex;align-items:center;justify-content:center;font-size:22px;color:var(--ink);background:var(--surface)}
.mk-dots{display:flex;gap:6px}.mk-dots i{width:7px;height:7px;border-radius:50%;background:var(--line)}.mk-dots i.on{background:var(--sakura-ink)}
.mk-peek{position:absolute;left:14px;right:14px;bottom:-9px;height:20px;background:var(--surface);border:1px solid var(--line);border-radius:0 0 var(--radius-lg) var(--radius-lg);z-index:-1;opacity:.7}
"""
HEADER = """<a class="back-link" href="/">← 単語カードに戻る</a><h1 class="mk-h1">ニュース</h1>
<p class="mk-sub">NHKニュース · 12月24日 9:00 更新 · <span class="mk-w">点線</span>はあなたのデッキの単語</p>"""
CHIPS = """<div class="mk-chips"><span class="mk-chip on">主要</span><span class="mk-chip">社会</span><span class="mk-chip">科学</span><span class="mk-chip">経済</span><span class="mk-chip">国際</span><span class="mk-chip">スポーツ</span></div>"""
ROWS = [
 ("東京都心で今季いちばんの<span class='mk-w'>冷え込み</span> 各地で初氷", "社会 · 8:42", 1),
 ("宇宙望遠鏡で新たな<span class='mk-w'>惑星</span>を<span class='mk-w'>観測</span> 研究チーム", "科学・文化 · 8:15", 2),
 ("年末の帰省ラッシュ始まる 新幹線の<span class='mk-w'>予約</span>は前年並み", "社会 · 7:58", 1),
 ("新しい駅ビル 来春の<span class='mk-w'>開業</span>へ 地下鉄と直結", "経済 · 7:30", 1),
 ("円相場 小幅な値動き 年末を前に取り引き少なく", "経済 · 7:02", 0),
 ("高校駅伝 あすスタート 都大路に47チーム", "スポーツ · 6:45", 0),
]
LIST = '<div class="mk-list">' + "".join(
    f'<div class="mk-row"><b>{t}</b><div class="mk-meta"><span>{m}</span>' + (f'<span class="mk-yours">あなたの単語 {n}</span>' if n else "") + '</div></div>'
    for t, m, n in ROWS) + "</div>"
SUMMARY = ("アメリカなどの研究チームは、宇宙望遠鏡を使って、地球から約120光年はなれた星のまわりに新しい"
           "<span class='mk-w'>惑星</span>を<span class='mk-w'>観測</span>したと発表しました。"
           "大気に<span class='mk-sel'>水蒸気</span>がふくまれている可能性があるということです。")
SHEET = f"""<div class="mk-dim"></div><div class="mk-sheet"><div class="mk-grab"></div>
<span class="mk-tag">科学・文化 · 8:15</span>
<h3>宇宙望遠鏡で新たな<span class='mk-w'>惑星</span>を<span class='mk-w'>観測</span> 研究チーム</h3>
<p class="mk-text">{SUMMARY}</p>
<div class="mk-pop"><span class="mk-add">＋ 追加</span><b>水蒸気</b>　すいじょうき<br>water vapour</div>
<div class="mk-btn">NHKで続きを読む ↗</div></div>"""
CARD = f"""<div class="mk-card"><span class="mk-tag">科学・文化 · 8:15</span>
<h3>宇宙望遠鏡で新たな<span class='mk-w'>惑星</span>を<span class='mk-w'>観測</span> 研究チーム</h3>
<p class="mk-text">{SUMMARY.replace("<span class='mk-sel'>水蒸気</span>",'水蒸気')}</p>
<p class="mk-mine">あなたの単語：<b>惑星・観測</b>　知らない言葉はタップで調べる</p>
<div class="mk-btn">NHKで続きを読む ↗</div><div class="mk-peek"></div></div>
<div class="mk-nav"><span class="mk-arrow">‹</span><span class="mk-dots"><i></i><i class="on"></i><i></i><i></i><i></i><i></i><i></i></span><span class="mk-arrow">›</span></div>
<p class="mk-sub" style="text-align:center;margin-top:8px">2 / 7 · 左右にスワイプで次のニュース</p>"""
SUFFIX = "-dark" if DARK else ""
with sync_playwright() as p:
    br = p.chromium.launch(executable_path="/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")
    ctx = br.new_context(locale="ja-JP", service_workers="block", viewport={"width": 393, "height": 852},
                         device_scale_factor=2, has_touch=True, is_mobile=True, color_scheme="dark" if DARK else "light")
    ctx.add_init_script("sessionStorage.setItem('tango-splash-seen','1')")
    pg = ctx.new_page(); pg.goto("http://127.0.0.1:5071/"); pg.wait_for_timeout(2500)
    pg.evaluate("u => TangoNav.go(u)", "/reading"); pg.wait_for_timeout(1800)
    frame = None
    for f in pg.frames:
        try:
            if f.url.endswith("/reading") and f.frame_element().is_visible(): frame = f
        except Exception: pass
    frame.add_style_tag(content=CSS)
    # rename the tab in the shell's tab bar (mockup only)
    pg.evaluate("""() => { const a = document.querySelector('.tg-tabbar a[href="/reading"]'); a.lastChild.textContent = 'ニュース'; }""")
    for name, html in [("A-list", HEADER + CHIPS + LIST), ("A-detail", HEADER + CHIPS + LIST + SHEET),
                       ("B-card", HEADER.replace("ニュース</h1>", "今日のニュース</h1>") + CHIPS + CARD)]:
        frame.evaluate("h => { document.querySelector('main').innerHTML = h; }", html)
        pg.wait_for_timeout(300)
        pg.screenshot(path=OUT + name + SUFFIX + ".png")
        over = frame.evaluate("() => document.documentElement.scrollHeight - innerHeight")
        print(name, "overflow px:", over)
