"""Ask Cloudflare's AI (Workers AI) a question. Tango's only AI, used for
new cards, hints, explanations and memory tips.
Needs CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN.

The AI thinks before it answers. Without a limit it can think for minutes about a
strange word, so Tango sets how hard it thinks and stops it after 30 seconds.
"""
import json
import os
import time

import requests

MODEL = "@cf/qwen/qwen3.8-27b"
API_URL = "https://api.cloudflare.com/client/v4/accounts/{account_id}/ai/run/{model}"

THINKING_LEVEL = "medium"   # low, medium or xhigh (what Cloudflare uses when nothing is set)
THINKING_SECONDS = 30       # how long the AI may think before its answer starts
WRITING_SECONDS = 30        # and then how long it may take to write the answer
MAX_TOKENS = 6000           # a safety net for the cost: thinking and answer together
CONNECT_SECONDS = 10
BUSY_WAIT_SECONDS = 2       # when Cloudflare is busy: wait this long, then try once more


class AiProblem(RuntimeError):
    """The AI gave no usable answer. reason says why, in one word; the text for each
    reason is in the language files (ai.why.<reason>). thinking is what the AI had
    thought so far, detail is what Cloudflare said."""

    def __init__(self, reason, detail="", thinking=""):
        super().__init__(detail or reason)
        self.reason = reason
        self.detail = detail
        self.thinking = thinking


# Cloudflare's own error numbers (developers.cloudflare.com/workers-ai/platform/errors).
REASON_FOR_CODE = {
    3036: "allowance",   # today's free amount is used up
    3040: "busy",
    3007: "too_long",
    3008: "too_long",
    5028: "model",       # the model was retired
    5007: "model",
    3042: "model",
    5035: "paid",        # the model needs the paid plan
}


def problem_from_response(response):
    """Turn an error answer from Cloudflare into an AiProblem with the real reason."""
    try:
        errors = response.json().get("errors") or []
    except (ValueError, AttributeError):
        errors = []
    first = errors[0] if errors and isinstance(errors[0], dict) else {}
    detail = f"{first.get('message', '')} (HTTP {response.status_code}, code {first.get('code', '-')})".strip()
    reason = REASON_FOR_CODE.get(first.get("code"))
    # The number may differ between Cloudflare's own systems; this sentence is clear enough.
    if "daily free allocation" in detail:
        reason = "allowance"
    if not reason:
        reason = {401: "key", 403: "key", 408: "too_long", 429: "busy"}.get(response.status_code, "cloudflare")
    return AiProblem(reason, detail)


def read_stream(response, started, on_progress=None):
    """Read the AI's answer while it is being written. Returns the answer text.

    Cloudflare sends lines like: data: {"choices": [{"delta": {"content": "…"}}]}
    The AI's thinking comes first, in its own field."""
    thinking, answer = "", ""
    answer_started = None
    cut_off = False
    for line in response.iter_lines(chunk_size=64):
        now = time.monotonic()
        if answer_started is None and now - started > THINKING_SECONDS:
            raise AiProblem("too_long", thinking=thinking)
        if answer_started is not None and now - answer_started > WRITING_SECONDS:
            raise AiProblem("too_long", thinking=thinking)
        if not line.startswith(b"data:"):
            continue
        data = line[len(b"data:"):].strip()
        if data == b"[DONE]":
            break
        try:
            piece = json.loads(data)
        except ValueError:
            continue
        choice = (piece.get("choices") or [{}])[0]
        delta = choice.get("delta") or {}
        # Models don't agree on the name of this field.
        thought = delta.get("reasoning_content") or delta.get("reasoning")
        if thought:
            thinking += thought
            if on_progress:
                on_progress(thinking, False)
        if delta.get("content"):
            answer += delta["content"]
            # Models often send an empty line or two first: that's not an answer yet.
            if answer_started is None and answer.strip():
                answer_started = now
                if on_progress:
                    on_progress(thinking, True)
        if choice.get("finish_reason") == "length":
            cut_off = True
    if cut_off:
        raise AiProblem("too_long", thinking=thinking)
    if not answer.strip():
        raise AiProblem("empty", thinking=thinking)
    return answer


def ask_once(messages, on_progress=None):
    """Send one question to Cloudflare and return the answer text, or raise AiProblem."""
    account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID")
    api_token = os.getenv("CLOUDFLARE_API_TOKEN")
    if not account_id or not api_token:
        raise AiProblem("key", "CLOUDFLARE_ACCOUNT_ID or CLOUDFLARE_API_TOKEN is not set.")
    started = time.monotonic()
    try:
        response = requests.post(
            API_URL.format(account_id=account_id, model=MODEL),
            headers={"Authorization": f"Bearer {api_token}"},
            json={
                "messages": messages,
                "reasoning_effort": THINKING_LEVEL,
                "max_completion_tokens": MAX_TOKENS,
                "stream": True,
            },
            timeout=(CONNECT_SECONDS, THINKING_SECONDS),
            stream=True,
        )
        with response:   # closes the connection, also when we stop early
            if response.status_code != 200:
                raise problem_from_response(response)
            return read_stream(response, started, on_progress)
    except requests.exceptions.ConnectTimeout as exc:
        raise AiProblem("offline", str(exc)) from exc
    except requests.Timeout as exc:
        raise AiProblem("too_long", str(exc)) from exc
    except requests.ConnectionError as exc:
        # A silence in the middle of the answer also arrives here, as "Read timed out".
        reason = "too_long" if "timed out" in str(exc).lower() else "offline"
        raise AiProblem(reason, str(exc)) from exc
    except requests.RequestException as exc:
        raise AiProblem("offline", str(exc)) from exc


def run_ai(messages, on_progress=None):
    """Ask the AI. Tries once more when Cloudflare says it's busy.

    on_progress(thinking, writing) is called while the AI works: everything it has thought
    so far, and whether it has started writing the answer.
    Returns the answer in the usual shape: {"choices": [{"message": {"content": "…"}}]}."""
    try:
        answer = ask_once(messages, on_progress)
    except AiProblem as problem:
        if problem.reason != "busy":
            raise
        time.sleep(BUSY_WAIT_SECONDS)
        answer = ask_once(messages, on_progress)
    return {"choices": [{"message": {"content": answer}}]}
