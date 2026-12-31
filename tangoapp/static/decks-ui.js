// Home-screen deck management for accounts: the ⋯ menu (rename, colour, 路線モード,
// export, import, delete), "＋ 新しいデッキ", and the import preview with undo.
// Used by index.html only when the server has accounts turned on.
(function () {
    "use strict";

    const COLORS = [
        { id: "sakura", css: "var(--sakura)", label: t("color.sakura") },
        { id: "peach", css: "var(--deck-peach)", label: t("color.peach") },
        { id: "sand", css: "var(--deck-sand)", label: t("color.sand") },
        { id: "cocoa", css: "var(--deck-cocoa)", label: t("color.cocoa") }
    ];
    let hooks = { onOpen() {}, onChanged() {}, onDeleted() {} };

    const A = () => window.TangoAccount;
    const ui = () => window.TangoAccount.ui;
    const esc = text => ui().escapeHtml(text);

    // The decks of the signed-in account.
    function decks() { return A().decks(); }
    // Find one deck by its ID.
    function deckById(id) { return decks().find(deck => deck.id === id); }

    // Call the server and get its JSON answer. If it says no, throw an error with its message.
    async function api(path, options = {}) {
        const response = await fetch(path, Object.assign({ headers: { "Content-Type": "application/json" } }, options));
        let body = null;
        try { body = await response.json(); } catch (error) { body = null; }
        if (!response.ok) {
            const error = new Error((body && body.error) || `HTTP ${response.status}`);
            error.body = body;
            error.status = response.status;
            throw error;
        }
        return body;
    }

    // Get the deck list again from the server and redraw the deck cards.
    async function refreshDecks() {
        const list = await api("/api/decks", { method: "GET", headers: {} });
        A().setDecks(list);
        render();
        return list;
    }

    // ----- Home list -----
    function render() {
        const stack = document.getElementById("deck-stack");
        if (!stack) return;
        const list = decks();
        stack.innerHTML = list.map(deck => `
            <div class="deck-item">
                <button type="button" class="tg-deck tg-deck-${esc(deck.color)}" data-deck="${esc(deck.id)}">
                    <div class="tg-deck-head">
                        <h3 class="tg-deck-title">${esc(deck.name)}</h3>
                        <span class="tg-deck-pct" data-role="percent"></span>
                    </div>
                    <div class="tg-deck-foot">
                        <span class="tg-chip" data-role="count">${t("count.words", { n: deck.count || 0 })}</span>
                        <span class="tg-deck-arrow" aria-hidden="true"><svg class="tg-icon"><use href="#i-arrow-right"/></svg></span>
                    </div>
                </button>
                <button type="button" class="deck-more${deck.color === "cocoa" ? " on-dark" : ""}" data-deck-more="${esc(deck.id)}" aria-label="${esc(t("deck.menu", { deck: deck.name }))}">⋯</button>
            </div>`).join("");
        let after = document.getElementById("deck-new-wrap");
        if (!after) {
            after = document.createElement("div");
            after.id = "deck-new-wrap";
            stack.after(after);
        }
        const empty = list.length === 0 || (list.length === 1 && !list[0].count);
        after.innerHTML = `<div class="deck-actions"><button type="button" class="deck-new" id="deck-new">＋ ${t("deck.new")}</button>` +
            `<a class="deck-new deck-recent" href="/recent">${t("recent.title")}</a></div>` +
            (empty ? `<p class="deck-empty-hint">${t("deck.emptyHint1")}<br><a href="/add-vocabulary" style="color:var(--sakura-ink);font-weight:700">${t("tab.add")}</a> ${t("deck.emptyHint2")}</p>` : "");
        after.querySelector("#deck-new").addEventListener("click", openNewDeck);
        hooks.onChanged(null);
    }

    // The four colour circles to pick a deck colour.
    function colorPicker(selected) {
        return `<div class="tg-colors" role="radiogroup" aria-label="${t("deck.color")}">${COLORS.map(color =>
            `<button type="button" class="tg-color" role="radio" aria-label="${color.label}" aria-checked="${color.id === selected}" data-color="${color.id}" style="background:${color.css}"></button>`
        ).join("")}</div>`;
    }

    // Make the colour circles tappable (only one stays picked).
    function wireColors(root) {
        root.querySelectorAll(".tg-color").forEach(button => button.addEventListener("click", () => {
            root.querySelectorAll(".tg-color").forEach(b => b.setAttribute("aria-checked", String(b === button)));
        }));
        return () => (root.querySelector('.tg-color[aria-checked="true"]') || {}).dataset?.color || "sakura";
    }

    // ----- ⋯ menu -----
    function openMenu(deckId) {
        const deck = deckById(deckId);
        if (!deck) return;
        const { element, close } = ui().sheet(`
            <h2>${esc(deck.name)}</h2>
            <p class="tg-sheet-sub">${t("count.words", { n: deck.count || 0 })}</p>
            <button type="button" class="tg-menu-row" data-act="words"><span class="tg-menu-icon">☰</span><span>${t("edit.menu")}<small>${t("edit.menuSub")}</small></span></button>
            <button type="button" class="tg-menu-row" data-act="rename"><span class="tg-menu-icon">✎</span>${t("deck.rename")}</button>
            <button type="button" class="tg-menu-row" data-act="line" role="switch" aria-checked="${deck.lineMode}"><span class="tg-menu-icon">🚇</span><span>${t("deck.lineMode")}<small>${t("deck.lineModeSub")}</small></span><span class="tg-switch${deck.lineMode ? " is-on" : ""}" aria-hidden="true"></span></button>
            <button type="button" class="tg-menu-row" data-act="export"><span class="tg-menu-icon">↓</span><span>${t("deck.export")}<small>${t("deck.exportSub")}</small></span></button>
            <button type="button" class="tg-menu-row" data-act="import"><span class="tg-menu-icon">↑</span><span>${t("deck.import")}<small>${t("deck.importSub")}</small></span></button>
            <button type="button" class="tg-menu-row is-danger" data-act="delete"><span class="tg-menu-icon">✕</span><span>${t("deck.delete")}<small>${t("deck.deleteSub")}</small></span></button>`,
        { label: t("deck.menu", { deck: deck.name }) });
        element.addEventListener("click", async event => {
            const row = event.target.closest("[data-act]");
            if (!row) return;
            const act = row.dataset.act;
            if (act === "line") {
                const next = !deckById(deckId).lineMode;
                row.setAttribute("aria-checked", String(next));
                row.querySelector(".tg-switch").classList.toggle("is-on", next);
                try {
                    await api(`/api/decks/${encodeURIComponent(deckId)}`, { method: "PATCH", body: JSON.stringify({ lineMode: next }) });
                    await refreshDecks();
                    hooks.onChanged(deckId, { lineMode: true });
                } catch (error) { TangoCheer.sorry(t("err.save"), error.message); }
                return;
            }
            close();
            if (act === "rename") openRename(deckId);
            if (act === "words") { TangoNav.go(`/deck/${encodeURIComponent(deckId)}`); return; }
            if (act === "export") {
                try {
                    const filename = await exportDeck(deckId);
                    TangoCheer.show({ title: t("cheer.exported"), detail: filename, deck: deckById(deckId) });
                } catch (error) { TangoCheer.sorry(t("err.export"), error.message); }
            }
            if (act === "import") pickFile(file => importIntoDeck(deckId, file));
            if (act === "delete") confirmDelete(deckId);
        });
    }

    // The 名前と色 sheet: rename a deck or change its colour.
    function openRename(deckId) {
        const deck = deckById(deckId);
        const { element, close } = ui().sheet(`
            <h2>${t("deck.nameColor")}</h2>
            <label class="tg-field-label" for="deck-name-input">${t("deck.name")}</label>
            <input class="tg-input" id="deck-name-input" maxlength="40" value="${esc(deck.name)}" autocomplete="off">
            <span class="tg-field-label">${t("deck.color")}</span>${colorPicker(deck.color)}
            <button type="button" class="tg-btn tg-btn-primary tg-btn-block" data-save>${t("common.save")}</button>`);
        const getColor = wireColors(element);
        element.querySelector("[data-save]").addEventListener("click", async () => {
            const name = element.querySelector("#deck-name-input").value.trim();
            if (!name) return;
            try {
                await api(`/api/decks/${encodeURIComponent(deckId)}`, { method: "PATCH", body: JSON.stringify({ name, color: getColor() }) });
                close();
                await refreshDecks();
                TangoCheer.show({ title: t("cheer.saved"), detail: t("deck.nameColor"), deck: deckById(deckId) });
            } catch (error) { TangoCheer.sorry(t("err.save"), error.message); }
        });
    }

    // ----- New deck -----
    function openNewDeck() {
        const used = new Set(decks().map(deck => deck.color));
        const color = (COLORS.find(c => !used.has(c.id)) || COLORS[0]).id;
        const { element, close } = ui().sheet(`
            <h2>${t("deck.new")}</h2>
            <label class="tg-field-label" for="new-deck-name">${t("deck.name")}</label>
            <input class="tg-input" id="new-deck-name" maxlength="40" placeholder="${t("deck.namePlaceholder")}" autocomplete="off">
            <span class="tg-field-label">${t("deck.color")}</span>${colorPicker(color)}
            <button type="button" class="tg-btn tg-btn-primary tg-btn-block" data-create>${t("deck.create")}</button>
            <button type="button" class="tg-link-btn" data-from-file>${t("deck.fromFile")}</button>`, { label: t("deck.new") });
        const getColor = wireColors(element);
        const nameInput = element.querySelector("#new-deck-name");
        element.querySelector("[data-create]").addEventListener("click", () => createDeck(nameInput.value.trim(), getColor(), null, close));
        element.querySelector("[data-from-file]").addEventListener("click", () => pickFile(async file => {
            const words = await parseFile(file);
            if (!words) return;
            const name = nameInput.value.trim() || file.name.replace(/\.json$/i, "");
            createDeck(name, getColor(), words, close);
        }));
    }

    // The first words of a list, for the cards that drop into the deck.
    function cardWords(words) {
        return Array.isArray(words) ? words.slice(0, 4).map(item => String((item && item.word) || "")) : [];
    }

    // Make a new deck (optionally with words from a file), then show it.
    async function createDeck(name, color, words, close) {
        if (!name) { TangoCheer.sorry(t("deck.needName")); return; }
        try {
            const deck = await api("/api/decks", { method: "POST", body: JSON.stringify({ name, color, words }) });
            close();
            await refreshDecks();
            TangoCheer.show({ title: t("cheer.newDeck"), detail: t("deck.created", { deck: deck.name }), deck: { name, color }, cards: cardWords(words), move: "in" });
            if (words) suggestLineMode(deck.id, words);
        } catch (error) {
            if (error.body && error.body.problems) showProblems(error.body);
            else TangoCheer.sorry(t("err.create"), error.message);
        }
    }

    // ----- Export -----
    async function exportDeck(deckId) {
        const deck = deckById(deckId);
        const response = await fetch(`/api/decks/${encodeURIComponent(deckId)}/export`, { cache: "no-store" });
        if (!response.ok) throw new Error(`HTTP ${response.status}`);
        const text = await response.text();
        const header = response.headers.get("Content-Disposition") || "";
        const match = header.match(/filename\*=UTF-8''([^;]+)/i);
        const filename = match ? decodeURIComponent(match[1]) : `${deck ? deck.name : "deck"}.json`;
        ui().download(filename, text);
        return filename;
    }

    // ----- Import -----
    function pickFile(callback) {
        const input = document.createElement("input");
        input.type = "file";
        input.accept = "application/json,.json";
        input.addEventListener("change", () => { if (input.files[0]) callback(input.files[0]); });
        input.click();
    }

    // Read a chosen file as JSON. If it isn't valid JSON, say which line is wrong.
    async function parseFile(file) {
        const text = await file.text();
        try {
            return JSON.parse(text);
        } catch (error) {
            const match = String(error.message).match(/position (\d+)/);
            let where = "";
            if (match) {
                const before = text.slice(0, Number(match[1]));
                where = t("json.line", { n: before.split("\n").length });
            }
            const message = where ? esc(t("json.badAt", { where })) : t("json.badFile");
            showWarning(t("json.bad"), `<p>${message}<br>${t("json.nothingChanged")}</p>`);
            return null;
        }
    }

    // A ⚠️ dialog with a title, some HTML and a 閉じる button.
    function showWarning(title, bodyHtml) {
        const { element, close } = ui().dialog(`
            <div class="tg-dialog-icon">⚠️</div>
            <h2>${title}</h2>
            ${bodyHtml}
            <button type="button" class="tg-btn tg-btn-primary" data-close>${t("common.close")}</button>`);
        element.querySelector("[data-close]").addEventListener("click", close);
    }

    // The server found problems in the file (missing fields, duplicates...): list them.
    function showProblems(body) {
        let list = (body.problems || []).map(problem => `<li>${esc(problem)}</li>`).join("");
        if (body.more) list += `<li>${t("json.more", { n: body.more })}</li>`;
        showWarning(t("json.problems"), `<p>${t("json.problemsSub")}</p><ul class="tg-problems">${list}</ul>`);
    }

    // What changed in one word: "<s>old</s> → <em>new</em>" for each field.
    function fieldsSummary(before, after) {
        const parts = [];
        ["reading", "meaning", "example", "translation"].forEach(field => {
            if ((before[field] || "") === (after[field] || "")) return;
            if (before[field]) {
                parts.push(`<s>${esc(before[field])}</s> → <em>${esc(after[field] || t("import.none"))}</em>`);
            } else {
                parts.push(`${t("import.added", { field: t("field." + field) })} <em>${esc(after[field])}</em>`);
            }
        });
        return parts.join("<br>") || t("import.other");
    }

    // One section of the import preview: a heading, then one row per word.
    // Returns "" when there are no words, so empty sections don't show.
    function importSection(heading, items, makeRow) {
        if (!items.length) return "";
        return `<p class="tg-import-sec">${heading}</p>` + items.map(makeRow).join("");
    }

    // Import a file into a deck: show what would change, then apply it if you agree.
    async function importIntoDeck(deckId, file) {
        const words = await parseFile(file);
        if (!words) return;
        let preview;
        try {
            preview = await api(`/api/decks/${encodeURIComponent(deckId)}/import/preview`, { method: "POST", body: JSON.stringify({ words }) });
        } catch (error) {
            if (error.body && error.body.problems) showProblems(error.body);
            else TangoCheer.sorry(t("err.check"), error.message);
            return;
        }
        const deck = deckById(deckId);
        const total = preview.changed.length + preview.added.length;

        // Changed words: what changes. New words: reading and meaning.
        // Words only in Tango: a tick box to remove them as well.
        const changedHtml = importSection(t("import.changed"), preview.changed, c =>
            `<div class="tg-import-item"><b lang="ja">${esc(c.after.word)}</b><span>${fieldsSummary(c.before, c.after)}</span></div>`);
        const addedHtml = importSection(t("import.addedSec"), preview.added, a =>
            `<div class="tg-import-item"><b lang="ja">${esc(a.word)}</b><span>${esc(a.reading)} · ${esc(a.meaning)}</span></div>`);
        const missingHtml = importSection(t("import.missingSec"), preview.missing, m =>
            `<label class="tg-import-item"><input type="checkbox" data-remove="${esc(m.word)}"><b lang="ja">${esc(m.word)}</b><span>${esc(m.reading)} · ${esc(m.meaning)}</span></label>`);
        const nothingHtml = !total && !preview.missing.length
            ? `<p class="tg-sheet-sub" style="margin-top:16px">${t("import.noChanges")}</p>` : "";

        const { element, close } = ui().sheet(`
            <h2>${t("import.title")}</h2>
            <p class="tg-sheet-sub">${esc(file.name)} → ${esc(deck.name)}</p>
            <div class="tg-pills">
                <span class="tg-pill is-changed">${t("import.nChanged", { n: preview.changed.length })}</span>
                <span class="tg-pill is-added">${t("import.nAdded", { n: preview.added.length })}</span>
                <span class="tg-pill is-missing">${t("import.nMissing", { n: preview.missing.length })}</span>
                <span class="tg-pill">${t("import.nSame", { n: preview.unchanged })}</span>
            </div>
            <div class="tg-import-body">
                ${changedHtml}
                ${addedHtml}
                ${missingHtml}
                ${nothingHtml}
            </div>
            <div class="tg-import-foot">
                <p>${t("import.undoNote")}</p>
                <button type="button" class="tg-btn tg-btn-primary" style="width:100%;min-height:50px" data-apply>${t("import.apply", { n: total })}</button>
            </div>`, { tall: true, label: t("import.title") });
        const applyButton = element.querySelector("[data-apply]");
        const updateCount = () => {
            const removing = element.querySelectorAll("[data-remove]:checked").length;
            applyButton.textContent = t("import.apply", { n: total + removing });
            applyButton.disabled = total + removing === 0;
        };
        element.addEventListener("change", updateCount);
        updateCount();
        applyButton.addEventListener("click", async () => {
            const remove = [...element.querySelectorAll("[data-remove]:checked")].map(box => box.dataset.remove);
            applyButton.disabled = true;
            try {
                const result = await api(`/api/decks/${encodeURIComponent(deckId)}/import/apply`, { method: "POST", body: JSON.stringify({ words, remove }) });
                close();
                await refreshDecks();
                hooks.onChanged(deckId, { words: true });
                TangoCheer.show({
                    title: t("cheer.imported"), detail: t("import.applied", { n: result.count }),
                    deck, cards: cardWords([...preview.added, ...preview.changed.map(change => change.after)]), move: "in",
                    action: { label: t("import.undo"), run: () => undoImport(deckId) }
                });
                if (!deck.lineMode) suggestLineMode(deckId, words);
            } catch (error) {
                applyButton.disabled = false;
                TangoCheer.sorry(t("err.apply"), error.message);
            }
        });
    }

    // 元に戻す after an import: put the deck back as it was.
    async function undoImport(deckId) {
        try {
            const result = await api(`/api/decks/${encodeURIComponent(deckId)}/import/undo`, { method: "POST", body: "{}" });
            await refreshDecks();
            hooks.onChanged(deckId, { words: true });
            TangoCheer.show({ title: t("cheer.undone"), detail: t("import.undone", { n: result.count }), deck: deckById(deckId) });
        } catch (error) { TangoCheer.sorry(t("err.undo"), error.message); }
    }

    // ----- 路線モード suggestion -----
    function suggestLineMode(deckId, words) {
        if (!window.TangoLines || !Array.isArray(words) || words.length < 5) return;
        const stations = words.filter(item => item && TangoLines.stopsFor(item.word).length).length;
        if (stations / words.length < 0.6) return;
        const deck = deckById(deckId);
        if (!deck || deck.lineMode) return;
        const { element, close } = ui().dialog(`
            <div class="tg-dialog-icon">🚇</div>
            <h2>${t("line.suggestTitle")}</h2>
            <p>${t("line.suggestBody1")}<br>${t("line.suggestBody2")}</p>
            <button type="button" class="tg-btn tg-btn-primary" data-on>${t("line.turnOn")}</button>
            <button type="button" class="tg-btn tg-btn-ghost" data-later>${t("common.later")}</button>`, { label: t("deck.lineMode") });
        element.querySelector("[data-later]").addEventListener("click", close);
        element.querySelector("[data-on]").addEventListener("click", async () => {
            close();
            try {
                await api(`/api/decks/${encodeURIComponent(deckId)}`, { method: "PATCH", body: JSON.stringify({ lineMode: true }) });
                await refreshDecks();
                hooks.onChanged(deckId, { lineMode: true });
                TangoCheer.show({ title: t("cheer.done"), detail: t("cheer.lineOn"), deck: deckById(deckId) });
            } catch (error) { TangoCheer.sorry(t("err.save"), error.message); }
        });
    }

    // ----- Delete -----
    function confirmDelete(deckId) {
        const deck = deckById(deckId);
        const fileName = deck.id === "main" ? "db.json" : `${deck.name}.json`;
        const { element, close } = ui().dialog(`
            <h2>${esc(t("deck.deleteTitle", { deck: deck.name }))}</h2>
            <p>${t("deck.deleteBody", { n: deck.count || 0 })}<br>${t("deck.deleteBackup", { file: `<b>${esc(fileName)}</b>` })}</p>
            <button type="button" class="tg-btn tg-btn-danger" data-delete>${t("deck.deleteConfirm")}</button>
            <button type="button" class="tg-btn tg-btn-ghost" data-cancel>${t("common.cancel")}</button>`, { label: t("deck.delete") });
        element.querySelector("[data-cancel]").addEventListener("click", close);
        element.querySelector("[data-delete]").addEventListener("click", async event => {
            event.currentTarget.disabled = true;
            try {
                await exportDeck(deckId);  // the backup comes first; if it fails nothing is deleted
                await api(`/api/decks/${encodeURIComponent(deckId)}`, { method: "DELETE" });
                close();
                await refreshDecks();
                hooks.onDeleted(deckId);
                TangoCheer.show({ title: t("cheer.deleted"), detail: `${t("deck.deleted", { deck: deck.name })} · ${t("deck.backupSaved")}`, mood: "calm" });
            } catch (error) {
                close();
                TangoCheer.sorry(t("err.delete"), error.message);
            }
        });
    }

    window.TangoDecksUI = {
        init(options) { hooks = Object.assign(hooks, options); },
        render,
        refresh: refreshDecks,
        openMenu,
        openNewDeck,
        isLineDeck(deckId) { const deck = deckById(deckId); return Boolean(deck && deck.lineMode); },
        deckName(deckId) { const deck = deckById(deckId); return deck ? deck.name : null; },
        deckCount(deckId) { const deck = deckById(deckId); return deck ? deck.count : null; }
    };
})();
