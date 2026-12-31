// Tango navigation: makes the app feel like one phone app.
//
// Home (/) is the "shell": it is loaded once and never reloads while you use the app.
// Every other page (記録, 読解, 検索, 追加, 設定, マスコット, a deck's word list) opens in
// a frame on top of Home and stays loaded in the background, so going back to it is
// instant and keeps where you were. The tab bar belongs to Home and never moves.
//
// This one file runs on every page, in one of three modes:
//   shell - Home, opened directly: owns the tab bar, the frames and the animations
//   frame - a page shown inside Home: hides its own tab bar, sends link taps to Home
//   page  - any other page opened directly (e.g. a bookmark of /stats): works as a
//           normal web page, links load normally
//
// Also, on every page: no pinch or double-tap zoom, buttons that shrink while pressed
// (CSS in tango.css), and, in the installed app, a swipe from the left edge to go back
// one step (the same place the ‹ button goes).
(function () {
    "use strict";

    const html = document.documentElement;

    // ----- Which mode -----
    let host = null;
    try {
        if (window.parent !== window && window.parent.TangoNav && window.parent.TangoNav.isShell) host = window.parent.TangoNav;
    } catch (error) { host = null; }
    const mode = host ? "frame" : (window.top === window && location.pathname === "/" ? "shell" : "page");
    html.classList.add("nav-mode-" + mode);

    // ----- Pages and how they relate -----
    // slot: one frame per kind of page. parent: where "back" goes. tab: which tab lights up.
    function slotOf(url) {
        const path = url.pathname.replace(/\/+$/, "") || "/";
        if (path === "/") return "home";
        if (path === "/stats") return "stats";
        if (path === "/news") return "news";
        if (path === "/vocabulary-search") return "search";
        if (path === "/add-vocabulary") return "add";
        if (path === "/settings") return "settings";
        if (path === "/mascot") return "mascot";
        if (path === "/recent") return "recent";
        if (path.startsWith("/deck/")) return "deck";
        return null;   // login, logout and anything else: a normal full page load
    }
    const PARENT = { settings: "home", deck: "home", recent: "home", mascot: "settings", stats: "home", news: "home", search: "home", add: "home" };
    const DEPTH = { home: 0, stats: 0, news: 0, search: 0, add: 0, settings: 1, deck: 1, recent: 1, mascot: 2 };
    const TAB = { home: "/", deck: "/", recent: "/", stats: "/stats", news: "/news", search: "/vocabulary-search", add: "/add-vocabulary", settings: "/settings", mascot: "/settings" };
    const ROOT = { home: "/", stats: "/stats", news: "/news", search: "/vocabulary-search", add: "/add-vocabulary", settings: "/settings", mascot: "/mascot", recent: "/recent" };

    // Saved data each page shows: when it changes elsewhere, the page is loaded again
    // the next time it is shown (so 記録 is up to date after a lesson).
    const LOG = "tango-study-log-v1", SETTINGS = "tango-settings-v1", MASCOT = "tango-mascot-v1";
    const WATCHES = { stats: [LOG, SETTINGS, MASCOT], settings: [SETTINGS, MASCOT], mascot: [SETTINGS, MASCOT], deck: [LOG] };
    // Pages that show words or decks: loaded again after words or decks change.
    const SHOWS_WORDS = new Set(["deck", "add", "news", "recent"]);

    // Does this request change words or decks? (Then pages that list them must reload.)
    function changesWords(method, path) {
        if (method === "GET" || method === "HEAD") return false;
        if (path === "/api/vocabulary/save") return true;
        return path.startsWith("/api/decks") && !path.endsWith("/import/preview");
    }

    const reduceMotion = () => window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const standalone = () => window.navigator.standalone === true ||
        window.matchMedia("(display-mode: standalone)").matches ||
        localStorage.getItem("tango-edge-swipe") === "1";   // tests turn the swipe on in a normal browser

    // ----- On every page: no zoom -----
    // Double-tap zoom is off through touch-action in tango.css; this stops pinching.
    ["gesturestart", "gesturechange"].forEach(type => document.addEventListener(type, event => event.preventDefault(), { passive: false }));
    document.addEventListener("touchmove", event => { if (event.touches.length > 1) event.preventDefault(); }, { passive: false });
    // iPhone only shows the :active (pressed) style when the page listens for touches.
    document.addEventListener("touchstart", () => {}, { passive: true });

    // ----- Sideways swipes -----
    // On the five main pages (記録 · 読解 · ホーム · 検索 · 追加) a sideways swipe moves to the
    // next or previous tab, following the finger. Everywhere else, in the installed app, a
    // swipe from the left edge goes back one step (the same place as ‹).
    const EDGE = 24, GO = 80;
    // Should a sideways swipe starting here be left alone? (Text boxes, menus, rows that scroll sideways.)
    function swipeBlocked(target) {
        if (!target || !target.closest) return false;
        if (target.closest("input, textarea, select, [contenteditable], [data-no-tab-swipe], .tg-sheet, .tg-dialog, dialog")) return true;
        if (document.querySelector(".tg-backdrop.is-open, dialog[open]")) return true;
        for (let el = target; el && el !== document.body; el = el.parentElement) {
            if (el.scrollWidth > el.clientWidth + 2 && /(auto|scroll)/.test(getComputedStyle(el).overflowX)) return true;
        }
        return false;
    }
    // api: tabs(target) → may this touch switch tabs; tabMove(dx); tabEnd(dx, fast, cancelled);
    //      edgeMove(dx, y, show); edgeEnd(go)
    function gestures(api) {
        let g = null;
        document.addEventListener("touchstart", event => {
            g = null;
            if (event.touches.length !== 1) return;
            const touch = event.touches[0];
            const atEdge = touch.clientX <= EDGE;
            // In Safari (not the installed app) a swipe from the very edge is Safari's own back.
            if (atEdge && !standalone()) return;
            const kind = api.tabs(event.target) ? "tabs" : (atEdge ? "edge" : null);
            if (!kind) return;
            g = { x: touch.clientX, y: touch.clientY, t: Date.now(), kind, active: false, dx: 0 };
        }, { passive: true });
        document.addEventListener("touchmove", event => {
            if (!g) return;
            const touch = event.touches[0];
            const dx = touch.clientX - g.x, dy = touch.clientY - g.y;
            if (!g.active) {
                if (Math.abs(dy) > 12 && Math.abs(dy) >= Math.abs(dx)) { g = null; return; }
                if (Math.abs(dx) < 12 || Math.abs(dx) < Math.abs(dy) * 1.5) return;
                if (g.kind === "edge" && dx < 0) { g = null; return; }
                g.active = true;
                g.x += dx > 0 ? 12 : -12;   // start from here, so the page doesn't jump
            }
            event.preventDefault();
            g.dx = touch.clientX - g.x;
            if (g.kind === "tabs") api.tabMove(g.dx); else api.edgeMove(g.dx, touch.clientY, true);
        }, { passive: false });
        const end = event => {
            if (!g) return;
            const done = g; g = null;
            if (!done.active) return;
            const fast = Math.abs(done.dx) > 40 && Date.now() - done.t < 300;
            const cancelled = event.type === "touchcancel";
            if (done.kind === "tabs") api.tabEnd(done.dx, fast, cancelled);
            else api.edgeEnd(!cancelled && (done.dx > GO || fast));
        };
        document.addEventListener("touchend", end, { passive: true });
        document.addEventListener("touchcancel", end, { passive: true });
    }

    // The ‹ bubble that follows the finger.
    let edgeEl = null;
    // Show the ‹ bubble that follows the finger during a swipe back from the left edge.
    function edgeIndicator(dx, y, show) {
        if (!edgeEl) {
            edgeEl = document.createElement("div");
            edgeEl.className = "nav-edge";
            edgeEl.setAttribute("aria-hidden", "true");
            edgeEl.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"><path d="M15 6l-6 6 6 6"/></svg>';
            document.body.appendChild(edgeEl);
        }
        const p = Math.max(0, Math.min(1, dx / GO));
        edgeEl.style.top = `${y - 22}px`;
        edgeEl.style.transform = `translateX(${-44 + p * 56}px) scale(${0.7 + p * 0.3})`;
        edgeEl.style.opacity = show ? String(0.35 + p * 0.65) : "0";
        edgeEl.classList.toggle("is-ready", p >= 1);
    }

    // The back link a page shows (‹ ホーム, ‹ 設定 …), if any.
    function backLinkIn(doc) {
        const link = doc.querySelector("[data-nav-back], .back-link, .deck-back");
        return link && link.getClientRects().length ? link : null;
    }

    // ===================================================================
    if (mode === "frame") {
        window.TangoNav = {
            isShell: false,
            framed: true,
            go(href, options) { host.go(href, options); },
            back() { host.back(); }
        };
        // Taps on links go to Home's navigation instead of loading inside the frame.
        document.addEventListener("click", event => {
            if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey) return;
            const link = event.target.closest && event.target.closest("a[href]");
            if (!link || link.target || link.hasAttribute("download")) return;
            const url = new URL(link.href, location.href);
            if (url.origin !== location.origin || (url.pathname === location.pathname && url.hash)) return;
            event.preventDefault();
            const isBack = link.matches("[data-nav-back], .back-link, .deck-back");
            host.go(url.href, isBack ? { dir: "back" } : {});
        });
        gestures({
            tabs: target => host.tabsAllowed() && !swipeBlocked(target),
            tabMove: dx => host.tabMove(dx),
            tabEnd: (dx, fast, cancelled) => host.tabEnd(dx, fast, cancelled),
            edgeMove: (dx, y, show) => host.edgeIndicator(dx, y, show),
            edgeEnd: go => { host.edgeIndicator(0, 0, false); if (go) host.back(); }
        });
        return;
    }

    if (mode === "page") {
        window.TangoNav = {
            isShell: false,
            go(href) { location.href = href; },
            back() {
                const link = backLinkIn(document);
                location.href = link ? link.href : "/";
            }
        };
        document.addEventListener("DOMContentLoaded", () => {
            gestures({
                tabs: () => false,
                edgeMove: edgeIndicator,
                edgeEnd: go => { edgeIndicator(0, 0, false); if (go) window.TangoNav.back(); }
            });
        });
        return;
    }

    // ===================================================================
    // Shell (Home)
    const frames = new Map();     // slot -> { slot, el, url, stale, used, ready }
    let current = "home";
    let stack = null;
    let busy = Promise.resolve();
    let navId = 0;
    let homeTitle = document.title;
    let homeDirty = { words: false, saved: false };
    const MAX_FRAMES = 6;
    const DURATION = 260;

    // Home tells the router what to do when it comes back into view (see index.html).
    let homeHooks = { show() {}, root() {}, back() { return false; }, canGoBack() { return false; }, atRoot() { return true; } };

    // Light up this page in the main menu (設定 is only in the menu of a laptop or iPad).
    function setTab(slot) {
        const tab = TAB[slot] || null;
        document.querySelectorAll(".tg-tabbar .tg-tab").forEach(link => {
            const on = tab !== null && new URL(link.href).pathname === tab;
            if (on) link.setAttribute("aria-current", "page"); else link.removeAttribute("aria-current");
        });
    }

    // Everything on Home except the frames, the tab bar and pop-ups (to hide or slide it).
    function homeParts() {
        return Array.from(document.body.children).filter(el =>
            el !== stack && !el.classList.contains("tg-tabbar") && !el.classList.contains("nav-edge") &&
            !/^(SCRIPT|STYLE|TEMPLATE)$/.test(el.tagName) && !el.classList.contains("cheer"));
    }
    // Make Home untouchable (inert) while a page is open on top of it, or usable again.
    function setHomeInert(on) {
        homeParts().forEach(el => { if (on) el.setAttribute("inert", ""); else el.removeAttribute("inert"); });
    }

    // The strip behind the phone's clock: the bar's colour when a bar is at the top, else the page's.
    function paintClockStrip() {
        const splash = document.getElementById("splash");
        const homeBar = document.getElementById("page-header");
        const pageOpen = stack && stack.classList.contains("is-open");
        // The splash has the bar's colour too.
        const barOnTop = splash || (pageOpen || (homeBar && homeBar.getClientRects().length > 0));
        const colours = getComputedStyle(document.documentElement);
        const colour = colours.getPropertyValue(barOnTop ? "--brand-fill" : "--bg").trim();
        document.querySelectorAll('meta[name="theme-color"]').forEach(meta => { if (meta.content !== colour) meta.content = colour; });
    }
    // Paint it again whenever Home changes screen, a page opens or closes, or the splash leaves.
    function watchClockStrip() {
        const observer = new MutationObserver(paintClockStrip);
        observer.observe(document.body, { childList: true, attributes: true, attributeFilter: ["class", "data-screen"] });
        observer.observe(stack, { attributes: true, attributeFilter: ["class"] });
        const homeBar = document.getElementById("page-header");
        if (homeBar) observer.observe(homeBar, { attributes: true, attributeFilter: ["class"] });
        paintClockStrip();
    }

    // Measure the real safe areas (around the notch and home bar) in pixels.
    function safeAreas() {
        const probe = document.createElement("div");
        probe.style.cssText = "position:fixed;visibility:hidden;pointer-events:none;padding:env(safe-area-inset-top,0px) env(safe-area-inset-right,0px) env(safe-area-inset-bottom,0px) env(safe-area-inset-left,0px)";
        document.body.appendChild(probe);
        const style = getComputedStyle(probe);
        const values = { "--sat": style.paddingTop, "--sar": style.paddingRight, "--sab": style.paddingBottom, "--sal": style.paddingLeft };
        probe.remove();
        return values;
    }
    // Give a page in a frame the safe-area sizes; inside a frame the browser reports 0.
    function passSafeAreas(entry) {
        try {
            const values = safeAreas();
            Object.keys(values).forEach(key => entry.el.contentDocument.documentElement.style.setProperty(key, values[key]));
        } catch (error) {}
    }

    // "/add-vocabulary?source=jisho": the address without the site name.
    function pathOf(url) { return url.pathname + url.search; }

    // Words or decks changed (saved a word, edited a card, renamed a deck…).
    function wordsChanged(source) {
        frames.forEach(entry => { if (entry !== source && SHOWS_WORDS.has(entry.slot)) entry.stale = true; });
        if (source !== "home") homeDirty.words = true;
    }

    // Watch a page's fetch calls: saving words or decks marks the other pages as out of date.
    function watchFetch(win, source) {
        const raw = win.fetch;
        if (!raw || raw.__tangoWatched) return;
        const wrapped = function (input, init) {
            const promise = raw.apply(this, arguments);
            try {
                const method = String((init && init.method) || (input && input.method) || "GET").toUpperCase();
                const url = new URL(typeof input === "string" ? input : input.url, win.location.href);
                if (changesWords(method, url.pathname)) promise.then(response => { if (response && response.ok) wordsChanged(source); }, () => {});
            } catch (error) {}
            return promise;
        };
        wrapped.__tangoWatched = true;
        win.fetch = wrapped;
    }

    // A frame finished loading: wire it up (safe areas, fetch watching, title, address).
    function onFrameLoad(entry) {
        let doc, win;
        try {
            win = entry.el.contentWindow;
            doc = entry.el.contentDocument;
            void doc.location.pathname;
        } catch (error) {
            // The frame was sent to the sign-in page (another site): sign in with the whole app.
            location.href = entry.url;
            return;
        }
        const here = new URL(doc.location.href);
        if (here.href === "about:blank") return;
        if (slotOf(here) !== entry.slot) {
            // Sent somewhere that isn't this kind of page (sign-in, not invited…): open it properly.
            location.href = here.href;
            return;
        }
        entry.url = pathOf(here);
        passSafeAreas(entry);
        watchFetch(win, entry);
        win.addEventListener("storage", event => {
            const keys = WATCHES[entry.slot];
            if (keys && (event.key === null || keys.includes(event.key))) entry.stale = true;
        });
        if (current === entry.slot) {
            document.title = doc.title || document.title;
            history.replaceState({ slot: entry.slot }, "", entry.url);
        }
        entry.el.title = doc.title || "";
    }

    // Create a hidden frame (iframe) for a page.
    function makeFrame(slot, path) {
        const el = document.createElement("iframe");
        el.className = "nav-frame";
        el.setAttribute("aria-hidden", "true");
        el.src = path;
        stack.appendChild(el);
        const entry = { slot, el, url: path, stale: false, used: Date.now(), loaded: false };
        entry.ready = new Promise(resolve => {
            el.addEventListener("load", () => {
                onFrameLoad(entry);
                if (!entry.loaded) { entry.loaded = true; resolve(entry); }
            });
        });
        return entry;
    }

    // Load a page again behind the one on screen, then swap them (no waiting, no blank).
    function refreshInPlace(entry) {
        if (entry.refreshing) return;
        entry.refreshing = true;
        entry.stale = false;
        const next = makeFrame(entry.slot, entry.url);
        show(next.el, false);
        stack.insertBefore(next.el, entry.el);
        wait(next.ready, 8000).then(() => {
            if (frames.get(entry.slot) !== entry) { next.el.remove(); return; }
            frames.set(entry.slot, next);
            if (current === entry.slot && !drag) show(next.el, true);
            entry.el.remove();
        });
    }

    // Remove a frame and forget it.
    function dropFrame(entry) {
        if (frames.get(entry.slot) === entry) frames.delete(entry.slot);
        entry.el.remove();
    }

    // Keep at most MAX_FRAMES pages loaded; close the ones used longest ago.
    function evict() {
        if (frames.size <= MAX_FRAMES) return;
        const list = Array.from(frames.values()).filter(entry => entry.slot !== current).sort((a, b) => a.used - b.used);
        while (frames.size > MAX_FRAMES && list.length) dropFrame(list.shift());
    }

    const wait = (promise, ms) => Promise.race([promise, new Promise(resolve => setTimeout(resolve, ms))]);

    // Play an animation on an element; returns a promise that finishes when it ends.
    function animate(el, keyframes, ms) {
        if (!el || !el.animate) return Promise.resolve();
        const animation = el.animate(keyframes, { duration: ms, easing: "cubic-bezier(.2,.8,.2,1)" });
        return animation.finished.catch(() => {});
    }
    // Animate a page coming in: slide from the right (going deeper) or fade and rise.
    // With "Reduce Motion" both only fade.
    function enter(el, dir) {
        if (reduceMotion()) return animate(el, [{ opacity: 0 }, { opacity: 1 }], 240);
        if (dir === "push") return animate(el, [{ transform: "translateX(100%)" }, { transform: "translateX(0)" }], DURATION);
        return animate(el, [{ opacity: 0, transform: dir === "back" ? "none" : "translateY(8px)" }, { opacity: 1, transform: "none" }], 180);
    }
    // Animate a page going away: slide to the right (going back) or fade out.
    function leave(el, dir) {
        if (reduceMotion()) return animate(el, [{ opacity: 1 }, { opacity: 0 }], 200);
        if (dir === "back") return animate(el, [{ transform: "translateX(0)" }, { transform: "translateX(100%)" }], DURATION);
        return animate(el, [{ opacity: 1 }, { opacity: 0 }], 160);
    }

    // Show or hide a frame (also for screen readers and the keyboard).
    function show(el, on) {
        el.classList.toggle("is-shown", on);
        el.setAttribute("aria-hidden", on ? "false" : "true");
        if (on) el.removeAttribute("inert"); else el.setAttribute("inert", "");
    }
    // The frame on screen now, or null when Home is showing.
    function activeFrame() { return current === "home" ? null : (frames.get(current) || null); }

    // The five tabs are side by side, not above one another: moving between them
    // (Home included) always fades, never slides.
    const TABS = new Set(["stats", "news", "home", "search", "add"]);
    // Which animation to use from one page to another: "push", "back", "fade" or "same".
    function direction(from, to) {
        if (from === to) return "same";
        if (TABS.has(from) && TABS.has(to)) return "fade";
        let p = PARENT[from];
        while (p) { if (p === to) return "back"; p = PARENT[p]; }
        if ((DEPTH[to] || 0) > (DEPTH[from] || 0)) return "push";
        return "fade";
    }

    // Show Home: the open page goes away (fades, or slides right when going back).
    async function showHome(url, dir) {
        const leaving = activeFrame();
        current = "home";
        setTab("home");
        stack.classList.remove("is-open");
        setHomeInert(false);
        document.title = homeTitle;
        const dirty = homeDirty;
        homeDirty = { words: false, saved: false };
        homeHooks.show({ deck: url.searchParams.get("deck"), dirty, fromFrame: Boolean(leaving) });
        if (leaving) {
            stack.classList.add("is-leaving");
            if (dir === "back") await leave(leaving.el, "back");
            else {
                // Like the other tabs: Home rises into view. The old page goes at once;
                // fading both together showed a see-through ghost of the old page.
                const home = document.querySelector("main");
                const rising = home ? enter(home, "fade") : null;   // starts invisible this frame
                show(leaving.el, false);
                await rising;
            }
            stack.classList.remove("is-leaving");
            if (current === "home") frames.forEach(entry => show(entry.el, false));
        }
    }

    // Show a page in its frame, loading it first if needed, with the right animation.
    async function showFrame(slot, url, dir, options) {
        const path = pathOf(url);
        let entry = frames.get(slot);
        const previous = activeFrame();
        if (entry && slot === current && entry.url === path && !options.reload && !url.search) {
            try { entry.el.contentWindow.scrollTo({ top: 0, behavior: reduceMotion() ? "auto" : "smooth" }); } catch (error) {}
            return;
        }
        current = slot;
        setTab(slot);
        setHomeInert(true);
        const fresh = !entry || entry.url !== path || url.search || options.reload;
        if (!fresh && entry.stale) refreshInPlace(entry);   // show the one we have now; the update swaps in
        if (fresh) {
            const old = entry;
            entry = makeFrame(slot, path);
            frames.set(slot, entry);
            // Wait a moment for it to draw, so it slides in ready; never long.
            await wait(entry.ready, 700);
            if (old) setTimeout(() => old.el.remove(), dir === "back" ? 0 : DURATION + 60);
        }
        if (current !== slot) return;      // another tap came in meanwhile
        entry.used = Date.now();
        try { document.title = entry.el.contentDocument.title || document.title; } catch (error) {}
        stack.classList.add("is-open");
        if (dir === "back" && previous && previous !== entry) {
            // The page underneath shows straight away; the one on top slides away.
            show(entry.el, true);
            previous.el.style.zIndex = "2";
            await leave(previous.el, "back");
            previous.el.style.zIndex = "";
            if (current === slot && previous !== frames.get(slot)) show(previous.el, false);
        } else {
            entry.el.style.zIndex = "2";
            show(entry.el, true);
            await enter(entry.el, dir);
            entry.el.style.zIndex = "";
            if (current === slot) frames.forEach(other => { if (other !== frames.get(slot)) show(other.el, false); });
        }
        try { frames.get(slot).el.contentWindow.focus(); } catch (error) {}
        evict();
    }

    // Go to an address inside the app. Use this instead of location.href = ...
    function go(href, options = {}) {
        const url = new URL(href, location.href);
        if (url.origin !== location.origin) { location.href = url.href; return; }
        const slot = slotOf(url);
        if (!slot) { location.href = url.href; return; }
        if (document.body.classList.contains("in-session") && slot !== "home") return;
        let dir = options.dir || direction(current, slot);
        if (dir === "same") dir = "fade";
        if (!options.fromHistory) {
            const target = slot === "home" ? "/" : pathOf(url);
            if (target !== location.pathname + location.search) history.pushState({ slot }, "", target);
        }
        // The tab lights up at once, even if an earlier tap is still animating.
        setTab(slot);
        const id = ++navId;
        busy = busy.then(() => {
            if (id !== navId) return;       // a newer tap replaced this one
            if (slot === "home") {
                if (current === "home") { homeHooks.root({ deck: url.searchParams.get("deck") }); return; }
                return showHome(url, dir);
            }
            return showFrame(slot, url, dir, options);
        }).catch(error => { console.warn("navigation", error); location.href = url.href; });
        return busy;
    }

    // Go back one step (the ‹ button and the swipe from the left edge).
    function back() {
        if (current === "home") { homeHooks.back(); return; }
        const entry = activeFrame();
        let target = null;
        try { const link = backLinkIn(entry.el.contentDocument); if (link) target = link.href; } catch (error) {}
        if (!target) target = ROOT[PARENT[current] || "home"] || "/";
        go(target, { dir: "back" });
    }

    // ----- Swiping between the five main tabs -----
    const ORDER = ["stats", "news", "home", "search", "add"];
    const ONLINE_ONLY = new Set(["news", "search", "add"]);
    let drag = null;
    // May a sideways swipe switch tabs right now? (Not in a lesson or on Home's inner screens.)
    function tabsAllowed() {
        if (!ORDER.includes(current) || document.body.classList.contains("in-session")) return false;
        if (current === "home") return homeHooks.atRoot();
        return true;
    }
    // Move a page sideways by x pixels (following the finger), or back to 0.
    function moveView(slot, x, animated) {
        const els = slot === "home" ? homeParts() : (frames.get(slot) ? [frames.get(slot).el] : []);
        els.forEach(el => {
            el.style.transition = animated ? "translate .24s cubic-bezier(.2,.8,.2,1)" : "none";
            el.style.translate = x ? `${x}px 0` : "";
        });
    }
    // Get the tab next to this one ready to slide in beside the finger.
    function prepare(slot) {
        if (slot === "home") return;      // Home is always underneath the frames
        let entry = frames.get(slot);
        if (!entry) { entry = makeFrame(slot, ROOT[slot]); frames.set(slot, entry); }
        stack.classList.add("is-open");
        entry.el.style.zIndex = "2";
        show(entry.el, true);
    }
    // Put a tab back where it was after a swipe.
    function unprepare(slot) {
        moveView(slot, 0, false);
        if (slot === "home") return;
        const entry = frames.get(slot);
        if (entry) { entry.el.style.zIndex = ""; if (slot !== current) show(entry.el, false); }
        if (current === "home") stack.classList.remove("is-open");
    }
    // The finger moved sideways: move this tab and the next one with it.
    function tabMove(dx) {
        if (!drag) drag = { from: current, index: ORDER.indexOf(current), to: null, width: window.innerWidth };
        let to = ORDER[drag.index + (dx < 0 ? 1 : -1)] || null;
        if (to && ONLINE_ONLY.has(to) && !navigator.onLine) to = null;
        if (to !== drag.to) {
            if (drag.to) unprepare(drag.to);
            drag.to = to;
            if (to) prepare(to);
        }
        const x = to ? dx : dx * 0.25;      // at the ends the page only gives a little
        moveView(drag.from, x, false);
        if (to) moveView(to, x + (dx < 0 ? drag.width : -drag.width), false);
    }
    // The finger let go: switch tabs if the swipe went far or fast enough, else spring back.
    function tabEnd(dx, fast, cancelled) {
        if (!drag) return;
        const { from, to, width } = drag;
        const go = Boolean(to) && !cancelled && (Math.abs(dx) > width * 0.3 || fast);
        if (go) {
            moveView(from, dx < 0 ? -width : width, true);
            moveView(to, 0, true);
        } else {
            moveView(from, 0, true);
            if (to) moveView(to, dx < 0 ? width : -width, true);
        }
        setTimeout(() => {
            drag = null;
            if (go) commitTab(to);
            unprepare(from);
            if (to) unprepare(to);
            if (go && to !== "home") show(frames.get(to).el, true);
        }, 260);
    }
    // The swipe already moved the pages: just make the new one current.
    function commitTab(slot) {
        navId++;
        setTab(slot);
        history.pushState({ slot }, "", slot === "home" ? "/" : ROOT[slot]);
        if (slot === "home") {
            current = "home";
            stack.classList.remove("is-open");
            setHomeInert(false);
            document.title = homeTitle;
            const dirty = homeDirty;
            homeDirty = { words: false, saved: false };
            homeHooks.show({ deck: null, dirty, fromFrame: true });
            frames.forEach(entry => show(entry.el, false));
            return;
        }
        const entry = frames.get(slot);
        current = slot;
        entry.used = Date.now();
        setHomeInert(true);
        stack.classList.add("is-open");
        frames.forEach(other => show(other.el, other === entry));
        try { document.title = entry.el.contentDocument.title || document.title; } catch (error) {}
        if (entry.stale) refreshInPlace(entry);
        evict();
    }

    // Is there anywhere to go back to? (Used by the swipe from the left edge.)
    function canGoBack() { return current !== "home" || homeHooks.canGoBack(); }

    // Load the main pages in the background so the first tap on a tab is instant.
    let preloaded = false;
    // Load the main pages quietly, one by one, so each tab opens instantly later.
    function preload() {
        if (preloaded) return;
        preloaded = true;
        const queue = ["/stats", "/settings", "/vocabulary-search", "/add-vocabulary", "/news"];
        const next = () => {
            if (!queue.length) return;
            const path = queue.shift();
            const slot = slotOf(new URL(path, location.href));
            if (frames.has(slot) || document.hidden) { setTimeout(next, 50); return; }
            const entry = makeFrame(slot, path);
            frames.set(slot, entry);
            show(entry.el, false);
            wait(entry.ready, 8000).then(() => setTimeout(next, 300));
        };
        next();
    }

    window.TangoNav = {
        isShell: true,
        go,
        back,
        edgeIndicator,
        tabsAllowed,
        tabMove,
        tabEnd,
        setHome(hooks) { homeHooks = Object.assign(homeHooks, hooks); },
        current: () => current,
        frame: slot => { const entry = frames.get(slot); return entry ? entry.el : null; },
        preload
    };

    document.addEventListener("DOMContentLoaded", () => {
        homeTitle = document.title;
        stack = document.createElement("div");
        stack.className = "nav-stack";
        stack.id = "nav-stack";
        const tabbar = document.querySelector(".tg-tabbar");
        document.body.insertBefore(stack, tabbar || null);
        watchClockStrip();
        history.replaceState({ slot: "home" }, "", location.pathname + location.search);
        watchFetch(window, "home");

        // Tab bar and any other link on Home.
        document.addEventListener("click", event => {
            if (event.defaultPrevented || event.button !== 0 || event.metaKey || event.ctrlKey || event.shiftKey) return;
            const link = event.target.closest && event.target.closest("a[href]");
            if (!link || link.target || link.hasAttribute("download")) return;
            const url = new URL(link.href, location.href);
            if (url.origin !== location.origin || !slotOf(url)) return;
            event.preventDefault();
            go(url.href);
        });

        window.addEventListener("popstate", event => {
            const url = new URL(location.href);
            const slot = slotOf(url) || "home";
            const d = direction(current, slot);
            go(url.href, { fromHistory: true, dir: d === "push" ? "push" : (d === "back" ? "back" : "fade") });
        });

        // Saved data changed by a page in a frame (settings, mascot, a moved card…).
        window.addEventListener("storage", () => { homeDirty.saved = true; });
        // Progress arrived from another device: pages that show it are loaded again.
        window.addEventListener("tango:synced", () => {
            frames.forEach(entry => {
                if (WATCHES[entry.slot]) entry.stale = true;
                try { entry.el.contentWindow.dispatchEvent(new entry.el.contentWindow.CustomEvent("tango:synced")); } catch (error) {}
            });
        });
        window.addEventListener("resize", () => frames.forEach(passSafeAreas));

        gestures({
            tabs: target => tabsAllowed() && !swipeBlocked(target),
            tabMove,
            tabEnd,
            edgeMove: (dx, y, on) => { if (canGoBack()) edgeIndicator(dx, y, on); },
            edgeEnd: go => { edgeIndicator(0, 0, false); if (go && canGoBack()) back(); }
        });

        // Get the other pages ready in the background (from the copy on the phone, so this is quick).
        window.addEventListener("load", () => setTimeout(preload, 800));

        // A new version of the app waits until it can take over without interrupting:
        // when the app comes back after a while and no lesson is open, it reloads once.
        let hiddenAt = 0;
        document.addEventListener("visibilitychange", async () => {
            if (document.hidden) { hiddenAt = Date.now(); return; }
            if (!("serviceWorker" in navigator) || !hiddenAt) return;
            const away = Date.now() - hiddenAt;
            try {
                const registration = await navigator.serviceWorker.getRegistration();
                if (!registration) return;
                if (away > 60 * 1000) registration.update().catch(() => {});
                if (registration.waiting && away > 5 * 60 * 1000 && !document.body.classList.contains("in-session")) {
                    navigator.serviceWorker.addEventListener("controllerchange", () => location.reload(), { once: true });
                    registration.waiting.postMessage({ type: "skipWaiting" });
                }
            } catch (error) {}
        });
    });
})();
