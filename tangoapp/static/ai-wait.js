// The mascot that waits with you while the AI works: it thinks out loud, shows how long
// it has been, and cheers when the answer is ready. The answer only appears after the cheer,
// so nothing is cut off halfway, however fast the AI was.
//
//   const wait = TangoWait.start(box);   // draws the mascot in this element
//   wait.update(job);                    // what the server says about the job, every time you ask
//   await wait.finish();                 // the cheer; then show the answer
//   wait.fail(message);                  // or: why it didn't work
//   wait.stop();                         // or: the page moved on, clear everything
(function () {
    "use strict";

    const LEAST_THINKING_MS = 1300;   // an instant answer still gets a moment of thinking
    const CHEER_MS = 1400;            // how long the cheer lasts
    const NEXT_WORD_MS = 3200;        // うーん… → なるほど → …

    const sleep = ms => new Promise(resolve => setTimeout(resolve, ms));

    // A new element with a class and, if given, some text.
    function make(tag, className, text = "") {
        const element = document.createElement(tag);
        element.className = className;
        element.textContent = text;
        return element;
    }

    // Start waiting in this box. small: only the mascot and one line (for the lesson card).
    function start(box, { small = false } = {}) {
        const startedAt = Date.now();
        let state = "thinking";       // thinking, writing, done or failed
        let limit = 30;               // after how many seconds the server stops the AI
        let face = "";                // the expression on screen now
        let word = "";                // the word in the bubble now

        const root = make("div", "ai-wait" + (small ? " is-small" : ""));
        const side = make("div", "ai-wait-side");
        const bubble = make("span", "ai-wait-bubble");
        const mascot = make("div", "ai-wait-mascot");
        const text = make("div", "ai-wait-text");
        const title = make("strong", "ai-wait-title");
        const time = make("span", "ai-wait-time");
        const thought = make("p", "ai-wait-thought hidden");
        const thoughtText = make("span", "");
        // Screen readers hear the title and the outcome, not every second and every thought.
        [side, time, thought].forEach(element => element.setAttribute("aria-hidden", "true"));
        side.append(bubble, mascot);
        thought.append(thoughtText);
        text.append(title, time, thought);
        root.append(side, text);
        box.replaceChildren(root);

        // Change the mascot's expression (the coloured dots when the mascot is turned off).
        function setFace(expression) {
            if (face === expression) return;
            face = expression;
            const id = window.TangoMascot ? TangoMascot.current() : null;
            if (id) mascot.innerHTML = TangoMascot.svg(id, expression, 92);
            else mascot.innerHTML = expression === "cheer" ? "" : '<div class="tg-dots"><span></span><span></span><span></span><span></span></div>';
        }
        // Change the word in the bubble; the new one fades in.
        function setWord(key) {
            if (word === key) return;
            word = key;
            bubble.textContent = t(key);
            bubble.classList.remove("is-new");
            void bubble.offsetWidth;   // so the fade starts again
            bubble.classList.add("is-new");
        }
        // Draw everything for this moment.
        function draw() {
            const passed = Date.now() - startedAt;
            const seconds = Math.floor(passed / 1000);
            root.dataset.state = state;
            if (state === "thinking") {
                const turn = Math.floor(passed / NEXT_WORD_MS);
                title.textContent = t("wait.thinking");
                time.textContent = t("wait.time", { s: seconds, left: Math.max(0, limit - seconds) });
                setFace(turn % 2 ? "happy" : "encourage");
                setWord("wait.say" + (turn % 4 + 1));
            } else if (state === "writing") {
                title.textContent = t("wait.writing");
                time.textContent = t("wait.soon");
                setFace("happy");
                setWord("wait.sayWriting");
            }
        }
        draw();
        const timer = setInterval(draw, 250);

        return {
            // Take over what the server says: thinking or writing, and the thoughts so far.
            update(job) {
                if (state !== "thinking" && state !== "writing") return;
                if (job.thinking_limit) limit = job.thinking_limit;
                if (job.writing) state = "writing";
                if (job.thinking && !small) {
                    thoughtText.textContent = job.thinking;
                    thought.classList.remove("hidden");
                }
                draw();
            },
            // The answer is here: cheer, and only then go on.
            async finish() {
                await sleep(Math.max(0, LEAST_THINKING_MS - (Date.now() - startedAt)));
                if (state === "stopped") return;
                clearInterval(timer);
                state = "done";
                root.dataset.state = state;
                title.textContent = t("wait.done");
                time.textContent = t("wait.doneIn", { s: Math.max(1, Math.round((Date.now() - startedAt) / 1000)) });
                thought.classList.add("hidden");
                setFace("cheer");
                setWord("wait.sayDone");
                await sleep(CHEER_MS);
            },
            // It didn't work: say why, with the tip.
            fail(message) {
                clearInterval(timer);
                state = "failed";
                root.dataset.state = state;
                title.textContent = t("wait.failed");
                time.textContent = "";
                thought.classList.remove("hidden");
                thought.removeAttribute("aria-hidden");
                thoughtText.textContent = message;
                setFace("encourage");
                setWord("wait.sayFailed");
            },
            // Forget about it (another card, another search).
            stop() {
                clearInterval(timer);
                state = "stopped";
                box.replaceChildren();
            }
        };
    }

    window.TangoWait = { start };
})();
