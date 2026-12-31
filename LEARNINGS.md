# Learnings from building Tango

What building Tango taught, written so the **next app** can start from it. Copy this file into a new project (or give it to Claude at the start) and skip the mistakes.

Each point: **what to do**, then *why* in a few words. Newest lessons are added to the right section, not the end.

---

## 1. Hosting on Azure App Service (Python / Flask)

> **Export the database while the subscription still works.** *(Tango, 2026-12-24.)* Azure for Students (and other credit-only subscriptions: Free Trial, Visual Studio) **cancels or disables itself the day the credit runs out**. A disabled subscription is read-only: you can see everything in the portal, but you can't change anything, and **Cosmos DB with Entra-only access (`disableLocalAuth: true`) can't be read by anyone who wasn't already given a data role**, because giving yourself one is a change. Moving the resources or transferring billing needs an active subscription too. Tango's words were stuck until a support request; only the copies on the iPhone could be read. So:
> - **Export regularly**, and always before the credit ends (watch the credit balance; Students credit lasts 12 months or until spent).
> - **Give the owner a read role on the data** (Cosmos "Built-in Data Reader", "Storage Blob Data Reader") while the subscription is active, so an export never needs a change.
> - **Keep a copy outside the cloud**: Tango on the Mac backs up `tango.db` to a private GitHub repo every day.
> - **The phone keeps copies** (service worker cache, localStorage) that Safari's Web Inspector can read over a cable (`dev/PHONE-BACKUP.md`, `dev/scripts/phone-backup.js`). To get a big result off the phone, don't use the console's `copy()` (it didn't reach the Mac's clipboard): add a button to the page that calls `navigator.share()` with a `File`, and AirDrop it.
> - A disabled subscription keeps its data for about 90 days; Microsoft support (issue type Subscription Management) can re-enable it for an export.

### Pick the size
- **B1 (Basic, Linux) is the floor for a real app.** *Free (F1) allows the same settings, but gives 60 CPU minutes a day and 1 GB of memory. On B1, Tango's plan already uses about 1.3–1.4 GB when idle, and AI calls and deploy builds would use up the CPU minutes.*
- **Memory runs out before CPU.** On B1, Tango sits at 75–80% memory all the time with peaks of 95–97%, but CPU is mostly 15–25%. *Most of that memory is a fixed cost (Python, Flask, Azure libraries, the built-in sign-in layer, Azure's own tools), not users.*
- **Next sizes up** (Linux, East US list prices, Dec 2026; check **Scale up** in the portal for your region):
  - B1: 1 core, 1.75 GB, about $13/month
  - B2: 2 cores, 3.5 GB, about $26/month (twice the room, same hardware)
  - P0v3: 1 faster core, 4 GB, about $57/month (newer hardware and SSD)
  - P0v4: about $66/month, or about $25/month on a 3-year reservation
- **Move up only if memory keeps creeping**, not because the app feels slow. *Tango's slowness was start-ups, not the size.*

### Why it felt slow (and what fixes it)
- **Normal requests took 0.1–0.3 s.** The code was never the slow part.
- **The slow moments were start-ups:** after every deploy, and after the app fell asleep. *With Always On off, the first visit after a quiet spell waits for the app to start.* → **Turn Always On on** (B1 includes it at no extra cost). Biggest single speed win.
- **Deploys max out the CPU (99%)** because the build runs on the same single core as the app. *Using the app right after a push feels slow; it settles.* Many pushes in one day = a bumpy day.
- **Turning on built-in sign-in + Cosmos DB + Key Vault raised idle CPU from about 5% to about 20%.** Expect a background cost when adding platform features.

### Gunicorn: workers and threads
- **Start with 1 worker and about 4 threads.** *One sync worker with no threads answers one request at a time: a slow AI call or database save makes page loads, scripts and syncs wait behind it.*
- **When threads matter:** a page load fires many requests at once (page, scripts, CSS, pictures, data); background requests (saving progress, checking AI jobs, offline cache) happen while an AI call runs; **more than one user**; the same user on two devices. *For one user it's a small gain; with friends it's a big one. Cheap, so do it before others join.*
- **Keep 1 worker if job status lives in memory.** *A second worker is a separate copy of the app and can't see the first one's jobs, and each worker is a full copy in memory.* If you ever need more workers, move job status into the database first.
- **Threads need locks on shared state.** *Tango's job lists and visit counter already had `threading.Lock`; check this before adding threads.*
- **Put gunicorn settings in `gunicorn.conf.py` in the app folder**, not in the Bicep start command. *Gunicorn reads it by itself, so changing it ships with a normal code push; the start command only changes when someone reruns the infrastructure script.*

### Users and memory
- **A database means more users add little memory.** *Data is read, sent and dropped per request. What adds memory: requests happening at the same moment, AI job status kept in memory (clear finished ones), threads (a few MB each), and above all extra workers.*

### Measuring instead of guessing
- **Use the Azure MCP server for read-only checks** (response times, requests, CPU and memory of the plan, deploy history). *It turned "is it my code or the tier?" into numbers in minutes.*
- **Pass the tenant ID on every call** if your sign-in defaults to another tenant (e.g. an External ID tenant). *Otherwise calls fail with a tenant mismatch.*
- Process-level detail (which process uses CPU) isn't available through the MCP: use the portal → **Diagnose and solve problems** → **Linux CPU Drill Down**.

---

## 2. Deploying
- **Setup installs its own copy; nothing runs from a clone.** A login item that points into a cloned folder breaks when someone deletes or moves the folder, and every `git pull` changes what runs. Download to a temporary folder, then swap it into one installed place (`~/.tango/setup`), with a command to update it. *(Tango and incusapp-deploy, 2026-12-27.)*
- **Watch a new app for leaks.** Measure memory, processor and disk right after a deploy, after a day and after a week, in the container *and* on the computer or phone the app is open on. A number that keeps growing is the sign. Commands: "Leak check" in incusapp-deploy's `docs/07-run-it.md`. *(Tango, 2026-12-27.)*
- **PowerShell drops a bare `--` before it reaches your own function.** `Invoke-Checked incus exec tango -- bash -c …` arrives as `incus exec tango bash -c …`, and incus then reads `-c` as its own option ("unknown shorthand flag: 'c'"). Calling the program directly (`& incus exec tango -- …`) keeps it; through a function, write `"--"` in quotes. *(Tango, 2026-12-25.)*
- **Terraform's Incus plugin on a Mac doesn't find Colima by itself.** The `incus` command keeps its connections in `~/Library/Application Support/incus` on macOS, but the plugin looks in `~/.config/incus` and then for a socket on the Mac itself ("Incus socket with write permissions not found"). Set `INCUS_CONF` to the macOS folder and name the remote in the provider (`default_remote = "colima"`, `remote { name = "colima" }`). *(Tango, 2026-12-25.)*
- **Colima's first start with Incus can stop halfway:** Incus inside the new VM restarts once during setup, Colima's `incus remote add` gets "EOF" and gives up, and the VM is left running without it. `colima stop` and start again fixes it; `2-install-tango.ps1` now does that by itself, once. *(Tango, 2026-12-25.)*
- **Don't `sudo tar -x … -C /usr/local`.** An archive that starts with a `./` entry (Lima's does) makes tar try to change `/usr/local` itself, which macOS protects ("Can't restore time: Operation not permitted"), and as root it could even change its owner. Unpack into a temporary folder, then `sudo cp -R folder/bin/ /usr/local/bin/` for each part (on macOS the `/` at the end copies what's inside). *(Tango, 2026-12-25, first real run of `2-install-tango.ps1`.)*
- **Moving a repo to another owner:** GitHub forwards the old address (clone, pull, push and raw file links keep working), but change every address in the scripts anyway, and point copies already made at the new one with `git remote set-url origin <new address>` (Tango's Mac scripts do this by themselves). Names that are only labels, like the Mac's login item `com.komorebidev.tango.colima`, can stay. *(Tango, 2026-12-25.)*

- **Two separate deploys, never mixed:**
  - **App code** → GitHub Actions on every push to `main`.
  - **Azure setup (Bicep)** → one script the owner runs by hand.
  *A Bicep redeploy updates resources in place and never touches the code. Exception: if it creates a brand-new web app, that app starts empty until the next code deploy.*
- **One reusable workflow file for every app.** It finds the web app by a `github-repo` tag (and the folder by `github-app-dir`), so nothing in it names a resource group or app. *Renaming or rebuilding the app needs no workflow change as long as Bicep sets the tag.* One-time setup per repo: `setup-github-deploy.ps1`.
- **Sign in to Azure from GitHub without a stored password** (federated identity, `id-token: write`), limited to the `main` branch and to deploying web apps.
- **Skip deploys for root `*.md` and `*.json`** (`paths-ignore`). *Docs and the change log are free to update; data files the app commits don't redeploy it.*
- **After a push, check the version, not only "does it answer?"** When the server fetches updates itself, the old version keeps answering while the new one is on its way, and also after a rollback, so a plain ping is green for a broken push. Let the health page say which commit is running and wait for that one. *(Tango, 2026-12-27.)*
- **End the workflow with a "does the site answer?" check** (any status below 500 counts, since sign-in pages answer 401/302).
- **Setup scripts must check every result and fail loudly** (red, stop before the restart). *Tango's script once printed "Deployed." after a failed deployment.*
- **Secrets live in Key Vault and app settings point at them** (`@Microsoft.KeyVault(...)`). *A redeploy used to blank secrets; with references it can't.* Save anything you'll need later (client ID, issuer URL) in the vault too, and have scripts read it back.
- **Scripts remember their last answers** (owner email, allowed emails, sign-up mode) so a re-run needs only the one thing that changes.
- **Make re-running safe.** Order of code deploy vs. setup script shouldn't matter; if both hit the app at once one may fail with a conflict, just re-run.
- **A self-updater must remember the commit that broke it.** *Tango's container updater (`terraform/container/tango-update.sh`) goes back to the previous version when Tango doesn't answer after an update. Without writing the bad commit down, it retried it every minute and took Tango down each time.*
- **PowerShell helpers that run other commands: use plain `$args`, not a `param()` block.** *With `param(... ValueFromRemainingArguments)`, options like `-U` or `-a` meant for `security` were taken as the helper's own parameters. And `$exe, $rest = $args` makes `$rest` a single string when there is one argument, which splatting splits into letters (`colima s t a t u s`). Use `$rest = @($args | Select-Object -Skip 1)`.*
- **Check a saved cloud sign-in still works by asking for a token, not by reading the account.** *`az account show` reads the saved account and succeeds even when Azure has expired the sign-in ("refresh token has expired due to inactivity"); `az account get-access-token` really asks Azure, so the export script can sign in again. Sign in with `az login --use-device-code`: the browser sign-in that opens by itself sometimes arrives incomplete ("AADSTS900144 … client_id"), while a code typed at microsoft.com/devicelogin works in any browser, even on a phone.*
- **Check Homebrew has ready-made builds for the machine before relying on it.** *Homebrew stopped making Intel Mac builds in September 2026, so on the Intel iMac `brew install powershell` "finished" but left no working `pwsh` (it has to build .NET first). A formula's `bottle do` block lists the machines it has builds for (`arm64_tahoe`, `x86_64_linux` …); no `tahoe:`/`sequoia:` line means no Intel Mac build. Tango's Mac scripts now use the makers' own downloads on Intel and keep Homebrew for Apple silicon. Python libraries are going the same way: `bcrypt` 5.1 and `cryptography` 50 have no Intel Mac builds, so `pip` tries to build them (needs Rust) and fails. `uv pip install --only-binary :all:` picks the newest versions that do have one; `uv pip compile --python-platform x86_64-apple-darwin --only-binary :all:` checks that from any computer.*
- **The very first setup script can't need the tools it installs.** *The Mac scripts are PowerShell, so PowerShell (and git) must come first, from a plain `bash` script run with `bash -c "$(curl …)"` (not `curl … | bash`, which leaves no keyboard for password prompts).*
- **After a deploy, phones may show the old version once.** *The service worker served its saved copy while the server was waking.* Use network-first and always save the fresh copy when it arrives; rename the cache (`…-v7`) when the offline files change.

---

## 3. Folder structure (and why)

- **The app lives in its own folder** (`tangoapp/` with `app.py` + `requirements.txt`). *The workflow zips just that folder; the repo root can hold scripts, docs and data without shipping them.*
- **Data files at the repo root** (word lists like `common.json`, `stations.json`). *Editing them doesn't trigger a deploy.* Don't add fields to a shared data file when the extra info can live in code (Tango's subway line data is in `static/lines.js`).
- **`bicep/` holds one module per resource** (service plan, web app, Cosmos, Key Vault, Blob, AI), with `main.bicep` tying them together. **`entra.bicep` is separate** *because it deploys at tenant level, not resource-group level.*
- **The setup script and its guide sit next to the Bicep** (`bicep/setup-accounts.ps1`, `bicep/ACCOUNTS-SETUP.md`).
- **Front-end scripts split by feature** (`study-log.js`, `mascot.js`, `settings.js`, `sound.js`, `lines.js`, `sw.js`, `i18n.js`). *Easy to find, and the offline cache lists them by name.*
- **Interface text in `i18n/en.json` + `ja.json`** from day one. *Tango added this late: 571 keys moved out of pages and scripts in one big change.*
- **Keep line endings consistent per file** (some Bicep files are CRLF). Note which in the project rules so edits don't flip them.

---

## 4. Accounts and sign-in (Entra External ID, then Cloudflare Access)

- **Creating the External ID tenant is manual** (portal); write the steps down the first time. *Getting it right took a lot of back and forth.* Tango's steps and every problem hit are in `bicep/ACCOUNTS-SETUP.md`.
- **Ask only for the claims you use** (Tango: `email`, `given_name`). Keep names in the identity tenant, not a settings field.
- **Make sign-up mode a switch** (open / invite-only) in the setup script from the start.
- **Cosmos DB for Table role assignments need a newer preview API** (`2024-12-01-preview`); the old one fails with *BadRequest … too old for RBAC*. Serverless Cosmos plus the free 7-day backup is enough for a small app.
- **Future work to plan for early:** sign-in with a client secret (code flow) instead of ID tokens only.
- **Without a client secret, the built-in sign-in lapses after a few hours** (no refresh token), so a Home Screen app asks for the email code again and again. *Fix without a secret:* the app sets its own signed login cookie (90 days) whenever the built-in sign-in recognises you, and accepts it when that sign-in has lapsed. Keep the signing key in storage, made by the app on first use, so there is nothing to renew.
- **Cloudflare Access sessions last a month at most.** *To stay signed in longer (Tango: 90 days), put the Access app on the login path only (`host/login`, and a cloudflared ingress rule with `path = "^/login"` that checks the token) and let the app give its own signed cookie there; the app's own gate protects everything else. Behind a whole-site Access app, an expired session also looks like being offline: Cloudflare answers with a redirect to its sign-in page, which `fetch` can't follow.*
- **Match accounts by email when moving sign-in providers.** *Azure gave each person an object ID; Cloudflare gives only the email. Looking the email up in the users table keeps everyone's old ID, so no data has to be rewritten.*

---

## 5. App and design

- **"It doesn't feel like an app" usually means the frame changes.** *On the Mac every page had its own width, title style and back link, and the menu was only on Home. The fix wasn't decoration: one bar, one menu that never leaves, one column, one main button, and the app calling you (Tango, 2026-12-30).*
- **When a change is for the phone only, say so and ask about the computer.** *The app's name left the phone's bar on 2026-12-28 but stayed on the Mac, and the owner thought the work had been lost.*
- **Notifications in a web app need no paid service.** *A key made once, one small timer in the server and the standard "web push" are enough. On an iPhone it only works from the Home Screen, and permission may only be asked after a tap. The message is sent while the app is closed, so the app saves the coming days' numbers for the service worker beforehand.*
- **A reminder needs three brakes:** *note the day before sending (never twice), stay quiet when the work is already done, and skip it when it is hours late.*
- **"Reduce Motion" doesn't mean "no animation".** *Switching everything off (`* { animation: none }`) makes an app look broken. Keep every animation and its pace, and give each one a calm twin that only fades: in CSS, the same `@keyframes` name again inside `@media (prefers-reduced-motion: reduce)`, in the file that loads last. No other code has to know (Tango, 2026-12-28).*
- **Never let loading speed decide how long an animation lasts.** *Count from when it is on screen, not from when the code runs: wait for the animation's own `finished`, then hold it a moment, then show the next thing (Tango's splash and AI mascot, 2026-12-28).*
- **A new AI model may think before it answers. Always set how hard, and for how long.** *(Tango, 2026-12-28.)*
  - **Seen:** some new words ended in "read timeout" after 60 seconds, others worked. It looked like Cloudflare was down; it wasn't.
  - **Cause (from Cloudflare's docs, not yet measured on the real AI):** Qwen 3.8 27B thinks at its highest level (`xhigh`) unless told otherwise, and Tango never set a level or a limit. The prompt made it worse: "decide confidently", "rank by likelihood", "never make up a word". Easy words needed little thinking, unclear ones went on for minutes. An older model without thinking (Azure) never had this.
  - **Fix:** `reasoning_effort` medium, at most 30 seconds of thinking, a token limit, and a prompt that says "decide quickly, take the most common meaning". The answer is streamed, so the thinking can be shown and stopped.
  - **Thinking is billed as output,** the expensive part ($3.20 per million tokens here, against $0.45 for input).
  - **Say the real reason.** Read the provider's error number before raising: "allowance used up", "busy" and "model retired" all looked the same. When the AI gets stuck, tell the person what they could type instead.
  - **When you switch models, read its page first:** thinking level and its default, price of output, retirement date, paid plan or not.
- **Test a Home Screen app at its real height.** *On the owner's iPhone the strip behind the clock takes 59 points, so a 852-point screen leaves 793 for the page. Tests at 852 said 追加 fitted while it touched the tab bar (Tango, 2026-12-28).*
- **Let the sound player rest: the 21 GB bug.** *(Tango on the iMac, 2026-12-27.)*
  - **Seen:** the Mac's sound service (`coreaudiod`) used 21 GB on an 8 GB iMac, almost all compressed or in swap (11 GB of swap files), grew about 6 MB a minute, and used half a processor core all the time.
  - **Tango's part:** `sound.js` woke the speaker (an `AudioContext`) on the first tap and never let it rest. The Tango web app had been open for 50 hours, which fits the size. The growth itself is inside macOS, so the proof is whether it stays small now; the Microsoft Teams sound driver is the other suspect. Quitting the web app did not stop the growth: the sound service still held three speaker requests for web processes that were gone.
  - **Fix:** suspend the `AudioContext` 1.5 seconds after the last sound. The memory only comes back after `sudo killall coreaudiod` or a restart.
  - **How it was found:** `top -l 1 -o mem` shows swapped-out memory (`ps` showed only 50 MB); `pmset -g assertions` names what holds the speaker and for how long.
  - **Missed at first:** Claude said it wasn't Tango before checking who held the speaker. Check first.
- **The iPhone tick trick (flipping a hidden switch) steals the keyboard's focus in Safari.** *Blur the switch right after; giving the focus back to the page itself does nothing. Test without `navigator.vibrate`: Chrome has it and hides the problem (Tango, 2026-12-27).*
- **Undo and sync: deleting isn't enough.** *When a sync keeps everything from every device, a deleted entry comes back from the server. Keep a short list of what was undone and drop those while merging (Tango's study log, 2026-12-27).*
- **Global Space/Enter keys: make a mouse-clicked button drop the focus first.** *Otherwise the next Space presses that button again. Do it before the button's own work (capture phase): a dialog gives focus back to the button when it closes (Tango, 2026-12-27).*
- **An "ignore the next click" flag must be cleared on the next touch.** *After a swipe the browser often sends no click, so the flag stayed on and swallowed the next real tap (Tango's card flip, 2026-12-27). Also let a tap slide about 24px.*

> **Design the way out of the database from the first day.** *(Tango, 2026-12-24.)* When the Azure subscription cancelled itself, the database couldn't be read and the deck export (which asked the server) failed too. The words were saved only because the Home Screen app happened to keep offline copies, and a Mac could read them with Safari's Web Inspector (`dev/PHONE-BACKUP.md`). For the next app:
> - Keep each person's data on their own phone or device as well (Cache Storage or IndexedDB for a web app), not just a cache that might be cleared.
> - Give them a **download of everything that works offline**, built from that local copy, not asked from the server.
> - Make the import accept that same file, and test the round trip.
> - Plan it with the first version. Adding it after the disaster is too late for the data already lost.

- **Phone screens fit without scrolling** (iPhone 393×852 with larger text), except pages that are lists by nature. Test with automated layout checks at several heights, including small phones.
- **Use design tokens (colour names), never raw colour codes; no text under 12px.** Check that small phones still fit after raising sizes.
- **Don't tie the first paint to the database.** *The mascot used to wait for decks to load; now it shows at once and talks while data loads.*
- **New users get the simplest defaults** (Tango: train mode off, the train picker only when the deck has station names). *A test account showed a confusing first screen.*
- **Let the answer decide in typing modes:** no "I remembered it" button where the app can check the answer.
- **The full recipe for a fast, app-like web app is in `APP-FEEL.md`** (the standard, the ten steps in order, a checklist). Copy it into the next app with this file.
- **Never cross-fade two pages (one fading out while the other fades in).** Halfway both are see-through and the old one shows as a ghost. Fade the new one in over the old, or remove the old one first. *Tapping ホーム showed a ghost of 読解.*
- **Confirm with a movement, not only with words.** *A line of text under a button is easy to miss. Show what happened (the card drops into its deck), then the words, near the button that was pressed. Failing must look different: no cheer. Some actions had no confirmation at all (renaming a deck, exporting); listing every action once found them.*
- **One big button per page.** *Three equal buttons in a row make throwing away look as important as saving. Put a helper next to what it fills in, and make throwing away a quiet link, apart.*
- **Tabs sit side by side, so they fade; only deeper pages slide.** *Tapping ホーム used to play the "back" slide because Home is every tab's parent; it felt wrong next to the other tabs' fade.*
- **Make a multi-page web app feel like one app with frames, not a rewrite.** Keep the main page (with the keyboard-heavy study screen) as the top-level shell; open every other page in an iframe on top and keep it loaded. Each page keeps its own scripts and styles, so nothing clashes. Reload a frame only when the data it shows changed (watch `storage` events and data-changing API calls). *Tango's tabs went from a full page load each tap to instant.*
- **Keep the app's own files on the phone, cache-first, as one versioned set.** Network-first pages wait for the server on every tap, and a sleeping server makes that seconds. Put a build number in the service worker so each deploy installs a fresh set in the background; show it on the next open. Test with a deliberately slow server. *Tango's tabs went from waiting on the server to 0.1–0.3 s.*
- **"Not centered" on a computer? Look at the window first.** *In a screenshot, square corners on one side mean the window runs off the screen there; compare where the middle of the words is with half the picture's width. Tango's window was 1280 wide on a 1152-wide screen (2026-12-31), and the page layout was changed before anyone noticed.*
- **Inside an iframe, `env(safe-area-inset-*)` is 0.** Have the shell measure the real insets and pass them as CSS variables.
- **iPhone details for an app feel:** `:active` styles only work when the page has a `touchstart` listener; pinch zoom needs `gesturestart` blocked; `navigator.vibrate` doesn't exist on iPhone (iOS 18+ ticks when an `<input type="checkbox" switch>` is toggled); the left-edge back swipe only exists in Safari, not in the installed app, so build your own there.
- **Spaced repetition can be worked out from an answer log you already keep.** Replay the answers in order (right = next box, wrong = box 1, one answer a day counts) each time instead of storing a schedule on every card: nothing to migrate, and it syncs for free with the log. *Tango's 今日の分 was added with no change to the cards or the database.*
- **When a settings page stops fitting, put several settings in one card as rows** (name on the left, choices on the right) instead of one card each. *Adding 1日の新しい単語 made 設定 scroll; three rows in one card fit.*
- **Navigation goes in a straight line.** Every screen has one back button that goes exactly one step back, and a way Home (tab bar, or a Home icon where the tab bar is hidden). Don't add shortcut buttons that skip steps; put "change settings" one step back instead. *Tango's results screen jumped to Home and had no way to change the mode.*
- **A list that must fit the screen can fill itself:** add rows one by one and stop at the first one that would end below the tab bar. Measure the list's bottom edge, not the page height. *ニュース's first try showed one headline: the page already looked "too tall" because the body has a minimum height and the top margin of `main` pushed the body down 24px (margins pass through a parent that has no padding).*
- **Read news from a public feed, and expect its address to move.** *NHK's old RSS feed (`www3.nhk.or.jp/rss/news/catN.xml`) stopped updating in August 2026 when NHK moved to NHK ONE; the same categories now live at `news.web.nhk/n-data/conf/na/rss/catN.xml`. Its description is the article's first paragraph, a ready-made summary, so no AI is needed.*
- **A Flask server started without debug mode keeps its first copy of each page.** Restart it after editing a template before you test, or you test the old page.

---
- **Save when something was added, from the first version.** Tango didn't, so "recently added words" later needed the dates rebuilt from Git history, and some words only have a month.
- **"It looks enlarged" is rarely the text.** *Tango's text was already near Apple's sizes; thick 3px edges, 5px ledges, bold lettering everywhere, 56px bars and a floating menu made it look big.* → Start from Apple's numbers (bars, rows and buttons 44, main text 17, thin edges) and keep them in one file.

## 6. Working with Claude

- **Stage everything for the owner.** *Every command to copy is a chance for a typo, the wrong window or the wrong folder. On a Mac: a `.command` file opened with `open` starts a Terminal with the command running, `osascript` shows a password box for `sudo -A`, and steps written in the repo need only one line to start (2026-12-27).*
- **Keep the house rules in `CLAUDE.md`** (docs every request, mockups before visual work, ask before pushing, change log, restore generated files before committing).
- **Change log per push:** date, title, then **Idea / Asked for / Changed**. *Easy to see later why something changed.*
- **Update the docs in the same request**, including a "problems we hit and how we fixed them" table.
- **Ask "check, don't touch" first** for performance and cost questions, then decide.
- **Log every prompt in `PROMPTS.md`** (one line: what was asked → what Claude did), in every repo. *Changes alone don't show why they happened or what was only asked about; the log keeps the app maintainable.* Make it a user-level rule (`~/.claude/CLAUDE.md`) so new repos get it too.
- **Write a `HANDOVER.md` before moving tools** (chat → Claude Code): IDs, current state, what's waiting on the owner, parked ideas, and anything that lived only in the old workspace (Tango's test scripts did).
- **Write code for a beginner to read.** Plain code over clever or faster code; one-line comment above every function saying what it is for. *Make it a house rule from the first day; cleaning up later took a whole review (three near-identical job systems in `app.py`, unused endpoints, minified scripts).*
- **Add new lessons here** when something surprising happens.
