"""Populates each tab's model dropdown from the live, endpoint-specific model list,
falling back to a hardcoded entry if the listing call fails (so the app can still start)."""

from api.client import get_json

_ENDPOINTS = {
    "chat": "/chat/completions/models",
    "fim": "/fim/completions/models",
    "edit": "/edit/completions/models",
}
_FALLBACK_MODELS = {
    "chat": [{"id": "mercury-2", "context_length": 128000}],
    "fim": [{"id": "mercury-edit-2", "context_length": 32000}],
    "edit": [{"id": "mercury-edit-2", "context_length": 32000}],
}


def list_models(kind: str) -> list[dict]:
    """Full model metadata (id, context_length, ...) for an endpoint, live if possible,
    falling back to a small hardcoded entry if the listing call fails."""
    try:
        return get_json(_ENDPOINTS[kind])["data"] or _FALLBACK_MODELS[kind]
    except Exception:
        return _FALLBACK_MODELS[kind]


def list_model_choices(kind: str) -> list[str]:
    return sorted(m["id"] for m in list_models(kind))
