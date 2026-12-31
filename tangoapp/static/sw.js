// Tango offline mode and speed.
//
// The whole app (pages, styles, scripts, icons) is kept on the phone as one set, made
// for one version of the app. Pages open straight from that set, so a tab never waits
// for the server. Your words and progress still come from the server (deck lists are
// network first, with the saved copy used when offline or very slow).
//
// Updates: the server puts a build number into this file (app.py), so each deploy is a
// new service worker. It downloads the new set in the background; the new version is
// used the next time the app opens (or when it comes back after a while, see nav.js).
const BUILD = "__TANGO_BUILD__";
const CACHE = "tango-app-" + BUILD;
const RUNTIME = "tango-runtime-v1";   // deck pages, other saved pages and deck word lists
const CDN = "tango-cdn-v1";           // fonts and the two CDN scripts
const REMINDER = "tango-reminder-v1"; // the coming days' numbers for the daily reminder (reminder.js)
const PAGES = ["/", "/stats", "/news", "/vocabulary-search", "/add-vocabulary", "/settings", "/mascot", "/recent"];
const FILES = [
    "/static/nav.js",
    "/static/i18n.js",
    "/static/mascot.js",
    "/static/settings.js",
    "/static/sound.js",
    "/static/lines.js",
    "/static/tango.css",
    "/static/cozy.css",
    "/static/sizes.css",
    "/static/ai-wait.js",
    "/static/cheer.js",
    "/static/guide.js",
    "/static/study-log.js",
    "/static/reminder.js",
    "/static/accounts.js",
    "/static/decks-ui.js",
    "/static/deck-page.js",
    "/static/recent.js",
    "/static/manifest.json",
    "/static/icons/icon-192.png",
    "/static/icons/apple-touch-icon.png",
    "/favicon.ico"
];
const NETWORK_TIMEOUT_MS = 4000;
// The JavaScript on these pages reads the address itself, so one saved copy serves them all.
const SAME_PAGE_ANY_QUERY = new Set(["/", "/add-vocabulary", "/stats", "/settings", "/mascot", "/news"]);
// Never answered from the saved set: sign-in and sign-out.
const ALWAYS_NETWORK = /^\/(cdn-cgi|login|logout|not-invited|sw\.js)/;

async function fetchFresh(url) {
    const response = await fetch(new Request(url, { cache: "reload", credentials: "same-origin" }));
    // A redirect means "not signed in": never save the sign-in page in place of the app.
    if (!response.ok || response.redirected) throw new Error(`precache ${url} ${response.status}`);
    return response;
}

self.addEventListener("install", event => {
    // All or nothing: if any part fails, the version on the phone stays as it was.
    event.waitUntil(caches.open(CACHE).then(async cache => {
        const responses = await Promise.all([...PAGES, ...FILES].map(url => fetchFresh(url).then(response => [url, response])));
        await Promise.all(responses.map(([url, response]) => cache.put(url, response)));
    }));
});

self.addEventListener("activate", event => {
    event.waitUntil(
        caches.keys()
            .then(keys => Promise.all(keys.filter(key => key.startsWith("tango-") && ![CACHE, RUNTIME, CDN, REMINDER].includes(key)).map(key => caches.delete(key))))
            .then(() => caches.open(RUNTIME))
            // Saved pages belong to a version: drop them, keep the deck word lists.
            .then(cache => cache.keys().then(requests => Promise.all(requests
                .filter(request => !new URL(request.url).pathname.startsWith("/api/"))
                .map(request => cache.delete(request)))))
            .then(() => self.clients.claim())
    );
});

// nav.js asks a waiting new version to take over when it is safe to reload.
self.addEventListener("message", event => {
    if (event.data && event.data.type === "skipWaiting") self.skipWaiting();
});

function timeout(ms) {
    return new Promise((_, reject) => setTimeout(() => reject(new Error("timeout")), ms));
}

function pageKey(url) {
    if (url.pathname.startsWith("/deck/")) return "/deck/";          // the same page for every deck
    if (SAME_PAGE_ANY_QUERY.has(url.pathname)) return url.pathname;
    return url.pathname + url.search;
}

async function fromSet(key) {
    const cache = await caches.open(CACHE);
    return cache.match(key);
}

// Pages and app files: the saved set first; anything not in it comes from the network
// and is saved for next time (and for offline).
async function appFile(request, event) {
    const url = new URL(request.url);
    const key = pageKey(url);
    const saved = await fromSet(key) || await caches.open(RUNTIME).then(cache => cache.match(key));
    const download = fetch(request).then(async response => {
        if (response && response.ok && !response.redirected && response.type === "basic" && !(await fromSet(key))) {
            const cache = await caches.open(RUNTIME);
            await cache.put(key, response.clone());
        }
        return response;
    });
    if (saved) {
        // Runtime copies (a deck page, a search) are refreshed quietly for next time.
        if (!(await fromSet(key))) event.waitUntil(download.catch(() => null));
        return saved;
    }
    try {
        return await download;
    } catch (error) {
        if (request.mode === "navigate") {
            const home = await fromSet("/");
            if (home) return home;
        }
        throw error;
    }
}

async function networkFirst(request, event) {
    const cache = await caches.open(RUNTIME);
    // Start the download and always let it finish: if it is slower than the timeout
    // (for example while the server wakes up), the saved copy is shown now and the
    // fresh one is saved for the next visit.
    const download = fetch(request).then(response => {
        if (response && response.ok && !response.redirected) {
            return cache.put(request, response.clone()).then(() => response, () => response);
        }
        return response;
    });
    if (event) event.waitUntil(download.catch(() => null));
    try {
        return await Promise.race([download, timeout(NETWORK_TIMEOUT_MS)]);
    } catch (error) {
        const cached = await cache.match(request);
        if (cached) return cached;
        return download;
    }
}

async function cacheFirst(request) {
    const cache = await caches.open(CDN);
    const cached = await cache.match(request);
    if (cached) return cached;
    const response = await fetch(request);
    if (response && (response.ok || response.type === "opaque")) {
        cache.put(request, response.clone());
    }
    return response;
}

self.addEventListener("fetch", event => {
    const request = event.request;
    if (request.method !== "GET") return;
    const url = new URL(request.url);

    if (url.origin === self.location.origin) {
        if (ALWAYS_NETWORK.test(url.pathname)) return;
        if (url.pathname === "/api/vocabulary" || url.pathname === "/api/recent") { event.respondWith(networkFirst(request, event)); return; }
        if (url.pathname.startsWith("/api/")) return;
        event.respondWith(appFile(request, event));
        return;
    }

    if (url.hostname === "fonts.googleapis.com" ||
        url.hostname === "fonts.gstatic.com" ||
        url.hostname === "cdn.jsdelivr.net") {
        event.respondWith(cacheFirst(request));
    }
});

// ---------- The daily reminder ----------
// Today as "2026-12-30", like the days in the saved plan.
function todayName() {
    const now = new Date();
    return `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;
}

// The server sent the reminder: show it with today's number, and put the number on the icon.
async function showReminder() {
    const cache = await caches.open(REMINDER);
    const saved = await cache.match("/reminder-plan");
    const plan = saved ? await saved.json() : { title: "Tango", body: "", counts: {}, texts: {} };
    const today = todayName();
    const count = plan.counts[today] || 0;
    if (count && self.navigator.setAppBadge) await self.navigator.setAppBadge(count).catch(() => {});
    await self.registration.showNotification(plan.title, {
        body: plan.texts[today] || plan.body, icon: "/static/icons/icon-192.png", tag: "tango-reminder"   // tag: a new one replaces yesterday's
    });
}
self.addEventListener("push", event => event.waitUntil(showReminder()));

// The reminder was tapped: go to Tango if it is open, else open it.
async function openTango() {
    const open = await self.clients.matchAll({ type: "window", includeUncontrolled: true });
    const home = open.find(client => client.frameType === "top-level");
    if (home) return home.focus();
    return self.clients.openWindow("/");
}
self.addEventListener("notificationclick", event => {
    event.notification.close();
    event.waitUntil(openTango());
});
