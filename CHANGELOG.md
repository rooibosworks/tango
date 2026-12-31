# Change log

One entry per push, newest first. Each entry has three parts:
- **Idea:** what started it
- **Asked for:** what was requested in the end
- **Changed:** what actually changed

Root `.md` and `.json` files don't trigger a deploy, so updating this file is free.

---

## 2026-12-31 · No more empty space at the right
- **Idea:** with pages in the middle of the whole screen, the right side was empty.
- **Asked for:** suggestions that keep Tango the same on every device; the even split was picked from a mockup.
- **Changed:** on iPad and desktop pages are wider, with the same gap left and right beside the menu. Nothing changes on iPhone.

## 2026-12-31 · In the middle on iPad and desktop
- **Idea:** on iPad and desktop every page sat to the right.
- **Asked for:** center it.
- **Changed:** pages and the words in the top bar are now in the middle of the whole screen, not of the space beside the menu. Short laptop windows no longer keep empty room for a menu at the bottom.

## 2026-12-31 · A soft glow instead of dots
- **Idea:** the polka dots behind every page should go.
- **Asked for:** other backgrounds to choose from; the glow was picked.
- **Changed:** every page is pink at the top and fades down, in light and dark. The ring around the mascot and the filters on the deck page are white, so they stay easy to see. The mascot page fits on small iPhones in English too.

## 2026-12-31 · Apple's sizes, and lists
- **Idea:** Tango looks enlarged next to other iPhone apps.
- **Asked for:** a mockup that follows Apple's design standards; option B was picked (Apple's sizes, plus lists like iPhone Settings).
- **Changed:** thinner edges, lighter lettering, and bars, rows and buttons 44 high on every page and device. The menu sits on the bottom edge. Decks, the ways to study and 設定 are lists. All in one new file, `static/sizes.css`.

---

## 2026-12-31 · Short buttons, nothing said twice
- **Idea:** What bothered the owner was that the words on the screen repeat themselves (ステップ1・下書きを作る / AIで単語を作成 / AIで下書きを作成).
- **Asked for:** a house rule against repetition and long buttons, and short names on 単語を追加.
- **Changed:** 単語を追加 lost its double headings, and its buttons are AIで作成 / 辞書 / 手入力 / 自動入力 / 保存 / 破棄. The long buttons on the other pages are short too (はじめる, 復習, もう一度, おまかせ, 追加 …). The rule is in `CLAUDE.md` and the design system, and the new `buttontest.py` measures every button.

---

## 2026-12-31 · 最近の単語, a sticker book of your newest words
- **Idea:** A way to look back at words added lately that is more fun than scrolling a list.
- **Asked for:** one month back, or the month before when this month has none; after trying sushi, capsules, a stamp calendar and stickers, a puffy sticker book with every sticker already stuck in.
- **Changed:** 最近の単語 on Home opens a binder of stickers, nine a page, one month at a time; peel one for its reading, meaning, example, deck and date. Every new card now saves the day it was added; older words in My vocabulary get theirs from the history of `db.json` (words after 2026-12-08 show under December without a day). New `recent.html`, `recent.js`, `added_dates.json`, `recenttest.py`.

---

## 2026-12-30 · The streak sits in the middle of its pill again
- **Idea:** Seen on the finished pictures right after the push before.
- **Asked for:** part of the same request.
- **Changed:** the words in the bar at the top are centred again, on every device.

---

## 2026-12-30 · Tango feels like an app on the Mac and iPad too
- **Idea:** Something was missing that made Tango not feel like a real app; and on the Mac "Tango" was still at the top.
- **Asked for:** streak and today's cards at the top on every device, and everything else that makes it feel like a well-designed app on a laptop or iPad.
- **Changed:** a menu at the left that always stays (設定 at the bottom), the same red bar and the same page width everywhere, no more "← back" links; decks side by side, 記録 and 設定 in two columns. **今日の◯枚をはじめる** on Home starts today's cards from all decks. **毎日のお知らせ** in 設定 sends a notification at 8, 12 or 20 on days you haven't studied, and the app's icon shows today's number. The browser's grey question boxes are Tango's own now. 効果音 is one row on phones, so 設定 also fits on an iPhone SE. New `reminders.py`, `reminder.js`, `_tabbar.html`, `widetest.py`, `remindertest.py`.

---

## 2026-12-30 · Your mascot explains, and one main button everywhere
- **Idea:** Grey explanation lines are easy to skip, and too many buttons compete on a page.
- **Asked for:** the explanations told by the mascot, with its whole body; simpler buttons on all the other pages.
- **Changed:** on 追加, 検索, 今日の分, 自由に練習 (computers) and the 記録 backup, your whole mascot stands beside a speech bubble. Every page has one main button; the other choices are quiet links (Jisho and by hand on 追加, one per Jisho result, 別のデッキへ移動, 記録を読み込む, もう一度 on the results). On 検索 the main button changes from making the example to sending it. Home's menu on computers is plain words. Fixed: 学習完了回数： None on computers. New `guide.js`.

---

## 2026-12-30 · Your mascot confirms it, and one big button on 追加
- **Idea:** "Saved" was only a line of text, easy to miss; and three buttons in a row felt like too much.
- **Asked for:** a cuter mascot animation when saving, and everywhere else that only showed text: the animation first, then the words. The new button layout. Both without mockups.
- **Changed:** the word card drops into its deck, your mascot hops, and then the words appear. Moving, deleting (with 元に戻す), importing, exporting, new decks, names, Jisho details and the study record have their own version; a failure shakes its head and says why. Renaming a deck and exporting used to say nothing. On 追加, 保存 is the only big button, the AI button sits beside the example, and 下書きを破棄 is a quiet link. The old message at the top is gone. New `cheer.js` and `cheertest.py`.

---

## 2026-12-28 · Animations that finish, also with Reduce Motion
- **Idea:** With "Reduce Motion" Tango looked stiff, the splash was sometimes gone in a flash, and the waiting dots weren't cute.
- **Asked for:** the thinking mascot (F) while the AI works; real animations for reduced motion in the whole app; a splash that always takes the same time; animations finish before anything new appears.
- **Changed:** your mascot waits with you: it thinks out loud, shows the seconds and the AI's own thoughts (not for quiz hints), and cheers before the answer appears. With "Reduce Motion", sliding, spinning and bouncing became fades and a slow breath, at the same pace. The splash plays to the end and stays 0.9 seconds, about 2.8 seconds in all, on fast and slow phones. Fixed: on 検索 the AI's progress was hidden; ↶ after turning a card had no animation. New `ai-wait.js` and `calmtest.py`.

---

## 2026-12-28 · The AI doesn't get stuck any more
- **Idea:** Some words ended in a read timeout, and nobody could tell why.
- **Asked for:** medium thinking, at most 30 seconds, the real reason when it fails, a tip about what to type, and a better prompt. No usage page, no records.
- **Changed:** Tango sets the AI's thinking level (it was at the highest) and stops it after 30 seconds. Every failure says its real reason in your language; for a new word it adds a tip. Busy is tried once more by itself. Shorter card prompts. New test `aitest.py`.

---

## 2026-12-28 · A bar at the top
- **Idea:** "Tango" at the top of Home told you nothing; a solid bar like a banking app looks better.
- **Asked for:** option B: the bar shows your streak and today's cards.
- **Changed:** on phones every page has a bar in Tango's red. Home: streak, today's cards from all decks, ⚙. Other pages: their name, with an arrow back on 設定, マスコット and a deck. The strip behind the clock takes the bar's colour. Lessons, どう練習する？ and the results have no bar. 追加, マスコット and 設定 now fit the real iPhone page (793 high). Computers keep the large titles. New test `bartest.py`.

---

## 2026-12-28 · No more English labels on a Japanese phone
- **Idea:** 追加 still said TANGO / VOCABULARY and STEP 1 · CREATE A DRAFT.
- **Asked for:** no English in the interface when the phone is Japanese.
- **Changed:** the line above the title is gone on 追加 and 検索; the step labels and two hidden ones (other words, dictionary) are in both language files.

---

## 2026-12-27 · House rule: stage everything for the owner
- **Idea:** Copying commands is slow and easy to get wrong.
- **Asked for:** Claude stages everything as much as possible, even if working out how takes longer.
- **Changed:** a rule in `CLAUDE.md` and a lesson in `LEARNINGS.md`. Nothing in the app changed.

---

## 2026-12-27 · The Mac scripts don't need a cloned folder
- **Idea:** Login items and later runs shouldn't depend on a folder someone may delete.
- **Asked for:** self-contained after the first run, as the standard for all repos.
- **Changed:** Tango's Mac scripts keep one installed copy in `~/.tango/setup` and use only that; `2-install-tango.ps1 -Update` gets the newest one without touching Tango. New house rule. Nothing in the app changed.

---

## 2026-12-27 · A health check on GitHub
- **Idea:** Know when a push breaks Tango, without a separate alert service.
- **Asked for:** a GitHub Action that asks Tango's health page after every push to `main` and fails if it doesn't answer in time; also startable by hand.
- **Changed:** new workflow `health-check.yml`. `/api/health` now also says which commit is running, so the check waits (up to 5 minutes) for the new version instead of being happy with the old one. By hand it only checks that Tango answers. It's a partial check: nothing looks between pushes.

---

## 2026-12-27 · The speaker rests between sounds
- **Idea:** The iMac's sound service had grown to 21 GB.
- **Asked for:** double-check that it's real; lower Tango's memory limit to 512 MB.
- **Changed:** Tango woke the speaker on the first tap and kept it awake for as long as it was open. It now rests 1.5 seconds after the last sound. The container's limit is 512 MB, on the iMac and in Terraform. New test `soundtest.py`.
- **Notes:** the whole story is in `LEARNINGS.md` ("the 21 GB bug"); new house rule: Claude watches deployed apps for leaks.

---

## 2026-12-27 · A trick to remember a word
- **Idea:** Some words just won't stick.
- **Asked for:** a button on the mistake card for an AI-made way to remember the word, only on a word you got wrong; the mascot version (C); in the device's language; not saved.
- **Changed:** the mascot asks 覚えにくい？ on the mistake card. A tap (or H) stops the countdown and the AI's tip takes the place of the example: the word's kanji with their meanings, and a short picture or story. Japanese phones get it in Japanese, everything else in English. With the mascot off, only the button shows. New address `/api/vocabulary/memory-tip/start`; new test `tiptest.py`.

---

## 2026-12-27 · The arrow keys keep working in Safari
- **Idea:** After proving a card's meaning, ← and → did nothing until you clicked the page.
- **Asked for:** find it, fix it, push it.
- **Changed:** the hidden switch that makes an iPhone tick kept the keyboard in Safari, so Tango thought you were typing. It now lets go straight away, and computers without a touch screen skip it. `keytest.py` checks this with a browser that behaves like Safari.

---

## 2026-12-27 · No line under Tango
- **Idea:** The small line under the Tango heading wasn't needed.
- **Asked for:** remove it.
- **Changed:** removed from Home (it only showed on computers and tablets). The ⚙ button is back on the same row as the others there.

---

## 2026-12-27 · Prove it in カード
- **Idea:** Picking the English meaning should be part of the normal card review, not another mode.
- **Asked for:** after 覚えた, four meanings to pick from.
- **Changed:** in カード, 覚えた (or a swipe right, or →) on a card you didn't flip shows four English meanings. Right goes on; wrong counts as もう一回. A flipped card goes straight on. ↶ goes back to the card while the meanings show. The separate 英語 mode is gone. `englishtest.py` became `provetest.py`.

---

## 2026-12-27 · Back to the last card
- **Idea:** A card marked 覚えた by accident couldn't be taken back.
- **Asked for:** a button between もう一回 and 覚えた; タップでめくる as helper text instead of something that looks like a button.
- **Changed:** ↶ brings the last card back (as many as you like, also from the review round) and removes that answer from 記録 and the review dates, also after syncing: undone answers are listed in the study log (`undone`). Backspace does the same. タップでめくる is now small quiet text at the bottom of the card, on the front only. New test `undotest.py`.

---

## 2026-12-27 · Keyboard controls
- **Idea:** On a computer, stopping the meaning card's countdown needed the mouse.
- **Asked for:** Space and Enter as a click.
- **Changed:** Space or Enter flips the card, stops the countdown, then goes on; it also starts a lesson and the review after it. ← again, → got it, 1–4 pick an answer, ↑ ↓ send the meaning card away. On a computer the card names the keys. Fixed: ← and → used to answer the card hidden behind the meaning card. New test `keytest.py`.

---

## 2026-12-27 · No hills
- **Idea:** The hills at the bottom of the screen weren't wanted.
- **Asked for:** get rid of the hill.
- **Changed:** removed them from every page (`cozy.css`), and the season marker in `nav.js` that only coloured them. The dots stay; petals, leaves and snow are as before.

---

## 2026-12-27 · A cozy look, 英語 mode, swipe anywhere
- **Idea:** Softer and cuter screens in a cozy village spirit; a way to show you remember the English meaning; a meaning card that's easy to swipe away.
- **Asked for:** the full cozy version if it doesn't clash with the seasons; 英語 as pick-from-4; an up-and-down arrow at the bottom of the meaning card.
- **Changed:** new `cozy.css` on every page (puffy edges, dots, stitches, a name tag, hills that follow the season) and round lettering (M PLUS Rounded 1c). New 英語 mode. The meaning card can be swiped up or down from anywhere on the screen. 検索 and 追加 no longer scroll a little on a normal iPhone. New test `englishtest.py`; `missedswipe.py` covers the new swipe area.

---

## 2026-12-27 · The first tap flips the card
- **Idea:** In カード mode the first tap on a card was often ignored.
- **Asked for:** a fix for the finicky flip.
- **Changed:** a swipe no longer swallows the next card's first tap, and a tap where the finger slides up to 24px still flips. New test: `dev/scripts/fliptest.py`.

---

## 2026-12-25 · Mascot styles: ふわふわ by default
- **Idea:** Softer, cozier mascots in a village-animal spirit (original designs).
- **Asked for:** option B (round plush heads) as the default, and a setting to change the style.
- **Changed:** `mascot.js` draws three styles: ふわふわ (default), 村のなかま (whole body in clothes) and クラシック (the old ones). The マスコット page has a スタイル row; the choice is saved with the settings, so it syncs. The page's preview is a little smaller so it still fits. Mockups in `dev/mockups/mascots/`; design system updated.

---

## 2026-12-25 · No scroll bars; a new README
- **Idea:** Scroll bars looked out of place in an app that feels like a phone app, and the README still described Azure and features that were removed.
- **Asked for:** hide the scroll bar; update the README and make it readable; plan country rules (JP, US, TW, KR).
- **Changed:** `tango.css` hides scroll bars everywhere (記録 and the deck list still scroll; checked at 393×852). `README.md` rewritten in short sections. Design system page and its backup updated. Country rules parked in `HANDOVER.md` with the WAF rule they need. The general version of the Mac setup is now `rooibosworks/incusapp-deploy`.

---

## 2026-12-25 · Tango runs on the iMac
- **Idea:** The move off Azure is done: Tango runs on the owner's iMac behind Cloudflare.
- **Asked for:** finish the migration on the iMac.
- **Changed:** nothing in the app. Installed with `2-install-tango.ps1` and the phone backup: https://tango.rooibosworks.com, all checks pass, first backup in `rooibosworks/tango-backup`. Docs: `README.md`, `MIGRATION.md` section 8, `HANDOVER.md`.

---

## 2026-12-25 · Install on the iMac: loading the data works
- **Idea:** The container was built, but loading the phone backup stopped with "unknown shorthand flag: 'c'".
- **Asked for:** (the error from the iMac).
- **Changed:** `2-install-tango.ps1` writes `"--"` in quotes when it runs commands in the container through its helpers (PowerShell dropped the bare `--`). This also fixes the check for data already there and the final service check.

---

## 2026-12-25 · Install on the iMac: Terraform finds Colima's Incus
- **Idea:** Terraform stopped with "Incus socket with write permissions not found", and Colima's first start had stopped halfway.
- **Asked for:** (the error from the iMac).
- **Changed:** the Incus provider uses the "colima" remote, and the install points `INCUS_CONF` at the Mac's Incus settings (tested on the iMac); the install restarts Colima once if its first start stops halfway. Docs: the Terraform token is short-lived on purpose and how to renew it (`terraform/README.md`, `mac/README.md`, `MIGRATION.md`, `HANDOVER.md`).

---

## 2026-12-25 · Install on the iMac: unpack Lima safely
- **Idea:** The first real run of `2-install-tango.ps1` on the Intel iMac stopped while unpacking Lima into `/usr/local` ("Can't restore time: Operation not permitted").
- **Asked for:** finish the migration on the iMac.
- **Changed:** Lima is unpacked into a temporary folder, then its `bin`, `libexec` and `share` are copied into `/usr/local` (tested on the iMac). Also: the backup repo `rooibosworks/tango-backup` has a README with restore steps; the easy way to add allowed emails is parked in `HANDOVER.md`.

---

## 2026-12-25 · iMac checked over SSH; handover notes
- **Idea:** Finish the migration on the iMac from the MacBook over SSH.
- **Asked for:** run the Mac steps there, asking when the owner is needed.
- **Changed:** nothing in the app. On the iMac: `~/tango` points at rooibosworks and is up to date; the phone backup converts there with the same counts. `HANDOVER.md` says how Claude reaches the iMac and what's waiting on the owner (password steps, Cloudflare and GitHub accounts).

---

## 2026-12-25 · New repo address: rooibosworks/tango
- **Idea:** The owner moved the repo from komorebidev to rooibosworks.
- **Asked for:** update the addresses.
- **Changed:** the Mac scripts, Terraform (`repo_url`, `tango-setup.sh`) and the current docs use `rooibosworks/tango`; `0-install-tools.sh` and `2-install-tango.ps1` point an existing `~/tango` at the new address before updating it. Left as they were: the login item's name, the old Azure files and the design-system history.

---

## 2026-12-25 · Load the phone backup, and a house rule: data can always be got back
- **Idea:** The iPhone backup had every word (main 1073, common 750, school 287, stations 216) and the study log; Tango on the Mac needs it in the export layout. The Azure lock-out showed a database must always have a way out.
- **Asked for:** (the backup file); make it a house rule that every app with a database keeps a copy on the device and a way to get the data out from the start; write up the Safari Web Inspector method; after the migration, plan how the database is always recoverable.
- **Changed:** new `dev/scripts/phone_backup_to_export.py` (tested on the real file: every card identical after loading) and `phonebackuptest.py`; `2-install-tango.ps1 -Import` takes the `.json` directly and now also sees existing data in `tango.db`; new `dev/PHONE-BACKUP.md`; house rule in `CLAUDE.md`; lesson in `LEARNINGS.md`; recovery plan parked in `HANDOVER.md`; note in the notes repo (`guides/iphone/safari-web-inspector`).

---

## 2026-12-25 · Phone backup: share the file from the iPhone
- **Idea:** Safari's `copy(tangoBackup)` didn't put the backup on the Mac's clipboard.
- **Asked for:** (Terminal never saved the file).
- **Changed:** `phone-backup.js` puts a button on the iPhone's screen; tapping it opens the share sheet with `tango-phone-backup.json`, to AirDrop to the Mac or save in Files.

---

## 2026-12-24 · Note: export the database before the subscription cancels
- **Idea:** Tango's words got stuck in a cancelled Azure for Students subscription.
- **Asked for:** a note about how important it is to export Cosmos DB in case the subscription cancels.
- **Changed:** a warning at the top of `LEARNINGS.md` section 1 (export regularly, give yourself a data read role while it works, keep a copy outside the cloud) and in `bicep/README.md`; an offline deck export idea parked in `HANDOVER.md`.

---

## 2026-12-24 · Azure export tries to read even when the subscription is read-only
- **Idea:** a cancelled subscription refuses the export's first step (adding read access), but reading might still work.
- **Asked for:** a way to at least export the Cosmos DB contents (Cloud Shell signs in as the same account, so it can't do more).
- **Changed:** `export_azure.py` carries on after the refusal and tries to read once with the access you already have; the tables are saved even if the files can't be read, and a clear message says what to do next. `phone-backup.js` for the iPhone copy.

---

## 2026-12-24 · Back up the words from the iPhone
- **Idea:** the Azure subscription is cancelled, so the export can't give itself read access; the iPhone's Home Screen app keeps copies of the word lists for offline use.
- **Asked for:** another way to get the database data.
- **Changed:** new `dev/scripts/phone-backup.js`, pasted into Safari's Web Inspector on the Mac: it reads every saved deck word list and Tango's phone storage into one JSON file, without changing anything. Steps in `MIGRATION.md` section 3.

---

## 2026-12-24 · Azure export: sign in with a code
- **Idea:** the browser sign-in on the iMac failed with "AADSTS900144: … client_id".
- **Asked for:** (the error).
- **Changed:** `export-from-azure.sh` signs in with a code typed at microsoft.com/devicelogin (any browser, even the iPhone) instead of the browser window that opens by itself.

---

## 2026-12-24 · Azure export: sign in again when the old sign-in expired
- **Idea:** an Azure sign-in from July was still saved on the iMac but had expired, so the export skipped signing in and then failed.
- **Asked for:** (the error) `The refresh token has expired due to inactivity`.
- **Changed:** `export-from-azure.sh` checks the sign-in by asking Azure for a token; when that fails it signs out and opens the sign-in again.

---

## 2026-12-24 · Azure export on the Intel iMac: ready-made libraries only
- **Idea:** the export failed on the iMac: `bcrypt` 5.1 has no Intel Mac build, and building it needs Rust.
- **Asked for:** (the error) `Failed to build bcrypt==5.1.0`.
- **Changed:** `export-from-azure.sh` installs only libraries that come ready-made for the Mac (`--only-binary`), which picks slightly older versions on Intel; it also updates `~/tango` first, so later fixes arrive without another step.

---

## 2026-12-24 · Mac setup without Homebrew on Intel
- **Idea:** on the Intel iMac, Homebrew's PowerShell and Azure tool didn't work: Homebrew has no ready-made Intel versions any more.
- **Asked for:** install PowerShell (and git) from a script too; use the makers' downloads on the Intel iMac, but keep Homebrew for other Macs.
- **Changed:** new `mac/0-install-tools.sh` (run first, in Terminal: git, PowerShell, `~/tango`) and `mac/export-from-azure.sh` (its own Python and Azure tool, sign-in, export). `2-install-tango.ps1` gets Colima, Lima, Incus and Terraform from GitHub and HashiCorp on Intel Macs, Homebrew on Apple silicon; Colima uses Apple's own virtual machines; the last check looks at `/login`, which is now the only page behind Cloudflare.

---

## 2026-12-24 · Stay signed in 90 days, and a name for the greeting
- **Idea:** Cloudflare signs people out after a month at most, and it only gives Tango the email, so the opening greeting had no name.
- **Asked for:** keep the 90-day sign-in; splash name option C (asked once, change it later in 設定).
- **Changed:** Cloudflare's email code now guards only `/login`; after it, Tango gives its own signed cookie that lasts 90 days and starts again on each visit (logout deletes it). New people are asked once on Home what to call you (はじめる or スキップ), with a preview of the greeting; 設定's account card shows the name on top (tap to change) with the email and sync status under it. Short sheets on pages with the tab bar now sit above it.

---

## 2026-12-24 · Splash name mockups, export script fix
- **Idea:** pick how the greeting gets a name; the export script needed the Azure libraries that left `requirements.txt`.
- **Asked for:** the splash name (mockups first), then the export and iMac setup.
- **Changed:** mockups A/B/C in `dev/mockups/splash-name/`. `export_azure.py` now installs its own libraries in a separate folder on the Mac (steps in its first lines and in `bicep/README.md`).

---

## 2026-12-24 · ニュース replaces 読解
- **Idea:** the AI reading passages weren't used, and they needed Azure OpenAI.
- **Asked for:** a ニュース tab with NHK headlines (option A), and remove the reading passages.
- **Changed:** new ニュース tab: NHK headlines by category, fitting the screen without scrolling; words from your decks are dotted; tap a headline for its summary, long-press a word to look it up and add it. 読解 and Azure OpenAI are gone; Cloudflare Workers AI is Tango's only AI. Old `/reading` links go to `/news`.

---

## 2026-12-24 · Keep the Azure version on a branch
- **Idea:** keep a copy of Tango exactly as it was on Azure, before the move.
- **Asked for:** a branch (or a tango-azure repo) with the setup, code and everything from before the migration.
- **Changed:** no change to the app. New branch `tango-azure` at 94b683b (Azure app code, Bicep, deploy workflow, export script), never to be changed. Noted in `CLAUDE.md`, `HANDOVER.md`, `MIGRATION.md`, `README.md`.

---

## 2026-12-24 · Sign in with Cloudflare, keep data in SQLite
- **Idea:** get Tango's own code ready for the Mac: no Azure sign-in or Azure storage.
- **Asked for:** start on the Tango code changes; explain the alert ping in the notes and keep it skippable.
- **Changed:** Tango reads who you are from Cloudflare's email-code sign-in (checked, so it can't be faked) and finds your account by email, so Azure accounts keep their data. Everything is kept in one SQLite file, `tango.db`, which loads the Azure export the first time. ログアウト signs out of Cloudflare. Removed the 90-day login cookie, the Azure sign-in and storage code, and the Azure deploy workflow (Azure keeps its current version). When Cloudflare's month of sign-in is over, the app opens the email-code page instead of looking offline. New test `dev/scripts/cloudflaretest.py`. `mac/README.md` explains the optional alert ping. Still to do: remove 読解 (with ニュース), a name for the splash.

---

## 2026-12-24 · What to make at Cloudflare and GitHub first
- **Idea:** the scripts need tokens the owner makes by hand.
- **Asked for:** what Cloudflare keys are needed.
- **Changed:** no change to the app. `MIGRATION.md`'s checklist now lists the Cloudflare account ID, both API tokens and the GitHub backup token.

---

## 2026-12-24 · Scripts to run Tango on the iMac
- **Idea:** move Tango off Azure to the owner's iMac (Colima + Incus, Cloudflare tunnel and email-code sign-in), set up with one command.
- **Asked for:** the two `irm` scripts and the Terraform files; Screen Sharing in the power script; names that say what the scripts do.
- **Changed:** no change to the app. New `mac/1-prepare-mac.ps1` (never sleep, start after a power cut, FileVault off, automatic login, screen lock, Screen Sharing for the home network; `-Undo`), `mac/2-install-tango.ps1` (installs Colima, Incus and Terraform, starts Colima at every login and keeps the Mac awake while it runs, runs Terraform, `-Import` for the Azure export) and `terraform/` (data volume with daily snapshots; container with Tango, cloudflared, an updater that rolls back a broken version, a daily backup to a private GitHub repo and an alert ping; Cloudflare tunnel, address and sign-in). Checked with `terraform validate`, PowerShell runs with stand-in Mac commands, shellcheck and fake git repos; not yet run on a Mac. `mac/` and `terraform/` don't trigger a deploy. Docs: `MIGRATION.md`, `HANDOVER.md`, `CLAUDE.md`, `README.md`, `LEARNINGS.md`.

---

## 2026-12-24 · Note: deploys to Azure no longer sign in
- **Idea:** the deploy started by the previous push failed.
- **Asked for:** push the remaining notes.
- **Changed:** no change to the app. `HANDOVER.md` records why deploys fail (Azure doesn't recognise GitHub's sign-in any more) and that it's not worth fixing before the move; `PROMPTS.md` updated.

---

## 2026-12-24 · Plans for leaving Azure, and an export script
- **Idea:** the Azure credits ran out, and the owner wants to run Tango on their own iMac behind Cloudflare.
- **Asked for:** plan the move (Incus, Terraform, cloudflared, one setup script and one power script run with `irm`), get the data out of Azure, and plan a ニュース tab (NHK headlines) to replace the AI reading passages.
- **Changed:** no change to the app. New `dev/scripts/export_azure.py` copies every account, deck, word and study log out of Cosmos DB and Blob storage into a folder in Tango's own file format (tested with fake Azure data). New `MIGRATION.md`: the full plan and checklist. ニュース mockups in `dev/mockups/news/` (owner picked A: a list of headlines). Notes in `HANDOVER.md`, `bicep/README.md`, `dev/README.md`.

---

## 2026-12-18 · 今日の分 (spaced repetition)
- **Idea:** decks have grown too big to cycle through, and the owner asked whether SRS was possible now that the words live in a database.
- **Asked for:** SRS as the main way to study (カード by default) with the other modes still available; option B (tabs) on どう練習する？ and H2 (badge) on Home, from the mockups in `dev/mockups/srs/`.
- **Changed:** どう練習する？ now opens on a 今日の分 tab: today's review cards plus a few new words (grouped by a shared kanji), up to 40 cards, in カード or any mode. The old steps moved to a 自由に練習 tab. Each card's next day (1, 3, 7, 14, 30, 90) is worked out from the study log you already have, so nothing was added to cards. Home deck rows show a white 「今日 N枚」 badge, then ✓. New words show a ✦ 新しい tag. New setting 設定 → 1日の新しい単語 (5/10/20/30, default 10); to keep 設定 on one screen, the goal, new words and missed-time settings now share one card as rows (a small change from mockup S). Small phones: slimmer tabs and train-line steps. Fix: a train-line lesson no longer moves the deck's shuffle along. New test `srstest.py`; design system page and backup updated.

---

## 2026-12-14 · Stay signed in for 90 days; simpler, commented code
- **Idea:** the Home Screen app asked for the email code every few hours (sign-in has no client secret), and the owner doesn't want to maintain one. The owner also wants the code readable by a beginner programmer.
- **Asked for:** Tango keeps you signed in itself; review the whole codebase for simple, human-maintainable code with a one-line comment on every important block; simple code is the standard from now on. Then: fix 検索 and 読解 reading the wrong word list, and delete the old pre-Azure folder.
- **Changed:** Tango now sets its own signed login cookie (90 days, renewed on every visit) whenever Azure recognises you, and accepts it when Azure has forgotten you; the signing key is made automatically in Blob storage, so nothing needs renewing; ログアウト removes it. `app.py` is regrouped into numbered sections with one jobs system for all AI work (three copies before); unused endpoints `/api/vocabulary/generate`, `/api/vocabulary/suggest` and `/api/stats` removed; `i18n.py` and the 読解 page rewritten in plain code; repeated code merged; a one-line comment above every function. No change in how the app looks or works. New "Simple code first" rule in `CLAUDE.md`; new tests `apptest.py` and `logincookietest.py`. Fix: with accounts on, 検索 and 読解 used the old GitHub `db.json` instead of your own My vocabulary, so new words were missing; they now use your deck (test `mywordstest.py`). The unused `tangoapp-preazure/` folder is deleted.

---

## 2026-12-13 · Swipe the answer card away while it counts down
- **Idea:** after a miss the answer card counts down and fades; the owner wanted to dismiss it when they feel like it.
- **Asked for:** swipe the card away without waiting (card mode).
- **Changed:** the card can now be swiped up or down at once; before, the first touch only stopped the countdown and the swipe needed a second touch. A tap still stops the countdown, a small drag springs back, an untouched card fades by itself. Design system page and its backup updated; new test `dev/scripts/missedswipe.py`.

---

## 2026-12-12 · No ghost of the old page when tapping ホーム
- **Idea:** the owner saw a faint after-image of the previous page (読解) while Home faded in.
- **Asked for:** remove the flash.
- **Changed:** the old page now disappears at once and Home rises in on its own (before, the page faded out while Home faded in, so both were see-through for a moment). Test added to `spatest.py`; lesson in `LEARNINGS.md` and `APP-FEEL.md`.

---

## 2026-12-12 · ホーム fades like the other tabs; the app-feel standard written down
- **Idea:** the owner was happy with how the app feels and wanted that standard kept; tapping ホーム played a slide-to-the-right that didn't match the other tabs.
- **Asked for:** record the steps that made the site feel fast and app-like; make ホーム animate like the other tabs.
- **Changed:** moving between the five tabs (ホーム included) now always fades and rises; ‹, ← ホーム and the edge swipe still slide back. New `APP-FEEL.md`: the standard, the ten steps that built it, a checklist and tests. Linked from `CLAUDE.md`, `README.md`, `LEARNINGS.md`, `HANDOVER.md` and the design system. Test added to `spatest.py`.

---

## 2026-12-12 · Design system backed up in the repo

- **Idea:** Deleting the chat would probably delete the design system artifact with it.
- **Asked for:** Save the design system in the repo without changing anything else, so Claude Code knows how Tango should look from the repo alone.
- **Changed:**
  - **`dev/design-system/current/`:** exact copy of the artifact's own files (README, `patterns.md`, `tokens.json`, `design-system.json`, component READMEs, previews, `bundle.css`/`bundle.js`), checked by fingerprint against the live version `1797050014-f254`.
  - One new pointer line each in `CLAUDE.md`, `HANDOVER.md` and `dev/README.md`. Nothing existing was edited or removed, and nothing deploys.

---

## 2026-12-12 · Swipe between tabs; tabs never wait for the server

- **Idea:** Tabs still felt slow, and swiping would be quicker than tapping the tab bar.
- **Asked for:** Option A: swipe the page sideways to the next tab. Fix the slow tabs.
- **Changed:**
  - **Why it was slow:** every page still came from the server first, and the server is slow when it has been asleep. The pages loaded in the background only after Home had heard back from the server.
  - **Whole app kept on the phone** (`static/sw.js`): pages, styles and scripts open from a saved copy, never waiting for the server. Each deploy has a build number (`app.py` puts it into `sw.js`), so phones download the new version in the background; it shows the next time the app opens, or when you come back after 5+ minutes and no lesson is open.
  - **Pages load in the background** right after Home appears, without waiting for the server.
  - **Out-of-date pages** (記録 after a lesson) show straight away and update behind the scenes, instead of making you wait.
  - **Swipe between tabs** on 記録 · 読解 · ホーム · 検索 · 追加: the page follows your finger; let go past about a third (or flick) to switch, otherwise it springs back. Not on どう練習する？, in a lesson, on text boxes or while a sheet is open. Up-and-down scrolling never switches tabs. On those five pages a swipe from the left edge goes to the previous tab.
  - Tests: new `dev/scripts/speedtest.py` with a deliberately slow server (`serve_slow.py`, 2.5 s per request): tabs open in 0.1–0.3 s. `spatest.py` (JA/EN), `navtest.py`, `decktest.py`, `summary_test.py` pass.

## 2026-12-12 · Tango works as one app

- **Idea:** Tabs felt stiff: a tap waited for the server, nothing moved, then the page jumped.
- **Asked for:** Step 6 (one-page app), plus buttons that shrink when pressed, swipe from the left edge to go back, small vibrations on right and wrong answers, no zooming, no stretching past the edge, and the app filling the whole screen. Push.
- **Changed:**
  - **One page:** new `static/nav.js`. Home is loaded once and never reloads. The other pages open in frames on top of Home and stay loaded, so tabs switch instantly and keep their place. The five main pages load in the background 2 seconds after Home. A page loads again when what it shows changed (記録 after a lesson, a deck after a word was saved), and Home catches up when you come back (deck counts, mascot, settings). The address still changes (`/stats` …), and the phone's back button and history work.
  - **Movement:** pages fade in when you switch tabs and slide in from the right when you go deeper (設定, マスコット, a deck's words); going back slides them away. Home's own screens (どう練習する？, results) slide too.
  - **Swipe back:** in the installed app, swipe from the left edge to go back one step (same place as ‹). A ‹ bubble follows your finger. Off during a lesson (the card uses swipes).
  - **Pressed buttons shrink** a little; no grey flash.
  - **Vibration** on right and wrong answers: Android uses the vibration API; iPhone (iOS 18+) uses a hidden switch trick. iPhones follow Settings → Sounds & Haptics → System Haptics.
  - **No pinch or double-tap zoom, no bounce past the edge;** the app fills the whole screen (`viewport-fit=cover`), with the tab bar kept clear of the home bar.
  - **Accounts:** a page in a frame uses Home's account and sync instead of starting its own.
  - Tests: `dev/scripts/spatest.py` (new, passes in Japanese and English), `navtest.py`, `decktest.py`, `summary_test.py`, `measure.py` all pass. Not testable here: a real iPhone (keyboard inside frames, vibration).

## 2026-12-12 · Straight-line navigation

- **Idea:** After a lesson you couldn't change the mode, and some buttons jumped straight to Home, skipping a step.
- **Asked for:** New mockups where all navigation goes in a straight line and every screen has a way back to Home. Picked D (back at the top left, Home icon at the top right).
- **Changed:**
  - **Lesson:** × is now ‹, which goes back to どう練習する？ (asks first). A new ⌂ button goes Home (also asks first).
  - **Results:** ‹ どう練習する？ at the top left (the last mode and word count are still picked, so changing the mode is one step back) and ⌂ at the top right. Buttons: まちがえた単語を復習 and もう一度（同じ設定）. デッキ一覧 is gone.
  - **Back buttons** on どう練習する？ and the deck page now say ホーム, because that's where they go.
  - Text in both language files; old keys removed. Tested in Japanese and English on 393×852 and 375×667: no scrolling (`dev/scripts/navtest.py`). Design system page has a new Navigation pattern.

## 2026-12-11 · Prompt log and handover

- **Idea:** Work is moving from a Claude chat to Claude Code, and the app should stay easy to maintain.
- **Asked for:** A handover document, a file with one line for every prompt and what Claude did, kept up for every change, and the same habit in every repo. Save the test scripts so nothing is lost, and push.
- **Changed:**
  - **`PROMPTS.md`:** every prompt from this chat so far, one line each.
  - **`HANDOVER.md`:** IDs, how deploys work, rules that are easy to miss, the mode-change pick that's waiting, parked ideas, and the text for a rule that applies to every repo.
  - **`CLAUDE.md`:** new rules to log every prompt and keep the handover current. README and `LEARNINGS.md` mention both.
  - **`dev/`:** everything from the chat workspace that wasn't in the repo: test servers and suites, test accounts, every mockup and screenshot, the language-file and station builders, design system copies, and the `app-build-learnings` skill. Changes in `dev/` don't deploy.
  - **`CLAUDE.md`** tells any new session to read `HANDOVER.md` first.

## 2026-12-09 · Server answers several requests at once; learnings file

- **Idea:** After checking why Tango sometimes feels slow (it's start-ups after deploys and sleep, not the code), the question was whether more threads would help with one user, and whether more users use more memory.
- **Asked for:** Increase the threads. Write all of this down as learnings the next app can use, along with the deploy workflow and folder layout reasoning.
- **Changed:**
  - **Threads:** new `tangoapp/gunicorn.conf.py`: 1 worker, 4 threads. A slow AI request no longer makes page loads and syncs wait. Ships with the normal code deploy; no Bicep run needed.
  - **`LEARNINGS.md`:** new file at the root with lessons on hosting size and speed, deploys, folder layout, sign-in, design and working with Claude.
  - **Docs:** README, `bicep/README.md` (server size and speed), a comment in `flask.bicep`, and a `CLAUDE.md` rule to keep `LEARNINGS.md` up to date.

## 2026-12-09 · Edit decks and cards in the app

- **Idea:** Now that the decks live in Cosmos DB, edit them right in Tango instead of export → edit → import.
- **Asked for:**
  - Option A: a deck page with every word, opened from the deck's ⋯ menu.
  - A list that scrolls inside a fixed page.
  - An "add example with AI" button for cards without one.
- **Changed:**
  - **Deck page:** ⋯ → 単語を見る・編集 (View and edit words) opens `/deck/<id>`. It has search, filters (すべて / 苦手 / 例文なし) and ＋ 単語を追加, which saves into that deck.
  - **Edit sheet:** tap a card to edit the word, reading, meaning, example and translation.
    - When the example is empty, 「AIで例文を作成」 fills in an example and translation for you to check before saving.
    - Offline, the button is greyed out.
  - **Move and delete:** move a card to another deck, or delete it with a 元に戻す (undo) toast.
  - **Progress follows the card:** when you rename or move a card, its history and 苦手 status go with it. A deleted card's history is ignored. This syncs across devices.
  - **New API:** `/api/decks/<id>/words` (list, add) and `/api/decks/<id>/words/<word>` (edit, delete, move). Deck counts stay correct.
  - **Language and layout:** all text is in both language files, and both languages fit on the iPhone SE.

## 2026-12-09 · English interface (follows the phone's language)

- **Idea:** Show Tango in the phone's language. Does that mean translating every language and every asset?
- **Asked for:** English and Japanese only, English as the fallback. AI hints and explanations stay in Japanese. Everything else goes through a language file.
- **Changed:**
  - **Language files:** all interface text (about 540 pieces, every page, script and server message) moved into `tangoapp/i18n/en.json` and `ja.json`.
  - **How the language is picked:** from the phone's language. Japanese phones get Japanese, every other language gets English.
  - **Stays Japanese:** AI hints and explanations, your deck words, readings and meanings, and station names.
  - **Line names:** English shows them as "Ginza Line"; the small chips show just "Ginza".
  - **Deleting your account in English:** you type DELETE instead of 削除.
  - **Plurals:** English says "1 word" and "2 words".
  - **Checks:** both languages were checked on phone sizes from the SE to 393×852, and nothing scrolls except 記録 (stats), as before. The offline cache was renamed (v6) so phones pick up the language files.
  - **House rules:** `CLAUDE.md` now says new text must go into both language files.

## 2026-12-09 · Typing modes: your answer decides; mascot shows first

- **Idea:**
  - Swiping right in the typing modes repeated the answer you'd just typed, with the full explanation.
  - A 覚えた button makes no sense when the typed answer decides.
  - The mascot only appeared once the database had loaded.
- **Asked for:**
  - In 読み, 意味から and 漢字, a wrong answer is wrong: no 覚えた and no ほぼ正解, plus a わからない button.
  - Right answers move on, and wrong ones show the small pop-up like カード mode.
  - The mascot appears first and says something while things load (the suggested lines).
- **Changed:**
  - **読み, 意味から, 漢字 and 次の駅:** only a small わからない button (or swipe left / ←). Swipe right and → do nothing, and tapping the card brings up the keyboard instead of revealing the answer.
  - **Right answer:** next card after a moment, and a flash of what wasn't shown (the meaning, or the kanji and reading).
  - **Wrong answer:** the mistake shows for a moment, then you go to the next card and the missed-word pop-up appears. It has a new あなた：… line with your wrong letters underlined. ほぼ正解 is gone.
  - **カード mode:** unchanged (覚えた / もう一回).
  - **Mascot:** drawn straight away from what's saved on the phone. The bubble says a loading line ("単語を準備中…"). After 3 seconds it switches to a slow line ("もう少しだけ…"). On a first sign-in it says "記録を持ってきてるよ".
  - **Known trade-off:** in 駅名 decks, the line strip used to appear on the card after you answered. Since a right answer now moves straight on, you no longer see it there.

## 2026-12-09 · Train picker only for station decks; updates show up reliably

- **Idea:** A brand-new test account saw the train line picker on its first deck. The new reading field also didn't seem to arrive after the deploy.
- **Asked for:** Keep 路線モード (train mode) off by default for other accounts so new people don't get a confusing first experience. Check why the update didn't show.
- **Changed:**
  - **Train picker:** now appears only when the deck has 路線モード on *and* actually holds station names. New accounts and new decks already started with 路線モード off; this guard covers any other way it could show.
  - **Updates:** the deploy did succeed. But right after a deploy the server takes a while to wake up, so the app showed its saved copy, and the slow fresh copy was thrown away. Now the fresh copy is always saved for the next open. The offline cache was renamed (v5) so phones pick this up.

## 2026-12-09 · 12px check on small phones

- **Idea:** Some 10–11px text had been small on purpose, so the screens fit on short phones.
- **Asked for:** Make sure raising everything to 12px didn't make anything look bad on smaller screens.
- **Changed:**
  - Checked the study setup, study and summary screens on iPhone SE (375×667), 390×700, 390×750 and 393×852, before and after. Everything still fits and no text sticks out.
  - One fix: on short phones the score ring's 1回目で正解 spilled past the ring at 12px. It now wraps onto two lines (1回目で / 正解) inside the ring.

## 2026-12-09 · Design system clean-up and a single reading field

- **Idea:** Review the Tango design system. The boxes-per-letter reading input broke while the Japanese keyboard was still converting.
- **Asked for:** Fix what the review found, switch the reading input to design option B (one field on a notebook line with a letter counter), update the design system and all docs, and keep a change log from now on.
- **Changed:**
  - **Reading field:** one normal text field on a line. Shows `3 文字` before typing and `2 / 3 文字` while typing. After a wrong answer, the wrong letters are underlined. The line turns sage when correct.
  - **New colour names in `tango.css`:**
    - `ok-ink` and `miss-ink` for green and red text
    - `danger` for the delete button
    - `brand-fill` for the splash and the ⏎ button
    - three tints for the import preview
  - **Dark-mode fixes:** step numbers, おすすめ-style badges, the "missed" pill and the ⏎ button were white text on light pink in dark mode. They now use `brand-fill`.
  - **Delete button:** now `danger` (6.3:1). It was 4.49:1 before.
  - **"Missing" pill:** readable now (5.1:1). It was 3.5:1 before.
  - **Text size:** nothing is smaller than 12px any more. 24 places were 10–11px.
  - **Design system page:** new colours, the 12px minimum, a *Patterns* section (reading field, splash, missed-word card, sheets, dialogs, settings, login), and updated tab bar, answer buttons, deck cards, word count picker, flashcard modes and icons.
  - **This change log:** started, and `CLAUDE.md` added with the house rules (docs every time, change log every push).

## 2026-12-09 · Docs: Cosmos DB backup status, deploys explained

- **Idea:** "How do I know backups work?" and "does the script deploy the app code?"
- **Asked for:** Put both in the docs.
- **Changed:**
  - `bicep/ACCOUNTS-SETUP.md` now explains the two separate deploys: app code goes through GitHub, and Azure settings go through the script.
  - It notes that a recreated web app starts empty until the code is deployed again.
  - It has commands to check the Cosmos DB backup.

## 2026-12-09 · Setup script remembers everything; sign-in values in Key Vault

- **Idea:** "I won't remember these values later."
- **Asked for:** Save the client ID and issuer URL in Key Vault, and make re-runs simple.
- **Changed:**
  - `setup-accounts.ps1` saves `auth-client-id` and `auth-issuer` in Key Vault and reads them back.
  - It also keeps the owner, sign-up mode and allowed list unless you change them.
  - A Quick reference table sits at the top of the setup guide.

## 2026-12-09 · Open sign-up by default

- **Idea:** Strangers could sign up but only ever saw 招待されていません.
- **Asked for:** Make sign-up open by default, with a way to close it later by running the script.
- **Changed:**
  - New `ACCOUNTS_SIGNUP_MODE` setting (`open` or `invite`); `-SignupMode Open` / `InviteOnly` in the script.
  - `signup_mode` shows on `/api/health/accounts`.

## 2026-12-09 · Accounts setup fixes and docs

- **Idea:** Setting up External ID took a lot of back and forth.
- **Asked for:** Document every problem and how it was fixed, plus step-by-step tenant creation.
- **Changed:**
  - **Cosmos DB:** the table permissions now use a newer API version, which fixed the BadRequest error.
  - **Setup script:** now stops in red if the deploy fails, after saving the secrets.
  - **Setup guide:** full External ID steps and a "Problems we hit" table. Harmless Bicep warnings are explained.

## 2026-12-09 · Splash greeting by first name

- **Idea:** Say welcome with the person's name.
- **Asked for:** Use only `given_name` from the External ID tenant (no name field in 設定), with a time-of-day greeting (option C).
- **Changed:** the splash shows おはよう, こんにちは or こんばんは、〇〇さん. `/api/health/whoami` shows the name it received.

## 2026-12-09 · Accounts

- **Idea:** Progress and streaks didn't carry over between iPhone and iPad.
- **Asked for:**
  - Email-code sign-in
  - Private decks per person in Cosmos DB for Table
  - Create, rename, colour and delete decks (with an automatic backup on delete)
  - JSON export and import with a preview and undo
  - 路線モード for any deck
  - Synced progress
  - Secrets in Key Vault
  - No client secret for now (flagged as future work)
- **Changed:**
  - New account system and deck menu.
  - Bicep for Cosmos DB, Key Vault and sign-in.
  - `setup-accounts.ps1` and `bicep/ACCOUNTS-SETUP.md`.
