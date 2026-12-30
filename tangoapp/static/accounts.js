// Tango accounts (only when the server has ACCOUNTS_ENABLED): who is signed in, and
// keeping this device's progress in sync with the account. Also small shared UI pieces
// (sheet, dialog) used by the deck screens.
//
// Progress lives in this browser's localStorage, exactly as before. This file copies it
// to and from the account so the iPhone, iPad and Safari all see the same streaks,
// 苦手, settings and mascot. It still works offline: changes sync when back online.
(function () {
    "use strict";

    const CACHE_KEY = "tango-account-cache-v1";
    const BASE_KEY = "tango-sync-base-v1";
    const LOG_KEY = "tango-study-log-v1";
    const SIMPLE_KEYS = [
        "tango-settings-v1",
        "tango-mascot-v1",
        "tango-study-mode-v1",
        "tango-level-size-v1",
        "tango-home-words-v1"
    ];
    const BAG_PREFIX = "tango-study-shuffle-bag-v1";

    // Inside Home's frames (static/nav.js) a page uses Home's account and sync instead of
    // asking the server again and running a second sync next to Home's.
    let hostAccount = null;
    try {
        if (window.parent !== window && window.parent.TangoNav && window.parent.TangoNav.isShell) hostAccount = window.parent.TangoAccount || null;
    } catch (error) { hostAccount = null; }

    const listeners = [];
    const state = hostAccount ? hostAccount.state : { me: null, syncing: false, lastSync: null, offline: false, pending: false };
    const rawSetItem = Storage.prototype.setItem;
    const rawRemoveItem = Storage.prototype.removeItem;

    // The account details saved on this phone last time (so pages can start before the server answers).
    function readCache() {
        try { return JSON.parse(localStorage.getItem(CACHE_KEY) || "null"); } catch (error) { return null; }
    }

    // Ask the server who is signed in. Not signed in: go to the login page.
    async function loadMe() {
        try {
            const response = await fetch("/api/me", { cache: "no-store", credentials: "same-origin" });
            if (response.status === 401) { location.href = "/login?next=" + encodeURIComponent(location.pathname); return null; }
            if (response.status === 403) { location.href = "/not-invited"; return null; }
            const me = await response.json();
            if (me && me.accounts) rawSetItem.call(localStorage, CACHE_KEY, JSON.stringify(me));
            else rawRemoveItem.call(localStorage, CACHE_KEY);
            return me;
        } catch (error) {
            // Offline: use what we knew last time so the decks still show.
            const cached = readCache();
            state.offline = true;
            return cached || { accounts: false };
        }
    }

    const ready = hostAccount
        ? hostAccount.ready.then(me => {
            if (me && me.accounts && me.allowed) watchSaves(() => hostAccount.scheduleSync());
            return me;
        })
        : loadMe().then(me => {
            state.me = me;
            if (me && me.accounts && me.allowed) startSync();
            return me;
        });

    // ----- Sync -----
    function isTracked(key) {
        return key === LOG_KEY || SIMPLE_KEYS.includes(key) || String(key).startsWith(BAG_PREFIX);
    }

    // Which saved keys (localStorage) are synced: the fixed list plus every per-deck key.
    function trackedKeys() {
        const keys = new Set(SIMPLE_KEYS);
        for (let i = 0; i < localStorage.length; i++) {
            const key = localStorage.key(i);
            if (key && key.startsWith(BAG_PREFIX)) keys.add(key);
        }
        return keys;
    }

    // This phone's copy of everything that is synced.
    function readLocal() {
        const keys = {};
        trackedKeys().forEach(key => {
            const value = localStorage.getItem(key);
            if (value !== null) keys[key] = value;
        });
        let log = null;
        try { log = JSON.parse(localStorage.getItem(LOG_KEY) || "null"); } catch (error) { log = null; }
        return { keys, log };
    }

    // The last copy that this phone and the server agreed on (to see what changed since).
    function readBase() {
        try { return JSON.parse(localStorage.getItem(BASE_KEY) || "null"); } catch (error) { return null; }
    }

    // Card moves from the deck page: the newest change to each card wins.
    function mergeMoves(a, b) {
        const out = Object.assign({}, a || {});
        Object.entries(b || {}).forEach(([key, move]) => {
            if (!out[key] || (move && move.at >= (out[key].at || 0))) out[key] = move;
        });
        return out;
    }

    // Combine two study logs into one, keeping every answer from both phones once.
    function mergeLogs(a, b) {
        if (!a) return b || null;
        if (!b) return a;
        const answers = new Map();
        for (const row of a.answers || []) answers.set(`${row[0]}|${row[1]}|${row[2]}`, row);
        for (const row of b.answers || []) answers.set(`${row[0]}|${row[1]}|${row[2]}`, row);
        // Answers taken back on either device stay away.
        const undone = [...new Set([...(a.undone || []), ...(b.undone || [])])].slice(-500);
        undone.forEach(name => answers.delete(name));
        const sessions = new Map();
        for (const row of a.sessions || []) sessions.set(`${row[0]}|${row[1]}`, row);
        for (const row of b.sessions || []) sessions.set(`${row[0]}|${row[1]}`, row);
        return {
            v: 1,
            answers: [...answers.values()].sort((x, y) => x[0] - y[0]).slice(-20000),
            sessions: [...sessions.values()].sort((x, y) => x[0] - y[0]).slice(-3000),
            items: Object.assign({}, a.items || {}, b.items || {}),
            moves: mergeMoves(a.moves, b.moves),
            undone
        };
    }

    // Three-way merge per key: a key changed on this device since the last sync wins;
    // otherwise the account's copy wins. The study log is always combined.
    function merge(server, local, base) {
        const keys = {};
        const all = new Set([...Object.keys(server.keys || {}), ...Object.keys(local.keys)]);
        all.forEach(key => {
            const s = (server.keys || {})[key];
            const l = local.keys[key];
            const b = base && base.keys ? base.keys[key] : undefined;
            let value;
            if (s === undefined) value = l;
            else if (l === undefined) value = base ? (b === undefined ? s : undefined) : s;
            else if (!base) value = s;           // first sync on this device: the account wins
            else value = l !== b ? l : s;         // changed here since last sync: keep it
            if (value !== undefined) keys[key] = value;
        });
        return { keys, log: mergeLogs(server.log, local.log) };
    }

    // Save what came from the server onto this phone. Returns true if anything changed.
    function applyLocal(data) {
        let changed = false;
        const current = readLocal();
        Object.entries(data.keys).forEach(([key, value]) => {
            if (current.keys[key] !== value) { rawSetItem.call(localStorage, key, value); changed = true; }
        });
        Object.keys(current.keys).forEach(key => {
            if (!(key in data.keys)) { rawRemoveItem.call(localStorage, key); changed = true; }
        });
        const logText = data.log ? JSON.stringify(data.log) : null;
        if (logText && logText !== JSON.stringify(current.log)) {
            try { rawSetItem.call(localStorage, LOG_KEY, logText); changed = true; } catch (error) {}
        }
        return changed;
    }

    // Sync now: send this phone's changes, get the other phones' changes, merge them.
    async function syncNow({ keepalive = false } = {}) {
        if (!state.me || !state.me.allowed) return;
        if (state.syncing) { state.pending = true; return; }
        state.syncing = true;
        try {
            for (let attempt = 0; attempt < 3; attempt++) {
                const response = await fetch("/api/progress", { cache: "no-store" });
                if (!response.ok) throw new Error("progress " + response.status);
                const remote = await response.json();
                let base = readBase();
                if (base && base.user !== state.me.id) {
                    // Someone else used this browser before: start from this account's copy.
                    base = null;
                    Object.keys(readLocal().keys).forEach(key => rawRemoveItem.call(localStorage, key));
                    rawRemoveItem.call(localStorage, LOG_KEY);
                }
                const server = remote.data || { keys: {}, log: null };
                const local = readLocal();
                const firstUpload = !remote.data && !base && (Object.keys(local.keys).length || (local.log && local.log.answers && local.log.answers.length));
                const merged = merge(server, local, base);
                const changedHere = applyLocal(merged);
                const payload = { keys: merged.keys, log: merged.log, savedAt: Date.now() };
                const sameAsServer = remote.data && JSON.stringify(server.keys) === JSON.stringify(merged.keys) &&
                    JSON.stringify(server.log) === JSON.stringify(merged.log);
                let etag = remote.etag;
                if (!sameAsServer) {
                    const put = await fetch("/api/progress", {
                        method: "PUT",
                        headers: { "Content-Type": "application/json" },
                        body: JSON.stringify({ data: payload, etag: remote.etag }),
                        keepalive: keepalive && JSON.stringify(payload).length < 60000
                    });
                    if (put.status === 412) continue;  // changed on another device meanwhile: merge again
                    if (!put.ok) throw new Error("save " + put.status);
                    etag = (await put.json()).etag;
                }
                rawSetItem.call(localStorage, BASE_KEY, JSON.stringify({ user: state.me.id, keys: merged.keys, etag }));
                state.lastSync = Date.now();
                state.offline = false;
                if (firstUpload && window.TangoCheer) TangoCheer.show({ title: t("cheer.done"), detail: t("sync.moved") });
                if (changedHere) window.dispatchEvent(new CustomEvent("tango:synced"));
                break;
            }
        } catch (error) {
            state.offline = true;
        } finally {
            state.syncing = false;
            notify();
            if (state.pending) { state.pending = false; schedule(1500); }
        }
    }

    let timer = null;
    // Sync a few seconds from now (many saves close together become one sync).
    function schedule(delay = 4000) {
        clearTimeout(timer);
        timer = setTimeout(() => syncNow(), delay);
    }

    // Watch this page's own saves to the tracked keys and sync shortly after.
    function watchSaves(onSave) {
        Storage.prototype.setItem = function (key, value) {
            rawSetItem.call(this, key, value);
            if (this === localStorage && isTracked(key)) onSave();
        };
        Storage.prototype.removeItem = function (key) {
            rawRemoveItem.call(this, key);
            if (this === localStorage && isTracked(key)) onSave();
        };
    }

    // Start syncing: now, after each save, and when the app comes back to the screen.
    function startSync() {
        watchSaves(() => schedule());
        syncNow();
        document.addEventListener("visibilitychange", () => {
            if (document.visibilityState === "hidden") { clearTimeout(timer); syncNow({ keepalive: true }); }
            else schedule(500);
        });
        window.addEventListener("online", () => schedule(500));
    }

    // Tell everything that listens (onChange) that the account state changed.
    function notify() { listeners.forEach(fn => { try { fn(state); } catch (error) {} }); }

    // ----- Shared UI -----
    function escapeHtml(text) {
        return String(text ?? "").replace(/[&<>"']/g, ch => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[ch]));
    }

    // Put a pop-up on screen with a dark backdrop; tapping outside or Esc closes it.
    function overlay(element, { onClose } = {}) {
        const backdrop = document.createElement("div");
        backdrop.className = "tg-backdrop";
        document.body.append(backdrop, element);
        const previousFocus = document.activeElement;
        requestAnimationFrame(() => { backdrop.classList.add("is-open"); element.classList.add("is-open"); });
        // Close the pop-up.
        function close() {
            backdrop.remove();
            element.remove();
            document.removeEventListener("keydown", onKey);
            if (previousFocus && previousFocus.focus) previousFocus.focus({ preventScroll: true });
            if (onClose) onClose();
        }
        // Esc key closes it.
        function onKey(event) { if (event.key === "Escape") close(); }
        backdrop.addEventListener("click", close);
        document.addEventListener("keydown", onKey);
        element.setAttribute("role", "dialog");
        element.setAttribute("aria-modal", "true");
        const first = element.querySelector("input, button");
        if (first) setTimeout(() => first.focus({ preventScroll: true }), 50);
        return close;
    }

    // A sheet that slides up from the bottom (menus, edit forms).
    function sheet(html, { tall = false, label = "" } = {}) {
        const element = document.createElement("div");
        element.className = "tg-sheet" + (tall ? " is-tall" : "");
        if (label) element.setAttribute("aria-label", label);
        element.innerHTML = `<div class="tg-sheet-grab" aria-hidden="true"></div>${html}`;
        const close = overlay(element);
        return { element, close };
    }

    // A dialog in the middle of the screen (questions and warnings).
    function dialog(html, { label = "" } = {}) {
        const element = document.createElement("div");
        element.className = "tg-dialog";
        if (label) element.setAttribute("aria-label", label);
        element.innerHTML = html;
        const close = overlay(element);
        return { element, close };
    }

    // Ask a yes-or-no question in Tango's own pop-up (never the browser's grey box).
    // Gives back true or false: if (await TangoAccount.ui.ask("…", "やめる")) …
    function ask(question, yes) {
        return new Promise(resolve => {
            let answer = false;
            const [title, ...rest] = question.split("\n");
            const element = document.createElement("div");
            element.className = "tg-dialog";
            element.setAttribute("aria-label", title);
            element.innerHTML = `
                <h2>${escapeHtml(title)}</h2>
                ${rest.length ? `<p>${escapeHtml(rest.join(" "))}</p>` : ""}
                <button type="button" class="tg-btn tg-btn-primary" data-yes>${escapeHtml(yes)}</button>
                <button type="button" class="tg-btn tg-btn-ghost" data-no>${escapeHtml(t("common.cancel"))}</button>`;
            // However the pop-up closes, the question is answered.
            const close = overlay(element, { onClose: () => resolve(answer) });
            element.querySelector("[data-yes]").addEventListener("click", () => { answer = true; close(); });
            element.querySelector("[data-no]").addEventListener("click", close);
        });
    }

    // The greeting on the opening screen, by time of day: "こんばんは、ロブさん".
    function greeting(name) {
        const hour = new Date().getHours();
        const key = hour >= 4 && hour < 11 ? "splash.morning" : hour >= 11 && hour < 18 ? "splash.afternoon" : "splash.evening";
        return t(key, { name });
    }

    // The 名前 sheet: the name the opening screen greets you with.
    // first: asked once on Home (with スキップ); otherwise changed from 設定.
    function nameSheet({ first = false } = {}) {
        const current = (state.me && state.me.givenName) || "";
        const { element, close } = sheet(`
            <h2>${escapeHtml(t(first ? "name.askTitle" : "name.editTitle"))}</h2>
            <p class="tg-sheet-sub">${escapeHtml(t(first ? "name.askSub" : "name.editSub"))}</p>
            <input class="tg-input tg-name-input" id="name-input" maxlength="20" autocomplete="given-name"
                   placeholder="${escapeHtml(t("name.placeholder"))}" value="${escapeHtml(current)}">
            <div class="tg-name-preview"><small>${escapeHtml(t("name.preview"))}</small><span id="name-preview" lang="ja"></span></div>
            <p class="tg-sheet-sub tg-name-error hidden" id="name-error" role="alert">${escapeHtml(t("name.saveFailed"))}</p>
            <button type="button" class="tg-btn tg-btn-primary tg-btn-block" id="name-save">${escapeHtml(t(first ? "name.start" : "name.save"))}</button>
            ${first ? `<button type="button" class="tg-btn tg-btn-ghost tg-btn-block" id="name-skip">${escapeHtml(t("name.skip"))}</button>` : ""}`,
            { label: t(first ? "name.askTitle" : "name.editTitle") });
        if (!first) element.classList.add("above-tabbar");   // 設定 has the tab bar under it
        const input = element.querySelector("#name-input");
        const preview = element.querySelector("#name-preview");
        // Show the greeting as it will look while typing.
        function showPreview() {
            const name = input.value.trim();
            preview.textContent = name ? greeting(name) : t("name.noGreeting");
        }
        input.addEventListener("input", showPreview);
        showPreview();

        // Save the name (or "" for none) and close the sheet.
        async function save(name) {
            element.querySelectorAll("button").forEach(button => { button.disabled = true; });
            try {
                const response = await fetch("/api/me/name", {
                    method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ name })
                });
                if (!response.ok) throw new Error("not saved");
                const data = await response.json();
                if (state.me) {
                    state.me.givenName = data.givenName;
                    state.me.askName = false;
                    rawSetItem.call(localStorage, CACHE_KEY, JSON.stringify(state.me));
                }
                close();
                changed();
                // スキップ needs no cheer; a new name or a changed one does.
                if (window.TangoCheer && (name || !first)) TangoCheer.show({ title: t(name ? "cheer.name" : "cheer.saved"), detail: name });
            } catch (error) {
                element.querySelector("#name-error").classList.remove("hidden");
                element.querySelectorAll("button").forEach(button => { button.disabled = false; });
            }
        }
        element.querySelector("#name-save").addEventListener("click", () => save(input.value.trim()));
        input.addEventListener("keydown", event => { if (event.key === "Enter") save(input.value.trim()); });
        if (first) element.querySelector("#name-skip").addEventListener("click", () => save(""));
    }

    // Tell the pages that the account changed (Home's listeners when inside a frame).
    function changed() {
        if (hostAccount && hostAccount.changed) hostAccount.changed();
        else notify();
    }

    // Save text as a file on the phone (deck export).
    function download(filename, text) {
        const blob = new Blob([text], { type: "application/json" });
        const link = document.createElement("a");
        link.href = URL.createObjectURL(blob);
        link.download = filename;
        document.body.appendChild(link);
        link.click();
        setTimeout(() => { URL.revokeObjectURL(link.href); link.remove(); }, 1000);
    }

    // "just now", "5 minutes ago"... for the sync status.
    function relativeTime(ms) {
        const seconds = Math.round((Date.now() - ms) / 1000);
        if (seconds < 60) return t("time.now");
        if (seconds < 3600) return t("time.minutes", { n: Math.floor(seconds / 60) });
        return t("time.hours", { n: Math.floor(seconds / 3600) });
    }

    window.TangoAccount = {
        ready,
        state,
        syncNow: hostAccount ? hostAccount.syncNow : syncNow,
        scheduleSync: hostAccount ? hostAccount.scheduleSync : schedule,
        onChange(fn) { if (hostAccount) hostAccount.onChange(fn); else listeners.push(fn); },
        get me() { return state.me; },
        enabled() { return Boolean(state.me && state.me.accounts); },
        decks() {
            if (state.me && state.me.decks) return state.me.decks;
            const cached = readCache();
            return (cached && cached.decks) || [];
        },
        setDecks(decks) {
            if (!state.me) return;
            state.me.decks = decks;
            rawSetItem.call(localStorage, CACHE_KEY, JSON.stringify(state.me));
        },
        cachedMe: readCache,
        changed,
        nameSheet,
        ui: { sheet, dialog, ask, escapeHtml, download, relativeTime }
    };
})();
