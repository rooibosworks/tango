// The mascot explains: every line (or small block) marked with data-guide becomes a speech bubble with the
// mascot beside it. The words stay in the page's own HTML; this only adds the picture.
//
//   <p data-guide>{{ t("search.intro") }}</p>
//
// How it looks and moves is in cozy.css ("The mascot explains").
(function () {
    "use strict";

    const SIZE = 92;   // the whole friend, from ears to feet (cozy.css cuts off the empty sides)

    // Put the mascot beside one line of text.
    function addMascot(line) {
        const row = document.createElement("div");
        row.className = "guide";
        // A line that only shows on some screens hides its mascot with it.
        ["tg-desktop-only", "free-only"].forEach(name => { if (line.classList.contains(name)) row.classList.add(name); });
        line.before(row);

        const id = window.TangoMascot ? TangoMascot.current() : null;   // null: the mascot is turned off
        if (id) {
            const picture = document.createElement("span");
            picture.className = "guide-mascot";
            picture.setAttribute("aria-hidden", "true");
            picture.innerHTML = TangoMascot.svg(id, "happy", SIZE, { style: "village" });
            row.append(picture);
        }
        line.classList.add("guide-bubble");
        row.append(line);
    }

    document.querySelectorAll("[data-guide]").forEach(addMascot);
})();
