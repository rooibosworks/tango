// Tango sound effects: the ころころ set, made in the browser (no audio files, works offline).
// Respects the 効果音 setting and volume. iPhone may keep them quiet in silent mode.
(function () {
    "use strict";
    let ctx = null;
    let master = null;
    let restTimer = null;
    const REST_AFTER_MS = 1500;   // longer than the longest sound

    // The phone's sound player, made the first time a sound plays.
    function audio() {
        if (!ctx) {
            const Context = window.AudioContext || window.webkitAudioContext;
            if (!Context) return null;
            ctx = new Context();
            master = ctx.createGain();
            master.connect(ctx.destination);
        }
        if (ctx.state !== "running") ctx.resume();
        // Let the speaker rest again soon. Left awake, it keeps the computer from sleeping, and
        // on the owner's iMac the Mac's sound service grew to 21 GB (2026-12-27).
        clearTimeout(restTimer);
        restTimer = setTimeout(() => ctx.suspend(), REST_AFTER_MS);
        return ctx;
    }

    // iPhone only lets audio start after a tap: wake the audio on the first touch.
    ["pointerdown", "keydown"].forEach(type => {
        window.addEventListener(type, function unlock() {
            const settings = window.TangoSettings ? TangoSettings.all() : { sound: true };
            if (settings.sound) audio();
            window.removeEventListener(type, unlock, true);
        }, true);
    });

    // Play one short tone: pitch, start, length, volume, optionally sliding to another pitch.
    function note(freq, start, dur, vol, to) {
        const c = audio();
        if (!c) return;
        const t = c.currentTime + start;
        const osc = c.createOscillator();
        const gain = c.createGain();
        osc.type = "triangle";
        osc.frequency.setValueAtTime(freq, t);
        if (to) osc.frequency.exponentialRampToValueAtTime(to, t + dur * 0.8);
        gain.gain.setValueAtTime(0.0001, t);
        gain.gain.exponentialRampToValueAtTime(vol, t + 0.008);
        gain.gain.exponentialRampToValueAtTime(0.0001, t + dur);
        osc.connect(gain);
        gain.connect(master);
        osc.start(t);
        osc.stop(t + dur + 0.05);
    }

    // Japanese five-note scale (ド レ ミ ソ ラ).
    const N = { G4: 392, A4: 440, C5: 523.25, D5: 587.33, E5: 659.25, G5: 783.99, A5: 880, C6: 1046.5, D6: 1174.66, E6: 1318.5, G6: 1568 };
    const SOUNDS = {
        correct: () => { note(N.D6, 0, 0.2, 0.25); note(N.G6, 0.07, 0.3, 0.22); },
        wrong: () => { note(N.A4, 0, 0.22, 0.28); note(N.G4, 0.09, 0.3, 0.26); },
        done: () => [N.C5, N.D5, N.E5, N.G5, N.A5, N.C6].forEach((f, i) => note(f, i * 0.07, 0.25, 0.2)),
        hop: () => note(N.E6, 0, 0.14, 0.2, N.A5 * 2)
    };

    // Play a named sound effect, unless sound is off in 設定.
    function play(name, { force = false, volume = null } = {}) {
        const settings = window.TangoSettings ? TangoSettings.all() : { sound: true, volume: 0.6 };
        if (!force && !settings.sound) return;
        const sound = SOUNDS[name];
        const c = audio();
        if (!sound || !c) return;
        master.gain.value = Math.max(0, Math.min(1, volume ?? settings.volume)) * 0.9;
        try { sound(); } catch (error) {}
    }

    window.TangoSound = { play };

    // A small vibration on right and wrong answers (on even when sounds are off).
    // Android phones have a vibration API. iPhones (iOS 18 and later) give a Taptic tick
    // when a switch is flipped, so a hidden switch is flipped; iPhones follow
    // Settings → Sounds & Haptics → System Haptics.
    let switchLabel = null;
    // iPhone has no vibrate(); toggling a hidden switch makes it tick instead (iOS 18 and later).
    function iosTick() {
        if (!switchLabel) {
            switchLabel = document.createElement("label");
            switchLabel.setAttribute("aria-hidden", "true");
            switchLabel.style.cssText = "position:fixed;left:-100px;top:0;width:1px;height:1px;overflow:hidden;opacity:0;pointer-events:none";
            const input = document.createElement("input");
            input.type = "checkbox";
            input.setAttribute("switch", "");
            input.tabIndex = -1;
            switchLabel.appendChild(input);
            document.body.appendChild(switchLabel);
        }
        // Never take the focus away from the answer field (that would close the keyboard).
        const active = document.activeElement;
        switchLabel.click();
        if (active === document.activeElement) return;
        // Let go of the switch first: when nothing had the focus, there is nothing to give it
        // back to, and a hidden switch that keeps it swallows every key (Safari).
        document.activeElement.blur();
        if (active && active !== document.body) active.focus({ preventScroll: true });
    }
    // Vibrate: Android uses vibrate(); iPhone gets a tick.
    function buzz(pattern) {
        if (typeof navigator.vibrate === "function") {
            try { if (navigator.vibrate(pattern)) return; } catch (error) {}
        }
        // Computers without a touch screen have nothing to tick.
        if (!window.matchMedia("(any-pointer: coarse)").matches) return;
        const ticks = Array.isArray(pattern) ? Math.ceil(pattern.length / 2) : 1;
        for (let i = 0; i < ticks; i++) setTimeout(iosTick, i * 110);
    }
    window.TangoHaptics = {
        answer(ok) { try { buzz(ok ? 14 : [26, 90, 26]); } catch (error) {} }
    };
})();
