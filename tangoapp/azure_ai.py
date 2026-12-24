"""Ask Azure's AI model (GPT-5 mini, in Azure AI Foundry) a question.

Used for reading practice, and as the backup when Cloudflare's AI fails
(see ai_fallback.py). Signs in with the app's own Azure identity, so there is
no API key to keep.
"""
import logging
import os

import requests
from azure.identity import DefaultAzureCredential

logger = logging.getLogger(__name__)
AZURE_AI_API_VERSION = "2024-10-21"


def is_configured():
    """Is Azure's AI set up? (Not on the Mac: there, Cloudflare's AI is the only one.)"""
    return bool(os.getenv("AZURE_AI_ENDPOINT") and os.getenv("AZURE_AI_DEPLOYMENT"))


def run_azure_ai(messages: list[dict], json_mode: bool = False, max_completion_tokens: int = 2000, read_timeout: int = 60) -> dict:
    """Return an Azure OpenAI chat-completions response matching Cloudflare's shape."""
    endpoint = os.getenv("AZURE_AI_ENDPOINT", "").rstrip("/")
    deployment = os.getenv("AZURE_AI_DEPLOYMENT", "")
    if not endpoint or not deployment:
        raise RuntimeError("Azure AI endpoint or deployment is not configured.")
    # Get a short-lived pass for the AI service, using the app's Azure identity.
    credential = DefaultAzureCredential()
    token = credential.get_token("https://cognitiveservices.azure.com/.default").token
    url = f"{endpoint}/openai/deployments/{deployment}/chat/completions"
    payload = {"messages": messages, "max_completion_tokens": max_completion_tokens}
    if json_mode:
        payload["response_format"] = {"type": "json_object"}
    try:
        response = requests.post(
            url,
            params={"api-version": AZURE_AI_API_VERSION},
            headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
            json=payload,
            timeout=(20, read_timeout),
        )
        response.raise_for_status()
        result = response.json()
    except requests.RequestException:
        logger.exception("[azure-ai] inference request failed")
        raise
    # Check the answer is complete before handing it back.
    if not result.get("choices"):
        raise RuntimeError("Azure AI returned no choices.")
    choice = result["choices"][0]
    if choice.get("finish_reason") == "length":
        raise RuntimeError("Azure AI response exceeded the completion token limit.")
    content = choice.get("message", {}).get("content")
    if not isinstance(content, str) or not content.strip():
        raise RuntimeError("Azure AI returned empty response content.")
    logger.info("[azure-ai] request_succeeded deployment=%s", deployment)
    return result