// Tango mascots: six animal friends drawn as small SVGs (no image files), in three styles:
// ふわふわ (default), 村のなかま and クラシック. The choice is saved on this device. "random"
// (default) picks one per day, "none" hides them. The style is saved with the settings.
(function () {
    "use strict";

    const KEY = "tango-mascot-v1";
    const INK = "#3A2E31";
    const BLUSH = "#F2A7B4";
    const S = `stroke="${INK}" stroke-width="3.2" stroke-linejoin="round"`;

    // Draw the eyes, cheeks and mouth for an expression (happy, sad, sleepy...).
    function face(cx, cy, expr, { spread = 20, eyeR = 4.5, owl = false, mouthDy = 14 } = {}) {
        const lx = cx - spread;
        const rx = cx + spread;
        let out = "";
        if (owl) {
            [lx, rx].forEach(x => {
                out += `<circle cx="${x}" cy="${cy}" r="${eyeR * 3.2}" fill="#FFFFFF" stroke="${INK}" stroke-width="3"/>`;
            });
        }
        [lx, rx].forEach(x => {
            if (expr === "happy" || expr === "cheer") {
                out += `<path d="M${x - 6} ${cy + 2} Q${x} ${cy - 6} ${x + 6} ${cy + 2}" fill="none" stroke="${INK}" stroke-width="3.2" stroke-linecap="round"/>`;
            } else if (expr === "sleepy") {
                out += `<path d="M${x - 6} ${cy + 1} Q${x} ${cy + 5} ${x + 6} ${cy + 1}" fill="none" stroke="${INK}" stroke-width="3" stroke-linecap="round"/>`;
            } else {
                out += `<circle cx="${x}" cy="${cy}" r="${eyeR}" fill="${INK}"/><circle cx="${x + 1.6}" cy="${cy - 1.8}" r="1.5" fill="#FFFFFF"/>`;
            }
        });
        [lx - 9, rx + 9].forEach(x => {
            out += `<ellipse cx="${x}" cy="${cy + 9}" rx="7" ry="4.5" fill="${BLUSH}" opacity=".8"/>`;
        });
        const my = cy + mouthDy;
        if (expr === "cheer") {
            out += `<path d="M${cx - 7} ${my - 2} Q${cx} ${my + 10} ${cx + 7} ${my - 2} Z" fill="#E0707F" stroke="${INK}" stroke-width="2.6" stroke-linejoin="round"/>`;
        } else if (expr === "happy") {
            out += `<path d="M${cx - 6} ${my - 1} Q${cx - 3} ${my + 4} ${cx} ${my} Q${cx + 3} ${my + 4} ${cx + 6} ${my - 1}" fill="none" stroke="${INK}" stroke-width="2.6" stroke-linecap="round" stroke-linejoin="round"/>`;
        } else if (expr === "sleepy") {
            out += `<ellipse cx="${cx}" cy="${my + 1}" rx="3" ry="2.4" fill="none" stroke="${INK}" stroke-width="2.4"/>`;
        } else {
            out += `<path d="M${cx - 5} ${my} Q${cx} ${my + 5} ${cx + 5} ${my}" fill="none" stroke="${INK}" stroke-width="2.6" stroke-linecap="round"/>`;
        }
        return out;
    }

    // Little extras around the mascot: sparkles when cheering, "z z" when sleepy.
    function extras(expr) {
        if (expr === "cheer") {
            return `<path d="M168 30 l3 7 7 3 -7 3 -3 7 -3 -7 -7 -3 7 -3z" fill="#F5C542"/><path d="M32 46 l2 5 5 2 -5 2 -2 5 -2 -5 -5 -2 5 -2z" fill="#F2A7B4"/>`;
        }
        if (expr === "sleepy") {
            return `<text x="162" y="48" font-family="M PLUS Rounded 1c, sans-serif" font-size="20" font-weight="700" fill="#8D7A7F">z</text><text x="176" y="34" font-family="M PLUS Rounded 1c, sans-serif" font-size="14" font-weight="700" fill="#8D7A7F">z</text>`;
        }
        return "";
    }

    const DRAW = {
        bunny: e =>
            `<ellipse cx="78" cy="68" rx="13" ry="34" transform="rotate(-12 78 68)" fill="#FFFAFA" ${S}/>` +
            `<ellipse cx="78" cy="70" rx="6" ry="22" transform="rotate(-12 78 70)" fill="#F7C9D1"/>` +
            `<ellipse cx="122" cy="64" rx="13" ry="34" transform="rotate(14 122 64)" fill="#FFFAFA" ${S}/>` +
            `<ellipse cx="122" cy="68" rx="6" ry="22" transform="rotate(14 122 68)" fill="#F7C9D1"/>` +
            `<path d="M130 36 q8 -8 14 -1 q-2 10 -12 9 q-6 -3 -2 -8z" fill="#E7A0AE" stroke="${INK}" stroke-width="2.2"/>` +
            `<path d="M28 136 C28 84 172 84 172 136 C172 178 28 178 28 136Z" fill="#FFFAFA" ${S}/>` +
            face(100, 132, e) + extras(e),
        tanuki: e =>
            `<circle cx="62" cy="72" r="14" fill="#8A6A55" ${S}/><circle cx="138" cy="72" r="14" fill="#8A6A55" ${S}/>` +
            `<ellipse cx="100" cy="122" rx="66" ry="56" fill="#C29A7C" ${S}/>` +
            `<ellipse cx="100" cy="146" rx="34" ry="24" fill="#F3E3D3"/>` +
            `<ellipse cx="78" cy="116" rx="17" ry="13" fill="#6E5242"/><ellipse cx="122" cy="116" rx="17" ry="13" fill="#6E5242"/>` +
            `<path d="M98 56 q-22 -20 -6 -40 q20 12 6 40z" fill="#9CCB6B" stroke="${INK}" stroke-width="2.6"/><path d="M98 56 q-6 -18 -6 -40" stroke="${INK}" stroke-width="1.8" fill="none"/>` +
            face(100, 116, e, { spread: 22 }).replaceAll(`stroke="${INK}" stroke-width="3.2" stroke-linecap="round"/>`, `stroke="#FFFFFF" stroke-width="3.2" stroke-linecap="round"/>`).replaceAll(`stroke="${INK}" stroke-width="3" stroke-linecap="round"/>`, `stroke="#FFFFFF" stroke-width="3" stroke-linecap="round"/>`) + extras(e),
        shiba: e =>
            `<path d="M50 78 L58 36 L86 62Z" fill="#E7A66B" ${S}/><path d="M150 78 L142 36 L114 62Z" fill="#E7A66B" ${S}/>` +
            `<path d="M58 70 L62 48 L76 62Z" fill="#F7C9D1"/><path d="M142 70 L138 48 L124 62Z" fill="#F7C9D1"/>` +
            `<rect x="38" y="58" width="124" height="112" rx="56" fill="#E7A66B" ${S}/>` +
            `<path d="M58 132 C58 112 142 112 142 132 C142 162 58 162 58 132Z" fill="#FFF6EC"/>` +
            `<ellipse cx="100" cy="128" rx="6" ry="4.5" fill="${INK}"/>` +
            `<ellipse cx="78" cy="96" rx="5" ry="3" fill="#FFF6EC"/><ellipse cx="122" cy="96" rx="5" ry="3" fill="#FFF6EC"/>` +
            face(100, 108, e, { spread: 24, mouthDy: 30 }) + extras(e),
        // Owl: milk-tea brown with a sakura scarf.
        owl: e =>
            `<path d="M52 62 L62 36 L80 56Z" fill="#B8916E" ${S}/><path d="M148 62 L138 36 L120 56Z" fill="#B8916E" ${S}/>` +
            `<ellipse cx="100" cy="114" rx="62" ry="66" fill="#D9B999" ${S}/>` +
            `<ellipse cx="100" cy="138" rx="36" ry="30" fill="#F8EDE1"/>` +
            `<path d="M44 150 Q100 170 156 150 L156 162 Q100 182 44 162Z" fill="#C87985" ${S}/>` +
            face(100, 100, e, { spread: 24, owl: true, mouthDy: 40 }) +
            `<path d="M94 112 L106 112 L100 122Z" fill="#F0A23A" stroke="${INK}" stroke-width="2.2" stroke-linejoin="round"/>` + extras(e),
        hamster: e =>
            `<circle cx="64" cy="66" r="14" fill="#F1CFA6" ${S}/><circle cx="136" cy="66" r="14" fill="#F1CFA6" ${S}/>` +
            `<circle cx="64" cy="66" r="7" fill="#F7C9D1"/><circle cx="136" cy="66" r="7" fill="#F7C9D1"/>` +
            `<ellipse cx="100" cy="120" rx="72" ry="58" fill="#F1CFA6" ${S}/>` +
            `<ellipse cx="100" cy="140" rx="48" ry="34" fill="#FFF8EE"/>` +
            `<circle cx="52" cy="126" r="20" fill="#F6DCBB"/><circle cx="148" cy="126" r="20" fill="#F6DCBB"/>` +
            `<g transform="rotate(-8 100 156)"><rect x="80" y="146" width="40" height="26" rx="5" fill="#FFFFFF" ${S}/><text x="100" y="165" text-anchor="middle" font-family="M PLUS Rounded 1c, sans-serif" font-size="14" font-weight="700" fill="${INK}">単</text></g>` +
            `<ellipse cx="80" cy="158" rx="7" ry="5" fill="#F1CFA6" ${S}/><ellipse cx="120" cy="158" rx="7" ry="5" fill="#F1CFA6" ${S}/>` +
            face(100, 110, e, { spread: 20, mouthDy: 13 }) + extras(e),
        neko: e =>
            `<path d="M46 84 L54 38 L88 64Z" fill="#F6F1F2" ${S}/><path d="M154 84 L146 38 L112 64Z" fill="#F6F1F2" ${S}/>` +
            `<path d="M56 74 L59 50 L77 64Z" fill="#F7C9D1"/><path d="M144 74 L141 50 L123 64Z" fill="#F7C9D1"/>` +
            `<ellipse cx="100" cy="118" rx="68" ry="56" fill="#F6F1F2" ${S}/>` +
            `<path d="M80 76 q6 8 0 16 M100 72 v18 M120 76 q-6 8 0 16" stroke="#D9B8C0" stroke-width="3" fill="none" stroke-linecap="round"/>` +
            `<path d="M34 122 h22 M36 132 h20 M144 122 h22 M144 132 h20" stroke="${INK}" stroke-width="2" stroke-linecap="round"/>` +
            face(100, 114, e, { spread: 22 }) + extras(e)
    };

    // ------------------------------------------------------------------ the newer styles
    // ふわふわ (fluffy, the default): just the head, like a plush toy, no outlines.
    // 村のなかま (village): the whole friend, a big head on a small body in clothes.
    // Both use these colours: fur, its shade, a soft outline, inner ears, muzzle, clothes.
    const LOOKS = {
        bunny: { fur: "#FFF7F4", shade: "#EAD6D2", line: "#C9A9A4", inner: "#F6C3CC", muzzle: "#FFFFFF", outfit: "#B7BD8C", outfit2: "#9AA06F", ears: "long" },
        tanuki: { fur: "#C9A27F", shade: "#A9825F", line: "#7E5E45", inner: "#7E5E45", muzzle: "#F4E6D6", outfit: "#E6C47A", outfit2: "#C9A85C", ears: "round", mask: true, leaf: true },
        shiba: { fur: "#E8A86C", shade: "#C98A52", line: "#9C6537", inner: "#F6C3CC", muzzle: "#FFF4E6", outfit: "#7FA6C9", outfit2: "#6489AD", ears: "point" },
        owl: { fur: "#D9B999", shade: "#BE9C79", line: "#8E6E50", inner: "#BE9C79", muzzle: "#F8EDE1", outfit: "#C87985", outfit2: "#A85F6B", ears: "tuft", owl: true },
        hamster: { fur: "#F1CFA6", shade: "#DDB283", line: "#B48659", inner: "#F6C3CC", muzzle: "#FFF8EE", outfit: "#EDB298", outfit2: "#D49579", ears: "small", cheeks: true },
        neko: { fur: "#F6F1F2", shade: "#DED3D5", line: "#B4A2A6", inner: "#F6C3CC", muzzle: "#FFFFFF", outfit: "#C87985", outfit2: "#A85F6B", ears: "cat", whiskers: true }
    };

    // The ears, drawn behind a head centred at (cx, cy) with size r.
    function newEars(look, cx, cy, r, fill, line, width) {
        const edge = `stroke="${line}" stroke-width="${width}" stroke-linejoin="round"`;
        if (look.ears === "long") {
            return [[-0.38, -10], [0.4, 14]].map(([dx, turn]) => {
                const x = cx + dx * r, y = cy - r * 1.13;
                return `<ellipse cx="${x}" cy="${y}" rx="${r * .24}" ry="${r * .62}" transform="rotate(${turn} ${x} ${y})" fill="${fill}" ${edge}/>` +
                    `<ellipse cx="${x}" cy="${y + r * .05}" rx="${r * .11}" ry="${r * .42}" transform="rotate(${turn} ${x} ${y})" fill="${look.inner}"/>`;
            }).join("");
        }
        if (look.ears === "round" || look.ears === "small") {
            const size = look.ears === "small" ? .26 : .3;
            return [-1, 1].map(d => `<circle cx="${cx + d * r * .68}" cy="${cy - r * .7}" r="${r * size}" fill="${fill}" ${edge}/>` +
                `<circle cx="${cx + d * r * .68}" cy="${cy - r * .7}" r="${r * size * .55}" fill="${look.inner}"/>`).join("");
        }
        if (look.ears === "point" || look.ears === "cat") {
            const tip = look.ears === "cat" ? 1.3 : 1.36;
            return [-1, 1].map(d => `<path d="M${cx + d * r} ${cy - r * .42} L${cx + d * r * .78} ${cy - r * tip} L${cx + d * r * .28} ${cy - r * .86}Z" fill="${fill}" ${edge}/>` +
                `<path d="M${cx + d * r * .88} ${cy - r * .55} L${cx + d * r * .76} ${cy - r * (tip - .2)} L${cx + d * r * .46} ${cy - r * .82}Z" fill="${look.inner}"/>`).join("");
        }
        // The owl's feather tufts.
        return [-1, 1].map(d => `<path d="M${cx + d * r * .95} ${cy - r * .45} L${cx + d * r * .82} ${cy - r * 1.25} L${cx + d * r * .4} ${cy - r * .85}Z" fill="${look.shade}" ${edge}/>`).join("");
    }

    // The face for an expression: eyes, muzzle, cheeks, nose, mouth, and each animal's touches.
    function newFace(look, cx, cy, r, expr, outlined) {
        const spread = r * .36, eyeY = cy - r * .02, eye = r * .085;
        let out = "";
        if (look.mask) out += [-1, 1].map(d => `<ellipse cx="${cx + d * spread}" cy="${eyeY + r * .02}" rx="${r * .24}" ry="${r * .19}" fill="${look.inner}" opacity=".85"/>`).join("");
        if (look.owl) out += [-1, 1].map(d => `<circle cx="${cx + d * spread}" cy="${eyeY}" r="${r * .25}" fill="#FFFFFF"${outlined ? ` stroke="${look.line}" stroke-width="2"` : ""}/>`).join("");
        // Closed eyes are white on the tanuki's dark mask.
        const lid = look.mask ? "#FFFFFF" : INK;
        [-1, 1].forEach(d => {
            const x = cx + d * spread;
            if (expr === "happy" || expr === "cheer") {
                out += `<path d="M${x - eye * 1.5} ${eyeY + eye * .6} Q${x} ${eyeY - eye * 1.6} ${x + eye * 1.5} ${eyeY + eye * .6}" fill="none" stroke="${lid}" stroke-width="${r * .06}" stroke-linecap="round"/>`;
            } else if (expr === "sleepy") {
                out += `<path d="M${x - eye * 1.5} ${eyeY} Q${x} ${eyeY + eye * 1.2} ${x + eye * 1.5} ${eyeY}" fill="none" stroke="${lid}" stroke-width="${r * .055}" stroke-linecap="round"/>`;
            } else {
                out += `<ellipse cx="${x}" cy="${eyeY}" rx="${eye}" ry="${eye * 1.3}" fill="${INK}"/><circle cx="${x + eye * .35}" cy="${eyeY - eye * .5}" r="${eye * .38}" fill="#FFFFFF"/>`;
            }
        });
        const muzzleY = cy + r * .32;
        out += look.owl
            ? `<ellipse cx="${cx}" cy="${cy + r * .42}" rx="${r * .42}" ry="${r * .3}" fill="${look.muzzle}"/>`
            : `<ellipse cx="${cx}" cy="${muzzleY}" rx="${r * .32}" ry="${r * .22}" fill="${look.muzzle}"/>`;
        if (look.cheeks) out += [-1, 1].map(d => `<circle cx="${cx + d * r * .62}" cy="${cy + r * .3}" r="${r * .22}" fill="${look.muzzle}" opacity=".9"/>`).join("");
        out += [-1, 1].map(d => `<ellipse cx="${cx + d * r * .6}" cy="${cy + r * .2}" rx="${r * .13}" ry="${r * .075}" fill="${BLUSH}" opacity=".75"/>`).join("");
        if (look.owl) {
            out += `<path d="M${cx - r * .08} ${cy + r * .16} L${cx + r * .08} ${cy + r * .16} L${cx} ${cy + r * .3}Z" fill="#F0A23A"/>`;
        } else {
            const pinkNose = look.ears === "long" || look.ears === "cat" || look.ears === "small";
            out += `<ellipse cx="${cx}" cy="${muzzleY - r * .1}" rx="${r * .07}" ry="${r * .05}" fill="${pinkNose ? "#E39AA8" : INK}"/>`;
        }
        const mouthY = muzzleY + r * .02, w = r * .1;
        if (expr === "cheer") {
            out += `<path d="M${cx - w * 1.1} ${mouthY} Q${cx} ${mouthY + w * 1.9} ${cx + w * 1.1} ${mouthY} Z" fill="#E0707F"/>`;
        } else if (expr === "sleepy") {
            out += `<ellipse cx="${cx}" cy="${mouthY + w * .4}" rx="${w * .4}" ry="${w * .32}" fill="none" stroke="${INK}" stroke-width="${r * .035}"/>`;
        } else {
            out += `<path d="M${cx - w} ${mouthY} Q${cx - w * .5} ${mouthY + w * .8} ${cx} ${mouthY + w * .1} Q${cx + w * .5} ${mouthY + w * .8} ${cx + w} ${mouthY}" fill="none" stroke="${INK}" stroke-width="${r * .035}" stroke-linecap="round"/>`;
        }
        if (look.whiskers) out += [-1, 1].map(d => `<path d="M${cx + d * r * .42} ${muzzleY} h${d * r * .3} M${cx + d * r * .42} ${muzzleY + r * .1} h${d * r * .26}" stroke="${look.line}" stroke-width="${r * .025}" stroke-linecap="round"/>`).join("");
        if (look.leaf) out += `<path d="M${cx} ${cy - r * .92} q${-r * .32} ${-r * .3} ${-r * .08} ${-r * .62} q${r * .3} ${r * .18} ${r * .08} ${r * .62}z" fill="#9CCB6B"/>` +
            `<path d="M${cx} ${cy - r * .92} q${-r * .08} ${-r * .3} ${-r * .08} ${-r * .62}" stroke="#6F9A45" stroke-width="${r * .03}" fill="none"/>`;
        return out;
    }

    // ふわふわ: the head alone, lit from the top left, with a soft shadow below.
    function drawFluffy(id, expr) {
        const look = LOOKS[id], cx = 100, cy = 118, r = 60, light = `tango-fluffy-${id}`;
        // Darker ears for the bunny and the cat, so they show without outlines.
        const earFill = look.ears === "long" || look.ears === "cat" ? look.shade : look.fur;
        return `<defs><radialGradient id="${light}" cx=".38" cy=".3" r=".85"><stop offset="0" stop-color="#FFFFFF" stop-opacity=".55"/>` +
            `<stop offset=".45" stop-color="${look.fur}" stop-opacity="0"/><stop offset="1" stop-color="${look.shade}" stop-opacity=".9"/></radialGradient></defs>` +
            `<ellipse cx="100" cy="190" rx="54" ry="6" fill="${INK}" opacity=".08"/>` +
            newEars(look, cx, cy, r, earFill, look.shade, 3) +
            `<ellipse cx="${cx}" cy="${cy}" rx="${r * 1.08}" ry="${r * .98}" fill="${look.fur}"/>` +
            `<ellipse cx="${cx}" cy="${cy}" rx="${r * 1.08}" ry="${r * .98}" fill="url(#${light})"/>` +
            newFace(look, cx, cy, r, expr, false) + extras(expr);
    }

    // 村のなかま: the whole friend, with clothes, little arms and feet (and a tail for some).
    function drawVillage(id, expr) {
        const look = LOOKS[id], cx = 100, cy = 88, r = 46;
        const edge = `stroke="${look.line}" stroke-width="2.6" stroke-linejoin="round"`;
        let out = `<ellipse cx="100" cy="190" rx="42" ry="6" fill="${INK}" opacity=".08"/>`;
        out += `<ellipse cx="86" cy="182" rx="11" ry="7" fill="${look.fur}" ${edge}/><ellipse cx="114" cy="182" rx="11" ry="7" fill="${look.fur}" ${edge}/>`;
        out += `<path d="M70 176 Q68 132 100 128 Q132 132 130 176 Q100 184 70 176Z" fill="${look.outfit}" ${edge}/>`;
        // Overalls for the tanuki and the hamster, a shirt with a collar for the others.
        if (id === "tanuki" || id === "hamster") {
            out += `<path d="M80 140 L80 176 M120 140 L120 176" stroke="${look.outfit2}" stroke-width="5"/><rect x="88" y="150" width="24" height="16" rx="4" fill="${look.outfit2}"/>`;
        } else {
            out += `<path d="M88 132 L100 146 L112 132" fill="none" stroke="${look.outfit2}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>`;
        }
        // Wings for the owl, little arms for the others.
        out += look.owl
            ? `<path d="M70 150 q-16 10 -8 24 q10 -2 12 -14z M130 150 q16 10 8 24 q-10 -2 -12 -14z" fill="${look.shade}" ${edge}/>`
            : `<ellipse cx="66" cy="156" rx="9" ry="13" transform="rotate(20 66 156)" fill="${look.fur}" ${edge}/><ellipse cx="134" cy="156" rx="9" ry="13" transform="rotate(-20 134 156)" fill="${look.fur}" ${edge}/>`;
        if (id === "tanuki") out += `<ellipse cx="146" cy="170" rx="12" ry="16" transform="rotate(30 146 170)" fill="${look.shade}" ${edge}/>`;
        if (id === "neko") out += `<path d="M130 172 q26 -2 20 -30" fill="none" stroke="${look.line}" stroke-width="9" stroke-linecap="round"/><path d="M130 172 q26 -2 20 -30" fill="none" stroke="${look.fur}" stroke-width="5" stroke-linecap="round"/>`;
        // The head, with a little shade below and a shine on top.
        out += newEars(look, cx, cy, r, look.fur, look.line, 2.6);
        out += `<ellipse cx="${cx}" cy="${cy}" rx="${r * 1.08}" ry="${r * .98}" fill="${look.fur}" ${edge}/>`;
        out += `<ellipse cx="${cx}" cy="${cy + r * .55}" rx="${r * .95}" ry="${r * .4}" fill="${look.shade}" opacity=".25"/>`;
        out += `<ellipse cx="${cx - r * .42}" cy="${cy - r * .5}" rx="${r * .22}" ry="${r * .12}" fill="#FFFFFF" opacity=".55" transform="rotate(-25 ${cx - r * .42} ${cy - r * .5})"/>`;
        return out + newFace(look, cx, cy, r, expr, true) + extras(expr);
    }

    // The mascot styles, in the order 設定 shows them. ふわふわ is the default.
    const STYLES = [
        { id: "fluffy", name: t("mascot.styleFluffy") },
        { id: "village", name: t("mascot.styleVillage") },
        { id: "classic", name: t("mascot.styleClassic") }
    ];

    // The style picked on the mascot page (saved with the other settings, so it syncs).
    function getStyle() {
        const value = window.TangoSettings && TangoSettings.get("mascotStyle");
        return STYLES.some(item => item.id === value) ? value : "fluffy";
    }

    // Remember the style picked on the mascot page.
    function setStyle(value) {
        if (window.TangoSettings) TangoSettings.set("mascotStyle", value);
    }

    // The village friends' heads sit higher, so the summer hat and winter scarf move up with them.
    const ACCESSORY_SHIFT = { village: { summer: -14, winter: -22 } };

    // Seasonal touches: a small accessory per season (drawn over any mascot), switchable in 設定.
    function season(date = new Date()) {
        const m = date.getMonth() + 1;
        if (m >= 3 && m <= 5) return "spring";
        if (m >= 6 && m <= 8) return "summer";
        if (m >= 9 && m <= 11) return "autumn";
        return "winter";
    }

    // The points of a star-shaped leaf (for the autumn decoration).
    function leafPoints(cx, cy) {
        const pts = [];
        for (let i = 0; i < 10; i++) {
            const r = i % 2 === 0 ? 16 : 7;
            const a = -Math.PI / 2 + i * Math.PI / 5;
            pts.push(`${(cx + r * Math.cos(a)).toFixed(1)},${(cy + r * Math.sin(a)).toFixed(1)}`);
        }
        return pts.join(" ");
    }

    const ACCESSORY = {
        spring: `<path d="M150 40 q6 -10 14 -4 q-1 10 -10 10z" fill="#F2A7B4" stroke="${INK}" stroke-width="2"/>` +
            `<path d="M158 48 q10 -2 12 6 q-8 6 -14 0z" fill="#F7C9D1" stroke="${INK}" stroke-width="2"/>` +
            `<path d="M146 52 q-4 9 4 12 q6 -6 2 -12z" fill="#F7C9D1" stroke="${INK}" stroke-width="2"/>` +
            `<circle cx="154" cy="50" r="3" fill="#E39AA8"/>`,
        summer: `<ellipse cx="100" cy="62" rx="58" ry="12" fill="#E6C47A" stroke="${INK}" stroke-width="3"/>` +
            `<path d="M70 60 Q72 30 100 30 Q128 30 130 60Z" fill="#EFD08C" stroke="${INK}" stroke-width="3"/>` +
            `<path d="M71 52 Q100 58 129 52 L130 60 Q100 66 70 60Z" fill="#C87985"/>`,
        autumn: `<polygon points="${leafPoints(132, 50)}" fill="#D9643C" stroke="${INK}" stroke-width="2.4" stroke-linejoin="round"/>` +
            `<path d="M132 50 L136 70" stroke="${INK}" stroke-width="2.4" stroke-linecap="round"/>`,
        winter: `<path d="M48 150 Q100 172 152 150 L154 166 Q100 188 46 166Z" fill="#C87985" stroke="${INK}" stroke-width="3"/>` +
            `<path d="M128 160 l6 26 l14 -4 l-6 -24z" fill="#C87985" stroke="${INK}" stroke-width="3" stroke-linejoin="round"/>` +
            `<path d="M62 160 v8 M78 164 v8 M94 166 v8 M110 166 v8 M126 164 v8" stroke="#F2DDE0" stroke-width="3" stroke-linecap="round"/>`
    };

    // Are seasonal decorations turned on in 設定?
    function seasonalOn() {
        return !window.TangoSettings || TangoSettings.get("seasonal") !== false;
    }

    const LIST = [
        { id: "bunny", name: t("mascot.bunny"), desc: t("mascot.bunnyDesc") },
        { id: "tanuki", name: t("mascot.tanuki"), desc: t("mascot.tanukiDesc") },
        { id: "shiba", name: t("mascot.shiba"), desc: t("mascot.shibaDesc") },
        { id: "owl", name: t("mascot.owl"), desc: t("mascot.owlDesc") },
        { id: "hamster", name: t("mascot.hamster"), desc: t("mascot.hamsterDesc") },
        { id: "neko", name: t("mascot.neko"), desc: t("mascot.nekoDesc") }
    ];

    // Which mascot was picked in 設定 ("none", "random" or a mascot's ID).
    function getChoice() {
        try {
            const value = localStorage.getItem(KEY);
            if (value === "none" || value === "random" || DRAW[value]) return value;
        } catch (error) {}
        return "random";
    }

    // Remember the mascot picked in 設定.
    function setChoice(value) {
        try { localStorage.setItem(KEY, value); } catch (error) {}
    }

    // ランダム: the same mascot all day, a new one tomorrow.
    function todaysRandom() {
        const d = new Date();
        const day = Math.floor(new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime() / 86400000);
        return LIST[((day * 7) % LIST.length + LIST.length) % LIST.length].id;
    }

    // The mascot to show now ("random" gives one per day), or null for none.
    function current() {
        const choice = getChoice();
        if (choice === "none") return null;
        return choice === "random" ? todaysRandom() : choice;
    }

    // A mascot's details (name and so on) by its ID.
    function info(id) {
        return LIST.find(item => item.id === id) || null;
    }

    // svg(id, expr, size, { seasonal: false, style: "classic" }): seasonal: false leaves the
    // seasonal accessory off; style draws one style (otherwise the one picked on the mascot page).
    function svg(id, expr = "happy", size = 120, options = {}) {
        if (!DRAW[id]) return "";
        const style = options.style || getStyle();
        const art = style === "classic" ? DRAW[id](expr) : style === "village" ? drawVillage(id, expr) : drawFluffy(id, expr);
        let extra = "";
        if (options.seasonal !== false && seasonalOn()) {
            const now = season();
            const shift = (ACCESSORY_SHIFT[style] || {})[now] || 0;
            extra = shift ? `<g transform="translate(0 ${shift})">${ACCESSORY[now]}</g>` : ACCESSORY[now];
        }
        return `<svg width="${size}" height="${size}" viewBox="0 0 200 200" aria-hidden="true" focusable="false">${art}${extra}</svg>`;
    }

    window.TangoMascot = { LIST, STYLES, getChoice, setChoice, getStyle, setStyle, current, info, svg, season, seasonalOn };
})();
