"""Tango's sounds wake the speaker and let it rest again (2026-12-27). Needs `serve.py` (5055)."""
from playwright.sync_api import sync_playwright
import os
CHROME = os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")
fails = []
# Print PASS or FAIL for one check.
def check(ok, text):
    print(("PASS " if ok else "FAIL ") + text)
    if not ok: fails.append(text)
with sync_playwright() as p:
    br = p.chromium.launch(executable_path=CHROME)
    pg = br.new_context(locale="ja-JP", service_workers="block").new_page(); errors = []; pg.on("pageerror", lambda e: errors.append(str(e)))
    # Keep hold of the page's sound players, and count the notes they play.
    pg.add_init_script("""sessionStorage.setItem('tango-splash-seen','1'); window.players = []; window.notes = 0;
        const Real = AudioContext; window.AudioContext = class extends Real { constructor() { super(); players.push(this); } createOscillator() { notes++; return super.createOscillator(); } };""")
    state = lambda: pg.evaluate("players.map(player => player.state).join()")
    pg.goto("http://127.0.0.1:5055/"); pg.wait_for_timeout(1200)
    pg.mouse.click(5, 300); pg.wait_for_timeout(400); check(state() == "running", "the first click wakes the sound")
    pg.wait_for_timeout(1700); check(state() == "suspended", "and it rests again by itself")
    for name in ("correct", "wrong", "done"):
        before = pg.evaluate("[notes, players[0].currentTime]"); pg.evaluate("name => TangoSound.play(name, {force: true})", name); pg.wait_for_timeout(1000)
        after = pg.evaluate("[notes, players[0].currentTime]")
        check(state() == "running" and after[0] > before[0] and after[1] - before[1] > 0.7, f"{name}: wakes up and plays to the end")
        pg.wait_for_timeout(900); check(state() == "suspended", f"{name}: rests afterwards")
    pg.evaluate("TangoSound.play('correct', {force: true})"); pg.wait_for_timeout(1000); pg.evaluate("TangoSound.play('wrong', {force: true})"); pg.wait_for_timeout(900)
    check(state() == "running", "a second answer soon after isn't cut off")
    check(not errors, f"no script errors {errors[:1]}")
    br.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED")
raise SystemExit(1 if fails else 0)
