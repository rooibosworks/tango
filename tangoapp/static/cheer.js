// The mascot says that something worked: a word card drops into its deck, the mascot
// cheers, and only then the words appear. It plays at the bottom of the screen, above the
// tab bar, and never blocks a tap. How it looks and moves is in cozy.css ("The mascot confirms").
//
//   TangoCheer.show({
//       title: "保存したよ！",            // the big line in the bubble
//       detail: "My vocabulary",         // the small line (optional)
//       deck: { name, color },           // draws this deck (optional)
//       cards: ["募金"],                  // words on the cards that move (optional, 4 at most)
//       move: "in",                      // in: into the deck, out: out of it and away,
//                                        // over: from another deck, back: it bounces off
//       from: { color },                 // the other deck, for "over"
//       mood: "cheer",                   // cheer: hops and stars, calm: quiet, sorry: it failed
//       action: { label, run }           // a button such as 元に戻す (optional)
//   });
//   TangoCheer.sorry(title, detail);     // the short way to say that something failed
(function () {
    "use strict";

    const STAY_MS = 3000;          // how long the words stay
    const STAY_SORRY_MS = 5000;    // longer when there is a reason to read
    const STAY_ACTION_MS = 8000;   // and longest when there is a button to press
    const FADE_MS = 300;
    const NEXT_CARD_S = 0.16;      // several cards follow each other this quickly

    const COLORS = { sakura: "var(--sakura)", peach: "var(--deck-peach)", sand: "var(--deck-sand)", cocoa: "var(--deck-cocoa)" };
    const STAR = '<path d="M7 0l2 5 5 2-5 2-2 5-2-5-5-2 5-2z" fill="var(--deck-peach)"/>';
    const HEART = '<path d="M7 13C-3 6 2 0 7 4c5-4 10 2 0 9z" fill="var(--sakura)"/>';

    let layer = null;      // what is on the screen now
    let timers = [];       // when it starts to fade, and when it is taken away

    // A new element with a class and, if given, some text.
    function make(tag, className, text = "") {
        const element = document.createElement(tag);
        element.className = className;
        element.textContent = text;
        return element;
    }

    // Take away what is on the screen now.
    function clear() {
        timers.forEach(clearTimeout);
        timers = [];
        if (layer) layer.remove();
        layer = null;
    }

    // After how many seconds the card reaches the deck, so the mascot hops at that moment.
    function landingTime(move, cardCount) {
        if (move === "in") return 0.98 + (cardCount - 1) * NEXT_CARD_S;
        if (move === "over") return 1.13;
        if (move === "out" || move === "back") return 0.85;
        return 0.5;
    }

    // Eight little stars and hearts that fly outwards from the mascot.
    function addSparks(place) {
        for (let i = 0; i < 8; i++) {
            const angle = i * Math.PI / 4 + 0.3;
            const distance = i % 2 ? 72 : 90;
            const spark = make("span", "cheer-spark");
            spark.style.setProperty("--x", Math.cos(angle) * distance + "px");
            spark.style.setProperty("--y", Math.sin(angle) * distance + "px");
            spark.innerHTML = `<svg viewBox="0 0 14 14">${i % 2 ? HEART : STAR}</svg>`;
            place.append(spark);
        }
    }

    // The picture: the mascot, the cards, and the deck in front of them.
    function drawScene({ deck, cards, move, from, mood }) {
        const scene = make("div", "cheer-scene");
        scene.setAttribute("aria-hidden", "true");

        const id = window.TangoMascot ? TangoMascot.current() : null;   // null: the mascot is turned off
        if (id) {
            const peek = make("div", "cheer-peek");
            const mascot = make("div", "cheer-mascot");
            mascot.innerHTML = TangoMascot.svg(id, mood === "cheer" ? "cheer" : "encourage", deck ? 108 : 122);
            peek.append(mascot);
            scene.append(peek);
        }
        cards.forEach((word, index) => {
            const card = make("div", "cheer-card", word);
            card.lang = "ja";
            card.style.setProperty("--start", 0.4 + index * NEXT_CARD_S + "s");
            // Long words get smaller letters, so they stay on the card.
            if (word.length > 2) card.style.fontSize = word.length > 4 ? "12px" : "14px";
            scene.append(card);
        });
        if (move === "over") {
            const other = make("div", "cheer-from");
            other.style.background = COLORS[from && from.color] || COLORS.sand;
            scene.append(other);
        }
        if (deck) {
            const box = make("div", "cheer-deck");
            const front = make("div", "cheer-deck-front", deck.name || "");
            front.style.background = COLORS[deck.color] || COLORS.sakura;
            if (deck.color === "cocoa") front.style.color = "var(--on-deck-cocoa)";
            box.append(front);
            scene.append(box);
        }
        if (mood === "cheer") addSparks(scene);
        return scene;
    }

    // Play it. A new one takes the place of the one still on the screen.
    function show({ title, detail = "", deck = null, cards = [], move = "", from = null, mood = "cheer", action = null }) {
        clear();
        const words = deck ? cards.filter(Boolean).slice(0, 4) : [];
        const moving = words.length ? move : "";
        const landing = landingTime(moving, words.length);

        layer = make("div", `cheer is-${mood}` + (deck ? "" : " no-deck") + (moving ? ` move-${moving}` : ""));
        layer.style.setProperty("--landing", landing + "s");

        const bubble = make("div", "cheer-bubble");
        bubble.setAttribute("role", "status");
        bubble.append(make("strong", "", title));
        if (detail) bubble.append(make("span", "", detail));
        if (action) {
            const button = make("button", "cheer-action", action.label);
            button.type = "button";
            button.addEventListener("click", () => { clear(); action.run(); });
            bubble.append(button);
        }
        layer.append(drawScene({ deck, cards: words, move: moving, from, mood }), bubble);
        document.body.append(layer);

        const stay = action ? STAY_ACTION_MS : mood === "sorry" ? STAY_SORRY_MS : STAY_MS;
        const fadeAt = landing * 1000 + stay;
        timers = [
            setTimeout(() => layer.classList.add("is-leaving"), fadeAt),
            setTimeout(clear, fadeAt + FADE_MS)
        ];
    }

    // Something failed: no hop and no stars, just the mascot and the reason.
    function sorry(title, detail = "") {
        show({ title, detail, mood: "sorry" });
    }

    window.TangoCheer = { show, sorry, clear };
})();
