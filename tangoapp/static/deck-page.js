// Deck page (accounts only): every card in one deck, with search and filters.
// Tap a card to edit it in a sheet: fix any field, add an example with AI, move it to
// another deck or delete it (with undo). Progress follows the card (TangoLog.moveItem).
(function () {
    "use strict";

    const deckId = decodeURIComponent(location.pathname.split("/").filter(Boolean).pop() || "");
    const COLORS = { sakura: "var(--sakura)", peach: "var(--deck-peach)", sand: "var(--deck-sand)", cocoa: "var(--deck-cocoa)" };
    const listElement = document.getElementById("deck-list");
    const searchInput = document.getElementById("deck-search");
    const state = { deck: null, words: [], filter: "all", query: "" };

    const ui = () => window.TangoAccount.ui;
    const esc = value => ui().escapeHtml(String(value == null ? "" : value));

    // Call the server and get its JSON answer. If it says no, throw an error with its message.
    async function api(path, options = {}) {
        const response = await fetch(path, Object.assign({ headers: { "Content-Type": "application/json" }, cache: "no-store" }, options));
        let body = {};
        try { body = await response.json(); } catch (error) {}
        if (!response.ok) {
            const error = new Error(body.error || `HTTP ${response.status}`);
            error.status = response.status;
            throw error;
        }
        return body;
    }

    // This deck's name and colour, for the mascot's animation.
    const thisDeck = () => ({ name: state.deck.name, color: state.deck.color });

    const wordsUrl = (suffix = "") => `/api/decks/${encodeURIComponent(deckId)}/words${suffix}`;

    // ----- List -----
    function normalize(text) {
        return String(text || "").normalize("NFKC").toLowerCase().replace(/\s+/g, "");
    }

    // The top of the page: deck name, colour dot and word count.
    function renderHeader() {
        document.getElementById("deck-name").textContent = state.deck.name;
        document.getElementById("deck-dot").style.background = COLORS[state.deck.color] || COLORS.sakura;
        document.getElementById("deck-total").textContent = t("count.words", { n: state.words.length });
        document.title = `${state.deck.name} | Tango`;
    }

    // Draw the word list, applying the search box and the filter pills.
    function render() {
        const query = normalize(state.query);
        const weak = window.TangoLog ? TangoLog.strugglingWordSet(deckId) : new Set();
        const shown = state.words.filter(item => {
            if (state.filter === "weak" && !weak.has(item.word)) return false;
            if (state.filter === "noexample" && item.example) return false;
            if (!query) return true;
            return [item.word, item.reading, item.meaning].some(field => normalize(field).includes(query));
        });
        listElement.textContent = "";
        if (!shown.length) {
            const empty = document.createElement("p");
            empty.className = "deck-empty";
            empty.textContent = state.words.length ? t("edit.noMatch") : t("edit.empty");
            listElement.appendChild(empty);
            return;
        }
        const fragment = document.createDocumentFragment();
        shown.forEach(item => {
            const row = document.createElement("button");
            row.type = "button";
            row.className = "word-row";
            row.setAttribute("role", "listitem");
            row.innerHTML = `<b lang="ja">${esc(item.word)}</b><span><span lang="ja">${esc(item.reading)}</span> · ${esc(item.meaning)}</span>` +
                (weak.has(item.word) ? `<em class="tag">${esc(t("weak.title"))}</em>` : "") +
                `<svg class="tg-icon" aria-hidden="true"><use href="#i-chevron-right"/></svg>`;
            row.addEventListener("click", () => openEdit(item));
            fragment.appendChild(row);
        });
        listElement.appendChild(fragment);
    }

    // Load the deck and its words from the server, then draw them.
    async function load() {
        try {
            const data = await api(wordsUrl());
            state.deck = data.deck;
            state.words = data.words;
            renderHeader();
            render();
        } catch (error) {
            listElement.innerHTML = `<p class="deck-empty">${esc(t("edit.loadFailed", { detail: error.message }))}</p>`;
        }
    }

    // ----- Edit sheet -----
    const FIELDS = [
        ["word", "add.word", false],
        ["reading", "add.reading", false],
        ["meaning", "add.meaning", true],
        ["example", "add.example", true],
        ["translation", "add.translation", true]
    ];

    // The edit sheet for one card: fields, AI example button, move, delete, save.
    function openEdit(item) {
        const fields = FIELDS.map(([name, label, long]) => {
            const id = `edit-${name}`;
            const lang = name === "word" || name === "reading" || name === "example" ? ' lang="ja"' : "";
            const control = long
                ? `<textarea class="tg-input" id="${id}" name="${name}" rows="${name === "meaning" ? 2 : 2}"${lang}>${esc(item[name])}</textarea>`
                : `<input class="tg-input" id="${id}" name="${name}" value="${esc(item[name])}" autocomplete="off"${lang}>`;
            const ai = name === "example"
                ? `<button type="button" class="tg-btn tg-btn-secondary tg-btn-sm edit-ai hidden" data-ai><svg class="tg-icon" aria-hidden="true"><use href="#i-sparkle"/></svg><span>${esc(t("edit.ai"))}</span></button>`
                : "";
            return `<label class="tg-field-label" for="${id}">${esc(t(label))}</label>${control}${ai}`;
        }).join("");
        const { element, close } = ui().sheet(`
            <div class="edit-sheet">
                <h2>${esc(t("edit.title"))}</h2>
                ${fields}
                <p class="edit-status" role="status" data-status></p>
                <div class="edit-actions">
                    <button type="button" class="tg-btn tg-btn-secondary tg-btn-sm" data-move>${esc(t("edit.move"))}</button>
                    <button type="button" class="edit-delete" data-delete>${esc(t("edit.delete"))}</button>
                    <button type="button" class="tg-btn tg-btn-primary" data-save>${esc(t("common.save"))}</button>
                </div>
            </div>`, { tall: true, label: t("edit.title") });

        const value = name => element.querySelector(`[name="${name}"]`).value.trim();
        const status = element.querySelector("[data-status]");
        const setStatus = (text, error = false) => { status.textContent = text; status.classList.toggle("is-error", error); };
        const aiButton = element.querySelector("[data-ai]");

        // AI example: offered while the example field is empty.
        function syncAi() {
            const online = navigator.onLine !== false;
            aiButton.classList.toggle("hidden", Boolean(value("example")));
            aiButton.disabled = !online || aiButton.dataset.busy === "1";
            aiButton.querySelector("span").textContent = aiButton.dataset.busy === "1" ? t("edit.aiWorking") : online ? t("edit.ai") : t("edit.aiOffline");
        }
        element.querySelector('[name="example"]').addEventListener("input", syncAi);
        window.addEventListener("online", syncAi);
        window.addEventListener("offline", syncAi);
        syncAi();
        aiButton.addEventListener("click", async () => {
            if (!value("word") || !value("reading") || !value("meaning")) { setStatus(t("edit.required"), true); return; }
            aiButton.dataset.busy = "1";
            syncAi();
            setStatus("");
            try {
                const result = await api("/api/vocabulary/enrich-example", {
                    method: "POST",
                    body: JSON.stringify({ word: value("word"), reading: value("reading"), meaning: value("meaning") })
                });
                element.querySelector('[name="example"]').value = result.example || "";
                if (result.translation) element.querySelector('[name="translation"]').value = result.translation;
                setStatus(result.example ? t("edit.aiDone") : t("edit.aiFailed"), !result.example);
                if (result.example) TangoCheer.show({ title: t("wait.sayDone"), detail: t("edit.aiDone") });
            } catch (error) {
                setStatus(`${t("edit.aiFailed")} (${error.message})`, true);
            } finally {
                aiButton.dataset.busy = "";
                syncAi();
            }
        });

        element.querySelector("[data-save]").addEventListener("click", async () => {
            const body = {};
            FIELDS.forEach(([name]) => { body[name] = value(name); });
            if (!body.word || !body.reading || !body.meaning) { setStatus(t("edit.required"), true); return; }
            const button = element.querySelector("[data-save]");
            button.disabled = true;
            try {
                const result = await api(wordsUrl(`/${encodeURIComponent(item.id)}`), { method: "PUT", body: JSON.stringify(body) });
                if (window.TangoLog) TangoLog.moveItem(deckId, item.word, deckId, result.entry.word, result.entry);
                const index = state.words.indexOf(item);
                state.words[index] = Object.assign({}, result.entry, { id: result.id });
                close();
                render();
                TangoCheer.show({ title: t("cheer.saved"), detail: t("cheer.inDeck", { deck: thisDeck().name }), deck: thisDeck(), cards: [result.entry.word], move: "in" });
            } catch (error) {
                setStatus(error.message, true);
                button.disabled = false;
            }
        });

        element.querySelector("[data-move]").addEventListener("click", () => openMove(item, close));

        element.querySelector("[data-delete]").addEventListener("click", async () => {
            try {
                const result = await api(wordsUrl(`/${encodeURIComponent(item.id)}`), { method: "DELETE" });
                if (window.TangoLog) TangoLog.moveItem(deckId, item.word, null, null);
                state.words = state.words.filter(other => other !== item);
                close();
                renderHeader();
                render();
                TangoCheer.show({
                    title: t("cheer.deleted"), detail: t("edit.deleted", { word: item.word }),
                    deck: thisDeck(), cards: [item.word], move: "out", mood: "calm",
                    action: { label: t("import.undo"), run: () => undoDelete(result.entry) }
                });
            } catch (error) {
                setStatus(error.message, true);
            }
        });
    }

    // 元に戻す after deleting a card: put it back.
    async function undoDelete(entry) {
        try {
            await api(wordsUrl(), { method: "POST", body: JSON.stringify({ entry }) });
            if (window.TangoLog) TangoLog.restoreItem(deckId, entry.word);
            await load();
            TangoCheer.show({ title: t("cheer.undone"), detail: t("cheer.inDeck", { deck: thisDeck().name }), deck: thisDeck(), cards: [entry.word], move: "in" });
        } catch (error) {
            TangoCheer.sorry(t("err.undo"), error.message);
        }
    }

    // The 別のデッキへ移動 sheet: pick another deck for this card.
    function openMove(item, closeEdit) {
        const others = (window.TangoAccount.decks() || []).filter(deck => deck.id !== deckId);
        const rows = others.length
            ? others.map(deck => `<button type="button" class="tg-menu-row" data-to="${esc(deck.id)}"><span class="deck-dot" style="background:${COLORS[deck.color] || COLORS.sakura}"></span><span>${esc(deck.name)}</span></button>`).join("")
            : `<p class="tg-sheet-sub">${esc(t("edit.noOtherDeck"))}</p>`;
        const { element, close } = ui().sheet(`<h2>${esc(t("edit.moveTitle"))}</h2><p class="tg-sheet-sub" lang="ja">${esc(item.word)}</p><div class="move-list">${rows}</div>`, { label: t("edit.moveTitle") });
        element.querySelectorAll("[data-to]").forEach(button => button.addEventListener("click", async () => {
            const to = button.dataset.to;
            try {
                const result = await api(wordsUrl(`/${encodeURIComponent(item.id)}/move`), { method: "POST", body: JSON.stringify({ to }) });
                if (window.TangoLog) TangoLog.moveItem(deckId, item.word, to, item.word, result.entry);
                state.words = state.words.filter(other => other !== item);
                close();
                closeEdit();
                renderHeader();
                render();
                const target = others.find(deck => deck.id === to) || result.to;
                TangoCheer.show({ title: t("cheer.moved"), detail: t("edit.moved", { deck: target.name }), deck: target, from: thisDeck(), cards: [item.word], move: "over" });
            } catch (error) {
                TangoCheer.sorry(t("err.save"), error.message);
            }
        }));
    }

    // ----- Wiring -----
    searchInput.addEventListener("input", () => { state.query = searchInput.value; render(); });
    document.querySelectorAll(".deck-filter").forEach(button => button.addEventListener("click", () => {
        state.filter = button.dataset.filter;
        document.querySelectorAll(".deck-filter").forEach(other => other.setAttribute("aria-checked", String(other === button)));
        render();
    }));
    // ＋ 単語を追加 saves into this deck.
    document.getElementById("deck-add").addEventListener("click", () => {
        try { localStorage.setItem("tango-add-deck-v1", deckId); } catch (error) {}
    });
    window.addEventListener("tango:synced", () => { if (state.deck) render(); });

    (window.TangoAccount ? TangoAccount.ready : Promise.resolve()).then(load);
})();
