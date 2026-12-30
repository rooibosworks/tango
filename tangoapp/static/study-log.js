// Tango study log: every answer and finished session, kept on this device (localStorage)
// and, when signed in, synced to your account by accounts.js. Powers the summary, streaks,
// the stats page, 苦手 (struggling words) and 今日の分 (spaced repetition).
(function () {
    "use strict";

    const KEY = "tango-study-log-v1";
    const MAX_ANSWERS = 20000;
    const MAX_SESSIONS = 3000;

    // A new, empty study log.
    function emptyLog() {
        return { v: 1, answers: [], sessions: [], items: {}, moves: {} };
    }

    // The study log saved on this phone (an empty one if there is none or it is damaged).
    function read() {
        try {
            const raw = localStorage.getItem(KEY);
            if (!raw) return emptyLog();
            const log = JSON.parse(raw);
            if (!log || !Array.isArray(log.answers)) return emptyLog();
            log.sessions = Array.isArray(log.sessions) ? log.sessions : [];
            log.items = log.items && typeof log.items === "object" ? log.items : {};
            log.moves = log.moves && typeof log.moves === "object" ? log.moves : {};
            return log;
        } catch (error) {
            return emptyLog();
        }
    }

    // Save the study log, keeping only the newest answers and sessions so it stays small.
    function write(log) {
        if (log.answers.length > MAX_ANSWERS) log.answers = log.answers.slice(-MAX_ANSWERS);
        if (log.sessions.length > MAX_SESSIONS) log.sessions = log.sessions.slice(-MAX_SESSIONS);
        try {
            localStorage.setItem(KEY, JSON.stringify(log));
        } catch (error) {
            // Storage full or unavailable: studying still works, it just is not recorded.
        }
    }

    // "2026-12-14": the day of a timestamp, in the phone's own time zone.
    function dayKey(timestamp) {
        const d = new Date(timestamp);
        return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
    }

    // "main|食べる": how one card is named in the log (deck + word).
    function itemKey(deck, word) {
        return `${deck}|${word}`;
    }

    // answers: [timestamp, deck, word, ok (1/0), mode]
    // Returns the answer's name ("time|deck|word"), for undoAnswer.
    function recordAnswer(deck, item, ok, mode) {
        if (!item || !item.word) return null;
        const log = read();
        const time = Date.now();
        log.answers.push([time, deck, item.word, ok ? 1 : 0, mode || "reading"]);
        if (!ok) {
            // Keep a copy of missed cards so the 苦手 deck can be studied on its own.
            log.items[itemKey(deck, item.word)] = {
                word: item.word,
                reading: item.reading || "",
                meaning: item.meaning || "",
                example: item.example || item.example_japanese || "",
                translation: item.translation || item.example_english || "",
                deck
            };
        }
        write(log);
        return `${time}|${deck}|${item.word}`;
    }

    // Take one answer back. Its name goes in "undone", so syncing with the account (which
    // keeps every answer from every device) doesn't bring it back: see mergeLogs in accounts.js.
    function undoAnswer(name) {
        if (!name) return;
        const log = read();
        log.answers = log.answers.filter(row => `${row[0]}|${row[1]}|${row[2]}` !== name);
        log.undone = [...(log.undone || []), name].slice(-500);
        write(log);
    }

    // "ほぼ正解": change the latest answer for this word to correct.
    function amendLastAnswer(deck, word, ok) {
        const log = read();
        for (let i = log.answers.length - 1; i >= 0; i--) {
            const a = log.answers[i];
            if (a[1] === deck && a[2] === word) {
                a[3] = ok ? 1 : 0;
                write(log);
                return;
            }
        }
    }

    // sessions: [timestamp, deck, words, firstTryCorrect, seconds, mode]
    function recordSession(deck, words, firstTryCorrect, seconds, mode) {
        const log = read();
        log.sessions.push([Date.now(), deck, words, firstTryCorrect, Math.round(seconds), mode || "reading"]);
        write(log);
    }

    // Cards edited in the deck page: moves["deck|old"] = { to: "deck|new" or null (deleted), at }.
    // History follows the card to its new spelling or deck; a deleted card's history is ignored.
    function resolveKey(log, key) {
        for (let hops = 0; hops < 20; hops++) {
            const move = log.moves && log.moves[key];
            if (!move || move.to === key) return key;
            if (move.to === null) return null;
            key = move.to;
        }
        return key;
    }

    // Record that a card moved to another deck (or was deleted, when to is empty).
    function setMove(log, from, to) {
        log.moves[from] = { to, at: Date.now() };
        if (to) delete log.moves[to];   // the new place is a live card again (e.g. undo)
    }

    // The deck page changed a card: follow it (new word or deck), or forget it (deleted).
    function moveItem(fromDeck, fromWord, toDeck, toWord, item) {
        const log = read();
        const from = itemKey(fromDeck, fromWord);
        const to = toWord ? itemKey(toDeck, toWord) : null;
        if (from !== to) setMove(log, from, to);
        if (to && item) {
            log.items[to] = Object.assign({}, log.items[from] || {}, {
                word: item.word, reading: item.reading || "", meaning: item.meaning || "",
                example: item.example || "", translation: item.translation || "", deck: toDeck
            });
        }
        if (from !== to) delete log.items[from];
        write(log);
    }

    // Undo a delete: the card is back.
    function restoreItem(deck, word) {
        const log = read();
        const key = itemKey(deck, word);
        log.moves[key] = { to: key, at: Date.now() };
        write(log);
    }

    // Every word's answers in order (true = right, false = wrong), following moved cards.
    function historyByWord(log, deck) {
        const map = new Map();
        for (const a of log.answers) {
            const key = resolveKey(log, itemKey(a[1], a[2]));
            if (!key) continue;
            if (deck && key.slice(0, key.indexOf("|")) !== deck) continue;
            if (!map.has(key)) map.set(key, []);
            map.get(key).push(a[3]);
        }
        return map;
    }

    // Struggling: 2+ misses in the last 5 tries, unless the last 2 were both right.
    function isStruggling(results) {
        const recent = results.slice(-5);
        const misses = recent.filter(r => r === 0).length;
        const lastTwoRight = results.length >= 2 && results[results.length - 1] === 1 && results[results.length - 2] === 1;
        return misses >= 2 && !lastTwoRight;
    }

    // Learned: answered right at least twice, including the latest try.
    function isLearned(results) {
        const right = results.filter(r => r === 1).length;
        return right >= 2 && results[results.length - 1] === 1;
    }

    // Every word you keep getting wrong, in any deck (for the 苦手 deck).
    function strugglingItems() {
        const log = read();
        const items = [];
        for (const [key, results] of historyByWord(log)) {
            if (isStruggling(results) && log.items[key]) items.push(log.items[key]);
        }
        return items;
    }

    // The words you keep getting wrong in one deck.
    function strugglingWordSet(deck) {
        const log = read();
        const set = new Set();
        for (const [key, results] of historyByWord(log, deck)) {
            if (isStruggling(results)) set.add(key.slice(key.indexOf("|") + 1));
        }
        return set;
    }

    // How many words in a deck count as learned.
    function learnedCount(deck) {
        const log = read();
        let count = 0;
        for (const results of historyByWord(log, deck).values()) {
            if (isLearned(results)) count++;
        }
        return count;
    }

    // ---------------------------------------------------------------- 今日の分 (spaced repetition)
    // Every card sits in a box. Right answer: one box up. Wrong answer: back to box 1.
    // The box says how many days the card waits before it comes back.
    // Nothing is stored for this: it is worked out from the answers above each time.
    const BOX_DAYS = [1, 3, 7, 14, 30, 90];   // box 1 → 1 day, box 2 → 3 days, … box 6 → 90 days
    const KANJI = /[\u4E00-\u9FFF々]/g;        // one kanji character

    // Midnight at the start of a timestamp's day, in the phone's own time zone.
    function startOfDay(timestamp) {
        const date = new Date(timestamp);
        date.setHours(0, 0, 0, 0);
        return date.getTime();
    }

    // Midnight a number of days later (setDate copes with month ends and summer time).
    function addDays(dayStart, days) {
        const date = new Date(dayStart);
        date.setDate(date.getDate() + days);
        return date.getTime();
    }

    // Where each card of a deck stands: Map word → { box, due, firstDay }.
    // due = midnight of the day it comes back; firstDay = the day it was first answered.
    // Only the first answer of each day counts, and the Home quiz doesn't count.
    function cardSchedule(deck) {
        const log = read();
        const answers = [...log.answers].sort((a, b) => a[0] - b[0]);
        const cards = new Map();
        for (const [time, answerDeck, answerWord, ok, mode] of answers) {
            if (mode === "quiz") continue;
            const key = resolveKey(log, itemKey(answerDeck, answerWord));
            if (!key || key.slice(0, key.indexOf("|")) !== deck) continue;
            const word = key.slice(key.indexOf("|") + 1);
            const day = startOfDay(time);
            let card = cards.get(word);
            if (!card) {
                card = { box: 0, due: day, firstDay: day, lastDay: null };
                cards.set(word, card);
            }
            if (card.lastDay === day) continue;   // this card already counted today
            card.lastDay = day;
            card.box = ok === 1 ? Math.min(card.box + 1, BOX_DAYS.length) : 1;
            card.due = addDays(day, BOX_DAYS[card.box - 1]);
        }
        return cards;
    }

    // A shuffled copy of a list.
    function shuffled(list) {
        const copy = [...list];
        for (let i = copy.length - 1; i > 0; i--) {
            const j = Math.floor(Math.random() * (i + 1));
            [copy[i], copy[j]] = [copy[j], copy[i]];
        }
        return copy;
    }

    // Put new words that share a kanji next to each other, biggest families first
    // (食事, 食品, 食堂, then 手紙, 手当, …). Returns the words in that order.
    function groupByKanji(words) {
        // How many of the words use each kanji.
        const count = {};
        for (const item of words) {
            for (const kanji of new Set(item.word.match(KANJI) || [])) count[kanji] = (count[kanji] || 0) + 1;
        }
        // Each word joins the family of its most shared kanji (or stays on its own).
        const families = new Map();
        for (const item of shuffled(words)) {
            let family = item.word;
            for (const kanji of item.word.match(KANJI) || []) {
                if (count[kanji] >= 2 && (family === item.word || count[kanji] > count[family])) family = kanji;
            }
            if (!families.has(family)) families.set(family, []);
            families.get(family).push(item);
        }
        const ordered = [...families.values()].sort((a, b) => b.length - a.length);
        return ordered.flat();
    }

    // How many new cards (never answered before) were started today.
    function newCardsToday(schedule) {
        const today = startOfDay(Date.now());
        let count = 0;
        for (const card of schedule.values()) {
            if (card.firstDay === today) count++;
        }
        return count;
    }

    // 今日の分 for one deck: cards due today, plus a few new ones (newPerDay a day, from 設定).
    // words = the deck's cards. Returns { due: [cards], fresh: [cards], kanji: ["食", "手"] }.
    function todaysCards(deck, words, newPerDay) {
        const schedule = cardSchedule(deck);
        const today = startOfDay(Date.now());
        const due = [];
        const unseen = [];
        for (const item of words) {
            if (!item || !item.word) continue;
            const card = schedule.get(item.word);
            if (!card) unseen.push(item);
            else if (card.due <= today) due.push(item);
        }
        const newLeft = Math.max(0, newPerDay - newCardsToday(schedule));
        const fresh = groupByKanji(unseen).slice(0, newLeft);
        // The kanji that two or more of today's new words share (shown as 「食・手 でまとめて」).
        const count = {};
        for (const item of fresh) {
            for (const kanji of new Set(item.word.match(KANJI) || [])) count[kanji] = (count[kanji] || 0) + 1;
        }
        const kanji = Object.keys(count).filter(k => count[k] >= 2).slice(0, 3);
        return { due: shuffled(due), fresh, kanji };
    }

    // How many cards 今日の分 has for a deck, from its word count only (for Home's badge).
    function todayCount(deck, wordCount, newPerDay) {
        const schedule = cardSchedule(deck);
        const today = startOfDay(Date.now());
        let due = 0;
        for (const card of schedule.values()) {
            if (card.due <= today) due++;
        }
        const unseen = Math.max(0, wordCount - schedule.size);
        const newLeft = Math.max(0, newPerDay - newCardsToday(schedule));
        return due + Math.min(unseen, newLeft);
    }

    // How many cards 今日の分 will have on each of the next days if you don't study until then:
    // { "2026-12-30": 23, … }. The daily reminder uses it, because it comes while Tango is closed.
    function countsAhead(deck, wordCount, newPerDay, days) {
        const schedule = [...cardSchedule(deck).values()];
        const unseen = Math.max(0, wordCount - schedule.length);
        const today = startOfDay(Date.now());
        const startedToday = schedule.filter(card => card.firstDay === today).length;
        const counts = {};
        for (let i = 0; i < days; i++) {
            const day = addDays(today, i);
            const due = schedule.filter(card => card.due <= day).length;
            const newLeft = Math.max(0, newPerDay - (i === 0 ? startedToday : 0));
            counts[dayKey(day)] = due + Math.min(unseen, newLeft);
        }
        return counts;
    }

    // How many answers on each day: { "2026-12-14": 25, ... }.
    function dayCounts() {
        const counts = {};
        for (const a of read().answers) {
            const key = dayKey(a[0]);
            counts[key] = (counts[key] || 0) + 1;
        }
        return counts;
    }

    // How many days in a row you have studied (today, or up to yesterday, counts).
    function streak() {
        const counts = dayCounts();
        const today = new Date();
        let current = 0;
        const cursor = new Date(today.getFullYear(), today.getMonth(), today.getDate());
        const studiedToday = Boolean(counts[dayKey(cursor.getTime())]);
        if (!studiedToday) cursor.setDate(cursor.getDate() - 1);
        while (counts[dayKey(cursor.getTime())]) {
            current++;
            cursor.setDate(cursor.getDate() - 1);
        }

        let best = 0;
        let run = 0;
        let previous = null;
        Object.keys(counts).sort().forEach(key => {
            const [y, m, d] = key.split("-").map(Number);
            const date = new Date(y, m - 1, d);
            if (previous && (date - previous) / 86400000 === 1) run++;
            else run = 1;
            best = Math.max(best, run);
            previous = date;
        });
        return { current, best: Math.max(best, current), studiedToday };
    }

    // Share of right answers in the last few days (null if there were none).
    function accuracy(days) {
        const since = Date.now() - days * 86400000;
        const recent = read().answers.filter(a => a[0] >= since);
        if (!recent.length) return null;
        return Math.round(recent.filter(a => a[3] === 1).length / recent.length * 100);
    }

    // The whole log as text, for the backup on 記録.
    function exportJson() {
        return JSON.stringify(read());
    }

    // Load a backup: add its answers to this phone's log (nothing is lost).
    function importJson(text) {
        const incoming = JSON.parse(text);
        if (!incoming || !Array.isArray(incoming.answers)) throw new Error(window.t ? t("log.notTango") : "Not a Tango progress file.");
        const log = read();
        const seen = new Set(log.answers.map(a => `${a[0]}|${a[1]}|${a[2]}`));
        incoming.answers.forEach(a => {
            if (!seen.has(`${a[0]}|${a[1]}|${a[2]}`)) log.answers.push(a);
        });
        const seenSessions = new Set(log.sessions.map(s => `${s[0]}|${s[1]}`));
        (incoming.sessions || []).forEach(s => {
            if (!seenSessions.has(`${s[0]}|${s[1]}`)) log.sessions.push(s);
        });
        Object.assign(log.items, incoming.items || {});
        Object.assign(log.moves, incoming.moves || {});
        log.answers.sort((a, b) => a[0] - b[0]);
        log.sessions.sort((a, b) => a[0] - b[0]);
        write(log);
        return log.answers.length;
    }

    window.TangoLog = {
        recordAnswer, undoAnswer,
        amendLastAnswer,
        moveItem,
        restoreItem,
        recordSession,
        strugglingItems,
        strugglingWordSet,
        learnedCount,
        cardSchedule,
        todaysCards,
        todayCount,
        countsAhead,
        dayCounts,
        dayKey,
        streak,
        accuracy,
        exportJson,
        importJson,
        read
    };
})();
