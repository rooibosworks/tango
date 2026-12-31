# dev

Everything used while building Tango that isn't the app itself. Nothing here is deployed (`dev/**` is skipped by the deploy workflow).

## scripts/ — test servers and tests

They were written in a temporary cloud workspace, so many still have that machine's paths (`/usr/bin/google-chrome`, screenshots to `/tmp/preview/`, a server at `http://127.0.0.1:5055`). Change those before running somewhere else. Needs Python, Flask, `playwright` and a Chromium/Chrome.

**Test servers** (no Azure needed; Azure libraries are faked):

| Script | What | How |
|---|---|---|
| `serve.py` | Tango without accounts, port 5055 | `python dev/scripts/serve.py` |
| `serve_acct.py` | Tango with accounts, one user per port | `python dev/scripts/serve_acct.py 5071 owner@example.com` (also 5072 `friend@example.com`, 5073 a stranger). Uses a temporary copy of `dev/test-data/acct-store` |
| `serve_old.py` | Older variant | |

Restart the server after editing templates (they are cached).

**Main test suites** (Playwright, `locale="ja-JP"` unless noted; each prints PASS/FAIL):

| Script | Checks |
|---|---|
| `full.py` | Whole study flow on the legacy server |
| `r2test.py` | Short-term repetition (missed cards come back) |
| `flip_test.py`, `autocard.py` | カード mode, flip and auto behaviour |
| `inputmode.py`, `fieldtest.py` | Typing modes: answer decides, reading field |
| `summary_test.py` | Summary screen fits at 4 phone sizes |
| `mascot_test.py`, `mascotload.py` | Mascot, and mascot showing before data loads |
| `acct_test.py` | Accounts: decks, import/export, invite-only, delete |
| `decktest.py` | Deck page: search, filters, edit sheet, move, delete with undo, AI example |
| `enscan.py`, `enacct.py` | English UI: no Japanese interface text left, accounts in English |
| `measure.py`, `measure_en.py`, `small.py`, `small_en.py` | No scrolling and no overlap at 393×852 and smaller phones (arg = height), Japanese and English |
| `modeprev.py` | Renders the change-mode options A/B/C on the real summary screen |
| `apptest.py` | The Flask app on its own (accounts off, temporary words file, AI faked): pages, deck reading, adding words, duplicates, search, Jisho, AI jobs, removed endpoints. Runs without a server: `python dev/scripts/apptest.py` |
| `mywordstest.py` | With accounts on, 検索 and ニュース use your own My vocabulary (not the old GitHub `db.json`), and your first deck if My vocabulary was deleted. Runs without a server |
| `cloudflaretest.py` | Cloudflare sign-in and SQLite: only Cloudflare-signed tokens for this app; Tango's 90-day login cookie (can't be changed, faked or used after 90 days; not for strangers; deleted at logout); accounts found by email; the splash name (asked once, saved, スキップ); the Azure export loads once; data survives a restart; import/undo/delete. No server needed: `python dev/scripts/cloudflaretest.py` |
| `nametest.py` | The splash name in a browser: asked once on Home after the splash, the greeting, changing it in 設定 (sheet above the tab bar), JA/EN fit. Needs `ACCT_STORE=/tmp/tango-acct-store-name python dev/scripts/serve_acct.py 5076 newbie@example.com` (fresh folder) |
| `missedswipe.py` | The answer card after a miss (カード and 読み modes) can be swiped away straight away, a tap still stops the countdown, a small drag springs back, an untouched card fades by itself. Needs `python dev/scripts/serve.py` |
| `spatest.py` | One-page app: tabs open in frames without reloading Home, back/edge swipe/history, ホーム fades like the other tabs, refresh after changes, haptics, pressed buttons (accounts server on 5071; `python dev/scripts/spatest.py http://127.0.0.1:5071 en-US` for English) |
| `speedtest.py` | Tabs open from the phone's copy in under 0.6 s while the server takes 2.5 s per request, and swiping between tabs. Needs `python dev/scripts/serve_slow.py 5074 owner@example.com` (slow while `/tmp/tango-slow` exists; the test creates it) |
| `provetest.py` | カード: 覚えた without flipping shows 4 different meanings; right, wrong, flipped; fair choices for up to 250 words from each list. Needs `serve.py` |
| `fliptest.py` | カード mode: the first tap flips every card, right after a swipe or with a sliding finger; a short drag springs back. Needs `serve.py` |
| `aitest.py` | The AI with a pretend Cloudflare on this computer: streamed answers, the 30-second limit, every failure's reason and tip. Needs nothing |
| `calmtest.py` | Splash time, "Reduce Motion" (fades only, nothing slides), and the AI's waiting mascot, which finishes before the answer. Parts: `splash` (run it alone: it measures time), `app`, `ai`. Needs `serve_acct.py 5071` |
| `cheertest.py` | The mascot confirms: save, edit, move, delete, undo, import, export and failures play first and show their words after; one big button on 追加; both languages, small phone, computer, "Reduce Motion". `cheertest.py <screenshot folder> add\|deck\|home\|guide` runs one part (run them side by side with `TANGO_URL`, each on its own server). Needs `serve_acct.py 5071` |
| `widetest.py` | Laptop and iPad: the menu stays, every page in the same place, both languages. Also はじめる on Home, Tango's own question boxes, and the reminder setting on a pretend phone. `widetest.py wide\|today\|reminder` runs one part. Needs `serve_acct.py 5071` |
| `sizeshots.py` | Pictures and measurements of every page at one screen size: nothing scrolls, no text under 12px, nothing under the tab bar. `sizeshots.py 5071 <folder> [ja-JP\|en-US] [width] [height] [light\|dark]`. Needs `serve_acct.py 5071` |
| `buttontest.py` | Buttons are short: at most 6 Japanese characters or 14 English ones, on every page. |
| `remindertest.py` | The daily reminder on the server: whose turn it is, never twice, quiet after studying, which addresses are accepted, and the locked message against the web standard's own example. Sends nothing. Needs nothing |
| `recenttest.py` | 最近の単語: new, moved, renamed, restored and imported cards keep the right date; the sticker book fits phones and a computer; an empty month goes back. Needs `serve_acct.py 5071` on a fresh `ACCT_STORE` |
| `bartest.py` | The bar at the top of every page, the clock strip's colour, no English on a Japanese phone, and that pages fit the real iPhone page. Needs `serve_acct.py 5071` |
| `soundtest.py` | Sounds wake the speaker, play to the end and let it rest again. Needs `serve.py` |
| `tiptest.py` | The mascot's memory tip on the mistake card, with a pretend AI: both languages, phones and a computer, long tips fit, failing and late answers. Needs `serve.py` |
| `undotest.py` | ↶ back to the last card: the lesson is exactly as before, across the review round, and the answer stays gone after a sync. Needs `serve.py` and `serve_acct.py 5071` |
| `keytest.py` | A lesson with only the keyboard: Space and Enter, arrows, number keys, typing still works. Needs `serve.py` |
| `navtest.py` | Straight-line navigation: back goes one step, Home from every step, no scrolling (JA/EN, 852 and 667) |
| `srstest.py` | 今日の分 (spaced repetition): boxes and due dates from a seeded study log, kanji groups for new words, new words a day setting, the today tab and its start button, the 今日 N枚 badge on Home, ✦ 新しい tag. Needs `python dev/scripts/serve.py`. The other study tests tap the 自由に練習 tab first |
| `export_azure.py` | Not a test: copies all account data (Cosmos tables users/decks/words and every Blob file) out of Azure into `tango-export-<date>/` (`tables.json` + `blobs/`, the same layout as Tango's file storage). Gives the person running it read access first. Run it on the Mac with `bash ~/.tango/setup/mac/export-from-azure.sh`, which installs its own Python and Azure tool and signs in first |
| `phone_backup_to_export.py` | Not a test: turns `tango-phone-backup.json` into an export folder (`tango-export-phone-<date>/`) that `2-install-tango.ps1 -Import` loads; the install script runs it by itself for a `.json`. Only Python's own libraries (works with the Mac's python3) |
| `phonebackuptest.py` | The phone backup turns into an export and loads: same account ID and name, decks, every card in order, study log, only synced settings (made-up data) |
| `phone-backup.js` | Not a test (steps in `dev/PHONE-BACKUP.md`): pasted into Safari's Web Inspector console on the Mac, with the iPhone's Home Screen Tango open (airplane mode). Reads the saved word lists (`/api/vocabulary` copies in the service worker cache) and Tango's phone storage into `tangoBackup`, then puts a button on the phone's screen that shares it as `tango-phone-backup.json` (AirDrop or Files; Safari's `copy()` didn't reach the Mac's clipboard). Read-only. For when Azure can't be read (MIGRATION.md section 3) |
| `newsmock.py` | Renders the NHK headline mockups A/B on the old 読解 screen into `dev/mockups/news/` (from before ニュース was built; needs `serve_acct.py` on 5071; add `dark` for dark mode) |
| `newsshots.py` | Screenshots of the real ニュース tab (list and sheet; JA/EN, light/dark, 852 and 667) into `dev/mockups/news/built/`, with page and sheet overflow. Reads real NHK headlines; Jisho is faked. Needs `serve_acct.py` on 5071 |
| `navprev.py` | Renders the straight-line navigation options D/E/F on the setup, lesson and summary screens (`python dev/scripts/navprev.py 852`; uses the built-in Chromium) |

The rest are one-off helpers from earlier changes (`patch_*.py`, `edit*.py` and similar edited files that are already in the repo), kept for the record.

## test-data/

`acct-store/` (sample accounts, decks and words for `serve_acct.py`) and the import files used by `acct_test.py`.

## mockups/

Screenshots of every option shown to the owner (e.g. `srs/` for 今日の分 (options A/B/C, H1/H2, and `built-*` screenshots of what was built), `modeprev/` for changing mode after a lesson, `glass/`, `decks/`, `acct/`), plus before/after phone-size checks.

## i18n-builder/

How `tangoapp/i18n/en.json` and `ja.json` were first built: `strings.json` (key → [ja, en]) and helper scripts. **The two JSON files in `tangoapp/i18n/` are now the source of truth**; edit those directly.

## design-system/

Local copies of the Tango design system page and other canvases made in Claude (`ds`, `ds2`, `tds`, `tsc`, `canvas`, `loadcanvas`). The live design system is the "Tango design system" artifact in the owner's Claude account.

**`current/`** is an exact backup of the live design system's own files (taken 2026-12-30, version `1798688530-0e38`); see `current/BACKUP.md`. The other folders are older working copies.

## stations-builder/

Scripts that built `stations.json` and `tangoapp/static/lines.js` (Tokyo Metro and Toei lines).

## sounds/

The page used to design the sound effects.

## skills/app-build-learnings/

The skill offered to the owner: Tango's `LEARNINGS.md` as a Claude skill for new apps. Upload it in Claude (or put the folder in `~/.claude/skills/` for Claude Code) to use it.
