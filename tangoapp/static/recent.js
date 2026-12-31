// 最近の単語: the words you added lately, as puffy stickers in a sticker book.
// One month at a time, newest first. It opens on the newest month that has words, so an
// empty month goes back by itself. Swipe the page to turn it; tap a sticker to read it.
(function () {
    "use strict";

    // Where the nine stickers of a page land: left %, top %, width %, tilt. Uneven on purpose.
    const SPOTS = [[5, 3, 36, -12], [39, 1, 30, 9], [68, 7, 29, -5], [25, 27, 33, 7], [58, 29, 38, 13],
                   [3, 45, 31, 15], [35, 55, 32, -14], [66, 63, 31, -9], [7, 68, 36, -6]];
    const STAR = "M50 6Q56 6 63 30Q92 30 94 37Q96 44 74 60Q84 88 77 92Q71 96 50 79Q29 96 23 92Q16 88 26 60Q4 44 6 37Q8 30 37 30Q44 6 50 6Z";
    const eyes = y => `<g fill="var(--sticker-ink)"><circle cx="34" cy="${y}" r="3.5"/><circle cx="66" cy="${y}" r="3.5"/></g>`;
    const mouth = d => `<path d="${d}" fill="none" stroke="var(--sticker-ink)" stroke-width="2.5" stroke-linecap="round"/>`;
    // The sticker shapes: colour, outline, how far down the word sits, and extra drawing on top.
    const SHAPES = [
        { color: "pink", d: "M50 92C-22 52 4-4 34 8Q46 13 50 26Q54 13 66 8C96-4 122 52 50 92Z", top: 45 },
        { color: "yellow", d: STAR, top: 56 },
        { color: "red", d: "M50 94C24 90 4 58 9 36C13 18 34 18 50 24C66 18 87 18 91 36C96 58 76 90 50 94Z", top: 58,
          extra: `<path d="M50 28L30 12 45 16 50 3 55 16 70 12Z" fill="var(--sticker-leaf)" stroke="var(--sticker-leaf)" stroke-width="5" stroke-linejoin="round"/>` },
        { color: "blue", d: "M24 78C2 78 0 48 22 46C20 20 55 10 64 34C84 24 100 46 90 60C100 80 70 88 60 76C52 88 34 88 24 78Z", top: 58 },
        { color: "brown", d: "M50 20C58 20 65 22 70 25C78 8 100 18 88 36C100 58 88 90 50 90S0 58 12 36C0 18 22 8 30 25C35 22 42 20 50 20Z", top: 45,
          extra: eyes(68) + mouth("M44 74Q50 80 56 74") },
        { color: "purple", d: "M12 8L34 24Q50 18 66 24L88 8Q94 8 92 40C100 70 80 90 50 90S0 70 8 40Q6 8 12 8Z", top: 48,
          extra: eyes(70) + mouth("M43 73q4 5 7 0q4 5 7 0") },
        { color: "green", d: "M50 8C66 4 76 16 74 26C90 22 100 40 90 52C100 66 90 84 74 80C74 94 58 100 50 90C42 100 26 94 26 80C10 84 0 66 10 52C0 40 10 22 26 26C24 16 34 4 50 8Z", top: 52 },
        { color: "orange", d: "M50 8C78 8 96 26 94 52C92 78 74 92 50 92S8 78 6 52C4 26 22 8 50 8Z", top: 50 }
    ];

    const CALM = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    const book = document.getElementById("book");
    const buttons = { older: "older", newer: "newer", prev: "prev-page", next: "next-page" };
    Object.keys(buttons).forEach(key => { buttons[key] = document.getElementById(buttons[key]); });

    let months = [];       // [{ key: "2026-12", words: [...] }], newest first
    let monthAt = 0;       // which month is open
    let pageAt = 0;        // which page of that month
    let peeled = null;     // the open word card, if any
    let gradients = 0;     // each sticker's shine needs its own name

    // A new element with a class and, if given, some text.
    function make(tag, className, text = "") {
        const element = document.createElement(tag);
        element.className = className;
        element.textContent = text;
        return element;
    }

    // Play an animation and wait for its end. With "Reduce Motion" it is only a fade.
    function play(element, frames, duration, easing = "ease") {
        if (CALM) frames = [{ opacity: 0.3 }, { opacity: 1 }];
        return element.animate(frames, { duration, easing }).finished.catch(() => {});
    }

    // "December", or "December 2025" for another year.
    function monthName(key) {
        const [year, month] = key.split("-").map(Number);
        const options = year === new Date().getFullYear() ? { month: "long" } : { year: "numeric", month: "long" };
        return new Date(year, month - 1, 1).toLocaleDateString(window.TANGO_LANG, options);
    }

    // The day a word was added, or only its month when the day isn't known.
    function addedName(added) {
        if (added.length < 10) return monthName(added);
        const [year, month, day] = added.split("-").map(Number);
        return new Date(year, month - 1, day).toLocaleDateString(window.TANGO_LANG, { month: "long", day: "numeric" });
    }

    // The mascot under the book, and what it says.
    function say(text, mood) {
        document.getElementById("says").textContent = text;
        const id = window.TangoMascot && TangoMascot.current();
        const box = document.getElementById("mascot");
        box.hidden = !id;
        if (id) box.innerHTML = TangoMascot.svg(id, mood, 76, { style: "village" });
    }

    // One puffy sticker with its word. The same word always gets the same shape.
    function sticker(word, tag) {
        const code = [...word].reduce((sum, letter) => sum + letter.codePointAt(0), 0);
        const shape = SHAPES[code % SHAPES.length];
        const id = "shine" + gradients++;
        const color = `var(--sticker-${shape.color})`;
        const element = make(tag, "sticker");
        element.style.setProperty("--word-top", shape.top + "%");
        element.innerHTML = `<svg viewBox="0 0 100 100" preserveAspectRatio="none" aria-hidden="true">` +
            `<defs><radialGradient id="${id}" cx=".36" cy=".28" r=".85"><stop offset="0" style="stop-color:var(--sticker-edge)"/>` +
            `<stop offset=".4" style="stop-color:${color};stop-opacity:.75"/><stop offset="1" style="stop-color:${color}"/></radialGradient></defs>` +
            `<path d="${shape.d}" fill="var(--sticker-edge)" stroke="var(--sticker-edge)" stroke-width="11" stroke-linejoin="round"/>` +
            `<path d="${shape.d}" fill="url(#${id})"/>${shape.extra || ""}` +
            `<ellipse cx="30" cy="30" rx="11" ry="6" fill="var(--sticker-edge)" opacity=".9" transform="rotate(-35 30 30)"/></svg>`;
        const label = make("b", "", word);
        label.lang = "ja";
        element.append(label);
        return element;
    }

    // Make the word as big as fits on its sticker (long words get two lines).
    function fitWord(element, width) {
        const label = element.querySelector("b");
        label.style.fontSize = Math.max(13, Math.min(22, width * 0.76 / label.textContent.length)) + "px";
    }

    // Draw the open month and page. turn: 1 or -1 swings the new page in.
    function draw(turn = 0) {
        const month = months[monthAt];
        const pageCount = Math.max(1, Math.ceil(month.words.length / SPOTS.length));
        const heading = document.getElementById("month");
        heading.textContent = monthName(month.key);
        heading.append(make("small", "", t("recent.count", { n: month.words.length })));

        book.innerHTML = `<div class="rings">${"<i></i>".repeat(7)}</div><span class="tape is-top"></span><span class="tape is-bottom"></span>`;
        month.words.slice(pageAt * SPOTS.length, (pageAt + 1) * SPOTS.length).forEach((item, index) => {
            const [left, top, width, tilt] = SPOTS[index];
            const element = sticker(item.word, "button");
            element.type = "button";
            // A wide, low book (computers, small phones) makes the stickers smaller, so they stay on the page.
            const pixels = Math.min(book.clientWidth * width / 100, book.clientHeight * 0.3);
            Object.assign(element.style, { left: left + "%", top: top + "%", width: pixels + "px", rotate: tilt + "deg" });
            fitWord(element, pixels);
            element.addEventListener("click", () => peel(item, element));
            book.append(element);
        });

        document.getElementById("page-number").textContent = month.words.length ? `${pageAt + 1} / ${pageCount}` : "";
        document.getElementById("pages").classList.toggle("is-single", pageCount < 2);
        buttons.older.disabled = monthAt >= months.length - 1;
        buttons.newer.disabled = monthAt === 0;
        buttons.prev.disabled = pageAt === 0;
        buttons.next.disabled = pageAt >= pageCount - 1;
        if (turn) play(book, [{ transform: `perspective(900px) rotateY(${turn * 55}deg)`, opacity: 0.2 }, { transform: "none", opacity: 1 }], 280, "ease-out");
    }

    // Turn to the next (1) or the previous (-1) page.
    function turnPage(step) {
        const last = Math.ceil(months[monthAt].words.length / SPOTS.length) - 1;
        if (pageAt + step < 0 || pageAt + step > last) return;
        pageAt += step;
        draw(step);
    }

    // Open an earlier (1) or later (-1) month.
    function turnMonth(step) {
        if (monthAt + step < 0 || monthAt + step >= months.length) return;
        monthAt += step;
        pageAt = 0;
        draw(-step);
        say(t("recent.hello"), "happy");
    }

    // Peel a sticker off the page and show everything about its word.
    async function peel(item, element) {
        if (peeled) return;
        peeled = make("div", "peeled");
        await play(element, [{ transform: "none" }, { transform: "skew(-10deg, 4deg) scale(1.1) translateY(-8px)" }, { transform: "scale(1.3) translateY(-20px)", opacity: 0 }], 260, "ease-in");

        const card = make("div", "word-card");
        card.setAttribute("role", "dialog");
        card.setAttribute("aria-label", item.word);
        const big = sticker(item.word, "div");
        fitWord(big, window.innerHeight <= 700 ? 120 : 160);
        card.append(big);
        [["read", item.reading], ["mean", item.meaning], ["example", item.example], ["translation", item.translation]].forEach(([kind, text]) => {
            if (!text) return;
            const line = make("p", kind, text);
            line.lang = kind === "read" || kind === "example" ? "ja" : "en";
            card.append(line);
        });
        card.append(make("p", "", `${item.deck} ・ ${t("recent.added", { date: addedName(item.added) })}`));
        const close = make("button", "tg-btn tg-btn-primary", t("recent.back"));
        close.type = "button";

        // Put the sticker back on the page.
        const stickBack = () => {
            peeled.remove();
            peeled = null;
            play(element, [{ transform: "scale(1.4) translateY(-16px)" }, { transform: "scale(.92)", offset: 0.7 }, { transform: "none" }], 300);
            element.focus({ preventScroll: true });
        };
        close.addEventListener("click", stickBack);
        peeled.addEventListener("click", event => { if (event.target === peeled) stickBack(); });
        peeled.addEventListener("keydown", event => { if (event.key === "Escape") stickBack(); });
        peeled.append(card, close);
        document.body.append(peeled);
        play(card, [{ transform: "scale(.4)", opacity: 0 }, { transform: "scale(1.05)", opacity: 1, offset: 0.7 }, { transform: "none" }], 300);
        close.focus({ preventScroll: true });
    }

    // Get the words, sort them into months and open the newest month that has some.
    async function start() {
        let words;
        try {
            const response = await fetch("/api/recent");
            if (!response.ok) throw new Error("HTTP " + response.status);
            words = (await response.json()).words;
        } catch (error) {
            say(t("recent.error"), "encourage");
            return;
        }
        const byMonth = new Map();
        words.forEach(item => {
            const key = item.added.slice(0, 7);
            if (!byMonth.has(key)) byMonth.set(key, []);
            byMonth.get(key).push(item);
        });
        months = [...byMonth].sort((a, b) => b[0].localeCompare(a[0])).map(([key, list]) => ({ key, words: list }));
        if (!months.length) {
            say(t("recent.none"), "encourage");
            return;
        }
        const now = new Date();
        const thisMonth = `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}`;
        draw();
        say(months[0].key < thisMonth ? t("recent.emptyMonth", { now: monthName(thisMonth), month: monthName(months[0].key) }) : t("recent.hello"),
            months[0].key < thisMonth ? "encourage" : "happy");
        window.addEventListener("resize", () => draw());
    }

    buttons.older.addEventListener("click", () => turnMonth(1));
    buttons.newer.addEventListener("click", () => turnMonth(-1));
    buttons.prev.addEventListener("click", () => turnPage(-1));
    buttons.next.addEventListener("click", () => turnPage(1));

    // A sideways swipe on the book turns the page, and is not also a tap on a sticker.
    let from = null, swiped = false;
    book.addEventListener("pointerdown", event => { from = event.clientX; swiped = false; });
    window.addEventListener("pointerup", event => {
        if (from !== null && Math.abs(event.clientX - from) > 50) {
            swiped = true;
            turnPage(event.clientX < from ? 1 : -1);
        }
        from = null;
    });
    book.addEventListener("click", event => { if (swiped) event.stopPropagation(); swiped = false; }, true);
    document.addEventListener("keydown", event => {
        if (peeled || !months.length) return;
        if (event.key === "ArrowLeft") turnPage(-1);
        if (event.key === "ArrowRight") turnPage(1);
    });

    start();
})();
