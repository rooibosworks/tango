# TabBar

Floating pill navigation pinned 16px above the bottom of the screen on phones.

Five destinations: 記録, ニュース, **ホーム (in the middle)**, 検索, 追加. `surface` fill with a `line` border and `shadow-float`, so it is white in light mode and dark grey in dark mode — never black on the light ground. Labels and icons in `ink-muted`; the current tab is `ink` on a `sakura-soft` pill. 読解, 検索 and 追加 grey out when offline. 設定 is not a tab on a phone: it is the gear button in Home's bar.  Leave `space-12` of page padding beneath content so the bar never covers the AnswerBar.

On a laptop or iPad (wider than 720px) the same menu is a column at the left with 設定 at the bottom; see Patterns → Laptop and iPad.
