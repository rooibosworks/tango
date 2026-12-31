# Tango

Tango (単語) is a Japanese vocabulary review app: pick a deck, a study mode and how many words, then answer each card (type the reading, choose the kanji, or flip) and mark it 覚えた or もう一回. This system keeps what already makes Tango Tango — the pale sakura ground, the soft rounded shapes, the cherry-blossom icon — and adds the confidence of the references it was built from: big grotesk type, a near-black anchor on every screen, and boldly coloured deck cards that stack like a real collection.

Built from the current app (`komorebidev/tango`, `tangoapp/templates/index.html`, the "Sakura Soft" styles) and six reference shots the owner chose: a colourful stacked-collection home, single-word cards with stacked layers behind them, a big-kanji card, a dark pill tab bar.

## Principles

1. **One word at a time.** The flashcard is the hero of the study screen; everything else is quieter than it.
2. **Soft ground, firm anchor.** Pages sit on `bg` (pale sakura). Each screen gets one `inverse` element — the primary button or the selected level — so the eye knows where to go.
3. **Decks are colour.** Every deck owns one deck colour and keeps it everywhere. Colour on Tango means *which deck*, plus sage `ok` for *remembered* and red-brown `miss` for *wrong*. Nothing else is decorated.
4. **Calm feedback.** No red, no buzz. Missing a word is normal; it gets an outlined button and `sakura-ink`, not an alarm.

## Voice

Tango's interface comes in **Japanese and English** and follows the phone's language: Japanese phones get Japanese, everything else gets English. Every label lives in the app's language files (`tangoapp/i18n/ja.json` and `en.json`, same keys), never written into a page. Study content stays Japanese in both: words, readings, AI hints and explanations, and station names. The memory tip (覚え方) is the one AI text that follows the phone's language. The English UI shows line names as “Ginza Line”, or just “Ginza” on the small chips.

Japanese copy is short, in plain polite form. Buttons are verbs or short noun phrases with no 。: 学習を始める, 英訳を見る, 再試行. Helper text is one sentence. English appears only as glosses and translations, in ink-muted under the Japanese.

- Do: 今回学習する単語数を選んでください。 / 学習完了！ (the one exclamation mark the app earns).
- Don't: emoji in labels (the current 📖 🔎 💡 prefixes become line icons), stacked exclamation marks, scolding copy on a miss.

English copy is sentence case, friendly and short: Got it / Again / Don't know, Start 10 words · Reading, Remember this word?. English runs longer than Japanese, so every no-scroll screen is checked in both languages on small phones. Keep English labels to what fits: mode descriptions are 2–3 words (Type the reading, Pick the kanji), and plurals are written “1 word|{n} words”.

## Colour

Two themes, light first. Use semantic tokens, never raw hex.

| Role | Tokens |
|---|---|
| Ground and surfaces | `bg` → `surface` → `surface-sunken`; `line` for hairlines |
| Text | `ink`, `ink-muted`; `sakura-ink` for brand text, links, the missed label and errors |
| Anchor | `inverse` fill with `on-inverse` text — primary button, selected level, deck arrow. The tab bar is a light `surface` pill, not inverse |
| Brand | `sakura` (fill only — never text on bg, never white text on it), `sakura-soft` for secondary fills |
| Decks | Terracotta palette: `sakura`, `deck-peach`, `deck-sand`, `deck-cocoa`; text `on-deck`, except cocoa takes `on-deck-cocoa`. Neighbouring decks differ in lightness. |
| Answers | `ok` (sage) for correct — the 覚えた button, the reading-field line, correct choices; `miss` (red-brown) for wrong — borders and underlines only. Their text versions are `ok-ink` and `miss-ink` |
| Brand fill | `brand-fill` with `on-brand-fill` — the splash and the ready ⏎ button. Never use `sakura-ink` as a fill: it turns light pink in dark |
| Destructive | `danger` with `on-danger` — only the final 削除 button, after a confirmation; `miss-ink` for destructive text links and menu rows |
| Import preview | `tint-changed`, `tint-added`, `tint-missing` pills (ink text; miss-ink on missing) |
| Focus | `focus-ring`: 3px solid, 3px offset, on everything focusable |

Deck colours are the same in both themes and keep their own text colour, so a deck looks identical in light and dark. Every text pair in this system is at least 4.5:1 in both themes; cocoa is the only deck that takes white text.

## Type

One round family from Google Fonts since 2026-12-27: **M PLUS Rounded 1c** (400, 500, 700, 800) for English, kana, kanji and numbers. (Before: Inter Tight and Noto Sans JP.)

- `display` 48px for the one screen title. `title-lg` for deck names and section headings, `title` for level names and meanings, `stat` for numbers (tabular figures).
- `word` 72px on the card (48px past four characters), `reading` and `example` beneath it.
- `answer` 26px for what you type in the reading field.
- `body`, `body-sm`, `button`, `label` for everything else; `caption` 12px is the floor. **Nothing in Tango is set below 12px** (the owner uses larger text on iPhone).

Tight negative tracking on Latin display sizes; Japanese stays at default tracking.

## Shape, space and depth

- Radii run soft to softer: `radius-sm` 12 (panels, tiles), `radius-md` 16 (levels, answers), `radius-lg` 28 (surfaces), `radius-xl` 36 (deck cards), `radius-pill` (buttons, chips, tab bar).
- A 4px-based scale: `space-4` phone gutter, `space-6` card padding, `space-12` under content so the tab bar never covers it. Content column max 760px.
- **Cozy look (2026-12-27):** cards and buttons are puffy: a 1px soft edge and a solid 1–2px ledge underneath in the same colour, never a blur. The app's background is a soft pink glow at the top. See *Patterns → Cozy look*. The component previews here don't show the ledges yet; the app does (`tangoapp/static/cozy.css`).
- Two shadows: `shadow-card` for resting surfaces, `shadow-float` for menus and the tab bar. Surfaces also carry a `line` border so they hold their edge in dark.
- Stacking is the signature: deck cards overlap by `space-6`; the flashcard shows two faded layers behind it.

## Motion

Short and physical: buttons scale to .98 on press (120ms), progress width eases 300ms, the card flip is a 200ms cross-fade, a wrong answer shakes the reading field (400ms), the reading flashes briefly in `ok-ink` after a correct answer, and the missed-word card counts down before fading. Respect `prefers-reduced-motion` by dropping the scale and fades.

## Iconography

24px line icons, 1.75 stroke, round caps, in `currentColor` — see Assets › Icons and the `Icon` component. The app's sprite has: arrow-right, book, chart, chevron-left, chevron-right, close, flame, gear, home, none, offline, play, plus, refresh, return, search, shuffle, speaker (the Assets group holds the original ten). Icons sit before the label in buttons and above it in the tab bar. The app icon (Assets › Logos) is the cherry blossom on a sakura tile; there is no wordmark — set "Tango" in `display`.

## Screens, in components

Every phone screen fits without scrolling (393×852 with larger text) except 記録 (stats). The deck page is fixed too, but its word list scrolls inside it. No scroll bars are shown anywhere (`tango.css`: `scrollbar-width: none` and `::-webkit-scrollbar { display: none }`); where a page scrolls, it still scrolls by swiping.

- **Splash** (once per visit): 単語 / たんご on `brand-fill`, with おはよう / こんにちは / こんばんは、〇〇さん when the account has a first name. See *Patterns*.
- **Home**: lockup, `DeckStack` (each deck has a ⋯ menu when signed in, plus ＋ 新しいデッキ), さっきの単語 strip, `TabBar`.
- **Study setup**: numbered steps — 1 mode, 2 word count (`LevelPicker`) — a big primary 学習を始める, and おまかせ underneath.
- **Study**: `ProgressBar`, `Flashcard`, then the answer for the mode (reading field, kanji choices, or tap-to-flip), `HintPanel`s on demand, `AnswerBar`. A missed word opens the missed-word card.
- **Summary**: 学習完了！ in `display`, a `StatTile` grid with the score as hero, primary もう一度 and secondary 別のデッキ.
- **Deck page** (⋯ → 単語を見る・編集): search, filters, the scrolling word list and the edit sheet. See *Patterns*.
- **設定, 記録, ニュース, 検索, 追加, login**: see *Patterns*.

The parts the app has that are not bundle components (reading field, splash, missed-word card, sheets, dialogs, toasts, switches, settings rows) are described in the *Patterns* section.

## Using this system

Components are in `components/bundle.js` as `window.Tango` (React 18 on the page) with styles in `components/bundle.css`, which also loads the two Google Fonts. Tango itself is a Flask app with plain HTML; to adopt the system there, copy `tokens.css` and `bundle.css` into `static/` and use the `tg-` classes directly on the existing markup — the components are a reference for that markup, not a requirement to switch to React.
