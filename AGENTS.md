# AGENTS.md

Guidance for coding agents working in this repository.

## What this is

A Gradio app demonstrating five Mercury (Inception Labs diffusion LLM) API capabilities in one
process. Tab order in `app.py`: **Chat**, **Tool calling**, **Structured output**,
**Fill-in-the-middle**, **Code edit completion**. Each tab lives in `tabs/<name>.py` with a
`build()` called once from `app.py`. Gradio callbacks *are* the backend — no separate
frontend/backend split.

## Commands

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env             # set INCEPTION_API_KEY (optional: INCEPTION_BASE_URL)
.venv/bin/python app.py          # or: .venv/bin/gradio app.py for hot reload
```

Prefer `.venv/bin/python` / `.venv/bin/pip` over a bare `python`/`pip` so the venv is unambiguous.

## HTTP client (`api/client.py`)

Talk to the API with raw `requests` via `post_json`, `get_json`, and `post_stream` only.

1. **One process-wide `requests.Session()`** (`_session` at module import). Never build a new
   `Session` or call `requests.post` inside an event handler.
2. **Drain SSE to the end** — on `[DONE]`, `continue`, never `break`. Breaking leaves the body
   unread and urllib3 closes the socket instead of returning it to the pool.
3. Retries (`429` / `500` / `503`, two backoff attempts) apply only to `post_json` / `get_json`,
   never to `post_stream`.

## Architecture

- **`api/errors.py`** — `ApiError`, `friendly_message()`, `safe_call()`. Non-streaming tabs use
  `result, error = safe_call(post_json, ...)`. Chat wraps `post_stream` in
  `try/except (ApiError, requests.RequestException)` and uses `friendly_message()`. Never let a
  raw traceback reach Gradio.
- **`api/models.py`** — `list_models("chat" | "fim" | "edit")` hits
  `/{kind}/completions/models` and returns metadata (including `context_length`), with a small
  hardcoded fallback if the call fails. `list_model_choices(kind)` returns sorted ids only. Call
  these once inside `build()`, never in event handlers. Chat uses `list_models` (not the choices
  wrapper) so it can read `context_length`.
- **`tabs/_common.py`** — shared document picker for tool-calling and structured-output. Commit
  via **"Update document"** into `gr.State` so mid-edit textbox changes do not affect an in-flight
  question. `build_document_picker()` returns `render=False` components; callers `.render()` the
  picker in the sidebar and the textbox/button in the main column.

## Layout

Every tab: `gr.Row(equal_height=False)` → main `Column(scale=3)` + sidebar `Column(scale=1,
min_width=220)`.

- **Main column** — content (chat, code, document) and primary actions next to/under their input
  (Chat **Send**, Tool/Structured **Ask**, FIM **Complete**, Edit **Predict next edit**).
- **Sidebar** — Model dropdown first, then tab-specific settings, then **"Load example"** last
  when present (Chat has none). Reference panels go after the picker: tool-calling's "Available
  tools" accordion, structured's JSON schema box.
- Put settings (`Dropdown` / `Slider`) in the sidebar, not the main column.
- Chat / question rows: `gr.Textbox(..., show_label=False, container=False)` beside a primary
  `gr.Button`. Tool-calling and structured put that input row **above** the output.

## Chat

Two modes via `gr.Radio(["Diffusion visualization", "Streaming"], value="Diffusion visualization")`.
`diffusing=True` only works with `stream=True`.

- **Streaming** — each SSE `delta.content` is a fragment; **append**.
- **Diffusion** — each chunk is the full current buffer; **replace**.

Sidebar: `reasoning_effort` default `"low"`, `temperature` `0.0–1.5` default `0.75` (only
sampling knob that has an effect — do not add `top_p` / `top_k` / penalties / "steps"),
`max_tokens` slider `64–24000` default `5000`.

At API default `reasoning_effort=medium`, reasoning tokens count against `max_tokens` and can
yield empty content with `finish_reason: "length"`. Chat and structured both check for that.

**Context label** on `gr.Chatbot(label=...)`: request
`"stream_options": {"include_usage": true}`; skip chunks with empty `choices` (usage-only final
chunk). Show `prompt_tokens + completion_tokens`, not `total_tokens` (that includes
`reasoning_tokens`, which do not re-enter the next turn). Update the label on the final yield via
`gr.update(...)`. `clear_chat` takes `model_dropdown` so it can reset to that model's
`context_length`.

## Tool calling

Sidebar accordion lists tool signatures from `describe_tools()` (signatures only in the UI). Cap
at `MAX_ROUNDS = 3`; no `tool_choice` — the model decides. Document text comes from committed UI
state / system prompt, not from the model. Tool bubbles use
`"metadata": {"title": ..., "status": "done"}` so they start collapsed.

## Structured output

Editable JSON schema in the sidebar (`DEFAULT_SCHEMA_TEXT`). `ask()` parses it into
`response_format` on every call. Single `gr.JSON` output — success payload or
`{"error": "..."}` (plus `raw_content` when the model reply is not JSON). No
`reasoning_effort` field; `max_tokens` is hardcoded `800`.

## FIM

One `gr.Code` editor; gap marked by a lone `### CODE_COMPLETION_HERE ###` line (`GAP_MARKER`).
`split_editor_text()` requires `line.strip() == GAP_MARKER` and strips the marker entirely —
it is UI-only, never sent. The API field `prompt` means the **prefix**, so do not name the
marker anything involving "prompt".

Output: request JSON (`model`, `prompt`, `suffix`, `max_tokens`) + `gr.HighlightedText` of
`[(prefix, None), (completion, "inserted"), (suffix, None)]` with
`show_inline_category=False` and `elem_classes=["code-font"]`. CSS in `app.py` (passed to
`demo.launch(css=CSS)`) sets monospace / `pre-wrap` and fixes blank-line height for consecutive
`.line-break` spans.

## Edit

Two inputs: `history_box` (prior edit pattern as a diff) and `file_box` (current file with a
single `█` cursor). `build_edit_message()` sends the same file text for both
`<|current_file_content|>` (marker stripped) and `<|code_to_edit|>` (marker → `<|cursor|>`).
Always include empty `<|recently_viewed_code_snippets|>` tags — omitting them returns 400.
Strip markdown fences from the model reply via `_strip_code_fence()` before diffing.
