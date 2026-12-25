# Tango | 単語

A Japanese vocabulary study app built with **Python, Flask, and AI**, designed to help learners memorize vocabulary, practice reading comprehension, and discover new Japanese words.

## Features

- **Japanese or English** — The app follows your phone's language: Japanese phones get Japanese, every other language gets English. Your words, readings, meanings and AI hints and explanations stay in Japanese either way.
- **Flashcards** — Study randomized vocabulary with multiple session sizes, progress tracking, and missed-word reviews.
- **JLPT Reading Practice** — Generate N3–N1 Japanese reading passages using vocabulary from your database.
- **AI Vocabulary Assistance** — Generate example sentences, translations, and vocabulary explanations.
- **Vocabulary Search** — Search your database by Japanese word, reading, or English meaning, with Jisho integration.
- **Vocabulary Discovery** — Select unfamiliar words from generated reading passages and add them to your database.
- **Accounts** — Sign in with a code sent to your email (no password), through Cloudflare Access; Tango then keeps you signed in for 90 days (each visit starts the 90 days again). New people are asked once what to call you (スキップ is fine), for the greeting on the opening screen; change it in 設定 by tapping your name. Invited people (or anyone, with open sign-up) get their own private decks and progress, synced across iPhone, iPad and Safari. Make, rename, colour and delete decks from the ⋯ menu (deleting saves a backup first). Export a deck as JSON, edit it anywhere (even with an AI), and import it back with a preview and undo. 路線モード turns on the station features for any deck (off for new decks, and the train picker only appears when the deck has station names). Everything is kept in one SQLite file (`tango.db`). If the server is ever lost, the words can be copied off the iPhone (`dev/PHONE-BACKUP.md`). Runs on the owner's iMac at tango.rooibosworks.com since 2026-12-25. Set up with `mac/2-install-tango.ps1` (see `MIGRATION.md`).
- **Edit Decks and Cards** — ⋯ on a deck → 単語を見る・編集 opens every card in that deck: search, filter (苦手, 例文なし), and tap a card to fix it, add an example with AI, move it to another deck, or delete it (with undo). Your progress follows the card. Needs accounts.
- **Multiple Decks** — My vocabulary, Common, School, and 駅名 (all Tokyo Metro and Toei subway stations).
- **Type the Reading** — Type the kana in one simple field on a line (it shows how many letters, like 2 / 3 文字). Right answers move on by themselves. ⏎ (or 改行) checks early. Your answer decides: there is no 覚えた button when you type or pick. Wrong = the answer pops up with your wrong letters underlined, counts down and fades (swipe it up or down whenever you like, or tap it to stop the countdown; seconds: 設定 → まちがえた単語の表示時間, default 4). Stuck? Tap わからない or swipe left.
- **Reading Flash** — After a right answer, what wasn't on the card floats up for a moment: the meaning after 読み or 漢字, the kanji and reading after 意味から. In カード mode it shows the reading if you swiped 覚えた without flipping.
- **今日の分 (Spaced Repetition)** — Tap a deck and どう練習する？ opens on 今日の分: the cards due for review today plus a few new words, in カード mode by default (any other mode works too). Right answer = the card waits longer (1, 3, 7, 14, 30, then 90 days); wrong = it comes back tomorrow. New words come in small groups that share a kanji. Set how many new words a day in 設定 (5/10/20/30, per deck; default 10). Home shows a white 「今日 N枚」 badge on each deck while cards wait, then ✓. Worked out from your answer history, so nothing is added to your cards. Home's この単語、覚えてる？ quiz doesn't count.
- **Start a Session** — Pick a deck, then the 自由に練習 tab: ① a mode and ② a word count (remembered), and tap the big はじめる button.
- **Straight-line Navigation** — Home → どう練習する？ → lesson → results. ‹ at the top left always goes back one step (from the results, back to どう練習する？ to change the mode), and every screen has a way Home (the tab bar, or a ⌂ button in the lesson and results).
- **Study Modes** — 読み (kanji → type the reading), 意味から (English → type the reading), 漢字 (reading → pick the kanji from 4 words in the same deck), or カード (see the kanji, tap to flip, swipe right if you knew it — the only mode where you judge yourself). おまかせで開始 picks a random mode and word count with a card-shuffle animation. AI hints hide the word (＿＿) in 意味から and 漢字 until you see the answer.
- **Short-term Repetition** — A missed card comes back 3–5 cards later until you get it right.
- **Stats, Streaks and 苦手** — A 記録 page with your streak, this week's accuracy, study days and learned words. Words you keep missing collect in a 苦手 deck. Kept on your device and, when signed in, synced to your account; back it up from the 記録 page.
- **Offline** — Works without a connection on decks you've opened before. AI, search and adding words need the internet. **Updates** download in the background and show the next time you open the app (or when you come back to it after 5 minutes or more, unless a lesson is open).
- **Mascots** — Six animal friends (bunny, tanuki, shiba, owl, hamster, cat) cheer you on at home and on the summary. Tap one to make it hop. Pick one in 設定 (⚙ on the home screen) → マスコット, or ランダム (default, a new one each day) or なし. The mascot shows up right away and chats while your words load ("単語を準備中…"; if it's slow, "もう少しだけ…").
- **この単語、覚えてる？** — The home screen quizzes you on a random My vocabulary word (pick the meaning from 3) every time you open it.
- **Daily Goal** — A ring around the mascot fills as you study today (10/20/30/50 cards, set in 設定).
- **Seasons** — The mascot wears a seasonal accessory (sakura, straw hat, momiji, scarf) and petals, leaves or snow drift on the home screen. Can be turned off.
- **Sounds** — Soft ころころ sound effects with an on/off switch and volume in 設定.
- **Stations by Line** — 駅名 cards show line badges (e.g. Z 14). Study one line in order, shuffled, or as a 次の駅クイズ. Line data lives in `static/lines.js`, so `stations.json` needs no extra fields.
- **Audio** — Hear the word and example sentence with the phone's built-in Japanese voice.
- **No Duplicates** — A word already in any deck can't be added again.
- **Feels Like an App** — Home loads once and stays loaded. Every other page (記録, ニュース, 検索, 追加, 設定, a deck's word list) opens on top of it and stays ready in the background, so tabs switch instantly and keep where you were. The whole app is kept on the phone, so pages open without waiting for the server (your words and progress still come from it). Swipe sideways on 記録 · ニュース · ホーム · 検索 · 追加 to move to the next tab. Pages slide or fade in, the tab bar never moves, and pressed buttons shrink a little. In the installed app (Add to Home Screen), swipe from the left edge to go back one step. Right and wrong answers give a small vibration (iPhone: iOS 18 or later, following System Haptics). No pinch or double-tap zoom, no stretching past the edge, and the app fills the whole screen. How it works, step by step, and the standard every change must keep: `APP-FEEL.md`.
- **ニュース** — Today's NHK headlines (主要, 社会, 科学, 経済, 国際, スポーツ). Words from your deck are underlined with dots. Tap a headline for its first paragraph; select a word you don't know to look it up and add it with ＋ 追加, or open the full story on NHK. Shows as many headlines as fit on the screen.
- **One Screen** — On phones, home, study and summary fit on the screen with no scrolling (only 記録 scrolls). Deck cards stack like Apple Wallet: name, today's cards (or word count and ✓), tap anywhere on the card. The total sessions count is on 記録.
- **Sakura Soft UI** — Responsive, mobile-friendly interface with a splash screen, light/dark mode and warm terracotta deck colours.

## AI Integration

Tango uses one AI provider: **Cloudflare Workers AI (Qwen)**, for new cards, hints, example sentences and explanations. (Azure OpenAI and the AI reading passages, 読解, were removed on 2026-12-24.)

## Technology Stack

- **Backend:** Python, Flask
- **Frontend:** HTML, CSS, JavaScript
- **Hosting:** Azure App Service (B1). The server runs 1 worker with 4 threads, so a slow AI request doesn't hold up everything else (`tangoapp/gunicorn.conf.py`).
- **Infrastructure:** Azure Bicep
- **Vocabulary Storage:** SQLite (`tango.db`) on the Mac, with daily snapshots and a daily backup to a private GitHub repo; JSON files on GitHub without accounts
- **Sign-in:** Cloudflare Access (email one-time code), in front of a Cloudflare tunnel
- **Secrets:** Azure Key Vault
- **AI:** Cloudflare Workers AI
- **Dictionary:** Jisho
- **News:** NHK's public RSS feeds (`news.web.nhk`)

## How It Works

1. Add Japanese vocabulary manually, through Jisho, or with AI assistance.
2. Study randomized flashcards and repeat missed words until remembered.
3. Generate Japanese reading passages based on your vocabulary.
4. Identify unfamiliar expressions and add them to your collection.
5. Continue studying with new randomized sessions.

## Design

Colors, fonts and shared components live in `tangoapp/static/tango.css`. They follow the **Tango design system** (a separate Claude design system page): use its colour names, never raw colour codes, and no text smaller than 12px. All interface text lives in `tangoapp/i18n/en.json` and `ja.json` (same keys): pages use `{{ t("key") }}`, scripts use `t("key")`. Add new text to both files. Study log: `static/study-log.js`. Mascots: `static/mascot.js`. Settings: `static/settings.js`. Sounds: `static/sound.js`. Subway lines: `static/lines.js`. Offline: `static/sw.js`.

## Deployment

Tango is moving from Azure to the owner's Mac (`MIGRATION.md`; not live yet). `mac/` has the setup scripts (Homebrew on Apple silicon Macs, the makers' own downloads on Intel Macs) and `terraform/` the container and Cloudflare setup. On the Mac, the container picks up every push to `main` within a minute, and goes back to the previous version if the new one doesn't start. (The old Azure deploy workflow was removed; `setup-github-deploy.ps1` is kept for other Flask apps on Azure.) The Azure version of Tango, with its Bicep and deploy workflow, is kept as it was on the `tango-azure` branch.

## Code style

The code is written for a beginner programmer: plain and readable over clever or fast, with a one-line comment above every function saying what it is for.

## Prompts and handover

`PROMPTS.md` has one line for every request made to Claude and what it did. `MIGRATION.md` is the plan for moving Tango off Azure to a Mac. `HANDOVER.md` says where things stand, for whoever picks up the work next. Test scripts, mockups and builders are in `dev/` (never deployed).

## Learnings

`LEARNINGS.md` collects what building Tango taught (hosting size and speed, deploys, folder layout, sign-in, design), so the next app can start from it.

## Change log

Every push is written down in `CHANGELOG.md`: the idea, what was asked for in the end, and what changed.

## License

Personal learning project.
