"""Thin HTTP layer over the Inception API. Two rules matter here more than anywhere
else in this codebase:

1. Reuse one `requests.Session()` for the whole process. A fresh connection per call
   pays a ~0.8-1.5s TCP+TLS handshake every single time.
2. Never `break` out of an SSE-consuming loop on `[DONE]` — always drain to the end.
   An unread response body can't be safely returned to the pool, so urllib3 closes the
   socket instead of reusing it, silently defeating the whole point of the Session.
"""

import json
import os
import time

import requests
from dotenv import load_dotenv

from api.errors import raise_for_api_error

load_dotenv()

BASE_URL = os.getenv("INCEPTION_BASE_URL", "https://api.inceptionlabs.ai/v1")
API_KEY = os.getenv("INCEPTION_API_KEY", "")

_session = requests.Session()
_session.headers.update({"Authorization": f"Bearer {API_KEY}", "Content-Type": "application/json"})

_RETRYABLE_STATUS_CODES = {429, 500, 503}
_RETRY_BACKOFF_SECONDS = (0.5, 1.5)  # one retry attempt, then a second, then give up


def _request_with_retry(method: str, path: str, **kwargs) -> requests.Response:
    resp = None
    for backoff in (0.0, *_RETRY_BACKOFF_SECONDS):
        if backoff:
            time.sleep(backoff)
        resp = _session.request(method, f"{BASE_URL}{path}", timeout=60, **kwargs)
        if resp.status_code not in _RETRYABLE_STATUS_CODES:
            return resp
    return resp  # retries exhausted; caller's raise_for_api_error surfaces the last status


def post_json(path: str, payload: dict) -> dict:
    resp = _request_with_retry("POST", path, json=payload)
    raise_for_api_error(resp)
    return resp.json()


def get_json(path: str) -> dict:
    resp = _request_with_retry("GET", path)
    raise_for_api_error(resp)
    return resp.json()


def post_stream(path: str, payload: dict):
    """Yields parsed SSE `data:` payloads as dicts. Not retried — once a caller has
    started consuming a stream it may already be showing partial output, so silently
    restarting would be worse than surfacing the error."""
    resp = _session.post(f"{BASE_URL}{path}", json={**payload, "stream": True}, stream=True, timeout=60)
    raise_for_api_error(resp)
    with resp:
        for line in resp.iter_lines():
            if not line or not line.startswith(b"data: "):
                continue
            data = line[len(b"data: "):]
            if data == b"[DONE]":
                continue
            yield json.loads(data)
