# Prompts

One line for every prompt the owner gave Claude, and what Claude did about it. Newest at the bottom of each day.

Format: `date · what was asked → what Claude did`. Questions count too ("→ explained …"). If nothing changed, say so.

Older history (before 2026-12-09, accounts work) is in `CHANGELOG.md`. The 2026-12-09 lines up to "Push (deck editing)" were written afterwards from a summary of the chat, so they are shortened.

---

## 2026-12-09

- Does the `given_name` claim grab my name or ask for one? Splash idea: "welcome given_name" → explained that it comes from the External ID profile, nothing to type in Tango.
- No name field in 設定; I'll add the claim; update code and Bicep; show mockups → `accounts.py` reads `given_name`; docs updated; showed splash greeting mockups.
- I like C, push; can the user-preferred-language claim set the UI language? → pushed splash greeting C (おはよう/こんにちは/こんばんは + name); explained `xms_pl`.
- Which optional claims fill themselves in? → explained which claims need no manual entry.
- Park the language idea; only `email` and `given_name` → kept just those two claims.
- What do I do about "claims require OpenID Connect scopes"? → told to tick the box, add, and grant admin consent.
- Help with the remaining steps, starting with endpoints → walked through Endpoints and the issuer URL.
- Cloud Shell or Codespace? Bicep not deployed yet → either works; run the setup script, don't deploy the Bicep by hand.
- How do I check the signed-in az account? → gave `az account show`.
- BCP081 warning → harmless, explained.
- `tableRoleAssignments` BadRequest → `cosmos.bicep` moved to API `2024-12-01-preview`; script now fails loudly instead of printing "Deployed."
- Document every issue and the manual External ID tenant steps → wrote the tenant steps and the "problems we hit" table in `bicep/ACCOUNTS-SETUP.md`.
- BCP329 warning, then "Deployed." → harmless; how to check it worked.
- Is the health endpoint public? → explained.
- Health result (accounts true, storage Cosmos DB…) → confirmed everything was set up.
- "This account does not exist" at sign-in → explained the sign-up flow fix.
- Signed in; would a friend who signs up get a whole profile? → explained invite-only mode.
- Make open sign-up the default, with a way to close it later → added `-SignupMode Open/InviteOnly` (open by default).
- Push and document; run the script with `-SignupMode Open` after? → pushed; quick reference added to the guide.
- Save the client ID and issuer URL in Key Vault → script saves and reads them from Key Vault.
- Push first, I'll run the script after → pushed.
- Wait for the app deploy before running the script? → no, order doesn't matter.
- Does the script redeploy Bicep and the app in one? → explained the two separate deploys and documented them.
- So a Bicep redeploy doesn't change the code unless the app is recreated? → yes; added that note.
- Add how to see the Cosmos DB backup status → added to `bicep/ACCOUNTS-SETUP.md`.
- One reading field instead of split boxes; show mockups → showed options.
- Review my design system → reviewed it.
- Use B for the reading field; update docs every time; record idea/asked/changed per push → built reading field B, cleaned up the design system, started `CHANGELOG.md` and the `CLAUDE.md` rules.
- Push; were some texts small on purpose for small phones? → pushed; checked 4 phone sizes, fixed the score ring label.
- Train mode off for new accounts; can the mascot load first?; last change didn't deploy → train picker only for station decks; explained mascot loading; fixed the offline cache showing old versions.
- In typing modes, swiping right shouldn't repeat the answer; show a pop-up when wrong → planned the change.
- No 覚えた button for direct input → your answer decides in typing modes.
- Mascot messages while loading; suggest some → suggested lines.
- Take the suggestion, push → pushed typing-mode changes and loading talk.
- Device-language UI: do I need translations for everything? → explained.
- Hints stay Japanese; everything else in language files; fallback English; push → built `i18n/en.json` + `ja.json` (571 keys); pushed.
- Edit decks and cards in Tango now that it's Cosmos DB → proposed options.
- A / yes / what about the AI example button? → explained.
- Yes I want it → built the deck page (search, filters, edit sheet, AI example, move, delete with undo).
- Push (deck editing) → pushed.
- Is it all Python? Is my code or the tier slow? Check, don't touch → investigated, reported; nothing changed.
- No (don't apply fixes) → nothing changed.
- One request at a time can't be changed? → explained threads.
- How many gunicorn threads? Is there an Azure MCP? → explained; suggested the Azure MCP server.
- The Azure MCP is installed → read-only metrics check: code fast, slowness is start-ups, memory tight on B1.
- What are B2 and P0v3? → explained.
- Search the pricing → found prices (B1 ~$13, B2 ~$26, P0v3 ~$57/month).
- Free tier or B1 now? → B1.
- Which Bicep settings does Free not allow? → corrected myself: none; the limits are CPU minutes and memory.
- So no need to change threads? → explained they still help.
- I don't do other things while waiting for AI anyway? → listed when threads help.
- Do more users use more memory, with a database? → explained: very little.
- Increase threads; note all this as learnings for future apps → `tangoapp/gunicorn.conf.py` (1 worker, 4 threads), `LEARNINGS.md`, skill proposal.
- I didn't change the server size, just threads? → confirmed.
- Push; does the conf file change 1 thread to 4? → pushed (deploy OK); explained how gunicorn reads the file.
- Pictures in hints without cost? (brainstorm) → options: emoji, Wikipedia, stock photos, AI pictures.
- I don't want to keep or maintain pictures → emoji + live Wikipedia lookup, nothing stored.

## 2026-12-11

- Set Tango to the free tier for now → couldn't change it from here; gave the command; drafted doc updates.
- No, cancel → reverted the doc edits; nothing changed.
- Can't change modes after finishing a lesson; mock up ways → showed three options.
- Use my design system → rendered A, B, C in the real app (light, dark, small phone); recommended B; waiting for a pick.
- Make a handover document for Claude Code; log every prompt in a file; make it a standard everywhere → `HANDOVER.md`, this `PROMPTS.md`, `CLAUDE.md` rule, `LEARNINGS.md` note, text for a global rule.
- Push; save the test scripts; make sure Claude Code only needs the handover and nothing is lost → saved scripts, test data, mockups, builders, design copies and the skill in `dev/` (not deployed); `CLAUDE.md` now says to read `HANDOVER.md` first; pushed.

## 2026-12-12

- Read HANDOVER.md and continue → read the handover; nothing half-built; showed the waiting mode-change options (A, B, C) again and asked for a pick.
- Suggest a different mockup; all navigation should go in a straight line; every menu needs a way back to home → checked every screen (only the lesson has no way home; the lesson's × and the results screen's デッキ一覧 skip a step); rendered options D (back + home at the top), E (step trail), F (tab bar always shown) on the real app in `dev/mockups/navprev/`; waiting for a pick.
- D; push → built straight-line navigation (lesson ‹ back to setup + ⌂ Home, results ‹ どう練習する？ + ⌂, もう一度（同じ設定）, back buttons say ホーム); tested JA/EN at two phone sizes; updated README, CHANGELOG, HANDOVER, LEARNINGS and the design system page; pushed.
- How do I make the website act more like a phone app without the App Store? Would Electron help? Can Azure App Service run it? → explained: Tango is already an installable home-screen web app; Electron is for computers only, not iPhone; App Service can't run Electron and doesn't need to; listed small changes that could make it feel more like an app. Nothing changed.
- (Picked no zoom, no bounce, fill behind the clock and home bar.) What other suggestions? Tabs feel stiff: a tap waits, nothing moves, then it jumps → explained why (every tab loads a whole new page from the server, which waits for the server, up to 4 s, before showing a saved copy); suggested fixes (instant tap feedback, page transitions, saved pages first, preloading tabs, Always On, more app-feel ideas); nothing changed yet.
- What happens if we do step 6 (one-page app)? → explained what changes, what stays, the work, the risks, and a lighter middle way; nothing changed.
- Go straight to 6; also buttons that shrink, swipe from the left edge to go back, vibration on answers; push → built the one-page app (`static/nav.js`: Home stays loaded, other pages in kept-alive frames, transitions, preloading, refresh after changes, history), edge swipe with a ‹ bubble, pressed buttons shrink, haptics, no zoom/bounce, full-screen; tests pass in Japanese and English; docs and design system updated; pushed.
- Instead of tapping the tab bar, swipe between the pages? → showed two options on the real app: A swipe the page sideways to the next tab, B slide a finger along the tab bar; recommended B (or both); waiting for a pick. (Deploy of the one-page app finished OK.)
- A; it still takes forever to switch tabs → found why (pages still came from the server first, background loading waited for the server); whole app now kept on the phone (versioned, updates on next open), pages load in the background right away, stale pages update behind; built swiping between the five tabs; tested with a deliberately slow server (tabs 0.1–0.3 s); docs and design system updated; pushed.
- Is Always On really off in my Bicep? → yes: `bicep/flask.bicep` sets `alwaysOn: false` on a B1 plan (which allows it at no extra cost); explained; nothing changed.
- In flask.bicep is it B1 or free tier? → explained: flask.bicep sets no tier; it uses the plan from serviceplan.bicep, which is B1 (Basic); nothing changed.
- In the Bicep is Always On set to false? → confirmed: yes, only in `bicep/flask.bicep` line 60; nothing changed.
- Is there a command that sets Always On temporarily? → yes, `az webapp config set … --always-on true` (stays until setup-accounts.ps1 runs again); added on/off/check commands to `bicep/README.md`.
- Do the changes waiting to push need a Bicep redeploy? (Always On set to true by hand.) If not, push → no redeploy needed (only `bicep/README.md` notes changed); noted the manual Always On in HANDOVER; pushed to main.
- If I delete this chat, does the design system artifact stay? → probably not (deleting a chat deletes its artifacts); offered a backup in the repo.
- Back up the design system into the repo, but check the repo first and change nothing; Claude Code should know the design from the repo → checked the repo (up to date with GitHub, nothing local); saved the artifact's 36 files to `dev/design-system/current/`; added pointer lines in `CLAUDE.md`, `HANDOVER.md`, `dev/README.md`; no existing content changed; pushed.
- Everything is perfect now; record this standard of app design and the steps that made it responsive and fast; tapping ホーム slides the page to the right, which I don't like (I like the other tabs' animation) → ホーム now fades and rises like the other tabs (back buttons and edge swipe still slide); wrote `APP-FEEL.md` (the standard, the ten steps, a checklist, tests) and linked it from CLAUDE.md, README, LEARNINGS, HANDOVER and the design system; tests pass; pushed.
- Push → another session had pushed the design system backup to main meanwhile; merged it, refreshed the backup with today's design system change (version `1797058038-8143`, fingerprints match), pushed to main; deploy checked.
- (Screenshot) A ghost of the previous page flashes when tapping ホーム before Home fades in → cause: the page faded out while Home faded in, so both were see-through; now the page goes at once and Home rises alone; checked mid-animation screenshot and tests; docs updated; pushed.
- Push → pushed to main; deploy checked.
- Can Tango find categories inside a deck (e.g. My vocabulary) automatically, without tagging by hand? Wouldn't AI scanning be slow and use credits? → explained: free automatic groups from what words already have (verbs, adjectives, katakana, shared kanji), or AI once in the background with a fixed category list (about 1–2 min, a few cents), new words labelled when added at no extra AI call; recommended both; nothing changed, offered mockups.
- Does rewriting the code base in Rust have any value? Is it Python now? → explained: backend is Python (Flask), front end is JavaScript; Rust would not help (speed limits are network, memory and the AI, not Python); not worth it; nothing changed.
- Why does the app prompt me for the email login so often? → looked at the sign-in setup (cookie set to 90 days in `bicep/flask.bicep`; no client secret so no refresh token); explained likely causes (Home Screen app has its own sign-in separate from Safari, iPhone clearing its data, the no-secret setup) and how to tell them apart; nothing changed.
- Home Screen app, every few hours → likely the no-client-secret sign-in (no refresh token, so the sign-in lapses with the short-lived token); pointed to the existing client-secret steps in `bicep/ACCOUNTS-SETUP.md` (owner runs `setup-accounts.ps1 -UseClientSecret`); nothing changed.
- In card mode, when I miss a word and wait for the card to go away, let me also swipe it away whenever I like → the answer card now follows a swipe up or down straight away (before, the first touch only stopped the countdown); tap still stops it; tested in カード and 読み modes; README, design system and its backup, dev/README updated; pushed.
- Push → pushed to main (with the earlier logged questions); deploy checked.
- How hard is passkey login, and is there native support? → checked Microsoft's docs: External ID (our sign-in) has passkey support but needs a password account to register and our own registration screen; Tango uses email codes only, so it would be a real project; explained options (wait, build our own passkeys, or fix the secret first); nothing changed.
- I don't want to maintain a client secret → explained: a 10-year secret means one reminder in 2036; other routes are a secret-free managed-identity sign-in (unsure it works with our separate External ID tenant) or Tango keeping its own long login cookie; nothing changed.
- How hard is it to implement passkeys into Tango (our own, not Microsoft's)? → looked at `accounts.py` (identity comes from one place, `current_user()`); explained: medium job, about 1–2 days, one new library, a passkeys table, a long-lasting login cookie, a register button in 設定 and a login button; security-sensitive, needs a real iPhone test; email login stays as the first step and the fallback; nothing changed.
- What about "Tango keeps you signed in itself"? → explained in detail: signed 90-day cookie set whenever Azure recognises you, accepted when Azure forgets; about half a day, no Azure change, no secret to renew; same risk level as Azure's own cookie; does not help if the iPhone wipes the app's data; nothing changed, offered to build it.

## 2026-12-14

- Build the cookie; also review the codebase and make it as simple and human-maintainable as possible (simple over clever, even over speed), with a one-line comment for every important block, for a beginner programmer; this is the standard from now on → built Tango's own 90-day login cookie (`accounts.py`, key made automatically in Blob, ログアウト removes it, no secret to renew); reviewed and simplified the code (`app.py` regrouped into numbered sections with one jobs system for all AI work, three unused endpoints removed, `i18n.py` and `reading.html` rewritten plainly, repeated code merged in `decks-ui.js` and `index.html`); a one-line comment above every function (about 250); new tests `apptest.py` and `logincookietest.py`; all tests pass; new "Simple code first" rule in `CLAUDE.md`; README, ACCOUNTS-SETUP, bicep/README, HANDOVER, LEARNINGS, dev/README updated; committed; pushed with the next request.
- Fix 1 (検索 and 読解 use the GitHub list), go ahead with 2 (delete `tangoapp-preazure/`), leave 3 (split `index.html`) alone, push → 検索 and 読解 now use your own My vocabulary with accounts on (first deck if it was deleted); new test `mywordstest.py`; deleted `tangoapp-preazure/`; HANDOVER, dev/README, CHANGELOG updated; pushed to main.

## 2026-12-18

- How do I add a way to pick the topic of cards to study? The words have English meanings, so can an AI call find the theme, or a local Python library? (planning) → tried a local library (WordNet) on the words in `db.json`: free but gives grammar-style groups, not study topics; recommended the AI labelling each card once from a fixed topic list, new cards labelled when made, plus a テーマ choice on どう練習する？; explained the steps and cost; nothing built, HANDOVER updated.
- Suggest other solutions; I don't want to label the cards → suggested ways that store nothing on cards: the AI picks matching cards at lesson time from a typed topic, a plain meaning/kanji search filter, groups by shared kanji, word-type groups; recommended AI-at-lesson-time with the instant search as first step; nothing built, HANDOVER updated.
- Is there no other way than asking the AI each time? → tried two local, no-AI ways on 1,037 words (WordNet: too noisy; word vectors with spaCy: top few right, then off-topic words, and a big library to add); explained them plus "AI once per topic, remembered" and the no-AI filters; nothing built, HANDOVER updated.
- The real problem: too many words in a deck, they should at least be grouped when studying; is SRS possible now that there is a database? (planning) → checked: the study log already records every answer with its date and syncs between devices, so SRS can be worked out from it with nothing added to cards; explained a simple box system (1, 3, 7, 14, 30, 90 days), a daily 今日の分 lesson with due and new cards, and how it solves the big-deck problem; nothing built, HANDOVER updated.
- Is there no point studying in groups, as long as I cover the whole deck? Getting very different words feels weird; is SRS really the best way? → explained: spacing is the best-supported method; studying new words in groups of similar meaning makes them easier to mix up, while mixed words and context (a story or scene) help; suggested SRS for which cards, plus optional small kanji groups for new words and 読解 from today's words for context; nothing changed.
- Make those (SRS, new words in kanji groups, due counts, new-words setting) but show mockups first; SRS should be the main way, as cards, with the other modes still available → made mockups on the real screens in `dev/mockups/srs/`: どう練習する？ options A (今日の分 panel, other lessons behind a button), B (tabs), C (今日の分 as the first choice in step ②), Home due counts H1 (text) and H2 (badge), the 1日の新しい単語 setting, and a ✦ 新しい tag in the lesson; カード picked by default everywhere; waiting for a pick, nothing built.
- B / H2 / push → built 今日の分 (spaced repetition): どう練習する？ tabs 今日の分 (default, カード by default, other modes allowed) | 自由に練習; schedule worked out from the synced study log (boxes 1–90 days), new words grouped by kanji, ✦ 新しい tag, 設定 → 1日の新しい単語 (study settings merged into one card of rows so 設定 fits), white 「今日 N枚」 badge on Home; small-phone tweaks; new test `srstest.py`, older tests updated; design system page, its backup and all docs updated; pushed to main.

## 2026-12-24

- Planning: move Tango from Azure to my own workstation (Incus runs it, Cloudflare Access email code for sign-in, cloudflared tunnel to reach it from outside; Bicep becomes Terraform); what would need to change? → went through the code's Azure ties (sign-in headers, Cosmos + Blob, Key Vault, Azure OpenAI with managed identity, GitHub Actions deploy) and Cloudflare's Access docs; explained what replaces each piece, the code changes, the Terraform parts, moving the data, risks and open questions; nothing built, HANDOVER updated.
- My Azure credits ran out; the data is in Cosmos and much is tied to that tenant; how do I move to another tenant, or is moving local better? → explained: either way the data must be copied out and people matched by email; recommended going local; wrote `dev/scripts/export_azure.py` (gives you read access, copies the Cosmos tables and Blob files into Tango's file-storage layout), tested offline with fake Azure data; dev/README, HANDOVER and bicep/README updated.
- What limits will I have troubleshooting and building with Claude once Tango runs locally? I don't want an Azure OpenAI key (it uses managed identity now); weigh the pros and cons with me → explained what stays the same and what gets harder (deploy check, logs, Terraform, outages) and ways around it (deploy status reported to GitHub, Remote Control or Claude Code on the workstation, the Cloudflare connector); weighed the AI options (Workers AI only, Azure Arc managed identity, a local model, another provider's key); recommended Workers AI only after a quality test of reading passages; nothing built.
- Tell me about the container setup; will it have a database like SQLite; can it back up to GitHub daily; check how big Cosmos is now; is even 1 MB a day far below GitHub's limits? → explained the Incus container (Tango, cloudflared, an updater and a daily backup inside; data on its own volume), recommended SQLite (one file, built into Python), a daily backup as text to a separate private repo (this repo is public); couldn't open Cosmos from here (no Azure access), estimated from the repo instead: about 0.5 MB of words, at most about 1 MB of study log per person, so 1–2 MB in all; explained GitHub's limits; HANDOVER updated; nothing built.
- What about backing up the volume to an rclone share, e.g. my mega.nz account mounted in the container? (planning) → explained: possible (FUSE in the container, or mounted on the host and passed in), but recommended plain `rclone copy` on a daily timer instead of a mount (mounts can hang), of a safe SQLite copy (`.backup`), dated, keep 30 days; MEGA's rclone login is the account password, so use a separate MEGA account and run the backup on the host, not in the internet-facing container; compared with the private GitHub backup (can do both); HANDOVER updated; nothing built.
- Just remove the reading passage feature (I don't use it); instead, can Tango scrape note.com for a daily article, or use a public Japanese news site with a free API? → checked what 読解 touches (its page, three endpoints, the tab bar and swiping order, the offline list, tests, docs) and the sources: note.com (no public read API, articles are the writers' own, scraping not advised; per-writer RSS is fine), NHK (official RSS: headlines and a short summary, tap to read on NHK), Wikipedia (free API, CC BY-SA text that can be shown in full), Aozora Bunko (public-domain stories on GitHub); removing 読解 also takes away Tango's last real need for Azure OpenAI; asked whether to drop the tab (four tabs) or reuse it for the daily article, with mockups first; nothing built yet.
- If I ran Claude desktop in a Windows 11 ARM VM, could Claude check Azure statistics like the Cosmos DB size, since there is an Azure MCP that only works on Windows? → explained: Claude can check Azure from any computer where you're signed in to Azure (Azure CLI); the Azure MCP server isn't Windows-only; no VM needed (Remote Control from your own computer, or Claude Code there); gave the two commands to read the Cosmos and Blob sizes yourself; nothing changed.
- NHK headlines; keep the tab then → made mockups on the real 読解 screen in `dev/mockups/news/` (sample headlines, light and dark): A a list of headlines with category chips and a 「あなたの単語」 badge, tap for the summary in a sheet with tap-a-word (reading, meaning, ＋追加) and NHKで続きを読む; B one story at a time as a card, swipe for the next; the tab shown as ニュース; waiting for a pick, nothing removed or built yet.
- List of headlines, call it ニュース, let's do A, but keep it as planning for now; I still need to migrate off Azure first → recorded the pick (A, tab named ニュース) in HANDOVER as the next feature after the move; nothing built.
- What's the cheapest domain I can buy for my test-lab projects (not numbers only; the ending matters less; I want a brand I like, for several GitHub projects)? → explained: buy it at Cloudflare (sold at cost, same price every renewal, and the tunnel needs the domain on Cloudflare anyway); .com/.dev/.app are about $10–12 a year; the very cheap endings are spam-flagged or cheap only the first year; suggested names built on komorebi (the GitHub name); tried a live availability check through the Cloudflare connector but it lacks Registrar permission; nothing bought or changed.
- How do I find a domain that costs the same every year? → explained: at Cloudflare every domain renews at the price you paid (they charge what the registry charges, no first-year deals), so look at the renewal price on domains.cloudflare.com, avoid names marked premium, and paying several years ahead locks the price against registry increases; nothing changed.
- Help me plan the migration, starting from the infra: Incus and Terraform, code and notes kept in the repo, cloudflared in the Incus container, one `irm` script from the repo that configures everything (container starts again after the Mac reboots, the Mac stays awake while Incus runs), and a separate `irm` script that turns off sleep and Power Nap but allows display sleep → wrote `MIGRATION.md`: the layout (Colima VM with Incus on the Mac, container with Tango, cloudflared, updater and backup, data volume), decisions and accounts to prepare (FileVault blocks starting after a reboot), getting the data out of Azure, the code changes, what each script does, what Terraform creates, moving day, cleanup and risks; checked Colima's Incus support and the Mac power settings on Apple silicon; nothing built.
- It's a 2020 iMac; FileVault is on, make the script check for it and turn it off → updated `MIGRATION.md`: the 2020 iMac is Intel with the T2 chip (Colima and the power settings work, start-after-power-cut too), script 2 checks FileVault, asks for `yes`, turns it off, turns on automatic login (or opens the right Settings page), explains the security trade-off and has `-Undo`; nothing built.
- The iMac only has 8 GB of memory → explained it's enough (Tango uses about 100–200 MB; the VM gets 2 GB, macOS keeps the rest); noted it in `MIGRATION.md`.
- Is there anything else I need to consider? → added section 11 to `MIGRATION.md`: Intel iMac support ending (macOS Tahoe is the last; Homebrew drops Intel Macs in 2027, so the script downloads tools from their official releases), planning a future Linux host, down alerts, automatic updates, a UPS, screen lock with automatic login, GitHub two-step login, dropping the no-accounts mode, electricity, Cloudflare free-plan notes, a way back to Azure, expecting fixes on the first run; nothing built.
- Can't Homebrew be used, even after updating to Tahoe? Will it still get old packages after support ends? I don't need new versions; just note the support drop as something to work on → explained: the cut-off is about the Intel chip, not the macOS version; old packages still install until September 2027, then brew itself stops running on Intel Macs (installed tools keep working); switched the plan back to Homebrew, noted the issue in `MIGRATION.md` and HANDOVER as a to-do before September 2027; nothing built.
- Push the export script and plans → added a change log entry and pushed to main (6713fab); the deploy it started (bicep/README.md isn't covered by the docs-only rule) failed at signing in to Azure: the GitHub sign-in no longer matches what Azure expects; the live app wasn't changed; noted in HANDOVER.
- Push → pushed the remaining notes (HANDOVER, PROMPTS, CHANGELOG) to main; only .md files, so no deploy.
- Make the scripts → built `mac/setup-mac.ps1`, `mac/mac-power.ps1` and `terraform/` (Incus volume and container with updater, backup and alert ping; Cloudflare tunnel, address and email-code sign-in); checked with PowerShell and stand-in Mac commands, shellcheck, fake git repos, `terraform fmt` and `terraform validate` (allowed registry.terraform.io for it); not yet run on a Mac; Tango's own code changes still to do; docs updated.
- Can the script turn on the Mac's built-in VNC server? → explained: yes, mostly (Screen Sharing via launchctl, then check port 5900, and open Settings → Sharing if macOS refuses); safe at home on the local network, never by opening port 5900 on the router; nothing changed.
- Add Screen Sharing to the power script and push; what does "loads your Azure export" mean? Rename the scripts to say what they do; will they run from irm? → explained the import and irm (options need the downloaded copy); added Screen Sharing (launchctl, check port 5900, Settings fallback, off with -Undo; tested with stand-ins); renamed to `mac/1-prepare-mac.ps1` and `mac/2-install-tango.ps1` (numbers give the order) everywhere; pushed to main.
- Push; what about Cloudflare, don't I need to make keys or an API token? → explained what to make before running the scripts (domain, Zero Trust with a team name, account ID, two Cloudflare API tokens, optional alert ping, GitHub backup repo and token); made the checklist in `MIGRATION.md` say so; pushed (docs only).
- Explain the healthchecks.io ping address → explained: a check there gives a secret web address; the container opens it every 5 minutes (or its /fail version when Tango is down); no visit within the set time = an email; how to set it up (5 min period, 10 min grace); nothing changed.
- Add the alert ping as a note and keep it skippable; start on the Tango code changes → explained healthchecks.io in `mac/README.md` and marked the question optional; Tango now signs people in with Cloudflare Access (token checked, accounts found by email so Azure data is kept) and keeps everything in SQLite (`tango.db`, loads the Azure export once); removed Azure sign-in, the 90-day cookie, Cosmos/Blob code and the Azure deploy workflow; an expired Cloudflare session reopens the sign-in; new test `cloudflaretest.py` (42 checks) plus the old tests; 読解 removal and the splash name still to do; docs updated.
- Push → added a change log entry and pushed the Cloudflare + SQLite changes to main; no deploy workflow any more, so Azure is unchanged.
- Make sure there's a branch (or a tango-azure repo) with the setup, code and everything from before the migration → made the `tango-azure` branch at 94b683b, the last commit before the code changed for the Mac (the app code is the same as what Azure runs); a branch rather than a new repo, since it keeps the full history in one place; noted in CLAUDE.md, HANDOVER, MIGRATION and README.
