"""Ask Cloudflare's AI first; if it is slow, busy or broken, ask Azure's AI instead."""
import logging

import requests
from cloudflare_ai import run_ai
from azure_ai import is_configured, run_azure_ai

logger = logging.getLogger(__name__)

def run_ai_with_fallback(
    messages: list[dict],
    read_timeout=None,
    max_completion_tokens=None
) -> dict:
    """Use Azure only for Cloudflare timeouts, rate limits, and server errors."""
    # No Azure AI set up: Cloudflare's answer (or its error) is the only one.
    if not is_configured():
        return run_ai(messages, read_timeout=read_timeout)
    try:
        return run_ai(messages, read_timeout=read_timeout)
    except requests.Timeout:
        logger.warning("[ai-fallback] Cloudflare timed out; trying Azure")
    except requests.HTTPError as exc:
        status = exc.response.status_code if exc.response is not None else None
        # Only "too slow" (408), "too busy" (429) and server errors (500+) are worth retrying elsewhere.
        if status not in (408, 429) and (status is None or status < 500):
            raise
        logger.warning("[ai-fallback] Cloudflare returned HTTP %s; trying Azure", status)

    # Azure can be told to answer in JSON. Turn that on when the instructions ask for a JSON object.
    json_mode = any(
        message.get("role") == "system" and "JSON object" in str(message.get("content", ""))
        for message in messages
    )

    return run_azure_ai(
        messages,
        json_mode=json_mode,
        max_completion_tokens=max_completion_tokens if max_completion_tokens is not None else 2000,
        read_timeout=read_timeout if read_timeout is not None else 60
    )