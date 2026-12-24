# TabBar

Floating pill navigation pinned 16px above the bottom of the screen on phones.

Five destinations: 記録, ニュース, **ホーム (in the middle)**, 検索, 追加. `surface` fill with a `line` border and `shadow-float`, so it is white in light mode and dark grey in dark mode — never black on the light ground. Labels and icons in `ink-muted`; the current tab is `ink` on a `sakura-soft` pill. 読解, 検索 and 追加 grey out when offline. 設定 is not a tab: it is the gear button in the header. On screens wider than 760px move the tabs into the header as `outline`/`sm` Buttons instead. Leave `space-12` of page padding beneath content so the bar never covers the AnswerBar.
