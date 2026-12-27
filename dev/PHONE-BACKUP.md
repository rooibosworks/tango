# Getting Tango's data off the iPhone (Safari Web Inspector)

Use this when the server can't give the data back (on 2026-12-24 the Azure
subscription was cancelled and the database could no longer be read). Tango's
Home Screen app keeps its own copies for offline use, and a Mac can read them.

**What the phone has:** every deck's word list it has opened (the full cards:
word, reading, meaning, example, translation), the deck names and colours, the
study log (every answer) and the settings. It's read-only: nothing is changed.

**What it worked for (2026-12-25):** My vocabulary 1,073 words (85 more than the
newest copy in the repo), Common 750, School 287, 駅名 216, 316 answers.

## Once: switch it on

1. **iPhone:** 設定 → アプリ → Safari → 詳細 → **Webインスペクタ** on.
2. **Mac:** Safari → 設定 → 詳細 → tick **Web デベロッパ用の機能を表示**. A **開発** menu appears.
3. Connect the iPhone to the Mac with a **data** cable (some only charge), unlock it and tap
   **このコンピュータを信頼**. Check it shows in Finder.

Any Mac works; it doesn't need a copy of Tango.

## Each time: make the backup

1. **iPhone:** airplane mode on (so Tango uses its saved copies), then open Tango from the Home Screen.
2. **Mac:** Safari → **開発** → your iPhone → **Tango** → **Console**.
3. **Mac Terminal:** put the snippet on the clipboard:
   ```
   curl -fsSL https://raw.githubusercontent.com/rooibosworks/tango/main/dev/scripts/phone-backup.js | pbcopy
   ```
4. **Console:** ⌘V, then Return. It prints `Found … main: N words … (N KB). Now tap the button on the iPhone.`
   If it says "Now type: copy(tangoBackup)", GitHub served an old copy for a few minutes:
   use the address with the commit ID in it, from `git log`.
5. **iPhone:** turn Wi-Fi and Bluetooth on (airplane mode can stay on), tap the black
   **バックアップを共有 / Share backup** button at the top → **AirDrop** → the Mac.
   The file lands in **Downloads** as `tango-phone-backup.json` (about 0.7 MB for 2,300 words).

**Keep the file private:** it has the email address and every word. Never put it in this repo
(it's public).

## Load it into Tango on the Mac

```
pwsh ~/.tango/setup/mac/2-install-tango.ps1 -Import ~/Downloads/tango-phone-backup.json
```

It runs `dev/scripts/phone_backup_to_export.py` first, which turns the file into the same
folder `export_azure.py` makes (`tango-export-phone-<date>/`: tables.json and blobs/). The
account keeps its old ID, so the phone carries on as the same account. Only the owner's own
account is in a phone backup. Test: `dev/scripts/phonebackuptest.py`.

## What didn't work (so you don't try it again)

- **The console's `copy(tangoBackup)`** didn't put the backup on the Mac's clipboard. Each
  `pbpaste` gave whatever was copied last (the Terminal command, or the words `copy(tangoBackup)`).
  That's why the snippet shares a file from the phone instead.
- **The deck page's ⋯ → export** asks the server, so it gives a 403 when the server is down.
- Copying commands from the chat while something waits on the clipboard: it replaces the clipboard.
