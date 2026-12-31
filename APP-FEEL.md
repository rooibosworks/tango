# The Tango app feel: fast, smooth, like a phone app

This is the standard for how Tango feels. Every new page and feature must keep it. The owner signed it off on 2026-12-12 ("Everything is perfect now").

It's a normal website (Flask on Azure App Service) added to the Home Screen. It has no App Store app, no Electron and no rewrite. Everything below is plain HTML, CSS and JavaScript.

---

## The standard (what must always be true)

1. **A tap answers at once.** The tab lights up and the button shrinks on the same frame as the finger. Nothing ever looks frozen.
2. **Tabs open in about 0.1–0.3 s, even when the server is slow or asleep.** Pages never wait for the server; only words and progress come from it.
3. **Every move is animated, and the animation says where you went:**
   - **Deeper** (Home → 設定, 設定 → マスコット, ⋯ → 単語を見る): the new page **slides in from the right** (0.26 s).
   - **Back one step** (‹, ← ホーム, swipe from the left edge): the page **slides away to the right**, the one underneath is already there.
   - **Between the five tabs** (記録 · ニュース · ホーム · 検索 · 追加), tapping **ホーム** too: the new page **fades in and rises 8px** (0.18 s). Tabs sit side by side, so they never slide like "back".
   - **Swiping sideways** between tabs: the page follows the finger, then finishes or springs back.
4. **Pages remember where you were.** Leaving a tab and coming back keeps its scroll, its typed text and its results.
5. **The tab bar never moves or reloads.** It belongs to Home and stays put while pages change above it.
6. **It behaves like an app, not a web page:** no pinch or double-tap zoom, no rubber-band stretching, no grey flash on tap, the background fills behind the clock and the home bar, and every screen fits without scrolling (except 記録 and the deck word list).
7. **Navigation is a straight line.** ‹ always goes exactly one step back; every screen has a way Home.
8. **Right and wrong answers give a small vibration.**
9. **Updates never interrupt.** A new version downloads quietly and shows on the next open, never in the middle of a lesson.
10. **Animations finish before the next thing appears,** and always take the same time, however fast or slow things load.
11. **Whatever you do is confirmed by an animation first, words second** (`cheer.js`): the card goes where it went, your mascot cheers. Text alone is easy to miss. It never blocks a tap.
12. **"Reduce Motion" gets its own calm animations** (fades at the same pace), never none.

---

## How it was done (the steps, in order)

Each step lists the problem it fixed. They build on each other; do them in this order on the next app.

### 1. Straight-line navigation (screens)
*Problem: the results screen jumped Home and you couldn't change the mode.*
- One ‹ per screen that goes exactly one step back, plus a ⌂ where the tab bar is hidden (lesson, results).
- No shortcut buttons that skip steps.
- Files: `templates/index.html` (`leaveSession`, `showLevels`, `showHome`).

### 2. App-like basics (CSS and the viewport)
*Problem: the page zoomed, bounced and flashed grey like a website.*
- Viewport: `width=device-width, initial-scale=1, maximum-scale=1, viewport-fit=cover`.
- `html`: `-webkit-tap-highlight-color: transparent; touch-action: manipulation; overscroll-behavior: none`.
- Pressed buttons shrink: `:where(button, .tg-btn, .tg-tab, [role="button"]):active:not(:disabled) { scale: .96; }` (deck cards `.98`).
- iPhone only shows `:active` if the page has a `touchstart` listener: add an empty one.
- Block pinch zoom: `gesturestart`/`gesturechange` and two-finger `touchmove` (`nav.js`).
- Files: `static/tango.css`, `static/nav.js`, every template's `<meta name="viewport">`.

### 2b. One frame on every device
*Problem: on the Mac every page had its own width and title, and the menu disappeared: it felt like a website.*
- The menu is one file (`templates/_tabbar.html`): a bar at the bottom on a phone, a column at the left above 720px. The page sets `tab` first.
- The bar at the top, the page's width and its left edge are the same on every page (`cozy.css`, "Laptop and iPad"). Frames fill the window and leave room for the menu with `--side`, on both sides, so the page is in the middle of the screen.
- Home has one button for the main thing: today's cards.
- Never `confirm()` or `alert()`: use `TangoAccount.ui.ask(question, yes)`.
- The app calls you: a number on the icon and a reminder you choose (`reminder.js`, `reminders.py`).
- Check: `dev/scripts/widetest.py`.

### 3. One page that never reloads (the shell and frames)
*Problem: every tab tap loaded a whole new page, so it froze and then jumped.*
- Home (`/`) is the **shell**: it loads once and stays. Its tab bar is the only tab bar.
- Every other page (記録, ニュース, 検索, 追加, 設定, マスコット, a deck's word list) opens in an **iframe on top of Home** and is **kept alive** (at most 6), so coming back is instant and keeps its state.
- Each page still works on its own (opened directly it's a normal page), keeps its own scripts and styles, and hides its own tab bar inside a frame.
- Links inside frames are caught and sent to the shell. In code, **always** use `TangoNav.go(url)`, never `location.href = …`.
- The address bar and history follow along (`pushState`), so back/forward work.
- Files: `static/nav.js` (modes `nav-mode-shell`, `nav-mode-frame`, `nav-mode-page`); it is on every page through `templates/_i18n.html`.

### 4. Frames show fresh data without reloading every time
*Problem: kept-alive pages would show old numbers (記録 after a lesson).*
- Each page lists what saved data it shows (`WATCHES` in `nav.js`); a `storage` event marks it stale.
- Calls that change words or decks (`/api/vocabulary/save`, `/api/decks…`) mark the deck and add pages stale.
- A stale page shows **at once**, and a fresh copy loads behind it and swaps in when ready (`refreshInPlace`), so the user never waits.
- Home has its own refresh hook (`TangoNav.setHome`), because Home never reloads.
- Sign-in and sync run once, in the shell; frames borrow them (`static/accounts.js`).

### 5. Transitions that show direction
*Problem: pages just appeared, so it felt stiff.*
- Web Animations API, `cubic-bezier(.2,.8,.2,1)`: push 260 ms slide, back 260 ms slide away, tabs 180 ms fade-and-rise (Home included).
- Going to Home, the old page disappears at once and Home rises on its own. Never fade two pages out and in at the same time: both go see-through and the old page shows as a ghost.
- Which one is decided by `direction()` in `nav.js` from each page's parent and depth; the five tabs always fade.
- Home's own screens (home, どう練習する？, lesson, results) use the matching CSS `nav-push-in`/`nav-back-in` in `tango.css`.
- `prefers-reduced-motion` shortens everything to a quick fade.

### 6. Gestures
*Problem: apps can be swiped; a website can't.*
- **Swipe from the left edge** (installed app only; Safari has its own) → back one step, with a ‹ bubble that grows under the finger.
- **Swipe sideways anywhere** on the five tabs → next tab; the page follows the finger. It moves after a 30% drag or a quick flick, otherwise it springs back.
- One recognizer (`gestures()` in `nav.js`) decides after 12px whether a touch is sideways (gesture) or up-down (normal scroll), and ignores text boxes, menus and dialogs, rows that scroll sideways (`swipeBlocked`), lessons and Home's inner screens (`tabsAllowed`). Offline, it skips the tabs that need the internet.

### 7. Safe areas inside frames
*Problem: inside an iframe, `env(safe-area-inset-*)` is 0, so pages slid under the clock and home bar.*
- The shell measures the real insets and passes them to each frame as `--sat`, `--sab`, `--sal`, `--sar`.
- In CSS write `var(--sab, env(safe-area-inset-bottom, 0px))`, never `env(…)` alone.

### 8. Keep the whole app on the phone (the biggest speed step)
*Problem: pages were still fetched from the server first; a slow or sleeping server meant seconds per tab.*
- The service worker (`static/sw.js`) saves every page, script, style and icon as **one set, cache-first**.
- The set is named after a **build number** (`BUILD_NUMBER` in `app.py`, a hash of the app's files, put into `sw.js` by the `/sw.js` route). Each deploy installs a fresh set quietly in the background; it's all-or-nothing, so a half-updated app is impossible.
- The new version takes over on the next open, or after 5+ minutes away (never during a lesson).
- Your words come network-first (4 s, then the saved copy); other API calls always go to the server.
- Sign-in pages and `sw.js` itself are never cached.

### 9. Load pages before they're needed
*Problem: the first tap on each tab still had to build the page.*
- About a second after Home appears, the main pages load quietly in hidden frames (`TangoNav.preload`).
- A tab tap waits at most 0.7 s for its page to draw, then shows it anyway.

### 10. Small touches
- **Vibration** on answers (`TangoHaptics` in `static/sound.js`): `navigator.vibrate` on Android; on iPhone (iOS 18+) toggling a hidden `<input type="checkbox" switch>` gives a tick.
- **The tab lights up before the page arrives**, and a quick second tap replaces the first (no queue of animations).
- **Always On** on the App Service (owner turned it on by hand on 2026-12-12; `bicep/flask.bicep` still says `false`). Stops the server sleeping, so words and progress also come quickly.

---

## Checklist for anything new

- [ ] Moving between pages in code? `TangoNav.go(url)`. Back links get `.back-link`, `.deck-back` or `data-nav-back`.
- [ ] A new page? Add it to `slotOf`, `PARENT`, `DEPTH` (and `TAB`/`ROOT`) in `nav.js`, and to `PAGES` in `sw.js`. Say what saved data it shows in `WATCHES`.
- [ ] Apple's sizes (`sizes.css`): bars, rows and buttons 44px, main text 17px, 1px edges; things to choose from are rows in a list. Check with `dev/scripts/sizeshots.py`.
- [ ] A new script or style file? Add it to `FILES` in `sw.js`.
- [ ] Nothing stays open for no reason: sound rests after playing, timers and background asking stop when the page or card is gone.
- [ ] Every new `@keyframes` that moves something has a calm twin at the end of `cozy.css`, and the next thing waits until it's done.
- [ ] Safe areas written as `var(--sa*, env(…))`.
- [ ] Buttons are real `<button>`s (or `.tg-btn` / `role="button"`), so they shrink when pressed.
- [ ] Fits without scrolling at 393×852 with larger text, in Japanese and English.
- [ ] Run the tests below on a slow server too.

## How to check

- `dev/scripts/spatest.py`: one-page app, back, swipe, refresh after changes, haptics, Home fades like the other tabs.
- `dev/scripts/speedtest.py`: tabs on a deliberately slow server (2.5 s a request) and swiping between tabs.
- `dev/scripts/navtest.py`: straight-line navigation, no scrolling.
- How to run them: `dev/README.md`.
- On a real iPhone (can't be tested in the container): typing in frames, vibration, the edge swipe and the look behind the clock.
