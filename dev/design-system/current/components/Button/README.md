# Button

Pill-shaped action button; one **primary** per screen.

- `primary` (inverse fill — near-black, near-white in dark): the single thing the screen is for — 学習を始める, もう一度このレベル.
- `secondary` (sakura-soft): supporting actions — 別のデッキ, 英訳を見る, 終了.
- `outline` (surface + line): navigation-like actions that sit beside a primary — 単語を検索, ニュース, the header 設定 gear.
- `ghost`: icon actions inside cards (speaker), low-emphasis retry.
- `danger` (app class `tg-btn-danger`: `danger` fill, `on-danger` text): only the final step of deleting something, inside a confirmation dialog.

Sizes: `md` 48px (default, the minimum tap target on study screens), `sm` 40px for header actions. Icon-only buttons need `aria-label`. Labels are short Japanese verbs or noun phrases, no trailing 。. Replace the old emoji prefixes (📖 🔎 ＋) with `icon`.

Props: `variant`, `size`, `icon`, `iconRight`, `block`, plus any `<button>` attribute.
