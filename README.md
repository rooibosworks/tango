# Tango | 単語

A Japanese vocabulary app for iPhone (and any browser). Study your own word lists
with flashcards and spaced repetition, read today's news, and add new words with
AI help.

**Live at https://tango.rooibosworks.com**, running on the owner's iMac since
2026-12-25. Sign in with a code sent to your email.

## What it does

**Study**
- **今日の分 (spaced repetition):** each day's due cards plus a few new words.
  Right answers wait longer (1, 3, 7, 14, 30, 90 days); wrong ones come back tomorrow.
- **Four modes:** 読み (type the reading), 意味から (English → reading), 漢字 (pick
  the kanji) and カード (flip and swipe; after 覚えた you prove it by picking the
  English meaning).
- **Memory tips:** when you miss a word, your mascot offers an AI trick to
  remember it, in your phone's language.
- **Back:** ↶ takes back an answer you gave by accident. Or 自由に練習 with your own mode and size.
- **Keyboard:** Space or Enter taps, ← again, → got it, 1–4 pick an answer.
- **Missed words** come back a few cards later, and collect in a 苦手 deck.
- **記録:** streak, accuracy, study days and learned words.

**Your words**
- **Decks:** My vocabulary, Common, School and 駅名 (every Tokyo subway station,
  with line badges and a 次の駅 quiz), plus any you make.
- **Add words** by hand, from Jisho, or with AI (reading, meaning, example).
- **Edit any card,** move it between decks, or delete it (with undo).
- **Export and import** a deck as JSON, with a preview before anything changes.
- **Search** by word, reading or meaning.
- **最近の単語:** the words you added lately, as puffy stickers in a sticker book. Peel one to read it.

**Read**
- **ニュース:** today's NHK headlines. Words from your decks are marked; select an
  unknown word to look it up and add it.

**Feels like an app**
- Add it to the Home Screen: tabs switch instantly, swipe between them, works
  offline on decks you've opened, and fits the screen with no scrolling.
- The same on a Mac or iPad, with a menu at the left that always stays.
- **はじめる on Home:** one tap starts today's cards from every deck.
- **Daily reminder:** pick a time in 設定. The icon shows how many cards are left.
- Japanese or English, following the phone's language.
- When you save, move or delete a word, the card moves and your mascot cheers.
- Your mascot also explains what each page does.
- Six mascots in three styles (ふわふわ, 村のなかま, クラシック; pick on the マスコット page), a daily goal ring, seasons, sounds and the phone's Japanese voice.

## How it runs

| | |
|---|---|
| App | Python + Flask, plain HTML, CSS and JavaScript |
| Data | SQLite (`tango.db`) in a container on the iMac |
| Hosting | an Incus container in Colima on the iMac, set up by Terraform (`terraform/`, `mac/`) |
| Address and sign-in | Cloudflare Tunnel + Cloudflare Access (email code on `/login`); Tango then keeps you signed in for 90 days |
| AI | Cloudflare Workers AI |
| Backups | daily to a private GitHub repo, plus 7 daily snapshots on the iMac; the iPhone keeps its own copy too (`dev/PHONE-BACKUP.md`) |
| Updates | push to `main` → live within a minute; if it doesn't start, the old version comes back |
| Health check | after each push GitHub checks that the Mac runs it within 5 minutes; any time by hand: **Actions → Health check → Run workflow** |

The general version of this setup, for any app, is
[rooibosworks/incusapp-deploy](https://github.com/rooibosworks/incusapp-deploy).
The Azure version (until 2026-12-24) is kept on the `tango-azure` branch.

## Where things are

| | |
|---|---|
| `tangoapp/` | the app (`app.py`, `accounts.py`, templates, `static/`, `i18n/`) |
| `mac/`, `terraform/` | setting up the Mac and the container (`MIGRATION.md`) |
| `dev/` | test scripts, mockups and the design system backup (never deployed) |
| `HANDOVER.md` | where things stand, for whoever picks up next |
| `LEARNINGS.md` | what building Tango taught, for the next app |
| `CHANGELOG.md` | every push: idea, what was asked, what changed |
| `PROMPTS.md` | every request made to Claude, and what it did |

## Design and code

- Colours, fonts and shared parts: `tangoapp/static/tango.css`, plus the cozy look in
  `cozy.css` and Apple's sizes in `sizes.css`, following the Tango design system (colour names only, no text under 12px).
- Interface text in `tangoapp/i18n/ja.json` and `en.json`.
- Written for a beginner to read: plain code, a one-line comment above every function.
- How it should feel: `APP-FEEL.md`.

Personal learning project.
