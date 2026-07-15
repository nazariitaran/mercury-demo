"""Shared error handling for the Inception API: a small typed exception plus a
status-code-keyed table of user-facing messages, so no tab has to hand-roll either."""

import requests


class ApiError(Exception):
    """Raised for any non-2xx response. Carries the parsed `error` object from the
    API's ErrorResponse body (`{"error": {"message", "type", "param", "code"}}`)."""

    def __init__(self, status_code: int, message: str, code: str | None):
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        self.code = code


def raise_for_api_error(resp: requests.Response) -> None:
    if resp.ok:
        return
    try:
        body = resp.json().get("error", {})
        message, code = body.get("message", resp.text), body.get("code")
    except ValueError:
        message, code = resp.text, None
    raise ApiError(resp.status_code, message, code)


_STATUS_MESSAGES = {
    401: "Authentication failed — check INCEPTION_API_KEY in your .env file.",
    402: "Account/billing issue on the Inception Platform — check your account status.",
    429: "Rate limited by the Mercury API — wait a few seconds and try again.",
    500: "The Mercury API hit an internal error — please retry in a moment.",
    503: "The Mercury API is temporarily overloaded — please retry in a moment.",
}


def friendly_message(exc: Exception) -> str:
    if isinstance(exc, ApiError):
        return _STATUS_MESSAGES.get(exc.status_code, f"API error ({exc.status_code}): {exc.message}")
    if isinstance(exc, requests.Timeout):
        return "Request timed out — the API may be under load; try again."
    if isinstance(exc, requests.ConnectionError):
        return "Could not reach the Inception API — check your network connection."
    return f"Unexpected error: {exc}"


def safe_call(fn, *args, **kwargs):
    """For non-streaming calls: returns (result, None) or (None, friendly_error_string)."""
    try:
        return fn(*args, **kwargs), None
    except (ApiError, requests.RequestException) as exc:
        return None, friendly_message(exc)
