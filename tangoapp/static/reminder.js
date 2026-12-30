// The number on Tango's icon, and the daily reminder.
//
// The icon shows how many of today's cards are left. The reminder is a notification at the time
// picked in 設定: the server sends it (reminders.py) and static/sw.js shows it.
// Both work in the installed app (Home Screen on iPhone and iPad, Dock on a Mac) after you allow
// notifications once. Nothing is asked until you pick a time in 設定.
(function () {
    "use strict";

    const TIME_KEY = "tango-reminder-time";     // minutes after midnight, on this device only; nothing saved = off
    const SENT_KEY = "tango-reminder-sent";     // the last day this device told the server about itself
    const PLAN_CACHE = "tango-reminder-v1";     // where sw.js finds the numbers for the coming days
    const DAYS_AHEAD = 30;

    // Notifications belong to the whole app, so inside Home's frames use Home's window.
    let app = window;
    try { if (window.parent !== window && window.parent.TangoNav) app = window.parent; } catch (error) {}

    // Can this browser show notifications for Tango? (On iPhone: only from the Home Screen.)
    function possible() {
        return "serviceWorker" in app.navigator && "PushManager" in app && "Notification" in app;
    }

    // The time picked on this device, in minutes after midnight, or null when the reminder is off.
    function time() {
        const saved = localStorage.getItem(TIME_KEY);
        if (saved === null || !possible() || app.Notification.permission !== "granted") return null;
        return Number(saved);
    }

    // The server's key, from text to bytes.
    function keyBytes(text) {
        const plain = atob(text.replace(/-/g, "+").replace(/_/g, "/"));
        return Uint8Array.from(plain, letter => letter.charCodeAt(0));
    }

    // Give the server this device's address and time.
    async function tellServer(minute) {
        const worker = await app.navigator.serviceWorker.ready;
        let subscription = await worker.pushManager.getSubscription();
        if (!subscription) {
            const answer = await fetch("/api/reminder/key");
            if (!answer.ok) throw new Error("no key");
            const { key } = await answer.json();
            subscription = await worker.pushManager.subscribe({ userVisibleOnly: true, applicationServerKey: keyBytes(key) });
        }
        const { endpoint, keys } = subscription.toJSON();
        const saved = await fetch("/api/reminder", {
            method: "PUT", headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ endpoint, p256dh: keys.p256dh, auth: keys.auth, minute, offset: -new Date().getTimezoneOffset(), lang: window.TANGO_LANG })
        });
        if (!saved.ok) throw new Error("not saved");
        localStorage.setItem(SENT_KEY, new Date().toDateString());
    }

    // Turn the reminder on (asks the phone's permission the first time).
    // Gives back "on", "blocked" (you said no), "unsupported" or "failed".
    async function turnOn(minute) {
        if (!possible()) return "unsupported";
        if (await app.Notification.requestPermission() !== "granted") return "blocked";
        try {
            await tellServer(minute);
        } catch (error) {
            console.warn("reminder", error);
            return "failed";
        }
        localStorage.setItem(TIME_KEY, String(minute));
        return "on";
    }

    // Turn it off on this device.
    async function turnOff() {
        localStorage.removeItem(TIME_KEY);
        localStorage.removeItem(SENT_KEY);
        if (!possible()) return;
        const worker = await app.navigator.serviceWorker.ready;
        const subscription = await worker.pushManager.getSubscription();
        if (!subscription) return;
        await fetch("/api/reminder", { method: "DELETE", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ endpoint: subscription.endpoint }) }).catch(() => {});
        await subscription.unsubscribe();
    }

    // Once a day, when Tango opens: tell the server again (the address or the time zone may have changed).
    function refresh() {
        const minute = time();
        if (minute === null || !navigator.onLine || localStorage.getItem(SENT_KEY) === new Date().toDateString()) return;
        tellServer(minute).catch(error => console.warn("reminder", error));
    }

    // Put today's number on the app's icon (0 takes it away).
    function badge(count) {
        if (!("setAppBadge" in app.navigator)) return;
        const done = count ? app.navigator.setAppBadge(count) : app.navigator.clearAppBadge();
        done.catch(() => {});   // not allowed yet: no number, nothing broken
    }

    // Save the numbers and words sw.js needs for the coming days. decks: [{ id, total }]
    let lastPlan = "";
    async function savePlan(decks, today, newPerDay) {
        if (time() === null || !("caches" in window)) return;
        const counts = {};
        decks.forEach(deck => Object.entries(TangoLog.countsAhead(deck.id, deck.total, newPerDay, DAYS_AHEAD)).forEach(([day, n]) => {
            counts[day] = (counts[day] || 0) + n;
        }));
        counts[TangoLog.dayKey(Date.now())] = today;   // today: exactly the number on Home
        const texts = {};
        Object.entries(counts).forEach(([day, n]) => { if (n) texts[day] = t("reminder.count", { n }); });
        const plan = JSON.stringify({ title: t("reminder.title"), body: t("reminder.body"), counts, texts });
        if (plan === lastPlan) return;
        lastPlan = plan;
        const cache = await caches.open(PLAN_CACHE);
        await cache.put("/reminder-plan", new Response(plan, { headers: { "Content-Type": "application/json" } }));
    }

    // Home calls this whenever today's numbers change.
    let waiting = null;
    function update(decks, today, newPerDay) {
        badge(today);
        clearTimeout(waiting);
        waiting = setTimeout(() => savePlan(decks, today, newPerDay).catch(error => console.warn("reminder", error)), 1500);
    }

    window.TangoReminder = { time, turnOn, turnOff, refresh, update };
})();
