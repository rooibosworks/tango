# Handover: continuing Tango in Claude Code

Written 2026-12-11 when work moved from a Claude chat to Claude Code. Read this, then `CLAUDE.md`, then the last few entries of `CHANGELOG.md` and `PROMPTS.md`.

**To start in Claude Code:** open the repo and say *"Read HANDOVER.md and continue."* `CLAUDE.md` (which Claude Code reads by itself) also points here.

## The owner

- Not a programmer. Uses an iPhone. Wants plain, short explanations and no jargon.
- Decides everything visual from mockups. Asks "check, don't touch" when they only want answers.
- Pushes only when they say "push".

## What Tango is

A Japanese vocabulary app: Flask + Jinja + plain JS, on Azure App Service. See `README.md` for features.

| | |
|---|---|
| Repo | `rooibosworks/tango` (moved from `komorebidev/tango` on 2026-12-25; GitHub forwards the old address), push straight to `main` |
| App folder | `tangoapp/` (only this folder is deployed) |
| Web app | `tangoapp-d3c0`, resource group `tango-d3c0`, plan `tango-plan-d3c0` (**B1**, Linux) |
| Subscription | `89ca3363-489e-48b8-b449-f61c1069d3c0` |
| Main tenant | `b021614f-bc20-4b53-b919-2a753834fa6f` |
| Sign-in tenant | External ID `tangovocab.onmicrosoft.com` (email code, claims `email` + `given_name`) |
| Data | Cosmos DB for Table (decks, words, users), Blob (progress, visits), Key Vault (secrets) |
| Server | gunicorn, 1 worker, 4 threads (`tangoapp/gunicorn.conf.py`), `alwaysOn: false` in Bicep, but the owner turned Always On **on** by hand (2026-12-12); running `setup-accounts.ps1` turns it off again |

## How changes go live

- **Code:** since 2026-12-24 nothing deploys to Azure (workflow removed; Azure keeps the last deployed version). On the Mac, the container's updater pulls `main` every minute and rolls back a version that doesn't start.
- **Health check (2026-12-27):** `.github/workflows/health-check.yml` runs on every push to `main` (waits up to 5 minutes until `/api/health` shows that commit) and by hand (only: does it answer). It doesn't watch between pushes; the 5-minute alert ping would, but has no address yet (`mac/README.md`).
- **Azure setup (Bicep):** only the owner runs `bicep/setup-accounts.ps1`. Never deploy Bicep any other way.
- Details: `bicep/ACCOUNTS-SETUP.md` ("Two separate deploys").

## Rules that are easy to miss

- **`tango-azure` branch** (2026-12-24): a frozen copy of everything from before the move off Azure, at 94b683b (Azure app code, Bicep, deploy workflow, export script). Its app code matches what Azure runs (deployed at 6621491). Never push to it; work goes to `main`.

All are in `CLAUDE.md`. The ones that bit before:

- Every request: update the docs it affects, add a line to `PROMPTS.md`, add lessons to `LEARNINGS.md`.
- Every push: a `CHANGELOG.md` entry (Idea / Asked for / Changed); restore `tangoapp/__pycache__/` and `tangoapp/visits.json` first.
- `bicep/main.bicep`, `bicep/blob.bicep`, `bicep/README.md` (and `bicep/serviceplan.bicep`) are CRLF.
- No scrolling on phones (393×852, larger text) except 記録 and the deck page's list. No text under 12px. Colour names from `tango.css` only.
- All interface text in `tangoapp/i18n/ja.json` + `en.json`. AI hints, deck content and station names stay Japanese; the memory tip (覚え方) follows the device language.
- Restart the Flask server after editing templates when testing (templates are cached).
- **Simple code first** (owner, 2026-12-14): written for a beginner programmer. Plain and readable beats clever or fast; every function gets a one-line comment saying what it is for.
- **App feel standard:** `APP-FEEL.md` (owner signed it off 2026-12-12). New pages: follow its checklist.
- **Moving between pages in code:** use `TangoNav.go(url)`, never `location.href = …` (that would load the page inside a frame or reload Home). Normal `<a href>` links are handled for you. `nav.js` is included on every page through `_i18n.html`.
- **Safe areas inside frames:** `env(safe-area-inset-…)` is 0 inside an iframe. Write `var(--sab, env(safe-area-inset-bottom, 0px))` (also `--sat`, `--sal`, `--sar`); Home passes the real values to each frame.

## Current state (2026-12-30)

- **Apple's sizes (2026-12-31):** the owner picked B from `dev/mockups/apple-size/`. All of it is in `static/sizes.css`, loaded after `cozy.css` on every page; its rules sit inside `html:not(#_)` so they win over the pages' own styles. Decks, study modes and 設定 are lists. Not yet tried on the owner's iPhone. Old tests that already failed before this: `summary_test`, `flip_test`, `inputmode`, `fieldtest`, and one check in `decktest`.
- **Background (2026-12-31):** the owner picked the glow (B in `dev/mockups/backgrounds/`). It replaced the polka dots; it is the `body` rule in `static/cozy.css`.
- **Even gaps (2026-12-31):** on iPad and desktop the page is centred in the space beside the menu (`--side` in `static/cozy.css`), the owner's pick from `dev/mockups/empty-space/`. It was centred on the whole screen for half an hour, because the owner's Mac window hung past the edge of the screen and looked off-centre.
- **最近の単語 (2026-12-31):** `/recent` (`templates/recent.html`, `static/recent.js`, `/api/recent`). Cards carry `added` ("2026-12-31", Japan time) since then; for the owner's My vocabulary, older cards are dated from `tangoapp/added_dates.json` (from `db.json`'s history, else "2026-12"), looked up when read, never written except when a card is moved or renamed. Mockups tried first: `dev/mockups/recent-words/`. Not yet tried on the owner's iPhone.
- **One frame on every device (2026-12-30):** `templates/_tabbar.html` is the menu for all pages (bottom bar on phones, column at the left above 720px); the rules are in `cozy.css`, "Laptop and iPad". Home's はじめる runs a lesson with `activeDeckId = "today"`, where each card carries its own `deck`.

- App code last changed with straight-line navigation (option D, see `CHANGELOG.md`). Mockups in `dev/mockups/navprev/`, test in `dev/scripts/navtest.py`.
- **Tango is a one-page app since 2026-12-12** (`tangoapp/static/nav.js`): Home is the shell and never reloads; other pages open in iframes over it (kept alive, max 6) and the tab bar is Home's. Since the second push that day the whole app is cached on the phone (`static/sw.js`, cache-first, versioned by `BUILD_NUMBER` in `app.py`): an update shows on the next open, not right away. Swiping sideways switches between the five main tabs. Watch for reports about the keyboard on 検索/追加/deck edit (inputs inside frames) and about vibration on iPhone; neither could be tested on a real phone here.
- Claude Code **can** reach the Tango design system artifact (slug `22110757-a0f3-453e-80af-87c88e8b84ff`); edit `project/patterns.md` there and update `lastChange` in `project/design-system.json`.
- **Sign-in and storage moved to Cloudflare + SQLite on 2026-12-24 (code on `main`; not live until moving day).** `accounts.py`: Cloudflare Access guards only `/login` (path-scoped app in `terraform/cloudflare.tf`; cloudflared checks the token there); Tango checks the token with PyJWT (`CF_ACCESS_TEAM_DOMAIN`, `CF_ACCESS_AUD`) and gives its own signed 90-day `tango_login` cookie (email only, key in `tango.db` under `app/login-cookie-key.txt`), renewed on each visit; logout deletes it and goes to Cloudflare's logout (owner wanted the 90 days kept; Cloudflare allows a month). Accounts found by email, so Azure IDs are kept; new people get `cf-<hash>`. `SqliteStore` (`tango.db` in `ACCOUNTS_LOCAL_DIR`, tables `rows` and `files`) loads an Azure export from the same folder once, then moves it to `imported/`. Splash name (option C): `/api/me` says `askName` until the person answers; Home asks once after the splash; `POST /api/me/name`; 設定's account card shows the name (tap to change). Test: `dev/scripts/cloudflaretest.py` (57 checks), `dev/scripts/nametest.py` (browser). Azure still runs the old version.
- **Code review 2026-12-14:** `app.py` reorganised into numbered sections with one jobs system for all AI work; three unused endpoints removed (`/api/vocabulary/generate`, `/api/vocabulary/suggest`, `/api/stats`); every function in the app has a one-line comment. Test: `dev/scripts/apptest.py`.
- **Fixed 2026-12-14:** with accounts on, 検索 (search your words) and 読解 (passage vocabulary) read the old GitHub `db.json`; they now use the person's own My vocabulary (`my_vocabulary()` in `app.py`; first deck if My vocabulary was deleted). Test: `dev/scripts/mywordstest.py`.
- **今日の分 (spaced repetition) built 2026-12-18** (owner picked B + H2 from `dev/mockups/srs/`). どう練習する？ has tabs 今日の分 (default, カード by default, its own remembered mode) | 自由に練習 (the old steps). Schedule is worked out in `study-log.js` (`cardSchedule`, `todaysCards`, `todayCount`) from the answers already logged and synced; nothing stored on cards. Boxes 1, 3, 7, 14, 30, 90 days; first answer of a day counts; Home quiz answers are skipped. New words come grouped by shared kanji, `newPerDay` in 設定 (default 10, per deck). A today lesson is at most 40 cards. Home shows 「今日 N枚」 or ✓. 設定's goal, new words and missed time are one card of rows (to fit). Test: `dev/scripts/srstest.py`. Known limits: Home's count for decks not open yet is an estimate (exact for the open deck); a word deleted outside the deck page can make it one off; at 375×667 with a train line picked the 自由に練習 tab is a few px over (was already 9 px over before); the log keeps the newest 20,000 answers, so very old history drops off. Not yet tried on the owner's iPhone.
- **The mascot confirms (2026-12-30, pushed without mockups because the owner said so):** `static/cheer.js` replaced the toast. Use `TangoCheer.show({...})` when something worked and `TangoCheer.sorry(title, detail)` when it failed; the words come after the animation. A page that uses it needs `mascot.js`, `settings.js` and `cheer.js`. 追加 has one big button now. The other two ideas (a pop in the middle, a peek from the bottom) are in `dev/mockups/save-animation/demo.html`. Test: `dev/scripts/cheertest.py`. Not yet tried on the owner's iPhone.
- **The mascot explains (2026-12-30):** put `data-guide` on an explanation and load `guide.js` (after `mascot.js`); it always draws the whole-body style (`village`), whatever style is picked. Quiet choices use the class `quiet-button`.
- Nothing half-built in the code.

## Waiting on the owner

- **incusapp-deploy (2026-12-25):** the general version of this setup for any app, site or portfolio, in `rooibosworks/incusapp-deploy` (ten guides, `mac/2-install-app.ps1 -App <name>`, per-app Terraform). Tango itself keeps its own `mac/` and `terraform/`; that repo's install reuses Tango's Colima login item on the iMac.
- **Daily reminder (2026-12-30):** built and tested with pretend phones only; no real notification has been sent yet. The owner turns it on in 設定 → 毎日のお知らせ on each device and says whether it arrives. Sent by the timer in `tangoapp/reminders.py`; devices are in the `reminders` table of `tango.db`, Tango's key is in its file `app/push-key.pem`.
- **Tango runs on the iMac (2026-12-25):** https://tango.rooibosworks.com, sign-in at rooibosworks.cloudflareaccess.com (Zero Trust team rooibosworks; its old display name brizz is unused), container `tango` in Colima/Incus, data from the phone backup, first backup in `rooibosworks/tango-backup` (daily 04:00 UTC). Waiting on the owner: sign in on the iPhone and add the new address to the Home Screen (keep the old Azure one until the new one is checked), restart test (pull the plug once), a restore test (`tango-backup` README). The sudo helper `/tmp/tango-sudo` was deleted.
- **Finishing the migration on the iMac (2026-12-25, later that day):** this cloud session is connected to the iMac's `tango` folder through Remote Control (`_host: imac`). Done: `1-prepare-mac.ps1` (power settings, Screen Sharing; sudo through a password box on the iMac's screen, `/tmp/tango-sudo/`), FileVault off and automatic login on (owner, in System Settings), domain `rooibosworks.com` (Tango at `tango.rooibosworks.com`), Zero Trust team `rooibosworks`, backup repo `rooibosworks/tango-backup` (private, README with restore steps), `~/.tango/settings.json` written (only the owner's email allowed). The iMac doesn't let a cloud session touch its Keychain, so the tokens are typed into the install script's hidden prompts in a Terminal window on the iMac (`/tmp/tango-sudo/run-install.sh`, log in `/tmp/tango-install.log`). First install run stopped at unpacking Lima; fixed. Second run: Colima's first start stopped halfway (fixed by stopping and starting it; the script now does that once by itself), then Terraform created the Cloudflare parts but couldn't reach Incus (plugin looked in ~/.config/incus; fixed with INCUS_CONF and the colima remote). Tokens (2026-12-25): Terraform token expires 2027-01-01 on purpose (make a new one before each install run, `-ChangeSettings`; `terraform/README.md`), Workers AI token reused from Azure (no expiry), GitHub backup token new (fine-grained, only `tango-backup`, Contents read/write).
- **Earlier that day:** Claude reaches it from the owner's MacBook with `ssh raphael@imac.local` (key login works; `sudo` needs the owner's password, so Claude can't run those steps). The owner allowed Claude to run the `mac/` scripts there. Done: iMac checked (Intel, macOS 15.8.3, FileVault still on, no PowerShell/Colima/Terraform yet), `~/tango` pointed at rooibosworks and updated, phone backup (`~/Downloads/tango-phone-backup.json` on the iMac) test-converted there (same counts). Next, by the owner at the iMac: `bash ~/.tango/setup/mac/0-install-tools.sh`, then `pwsh ~/.tango/setup/mac/1-prepare-mac.ps1` (FileVault off, automatic login). Also needed first: Cloudflare domain + Zero Trust + account ID + two tokens, a private backup repo + token, invite-only or open. Then the owner runs `pwsh ~/.tango/setup/mac/2-install-tango.ps1 -Import ~/Downloads/tango-phone-backup.json` (tokens typed there, never in chat) and Claude checks and fixes over SSH.

- **GitHub → Azure deploys were broken (2026-12-24)** (AADSTS700213: no federated credential matches the new subject format `repo:rooibosworks@…/tango@…`), and the workflow was then removed with the code changes for the Mac. Azure keeps running the last deployed version.

- **Azure for Students is cancelled (2026-12-24), so the export can't run:** the subscription is read-only and Cosmos only lets the web app read (Entra only, no keys). 2026-12-25: the iPhone backup worked (`dev/PHONE-BACKUP.md`): main 1073, common 750, school 287, stations 216 words, 316 answers, in `~/Downloads/tango-phone-backup.json` on the owner's MacBook Air (move it to the iMac). Load it with `pwsh ~/.tango/setup/mac/2-install-tango.ps1 -Import ~/Downloads/tango-phone-backup.json` (converter tested on the real file: every card identical). Azure support is still worth asking, for the friends' accounts and the deck backups only Azure has. Fallback: `db.json` (988 words, 2026-12-08).
- **Azure credits ran out (2026-12-24).** Get the data out first: make sure the subscription is active (pay-as-you-go if it was disabled), then on the iMac run `mac/0-install-tools.sh` and `bash ~/.tango/setup/mac/export-from-azure.sh` (it installs its own Python and Azure tool, signs in and exports). It writes `tango-export-<date>/`; copy that folder somewhere safe. Then decide the four questions under "Move off Azure" below.

## Ideas parked (not asked to build)
- **Top buttons within thumb reach (2027-01-01):** the owner can't reach 戻る and ⌂ at the top, but turned down all three mockups in `dev/mockups/thumb-reach/` (A bar at the bottom, B 戻る in the menu, C a round ‹ above the menu). Left alone for now; do not offer these three again.
- **WordPress sites on the iMac (planning, 2026-12-27):** Colima VM 2 → 4 GB, Tango's container limit 1 GiB → 512 MiB, about 256–384 MiB per site, one shared MariaDB container with a database and user per site. Measure real memory use on the iMac first. incusapp-deploy needs a WordPress example and the shared database. **Measured 2026-12-27:** Tango uses about 90 MB (320 MB with cache, never above 371 MB since it started), so its limit is now 512 MiB (set live on the iMac and in `terraform/variables.tf`); the Colima VM uses 0.8 of 2 GB. The iMac's `coreaudiod` (macOS sound) had grown to 21 GB, mostly in swap, while the 単語 web app (Tango) held the speaker open for 50 hours. Tango now lets it rest after each sound (`sound.js`). The memory only comes back after restarting the sound service or the iMac; check afterwards that it stays small. **Still to do (needs the owner at the iMac for the password):** quitting 単語 (19:32) did not stop the growth, about 7 MB a minute at first and 14 MB a minute by the evening; 49 GB of disk was free. Remote Control without the desktop app runs as a login item (`com.incusapp.claude-remote`, made by incusapp-deploy); its first restart is still to be tested. The iMac is reachable from the Claude app without the desktop app (Devices → imac → `claude`). The owner doesn't want the desktop app's Remote Control on again: never ask for it. For work on the iMac, write the steps into incusapp-deploy's HANDOVER.md and give the owner one short line to paste there. Never make them type commands: only Enter, a choice or a password.
- **Only some countries** (owner asked 2026-12-25, planning only): traffic only from Japan, the United States, Taiwan and Korea. Today there's no country rule (the only Access rule is the owner's email, on `/login`). Best fit: a Cloudflare WAF custom rule on the zone, `(not ip.src.country in {"JP" "US" "TW" "KR"})` → Block, which covers every page; it needs Zone · WAF · Edit added to the Terraform token (the current one has only Access, Tunnel, DNS and Zone read, and expires 2027-01-01). An Access rule group (Include → Country) required in the policy would work with the current token but only guards `/login`. Planned the same way in incusapp-deploy (docs/04).
- **An easy way to add allowed emails** (owner asked 2026-12-25; only the owner uses Tango for now). Today: `pwsh ~/.tango/setup/mac/2-install-tango.ps1 -ChangeSettings` and change the list (Terraform updates Cloudflare Access). Easier later: e.g. one short command that only asks for the emails, or an owner-only page in 設定 that saves the list for the Mac to apply. Show options first.
- **After the migration: plan how the database is always recoverable** (owner asked 2026-12-25), even without the offsite GitHub backup: e.g. a full offline download built from the phone's copy, the phone keeping all decks (not only opened ones) in storage that isn't cleared, a restore that takes that file, and a regular check that a backup really restores. First finish the move to the Mac, then plan it and record the plan in the repo. The house rule in `CLAUDE.md` (data can always be got back) covers every new app from day one.
- **Deck export that works offline:** the old app's ⋯ → export asks the server (`/api/decks/<id>/export`), so it fails when the server is down, even though the phone has the words saved. Building the JSON from the phone's saved copy would make it a real emergency backup (owner asked 2026-12-24 during the Azure lock-out).

- **Always On** (free on B1): on by hand since 2026-12-12; `flask.bicep` still says `false`, so the next `setup-accounts.ps1` run turns it off. Offer to change the Bicep to `true`.
- **Pictures in hints:** emoji in the hint text + a live Wikipedia picture lookup, nothing stored. Owner doesn't want to keep or maintain pictures.
- **Free tier:** asked for, then cancelled. If it comes back: the command is in `bicep/README.md`; `serviceplan.bicep` still says B1, so the setup script switches back.
- **Sign-in with a client secret** (future work in `bicep/ACCOUNTS-SETUP.md`). Owner doesn't want to maintain one; the 90-day login cookie covers the frequent sign-ins instead.
- **Passkeys:** our own would be 1–2 days of work; parked.
- **Pick the topic of cards:** planning only (2026-12-18). The owner doesn't want topics labelled or stored on cards, and asked for a way other than calling the AI each time. Tried on common.json + school.json (1,037 words): WordNet (local library) is too noisy (企業 under "body"); local word vectors (spaCy `en_core_web_md`, no AI) get the top 3–5 right then drift ("food" → 馳走, 食品, then 追加, 代わり) and add a large library to the app. Options given: local word vectors; AI once per topic with the result remembered; no-AI filters (search, shared kanji, word type). Mockups needed before building.
- **Clean-ups found in the review:** splitting the very long `index.html` into smaller script files (owner said leave it, 2026-12-14); maybe drop the no-accounts mode. The old `tangoapp-preazure/` folder was deleted 2026-12-14.
- **Move off Azure to the owner's Mac:** scripts built 2026-12-24, not yet run on a Mac: `mac/2-install-tango.ps1` (Colima + Incus + Terraform, login item that runs Colima under `caffeinate`, settings in `~/.tango/`, tokens in the Keychain, `-Import`), `mac/1-prepare-mac.ps1` (run first: pmset, FileVault off, opens Settings for automatic login and screen lock, Screen Sharing for the home network, `-Undo`), `terraform/` (volume, container with updater/backup/ping, tunnel, DNS, Access). Checked here: Terraform format, PowerShell parsing and runs with stand-in Mac commands, shellcheck, the updater (update, roll back, skip the bad commit) and backup against fake repos. `terraform validate` passes (Cloudflare provider 5.30.0, Incus 1.2.1; registry.terraform.io added to this repo's cloud environment for it). Not checked: anything on a real Mac. Tango's code changes (section 4) are done except the splash name. **The full plan is in `MIGRATION.md`** (Colima VM with Incus, two `irm` scripts, Terraform, moving day). Earlier notes: Incus container (gunicorn + Tango + cloudflared), Cloudflare Access one-time PIN instead of External ID, files on an Incus volume instead of Cosmos/Blob (Tango's `LocalStore` already does this), Terraform (`lxc/incus` + `cloudflare` providers) instead of Bicep. Code changes: identity from the Access token, looking up existing accounts by email (Azure object ids won't match), logout via `/cdn-cgi/access/logout`, remove the 90-day cookie (Access stops requests before Tango; its session is at most 1 month), notice an expired Access session in `accounts.js` (it shows as a failed fetch, not a 401), first name for the splash (Access gives only the email), Azure OpenAI needs a key or Workers AI. Deploy by the container pulling `main` (repo is public, so no self-hosted runner). Backups: Incus snapshots + an off-machine copy. Database: SQLite (one file `tango.db`, the three tables plus a table for the files now in Blob) recommended over the JSON `LocalStore`. Backup: a daily export as sorted text JSON pushed to a separate **private** repo (this repo is public; the data has emails), plus Incus snapshots. Owner also asked about MEGA via rclone: recommended `rclone copy` of a dated SQLite `.backup` copy on a daily timer (no mount), run on the host with a separate MEGA account (rclone stores the MEGA password). Size estimate (2026-12-24, from the repo, Cosmos not reachable from Claude): about 0.5 MB of words (2,241 words; the test copy of the owner's account is 514 KB), study log at most about 1 MB per person (47 bytes an answer, 20,000 cap). Open questions for the owner: domain on Cloudflare, AI choice (Workers AI only recommended after a quality test; no Azure key wanted), open or invite-only, the splash name.
- **ニュース replaced 読解 (2026-12-24, option A):** `templates/news.html`, `/news`, `/api/news?category=` in `app.py` section 10. Reads NHK's RSS (`https://news.web.nhk/n-data/conf/na/rss/catN.xml`: 0 主要, 1 社会, 3 科学・文化, 5 経済, 6 国際, 7 スポーツ; the old `www3.nhk.or.jp/rss` feed stopped in August 2026), keeps it 10 minutes, marks your deck's words (2+ characters). The sheet's word lookup uses Jisho and fills in 追加 (`?source=news`). The list shows as many headlines as fit. Azure OpenAI, `azure_ai.py`, `ai_fallback.py` and `azure-identity` are gone; all AI is Workers AI. Test: `apptest.py` (fake feed), `mywordstest.py`; screenshots `dev/scripts/newsshots.py`.
- **No Homebrew on the Intel iMac (2026-12-24):** Homebrew has no ready-made Intel versions any more (its PowerShell and Azure tool didn't work on the iMac, and were removed with `brew uninstall`). The Mac scripts use the makers' own downloads on Intel Macs and Homebrew on Apple silicon Macs that have it: `mac/0-install-tools.sh` (git, PowerShell, `~/tango`), `mac/export-from-azure.sh` (uv + Azure tool in `~/tango-export-env`), `2-install-tango.ps1` (Colima, Lima, Incus, Terraform into `/usr/local/bin`, versions in `~/.tango/tools.json`). The owner's Homebrew stays for their other tools (gh, node, rclone, go). Not tested on a real Mac yet.
- **Language from the `xms_pl` claim:** parked; the UI already follows the phone's language.

## Tools and tips

- **Azure MCP server** works for read-only checks (metrics, deploys, settings). Pass `tenant: b021614f-bc20-4b53-b919-2a753834fa6f` on every call, or it signs in to the wrong tenant. It can't read process-level diagnostics or change the plan size.
- **Design system:** the "Tango design system" page in the owner's Claude artifacts (tokens, patterns, components). Update it for anything visual. Claude Code can reach it with the artifacts tools (see Current state).
- **Design system backup:** an exact copy of the artifact's own files (README, `patterns.md`, `tokens.json`, components) is in `dev/design-system/current/`, taken 2026-12-31 from version `1798695010-b065`. Read it for how Tango should look, even without the artifact. Refresh it whenever the artifact changes.
- **Tests:** in `dev/scripts/` (see `dev/README.md`). `spatest.py` covers the one-page navigation; `speedtest.py` (with `serve_slow.py`) checks tabs stay instant on a slow server and tests the tab swipe. Start a test server with `python dev/scripts/serve.py` (port 5055, no accounts) or `python dev/scripts/serve_acct.py 5071 owner@example.com` (accounts). The Playwright suites still have the old workspace's Chrome path and `/tmp/preview/` screenshot folder; adjust before running.
- **Skill:** `app-build-learnings` (Tango's lessons for new apps) is in `dev/skills/app-build-learnings/SKILL.md`. To use it in Claude Code everywhere, copy that folder to `~/.claude/skills/`.

## Where everything from the chat went

Nothing from the chat workspace is left behind:

| What | Where now |
|---|---|
| App code, docs, Bicep | repo (as before) |
| Every prompt and what was done | `PROMPTS.md` |
| Lessons for future apps | `LEARNINGS.md`, and as a skill in `dev/skills/` |
| Test servers, test suites, one-off helper scripts | `dev/scripts/` |
| Test accounts and import files | `dev/test-data/` |
| Every mockup and screenshot shown to the owner (incl. the change-mode options) | `dev/mockups/` |
| Language-file builder | `dev/i18n-builder/` (the JSON files in `tangoapp/i18n/` are now the source) |
| Station and line data builders | `dev/stations-builder/` |
| Design system and canvas source copies | `dev/design-system/` (the live one is the "Tango design system" artifact in Claude) |
| Sound design page | `dev/sounds/` |

Left out on purpose: server logs and automatic screenshot output from test runs (they're recreated by running the tests).

## Every repo: prompt log

The owner wants this in **every** repo, not just Tango: a `PROMPTS.md` with one line per prompt (`date · what was asked → what Claude did`), added in the same turn, committed with the next push. To apply it everywhere in Claude Code, put this in `~/.claude/CLAUDE.md` (the user-level file Claude Code reads for every project):

```markdown
## Where everything from the chat went

Nothing from the chat workspace is left behind:

| What | Where now |
|---|---|
| App code, docs, Bicep | repo (as before) |
| Every prompt and what was done | `PROMPTS.md` |
| Lessons for future apps | `LEARNINGS.md`, and as a skill in `dev/skills/` |
| Test servers, test suites, one-off helper scripts | `dev/scripts/` |
| Test accounts and import files | `dev/test-data/` |
| Every mockup and screenshot shown to the owner (incl. the change-mode options) | `dev/mockups/` |
| Language-file builder | `dev/i18n-builder/` (the JSON files in `tangoapp/i18n/` are now the source) |
| Station and line data builders | `dev/stations-builder/` |
| Design system and canvas source copies | `dev/design-system/` (the live one is the "Tango design system" artifact in Claude) |
| Sound design page | `dev/sounds/` |

Left out on purpose: server logs and automatic screenshot output from test runs (they're recreated by running the tests).

## Every repo: prompt log
- Keep a `PROMPTS.md` at the repo root (create it if missing).
- After every prompt, add one line under today's date: `what was asked → what Claude did`. Questions count ("→ explained …"); if nothing changed, say so.
- Commit it with the next push. Keep it short and plain.
```
