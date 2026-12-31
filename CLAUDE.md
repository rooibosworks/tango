# Working on Tango

House rules from the owner. Follow them on every request.

**New session or new tool? Read `HANDOVER.md` first.** It has the IDs, where things stand, what's waiting on the owner and where every file lives.

## Every request

- **Log the prompt.** Add one line to `PROMPTS.md` under today's date for every prompt, questions included: `what was asked → what Claude did` ("→ explained …", or say nothing changed). Commit it with the next push.
- **Update the documentation every time.** Change the docs a request affects as part of that request, without being asked:
  - `README.md` (very short, simple wording)
  - `bicep/ACCOUNTS-SETUP.md` and `bicep/README.md` for anything about Azure or accounts
  - the Tango design system page for anything visual
  - its backup in `dev/design-system/current/` (same files as the artifact's `project/` folder). Read it to know how Tango should look; refresh it whenever the artifact changes
  - `LEARNINGS.md` when something teaches a lesson worth carrying to the next app (put it in the right section)
- **Show mockups and options before building** anything visual. Wait for a pick.
- **No scrolling on phone screens** (iPhone 393×852 with larger text; the page itself is 393×793, because the strip behind the clock takes 59). Only 記録 (stats) may scroll. The deck page is the one other exception: the page stays fixed and only its word list scrolls inside it.
- **Design:** use the colour names in `tangoapp/static/tango.css`, never raw colour codes. The cozy look (puffy edges, a soft glow, stitches) lives in `tangoapp/static/cozy.css`, loaded after each page's own styles; a new page needs that `<link>` too. How big things are (Apple's sizes: 44px bars, rows and buttons, 17px text, 1px edges, lists) lives in `tangoapp/static/sizes.css`, loaded last; a new page needs it too. No text below 12px. White text never goes on `sakura-ink`; use `brand-fill`.
- **Data can always be got back, from day one.** Any app with a database keeps a copy of each person's data on their own phone or device, and has a way to get all of it out that works even when the server, the cloud account or the database is gone (for example: a download built from the phone's own copy, not from the server). Build it with the first version, never after something breaks. Tango learned this on 2026-12-24 (`dev/PHONE-BACKUP.md`).
- **Watch for leaks after deploying.** After deploying an app, or a change that keeps something open, Claude measures memory, processor and disk right away, after a day and after a week, in the container *and* on the Mac the app is open on, and says what grew. Anything the app opens (sound, timers, connections, files) is closed or rested when it isn't needed. Tango learned this on 2026-12-27 (`LEARNINGS.md`, "the 21 GB bug").
- **Stage everything for the owner.** Never hand them commands to type. Claude prepares and runs all of it, so the owner only presses Enter, picks a choice, clicks Allow or types a password. Take the extra time to work out how: open a window with the command already running, show a password box, put long steps in the repo so one short line starts them. If a step really can't be staged, say why and make it as small as possible.
- **Self-contained after setup.** Once a setup script has run, nothing on the Mac may need a cloned repo: login items, timers and later runs use an installed copy (`~/.incusapp/setup`, `~/.tango/setup`) or their own files. A clone is only a place to work in. Check: move the clones away, restart, everything still works.
- **Simple code first:** the reader is a beginner programmer. Pick the plain, readable way over the clever or faster one, every time. Every function and important block gets a one-line comment above it saying what it is for, in plain words.
- **Say it once, keep buttons short.** No repetition on a screen: a button, heading, label or line never says what another one there already says (a heading 「AIで単語を作成」 above a button 「AIで下書きを作成」 is one too many). Buttons never have long text: one or two words, at most 6 Japanese characters or 14 English ones, no numbers or modes that already show elsewhere. If a button needs explaining, the mascot or the label does it. `dev/scripts/buttontest.py` checks the length.
- **App feel:** keep the standard in `APP-FEEL.md` (instant taps, tabs in 0.1–0.3 s, animations that show direction, app-like gestures). Check every new page or feature against its checklist.
- **Don't add properties to `stations.json`.**
- **Interface text goes in both language files.** Never write text directly into a page or script: add a key to `tangoapp/i18n/ja.json` and `tangoapp/i18n/en.json`, then use `{{ t("key") }}` (templates), `t("key")` (scripts) or `t("key")` from `i18n` (Python). English plurals use `"1 word|{n} words"`. Japanese phones get Japanese; everything else gets English. AI hints and explanations, deck content and station names stay Japanese. The memory tip on the mistake card (覚え方) is the exception: it follows the device language. Check that both languages fit without scrolling.

## Moving between tools

- `HANDOVER.md` describes where things stand (IDs, what's waiting on the owner, parked ideas). Update it when that changes.

## Every push

- Push straight to `main` (no branches). Ask before pushing unless the owner says "push".
- The `tango-azure` branch is a frozen copy of Tango from before the move off Azure (owner asked, 2026-12-24). Never push to it or change it.
- **Add an entry to `CHANGELOG.md` in the same push**, at the top: date and title, then **Idea / Asked for / Changed** in a few plain lines.
- Before committing, restore `tangoapp/__pycache__/` and `tangoapp/visits.json` (`git checkout -- …`).
- `bicep/main.bicep`, `bicep/blob.bicep` and `bicep/README.md` use CRLF line endings. Keep them that way.
- After every push, GitHub's **Health check** (`.github/workflows/health-check.yml`) waits up to 5 minutes until the Mac runs that push. Look at its result; red means Tango is down or went back to the version before.
- There is no GitHub Actions deploy any more (removed 2026-12-24). Once Tango runs on the Mac, its container picks up every push to `main` within a minute (`terraform/container/tango-update.sh`), and goes back to the previous version if the new one doesn't start.
- `mac/` and `terraform/` set up the Mac that will run Tango (`MIGRATION.md`). Only the owner runs them on the Mac: `mac/0-install-tools.sh`, `mac/export-from-azure.sh`, `mac/1-prepare-mac.ps1` and `mac/2-install-tango.ps1`. Intel Macs get the makers' own downloads, Apple silicon Macs with Homebrew get Homebrew; keep both ways working. Never run Terraform any other way.
- Bicep and Azure settings are deployed only by `bicep/setup-accounts.ps1`, which the owner runs. Never deploy `main.bicep` any other way.
