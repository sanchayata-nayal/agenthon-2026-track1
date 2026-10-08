"""Small, budgeted client for the organizer-injected House chat route.

There is no provider fallback and no automatic retry. A failed or lost response can
still consume an admitted request, so every attempted HTTP request spends a local
slot. The default urllib proxy handlers read the injected environment unchanged.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from http.client import HTTPException
import json
import math
import os
import threading
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


HOUSE_REQUEST_LIMIT = 25
HOUSE_OUTPUT_TOKEN_LIMIT = 4_000
MAX_RESPONSE_BYTES = 2 * 1024 * 1024


class HouseError(RuntimeError):
    """A safe-to-display House configuration, budget, or completion error."""


class HouseResponseError(HouseError):
    """An admitted response which the caller may repair within its budget."""


class _NoRedirect(HTTPRedirectHandler):
    """Prevent bearer forwarding or another method/path after an HTTP redirect."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def urlopen(request: Request, *, timeout: float):
    """Open the exact route using urllib's environment-aware proxy handling.

    Passing only a redirect handler keeps urllib's default ProxyHandler, including
    HTTP(S)_PROXY and NO_PROXY behavior. Do not install a proxy-free opener here.
    This small boundary is also mocked in unit tests; tests never contact a model.
    """

    return build_opener(_NoRedirect()).open(request, timeout=timeout)


def _bounded_integer(value: int, name: str, maximum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= maximum:
        raise HouseError(f"{name} must be an integer between 1 and {maximum}.")
    return value


def _route_url(endpoint: str) -> str:
    if not isinstance(endpoint, str) or not endpoint:
        raise HouseError("MODEL_ENDPOINT is required; House access is not configured.")
    # urlsplit silently strips some control characters: reject them before parsing.
    if any(character.isspace() or ord(character) < 32 for character in endpoint) or "\\" in endpoint:
        raise HouseError("MODEL_ENDPOINT must be an HTTP(S) origin without whitespace.")
    try:
        parts = urlsplit(endpoint)
        valid_port = parts.port is None or 1 <= parts.port <= 65_535
        valid_origin = (
            parts.scheme in {"http", "https"}
            and bool(parts.netloc)
            and bool(parts.hostname)
            and parts.username is None
            and parts.password is None
            and not parts.netloc.endswith(":")
            and valid_port
            and parts.path in {"", "/"}
            and not parts.query
            and not parts.fragment
            and "?" not in endpoint
            and "#" not in endpoint
        )
    except ValueError:
        valid_origin = False
    if not valid_origin:
        raise HouseError("MODEL_ENDPOINT must be an HTTP(S) origin with no credentials, path, query, or fragment.")
    return endpoint.rstrip("/") + "/v1/chat/completions"


class HouseClient:
    """One task's fixed-sampling House client and conservative request counter."""

    def __init__(
        self,
        endpoint: str,
        model: str,
        token: str,
        *,
        max_requests: int = 8,
        max_tokens: int = HOUSE_OUTPUT_TOKEN_LIMIT,
    ) -> None:
        self._url = _route_url(endpoint)
        if not isinstance(model, str) or not model.strip() or any(ord(char) < 32 for char in model):
            raise HouseError("MODEL_NAME is required and must contain a valid runtime alias.")
        if not isinstance(token, str) or not token.strip() or any(char.isspace() or ord(char) < 32 for char in token):
            raise HouseError("MODEL_TOKEN is required and must contain a valid bearer credential.")
        self._model = model
        self._token = token
        self._max_requests = _bounded_integer(max_requests, "max_requests", HOUSE_REQUEST_LIMIT)
        self._max_tokens = _bounded_integer(max_tokens, "max_tokens", HOUSE_OUTPUT_TOKEN_LIMIT)
        self._requests_used = 0
        self._budget_lock = threading.Lock()

    @classmethod
    def from_env(cls, max_requests: int = 8, max_tokens: int = HOUSE_OUTPUT_TOKEN_LIMIT) -> HouseClient:
        """Require all three injected settings; never guess a model or endpoint."""

        return cls(
            os.environ.get("MODEL_ENDPOINT", ""),
            os.environ.get("MODEL_NAME", ""),
            os.environ.get("MODEL_TOKEN", ""),
            max_requests=max_requests,
            max_tokens=max_tokens,
        )

    @property
    def requests_used(self) -> int:
        with self._budget_lock:
            return self._requests_used

    def complete(
        self,
        messages: Sequence[Mapping[str, str]],
        timeout_seconds: float = 120.0,
    ) -> str:
        """Return one complete text answer, spending exactly one attempted slot.

        Caller-side repair is explicit: a retry here would hide its request cost.
        Errors intentionally exclude endpoint, bearer, proxy, and response bodies.
        """

        if (
            isinstance(timeout_seconds, bool)
            or not isinstance(timeout_seconds, (int, float))
            or not math.isfinite(timeout_seconds)
            or timeout_seconds <= 0
        ):
            raise HouseError("House timeout_seconds must be a finite positive number.")
        if isinstance(messages, (str, bytes)) or not isinstance(messages, Sequence) or not messages:
            raise HouseError("House messages must be a non-empty sequence of text messages.")
        clean_messages = []
        for message in messages:
            if (
                not isinstance(message, Mapping)
                or set(message) != {"role", "content"}
                or not isinstance(message["role"], str)
                or message["role"] not in {"system", "user", "assistant"}
                or not isinstance(message["content"], str)
            ):
                raise HouseError("Each House message must contain only a supported role and text content.")
            clean_messages.append({"role": message["role"], "content": message["content"]})
        payload = {
            "model": self._model,
            "messages": clean_messages,
            "max_tokens": self._max_tokens,
            "n": 1,
            "temperature": 0,
            "seed": 42,
            "chat_template_kwargs": {"enable_thinking": False},
        }
        request = Request(
            self._url,
            data=json.dumps(payload, ensure_ascii=False, allow_nan=False).encode("utf-8"),
            headers={
                "Authorization": "Bearer " + self._token,
                "Content-Type": "application/json",
                "Accept": "application/json",
            },
            method="POST",
        )
        with self._budget_lock:
            if self._requests_used >= self._max_requests:
                raise HouseError(f"House request budget exhausted ({self._max_requests} attempted requests).")
            self._requests_used += 1
        try:
            with urlopen(request, timeout=float(timeout_seconds)) as response:
                status = response.status
                if status != 200:
                    raise HouseError(f"House returned HTTP {status}; no automatic retry was performed.")
                body = response.read(MAX_RESPONSE_BYTES + 1)
        except HTTPError as error:
            status = error.code
            error.close()
            if status in {401, 403}:
                raise HouseError(f"House refused the request (HTTP {status}); check injected House and proxy settings.") from None
            if status == 429:
                raise HouseError("House refused the request (HTTP 429); request or rate allowance is unavailable.") from None
            raise HouseError(f"House request failed (HTTP {status}); no automatic retry was performed.") from None
        except (URLError, OSError, HTTPException):
            raise HouseError("House connection failed or timed out; the attempted request remains counted.") from None
        if len(body) > MAX_RESPONSE_BYTES:
            raise HouseResponseError("House response exceeded the 2 MiB safety limit.")
        try:
            completion = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError, RecursionError):
            raise HouseResponseError("House returned invalid or incomplete JSON.") from None
        if not isinstance(completion, dict) or completion.get("error"):
            raise HouseResponseError("House returned an error or malformed completion object.")
        choices = completion.get("choices")
        if not isinstance(choices, list) or len(choices) != 1 or not isinstance(choices[0], dict):
            raise HouseResponseError("House response must contain exactly one completion choice.")
        choice = choices[0]
        finish_reason = choice.get("finish_reason")
        if finish_reason == "length":
            raise HouseResponseError("House response was truncated at the output-token limit; request a smaller solution.")
        if finish_reason != "stop":
            raise HouseResponseError("House response did not finish normally; no complete text answer is available.")
        message = choice.get("message")
        if not isinstance(message, dict) or message.get("role", "assistant") != "assistant":
            raise HouseResponseError("House response is missing a valid assistant message.")
        if message.get("tool_calls") or message.get("function_call") or message.get("refusal"):
            raise HouseResponseError("House returned a tool request or refusal instead of a text solution.")
        content = message.get("content")
        if not isinstance(content, str) or not content.strip():
            raise HouseResponseError("House returned an empty or non-text answer.")
        return content
