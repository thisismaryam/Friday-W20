"""
BARBIE's brain.

Normal mode  -> calls the cloud API (or whatever BARBIE used before).
Private mode -> FRIDAY_PRIVATE=1 forces every request to the local runner
                at FRIDAY_LOCAL_URL (default http://localhost:11434) ONLY.
                If the runner is off, we raise a clear error and never
                touch the network anywhere else.
"""

import http.client
import ipaddress
import json
import os
import urllib.error
import urllib.request
from urllib.parse import urlsplit


# Default local runner address (Ollama's own address, no path).
DEFAULT_LOCAL_URL = "http://localhost:11434"
DEFAULT_CLOUD_URL = "https://api.groq.com/openai/v1"

_CLOUD_KEY_ENVS = (
    "CLOUD_API_KEY",
    "FRIDAY_API_KEY",
    "OPENAI_API_KEY",
    "MODEL_API_KEY",
    "GROQ_API_KEY",
    "GEMINI_API_KEY",
    "GOOGLE_API_KEY",
    "OPENROUTER_API_KEY",
    "ANTHROPIC_API_KEY",
)

_CLOUD_URL_ENVS = (
    "CLOUD_BASE_URL",
    "FRIDAY_URL",
    "OPENAI_BASE_URL",
    "MODEL_BASE_URL",
    "GROQ_BASE_URL",
)

_CLOUD_MODEL_ENVS = (
    "CLOUD_MODEL",
    "FRIDAY_MODEL",
    "OPENAI_MODEL",
    "GROQ_MODEL",
)


class LocalRunnerDown(RuntimeError):
    """Raised when private mode is on but the local runner isn't answering."""


def _first_env(*names: str) -> str | None:
    """Return the first non-empty stripped environment variable value."""
    for name in names:
        val = os.environ.get(name)
        if val and val.strip():
            return val.strip()
    return None


def _is_private() -> bool:
    val = (os.environ.get("FRIDAY_PRIVATE") or "").strip().lower()
    return val in {"1", "true", "yes", "on"}


def _local_base() -> str:
    # Trailing slash stripped so we can safely append a path.
    raw = os.environ.get("FRIDAY_LOCAL_URL")
    if raw is None or not raw.strip():
        return DEFAULT_LOCAL_URL
    return raw.strip().rstrip("/")


def _append_chat_path(url: str) -> str:
    """Normalize a base or full chat-completions URL to a chat endpoint."""
    base = url.rstrip("/")
    path = urlsplit(base).path
    if path.endswith("/chat/completions") or path.endswith("/api/chat"):
        return base
    if path:
        return base + "/chat/completions"
    return base + "/v1/chat/completions"


def _local_chat_url() -> str:
    url = _local_base()
    try:
        parsed = urlsplit(url)
    except ValueError as exc:
        raise LocalRunnerDown(
            f"Private mode only allows a local runner URL; refusing {url}."
        ) from exc

    hostname = parsed.hostname
    try:
        is_loopback_ip = hostname is not None and ipaddress.ip_address(hostname).is_loopback
    except ValueError:
        is_loopback_ip = False

    if (
        parsed.scheme not in {"http", "https"}
        or parsed.username is not None
        or parsed.password is not None
        or parsed.query
        or parsed.fragment
        or not (hostname == "localhost" or is_loopback_ip)
    ):
        raise LocalRunnerDown(
            f"Private mode only allows a local runner URL; refusing {url}."
        )
    return _append_chat_path(url)


def _post_json(
    url: str,
    payload: dict,
    timeout: float = 30.0,
    headers: dict[str, str] | None = None,
) -> dict:
    """POST JSON to url, return the parsed JSON. Network failures bubble up."""
    req_headers = {"Content-Type": "application/json"}
    if headers:
        req_headers.update(headers)
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers=req_headers,
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _extract_content(body: dict) -> str:
    """Extract assistant text from OpenAI-compatible or Ollama chat payloads."""
    try:
        return body["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        pass
    if isinstance(body, dict):
        msg = body.get("message")
        if isinstance(msg, dict) and isinstance(msg.get("content"), str):
            return msg["content"]
        if isinstance(body.get("response"), str):
            return body["response"]
    raise KeyError("No reply content in response")


def _ask_local(messages: list[dict]) -> str:
    """
    Send the whole conversation to the local model and return its text.
    Raises LocalRunnerDown with a clear message if the runner is off.
    """
    payload = {
        "model": _first_env("FRIDAY_LOCAL_MODEL") or "qwen3:1.7b",
        "messages": messages,
        "stream": False,
        "think": False,
    }
    url = _local_chat_url()
    try:
        body = _post_json(url, payload, timeout=120.0)
    except (OSError, http.client.HTTPException, ValueError) as exc:
        # This fires when the runner is off, returns an error, or times out.
        raise LocalRunnerDown(
            f"Private mode is on but the local runner is not answering at "
            f"{url}. Start it (e.g. `ollama serve`) and try again. "
            f"Nothing was sent to the cloud. ({exc})"
        ) from exc

    try:
        return _extract_content(body)
    except KeyError as exc:
        raise LocalRunnerDown(
            f"Local runner at {url} returned an unexpected reply: {body!r}"
        ) from exc


def _ask_cloud(messages: list[dict]) -> str:
    """
    Normal mode: calls the cloud model.
    Uses standard OpenAI-compatible API (works for Groq, OpenRouter, Gemini, etc).
    """
    api_key = _first_env(*_CLOUD_KEY_ENVS)
    custom_url = _first_env(*_CLOUD_URL_ENVS)

    if not api_key and not custom_url:
        raise RuntimeError("Normal mode requires CLOUD_API_KEY to be set.")

    url = _append_chat_path(custom_url or DEFAULT_CLOUD_URL)
    payload = {
        "model": _first_env(*_CLOUD_MODEL_ENVS) or "llama3-8b-8192",
        "messages": messages,
        "stream": False,
    }
    headers = {"Authorization": f"Bearer {api_key}"} if api_key else None

    try:
        body = _post_json(url, payload, timeout=30.0, headers=headers)
        return _extract_content(body)
    except (OSError, http.client.HTTPException, ValueError, KeyError) as exc:
        raise RuntimeError(f"Cloud API failed: {exc}") from exc


def ask(messages: list[dict] | str) -> str:
    """
    The one function BARBIE calls. `messages` is a list of
    {"role": "user"|"assistant"|"system", "content": "..."} dicts (or a prompt str).

    In private mode this only ever talks to FRIDAY_LOCAL_URL.
    """
    if isinstance(messages, str):
        messages = [{"role": "user", "content": messages}]
    if _is_private():
        return _ask_local(messages)
    return _ask_cloud(messages)
