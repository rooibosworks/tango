// Tango phone backup (2026-12-24): reads the copies Tango's Home Screen app keeps for
// offline use and puts them in one JSON text: every deck's word list it has saved
// (/api/vocabulary?deck=…) and everything Tango keeps in the phone's storage (decks,
// settings, study progress). Read-only: it changes nothing on the phone or in Azure.
//
// How to use it (see MIGRATION.md section 3):
//   1. iPhone in airplane mode, then open Tango from the Home Screen.
//   2. Mac Safari → Develop → your iPhone → Tango → Console.
//   3. Paste this whole file and press Return. It prints how many words it found, and a
//      button appears at the top of the iPhone's screen.
//   4. On the iPhone, tap the button: the share sheet opens with tango-phone-backup.json.
//      Send it to the Mac with AirDrop (turn Wi-Fi and Bluetooth on first), or save it in Files.
//      (Safari's copy(tangoBackup) didn't reach the Mac's clipboard, so the file goes this way.)

// Collect the saved word lists and the phone's storage into window.tangoBackup.
(async () => {
    const backup = { made: new Date().toISOString(), origin: location.origin, decks: {}, storage: {} };

    // Every saved answer from /api/vocabulary, one per deck (the largest if there are several).
    for (const cacheName of await caches.keys()) {
        const cache = await caches.open(cacheName);
        for (const request of await cache.keys()) {
            const url = new URL(request.url);
            if (url.pathname !== "/api/vocabulary") continue;
            const deck = url.searchParams.get("deck") || "main";
            try {
                const words = await (await cache.match(request)).json();
                const before = backup.decks[deck] || [];
                if (Array.isArray(words) && words.length >= before.length) backup.decks[deck] = words;
            } catch (error) {
                console.log("Couldn't read the saved copy of " + url.search, error);
            }
        }
    }

    // Everything Tango keeps in the phone's storage (deck names, settings, study progress).
    for (let i = 0; i < localStorage.length; i++) {
        const key = localStorage.key(i);
        backup.storage[key] = localStorage.getItem(key);
    }

    window.tangoBackup = JSON.stringify(backup);
    const counts = Object.entries(backup.decks).map(([deck, words]) => deck + ": " + words.length + " words");
    console.log("Found " + (counts.join(", ") || "no saved word lists") + "; " +
        Object.keys(backup.storage).length + " saved items (" + Math.round(window.tangoBackup.length / 1024) +
        " KB). Now tap the button on the iPhone.");

    // A big button on the phone's screen; tapping it shares the backup as a file.
    // (Sharing has to start from a tap on the phone, so it can't run from here by itself.)
    const old = document.getElementById("tango-backup-button");
    if (old) old.remove();
    const button = document.createElement("button");
    button.id = "tango-backup-button";
    button.textContent = "バックアップを共有 / Share backup (" + Math.round(window.tangoBackup.length / 1024) + " KB)";
    button.style.cssText = "position:fixed;top:60px;left:16px;right:16px;z-index:99999;padding:18px;" +
        "font-size:18px;font-weight:700;border:0;border-radius:16px;background:#000;color:#fff";
    button.addEventListener("click", async () => {
        const file = new File([window.tangoBackup], "tango-phone-backup.json", { type: "application/json" });
        if (navigator.canShare && navigator.canShare({ files: [file] })) {
            try {
                await navigator.share({ files: [file], title: "tango-phone-backup.json" });
                console.log("Shared.");
            } catch (error) {
                console.log("Sharing stopped: " + error.name + " " + error.message);
            }
        } else {
            // No file sharing here: open the file instead (then use the share button there).
            location.href = URL.createObjectURL(file);
        }
    });
    document.body.appendChild(button);
})();
