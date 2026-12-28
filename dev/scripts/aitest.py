"""Tango and the AI, with a pretend Cloudflare on this computer (2026-12-28): the answer arrives in
pieces, the thinking shows, 30 seconds is the limit, and every failure says its real reason.
Usage: python dev/scripts/aitest.py"""
import json, os, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, REPO + "/tangoapp"); os.chdir(REPO + "/tangoapp")
os.environ.update(CLOUDFLARE_ACCOUNT_ID="test", CLOUDFLARE_API_TOKEN="test")
import app as tango, cloudflare_ai as ai
fails = []
# Print PASS or FAIL for one check.
def check(ok, text):
    print(("PASS " if ok else "FAIL ") + text)
    if not ok: fails.append(text)
CARD = json.dumps({"matched": True, "word": "支度", "reading": "したく", "meaning": "preparation", "example": "支度をする。", "translation": "I get ready.", "alternatives": []}, ensure_ascii=False)
plan = {"mode": "good"}; seen = []

class Cloudflare(BaseHTTPRequestHandler):
    """Answers like Workers AI, in the way plan["mode"] says."""
    protocol_version = "HTTP/1.1"
    def log_message(self, *args): pass
    def piece(self, text):   # one piece of a streamed answer
        data = text.encode(); self.wfile.write(b"%x\r\n%s\r\n" % (len(data), data)); self.wfile.flush()
    def say(self, **delta): self.piece("data: " + json.dumps({"choices": [{"delta": delta}]}, ensure_ascii=False) + "\n\n")
    def refuse(self, status, code, message):
        body = json.dumps({"success": False, "errors": [{"code": code, "message": message}]}).encode()
        self.send_response(status); self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_POST(self):
        seen.append(json.loads(self.rfile.read(int(self.headers["Content-Length"])))); mode = plan["mode"]
        if mode == "busy once": plan["mode"] = "good"; return self.refuse(429, 3040, "Capacity temporarily exceeded, please try again.")
        if mode == "allowance text": return self.refuse(429, 4006, "you have used up your daily free allocation of 10,000 neurons")
        errors = {"busy": (429, 3040), "allowance": (429, 3036), "model": (410, 5028), "key": (401, 10000), "paid": (403, 5035), "cloudflare": (500, 9999)}
        if mode in errors: return self.refuse(*errors[mode], f"pretend {mode}")
        self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.send_header("Transfer-Encoding", "chunked"); self.end_headers()
        try:
            for i in range(200 if mode == "too_long" else 3): self.say(**{plan.get("field", "reasoning_content"): f"考え{i} "}); time.sleep(.05)
            if mode == "silent": time.sleep(3)
            if mode != "empty":
                self.say(content="\n\n")
                for part in ([CARD[i:i + 9] for i in range(0, len(CARD), 9)] if mode != "unreadable" else ["Sure! ", "It means…"]): self.say(content=part)
            self.piece("data: [DONE]\n\n"); self.piece("")
        except (BrokenPipeError, ConnectionResetError): plan["stopped"] = True

server = ThreadingHTTPServer(("127.0.0.1", 0), Cloudflare); threading.Thread(target=server.serve_forever, daemon=True).start()
ai.API_URL = f"http://127.0.0.1:{server.server_port}/{{account_id}}/{{model}}"; ai.BUSY_WAIT_SECONDS = .1
client = tango.app.test_client()
# Ask for a card like the 追加 page does; returns the finished job and every bit of thinking seen on the way.
def card(word, mode, lang="ja"):
    plan.update(mode=mode, stopped=False)
    url = client.post("/api/vocabulary/generate/start", json={"word": word}, headers={"Accept-Language": lang}).get_json()["status_url"]
    thoughts = []
    for _ in range(300):
        job = client.get(url).get_json()
        if job.get("thinking"): thoughts.append(job["thinking"])
        if job["status"] != "running": return job, thoughts
        time.sleep(.02)
    return job, thoughts

job, thoughts = card("支度", "good")
check(job["status"] == "completed" and job["result"]["entry"]["reading"] == "したく", "a card arrives in pieces and is put together")
check(len(set(thoughts)) > 1 and "考え2" in thoughts[-1], "the page can follow the thinking while it happens")
check(seen[-1]["reasoning_effort"] == "medium" and seen[-1]["stream"] and seen[-1]["max_completion_tokens"] > 0, "Tango asks for medium thinking, with a limit")
check("lang" not in job, "the job's own notes stay on the server")
check(job["writing"] and job["thinking_limit"] == ai.THINKING_SECONDS, "the page hears when the answer starts, and the limit")
plan["field"] = "reasoning"; job, thoughts = card("支度", "good"); check(thoughts and job["status"] == "completed", "the other name for the thinking works too"); plan["field"] = "reasoning_content"
ai.THINKING_SECONDS = 1; tango.THINKING_SECONDS = 1
start = time.time(); job, thoughts = card("したく", "too_long"); took = time.time() - start; time.sleep(.3)
check(job["status"] == "failed" and took < 2 and "考え続けた" in job["error"], f"thinking too long is stopped ({took:.1f} s): {job['error']}")
check("漢字で" in job["error"] and not job["suggest_available"] and job["thinking"], "with a tip about what was typed, what it was thinking, and no second long wait")
check(plan["stopped"], "and the connection is closed, so the AI isn't left writing")
job, _ = card("支度", "silent"); check("考え続けた" in job["error"], "a silent AI counts as too long")
for word, tip in (("shitaku", "ローマ字"), ("出かける支度をする", "漢字や送りがな"), ("支度、準備", "1つだけ"), ("生", "1文字"), ("支渡", "送りがな")):
    check(tip in card(word, "empty")[0]["error"], f"tip for {word}")
count = len(seen); job, _ = card("支度", "busy once"); check(job["status"] == "completed" and len(seen) == count + 2, "busy: tries once more by itself")
for mode, ja, en in (("busy", "混み合って", "busy"), ("allowance", "無料枠", "allowance"), ("allowance text", "無料枠", "allowance"), ("model", "使えなくなって", "available"), ("key", "APIキー", "key"), ("paid", "有料プラン", "paid"), ("cloudflare", "pretend cloudflare", "pretend cloudflare"), ("unreadable", "読み取れません", "read")):
    a, b = card("支度", mode)[0]["error"], card("支度", mode, "en")[0]["error"]
    check(ja in a and en in b, f"{mode}: {a}")
count = len(seen); card("支度", "allowance"); check(len(seen) == count + 1, "allowance used up: no second try")
ai.API_URL = "http://127.0.0.1:9/{account_id}/{model}"; check("接続できません" in card("支度", "good")[0]["error"], "no connection says so")
ai.API_URL = f"http://127.0.0.1:{server.server_port}/{{account_id}}/{{model}}"
plan["mode"] = "good"; url = client.post("/api/vocabulary/hint/start", json={"word": "支度"}).get_json()["status_url"]; time.sleep(.6); job = client.get(url).get_json()
check(job["status"] == "completed" and "thinking" not in job, "a quiz hint never shows its thinking (it could give the answer away)")
print("ALL PASS" if not fails else f"{len(fails)} FAILED")
raise SystemExit(1 if fails else 0)
