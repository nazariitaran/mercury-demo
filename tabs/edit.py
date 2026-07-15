"""Tab 5 — Code edit completion ("next-edit prediction"). Mercury Edit 2's edit endpoint is
not a chat "make this edit" tool: given a recent edit elsewhere (the pattern) and a cursor
position in the file, it predicts what gets edited next near that cursor — closer to
Cursor/Zed's next-edit-suggestion feature. The two inputs are laid out as an explicit
1-then-2 story (pattern, then cursor) so that causality — not just the API shape — is
visible in the UI."""

import difflib
import re

import gradio as gr

from api.client import post_json
from api.errors import safe_call
from api.models import list_model_choices
from examples.edit_examples import EDIT_EXAMPLES

CURSOR_MARKER = "█"
_EXAMPLES_BY_NAME = {ex["name"]: ex for ex in EDIT_EXAMPLES}
_FENCE_RE = re.compile(r"^```[\w+-]*\n(.*?)\n?```$", re.DOTALL)


def _strip_code_fence(text: str) -> str:
    """The model sometimes wraps its predicted region in a markdown code fence even
    though the endpoint returns plain code — confirmed by live testing. Stripping it
    keeps the diff focused on the actual predicted edit instead of fence noise."""
    match = _FENCE_RE.match(text.strip())
    return match.group(1) if match else text


def build_edit_message(file_with_cursor: str, diff_history: str) -> str:
    """`file_with_cursor` doubles as both the endpoint's file-context tag and its
    to-edit-region tag: for this demo's small snippets, the whole file *is* the edit
    region. A real editor integration would send a smaller, currently-visible region
    for the latter instead."""
    if file_with_cursor.count(CURSOR_MARKER) != 1:
        raise gr.Error(f"Mark exactly one cursor position with a single {CURSOR_MARKER} character.")
    region_with_cursor = file_with_cursor.replace(CURSOR_MARKER, "<|cursor|>")
    file_plain = file_with_cursor.replace(CURSOR_MARKER, "")

    # The API rejects requests missing <|recently_viewed_code_snippets|> even when there's
    # nothing to put in it (confirmed by a live 400 during manual testing) — there's no
    # guided field for it, so it's always sent, empty.
    parts = ["<|recently_viewed_code_snippets|>\n<|/recently_viewed_code_snippets|>"]
    if diff_history.strip():
        parts.append(f"<|edit_diff_history|>\n{diff_history}\n<|/edit_diff_history|>")
    parts.append(f"<|current_file_content|>\n{file_plain}\n<|/current_file_content|>")
    parts.append(f"<|code_to_edit|>\n{region_with_cursor}\n<|/code_to_edit|>")
    return "\n".join(parts)


def build():
    model_choices = list_model_choices("edit")

    gr.Markdown(
        "Code edit completion (Mercury Edit 2's **next-edit predictor**) — not a chat "
        "\"make this edit\" tool. Show it a pattern from a recent edit and where your "
        "cursor is now, and it predicts what changes next near the cursor, the same way "
        "Cursor/Zed's next-edit suggestions work. **You never describe the edit.**"
    )

    with gr.Row(equal_height=False):
        with gr.Column(scale=3):
            history_box = gr.Textbox(
                value=EDIT_EXAMPLES[0]["diff_history"],
                label="1. The pattern — a diff of an edit already made elsewhere (optional)",
                lines=6,
            )
            file_box = gr.Code(
                value=EDIT_EXAMPLES[0]["file_content"],
                label=f"2. Your file now — mark the cursor with a single {CURSOR_MARKER}",
                lines=12,
            )
            predict_button = gr.Button("Predict next edit", variant="primary")
            diff_output = gr.Markdown(label="Predicted diff")
            with gr.Accordion("Raw model output", open=False):
                raw_output = gr.Textbox(show_label=False, interactive=False)

        with gr.Column(scale=1, min_width=220):
            model_dropdown = gr.Dropdown(model_choices, value=model_choices[0], label="Model")
            example_dropdown = gr.Dropdown(
                choices=list(_EXAMPLES_BY_NAME), label="Load example", value=EDIT_EXAMPLES[0]["name"]
            )

    def load_example(name):
        example = _EXAMPLES_BY_NAME[name]
        return example["file_content"], example["diff_history"]

    example_dropdown.change(load_example, inputs=example_dropdown, outputs=[file_box, history_box])

    def predict(file_with_cursor, diff_history, model):
        composed = build_edit_message(file_with_cursor, diff_history)
        payload = {"model": model, "messages": [{"role": "user", "content": composed}], "max_tokens": 1024}
        result, error = safe_call(post_json, "/edit/completions", payload)
        if error:
            return f"⚠️ {error}", ""

        predicted_region = _strip_code_fence(result["choices"][0]["message"]["content"] or "")
        original_region = file_with_cursor.replace(CURSOR_MARKER, "")
        diff_lines = difflib.unified_diff(
            original_region.splitlines(keepends=True),
            predicted_region.splitlines(keepends=True),
            fromfile="before",
            tofile="after",
        )
        diff_text = "".join(diff_lines) or "(no changes predicted)"
        return f"```diff\n{diff_text}\n```", predicted_region

    predict_button.click(
        predict,
        inputs=[file_box, history_box, model_dropdown],
        outputs=[diff_output, raw_output],
    )
