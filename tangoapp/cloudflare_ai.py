"""Ask Cloudflare's AI (Workers AI) a question. Tango's only AI, used for
new cards, hints and explanations.
Needs CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN. Each step is logged with
its timing, to see where slow requests spend their time.
"""
import logging
import os
import time

import requests

DEFAULT_MODEL = "@cf/qwen/qwen3.8-27b"
CLOUDFLARE_API_URL = (
    "https://api.cloudflare.com/client/v4/accounts/"
    "{account_id}/ai/run/{model}"
)
logger = logging.getLogger(__name__)
CONNECT_TIMEOUT_SECONDS = float(os.getenv("CLOUDFLARE_AI_CONNECT_TIMEOUT", "20"))
READ_TIMEOUT_SECONDS = float(os.getenv("CLOUDFLARE_AI_READ_TIMEOUT", "60"))

def run_ai(messages: list[dict], read_timeout=None) -> dict:
    """Send a chat request to Cloudflare Workers AI and log each network stage."""
    account_id = os.getenv("CLOUDFLARE_ACCOUNT_ID")
    api_token = os.getenv("CLOUDFLARE_API_TOKEN")
    if not account_id or not api_token:
        raise RuntimeError("Cloudflare AI credentials are not configured.")
    url = CLOUDFLARE_API_URL.format(account_id=account_id, model=DEFAULT_MODEL)
    effective_read_timeout = READ_TIMEOUT_SECONDS if read_timeout is None else read_timeout
    started = time.perf_counter()
    logger.info(
        "[cloudflare-ai] request_started model=%s messages=%s connect_timeout=%ss read_timeout=%ss",
        DEFAULT_MODEL, len(messages), CONNECT_TIMEOUT_SECONDS, effective_read_timeout,
    )
    try:
        response = requests.post(
            url,
            headers={
                "Authorization": f"Bearer {api_token}",
                "Content-Type": "application/json",
            },
            json={"messages": messages},
            timeout=(CONNECT_TIMEOUT_SECONDS, effective_read_timeout),
        )
        elapsed = time.perf_counter() - started
        logger.info("[cloudflare-ai] http_response status=%s elapsed_seconds=%.2f", response.status_code, elapsed)
        response.raise_for_status()
    except requests.Timeout:
        logger.exception(
            "[cloudflare-ai] timeout elapsed_seconds=%.2f connect_timeout=%ss read_timeout=%ss",
            time.perf_counter() - started, CONNECT_TIMEOUT_SECONDS, effective_read_timeout,
        )
        raise
    except requests.RequestException:
        logger.exception("[cloudflare-ai] http_request_failed elapsed_seconds=%.2f", time.perf_counter() - started)
        raise
    # Cloudflare wraps the answer: {"success": true, "result": {...}}.
    try:
        result = response.json()
    except ValueError:
        logger.exception("[cloudflare-ai] invalid_json elapsed_seconds=%.2f", time.perf_counter() - started)
        raise RuntimeError("Cloudflare AI returned a response that was not valid JSON.") from None
    if not result.get("success"):
        errors = result.get("errors")
        logger.error("[cloudflare-ai] provider_error elapsed_seconds=%.2f errors=%r", time.perf_counter() - started, errors)
        raise RuntimeError(f"Cloudflare AI request failed: {errors}")
    ai_result = result.get("result", {})
    logger.info("[cloudflare-ai] request_succeeded elapsed_seconds=%.2f", time.perf_counter() - started)
    return ai_result