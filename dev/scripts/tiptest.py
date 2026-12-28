"""The mascot's memory tip on the mistake card (2026-12-27), with a pretend AI. Needs `serve.py` (5055)."""
from playwright.sync_api import sync_playwright
import os
CHROME = os.environ.get("CHROME", "/opt/pw-browsers/chromium-1243/chrome-linux64/chrome")
fails = []
# Print PASS or FAIL for one check.
def check(ok, text):
    print(("PASS " if ok else "FAIL ") + text)
    if not ok: fails.append(text)
TIPS = {"ja": {"parts": [{"text": "子", "meaning": "こども"}, {"text": "孫", "meaning": "まご"}], "story": "子の次に孫、その次も…と続いていく家族が「子孫」。枝がどんどんのびる木を思いうかべよう。"},
        "en": {"parts": [{"text": "子", "meaning": "child"}, {"text": "孫", "meaning": "grandchild"}], "story": "First a child, then a grandchild, then theirs, and on it goes. Picture a tree that keeps growing new branches: that family is 子孫, your descendants."}}
# The longest things a card can hold, to see that it still fits.
LONG = {"parts": [{"text": c, "meaning": "to look up to"} for c in "一言居士"], "story": "One word is never enough for this gentleman: he sits in his chair and has one more thing to say about everything, every single day, to every guest who visits his home."}
CARD = "word => { currentDeck[currentIndex] = {word, reading: 'いちげんこじ', meaning: 'person who has something to say about everything; ready critic', example: 'この木は子孫のために植えた。', translation: 'We planted this tree for our descendants.'}; renderCard(); markMissed(); }"
FITS = "(() => { const r = missedDialog.getBoundingClientRect(); const foot = missedDialog.querySelector('.missed-dialog-foot').getBoundingClientRect(); return r.top >= 0 && r.bottom <= innerHeight && foot.bottom <= r.bottom; })()"
with sync_playwright() as p:
    br = p.chromium.launch(executable_path=CHROME)
    for lang, height, touch in (("ja", 852, True), ("en", 852, True), ("ja", 667, True), ("en", 667, True), ("en", 800, False)):
        name = f"{lang} {height}{'' if touch else ' computer'}"
        ctx = br.new_context(locale={"ja": "ja-JP", "en": "en-US"}[lang], service_workers="block", has_touch=touch, is_mobile=touch,
                             viewport={"width": (393 if height == 852 else 375) if touch else 1200, "height": height}, device_scale_factor=2)
        ctx.set_default_timeout(5000); ctx.add_init_script("sessionStorage.setItem('tango-splash-seen','1')")
        pg = ctx.new_page(); errors = []; pg.on("pageerror", lambda e: errors.append(str(e)))
        ai = {"job": {"status": "running"}, "asked": []}
        pg.route("**/memory-tip/start", lambda r: (ai["asked"].append(r.request.post_data_json["word"]), r.fulfill(json={"job_id": "j", "status_url": "/tipstatus"})))
        pg.route("**/tipstatus", lambda r: r.fulfill(json=ai["job"]))
        pg.goto("http://127.0.0.1:5055/"); pg.wait_for_timeout(1300)
        press = pg.tap if touch else pg.click
        press(".tg-deck[data-deck='main']"); pg.wait_for_timeout(300); press("#setup-tabs [data-tab='free']"); press(".mode-option[data-mode=flip]")
        press(".level-button[data-size='10']"); press("#start-session"); pg.wait_for_timeout(500)
        check(not pg.is_visible("#tip-button"), f"{name}: no button on a normal card")
        pg.evaluate(CARD, "子孫"); pg.wait_for_timeout(500)
        check(pg.is_visible("#tip-button") and pg.is_visible("#tip-face svg"), f"{name}: the mascot offers a tip on the missed word")
        check(pg.evaluate(FITS), f"{name}: the card fits with the offer")
        pg.screenshot(path=f"/tmp/tip-{lang}-{height}-ask.png")
        press("#tip-button") if touch else pg.keyboard.press("h")
        pg.wait_for_timeout(200)
        check(ai["asked"] == ["子孫"] and pg.is_disabled("#tip-button") and pg.evaluate("missedDialog.classList.contains('is-paused')"), f"{name}: {'a tap' if touch else 'H'} asks once and stops the countdown")
        ai["job"] = {"status": "completed", "result": TIPS[lang]}; pg.wait_for_selector("#tip-box:not(.hidden)")   # after the mascot has cheered
        check(pg.inner_text("#tip-story") == TIPS[lang]["story"] and pg.locator(".tip-part").count() == 2, f"{name}: the tip shows")
        check(not pg.is_visible("#missed-dialog-example") and not pg.is_visible("#tip-button") and pg.evaluate(FITS), f"{name}: in the place of the example, and it fits")
        pg.screenshot(path=f"/tmp/tip-{lang}-{height}.png")
        # Next word: the button is back. The AI fails, then a swipe leaves while it is still thinking.
        pg.evaluate("missedDialog.close()"); pg.wait_for_timeout(150); ai["job"] = {"status": "failed", "error": pg.evaluate("t('ai.why.too_long', {n: 30})")}; pg.evaluate(CARD, "一言居士"); pg.wait_for_timeout(500)
        check(pg.is_visible("#tip-button") and not pg.is_visible("#tip-box") and pg.is_visible("#missed-dialog-example"), f"{name}: the next missed word starts fresh")
        press("#tip-button"); pg.wait_for_timeout(500)
        check(pg.is_enabled("#tip-button") and pg.evaluate("t('tip.failed')") in pg.inner_text("#tip-button") and pg.evaluate(FITS), f"{name}: when the AI fails, you can try again")
        ai["job"] = {"status": "completed", "result": LONG}; press("#tip-button"); pg.wait_for_selector("#tip-box:not(.hidden)")
        check(pg.is_visible("#tip-box") and pg.evaluate(FITS), f"{name}: a long tip fits too")
        pg.screenshot(path=f"/tmp/tip-{lang}-{height}-long.png")
        pg.evaluate("missedDialog.close()"); pg.wait_for_timeout(150); ai["job"] = {"status": "running"}; pg.evaluate(CARD, "子孫"); pg.wait_for_timeout(500); press("#tip-button"); pg.wait_for_timeout(200)
        pg.evaluate("leaveMissedCard(1)"); pg.wait_for_timeout(400); pg.evaluate(CARD, "一言居士"); ai["job"] = {"status": "completed", "result": TIPS[lang]}; pg.wait_for_timeout(2800)
        check(not pg.is_visible("#tip-box") and pg.is_enabled("#tip-button"), f"{name}: a late tip never lands on another word")
        pg.evaluate("missedDialog.close(); TangoMascot.current = () => null"); pg.wait_for_timeout(150); pg.evaluate(CARD, "子孫"); pg.wait_for_timeout(400)
        check(pg.is_visible("#tip-button") and not pg.is_visible("#tip-face"), f"{name}: mascot off: just the button")
        check(not errors, f"{name}: no script errors {errors[:1]}")
        ctx.close()
    br.close()
print("ALL PASS" if not fails else f"{len(fails)} FAILED")
raise SystemExit(1 if fails else 0)
