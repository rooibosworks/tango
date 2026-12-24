// Tango phone backup (2026-12-24): reads the copies Tango's Home Screen app keeps for
// offline use and puts them in one JSON text: every deck's word list it has saved
// (/api/vocabulary?deck=…) and everything Tango keeps in the phone's storage (decks,
// settings, study progress). Read-only: it changes nothing on the phone or in Azure.
//
// How to use it (see MIGRATION.md section 3):
//   1. iPhone in airplane mode, then open Tango from the Home Screen.
//   2. Mac Safari → Develop → your iPhone → Tango → Console.
//   3. Paste this whole file and press Return. It prints how many words it found.
//   4. Then type   copy(tangoBackup)   and press Return: the backup is on the Mac's clipboard.
//   5. In Terminal:   pbpaste > ~/tango-phone-backup.json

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
        Object.keys(backup.storage).length + " saved items. Now type: copy(tangoBackup)");
})();
