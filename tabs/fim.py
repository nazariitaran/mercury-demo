"""Tab 2 — Fill-in-the-middle. Single blocking call, no streaming.

The editor holds prefix and suffix together as one file rather than two separate boxes —
closer to how FIM actually feels to use (a gap in existing code) — with a single
`### CODE_COMPLETION_HERE ###` marker line indicating where the gap is, the same "mark the one spot" idea as
the edit tab's `█` cursor marker, just for a prefix/suffix split instead of a single cursor.
Deliberately not called "PROMPT": the FIM endpoint's actual request field named `prompt` is
the *entire prefix* (confirmed by live testing), not this marker — the marker itself carries
no data at all and is stripped out before the request is built, so naming it "prompt" would
suggest it's part of the payload when it isn't. The marker must sit alone on its line: it's a
plain boundary, not a place to type instructions — text folded into the prefix would land at
column 0 regardless of the surrounding indentation (e.g. mid-docstring), producing bad
completions.
"""

import json

import gradio as gr

from api.client import post_json
from api.errors import safe_call
from api.models import list_model_choices
from examples.fim_examples import FIM_EXAMPLES

_EXAMPLES_BY_NAME = {ex["name"]: ex for ex in FIM_EXAMPLES}
DEFAULT_MAX_TOKENS = 8000
GAP_MARKER = "### CODE_COMPLETION_HERE ###"


def _combined_editor_text(prefix: str, suffix: str) -> str:
    return f"{prefix}{GAP_MARKER}\n{suffix}"


def split_editor_text(text: str) -> tuple[str, str]:
    """Splits the combined editor text into (prefix, suffix) around the single
    `### CODE_COMPLETION_HERE ###` marker line, which must be alone on its line."""
    lines = text.splitlines(keepends=True)
    marker_indices = [i for i, line in enumerate(lines) if line.strip() == GAP_MARKER]
    if len(marker_indices) != 1:
        raise gr.Error(f"Mark exactly one gap with a single `{GAP_MARKER}` line (nothing else on that line).")

    index = marker_indices[0]
    prefix = "".join(lines[:index])
    suffix = "".join(lines[index + 1:])
    return prefix, suffix


def _request_body_json(model: str, prefix: str, suffix: str) -> str:
    payload = {"model": model, "prompt": prefix, "suffix": suffix, "max_tokens": DEFAULT_MAX_TOKENS}
    return json.dumps(payload, indent=2)


def build():
    model_choices = list_model_choices("fim")

    gr.Markdown(
        "Fill-in-the-middle: write code with a gap marked by a "
        f"`{GAP_MARKER}` line, and Mercury Edit 2 completes it. No streaming — FIM "
        "responses are returned in one shot."
    )

    with gr.Row(equal_height=False):
        with gr.Column(scale=3):
            editor_box = gr.Code(
                value=_combined_editor_text(FIM_EXAMPLES[0]["prefix"], FIM_EXAMPLES[0]["suffix"]),
                label=f"Code with a gap (mark it with a single `{GAP_MARKER}` line)",
                lines=18,
            )
            complete_button = gr.Button("Complete", variant="primary")
            with gr.Row(equal_height=False):
                with gr.Column():
                    request_display = gr.Code(
                        label="Request body — POST /fim/completions",
                        language="json",
                        interactive=False,
                        wrap_lines=True,
                    )
                with gr.Column():
                    result_display = gr.HighlightedText(
                        label="Completed result",
                        show_inline_category=False,
                        color_map={"inserted": "green"},
                        elem_classes=["code-font"],
                    )

        with gr.Column(scale=1, min_width=220):
            model_dropdown = gr.Dropdown(model_choices, value=model_choices[0], label="Model")
            example_dropdown = gr.Dropdown(
                choices=list(_EXAMPLES_BY_NAME), label="Load example", value=FIM_EXAMPLES[0]["name"]
            )

    def load_example(name):
        example = _EXAMPLES_BY_NAME[name]
        return _combined_editor_text(example["prefix"], example["suffix"])

    example_dropdown.change(load_example, inputs=example_dropdown, outputs=[editor_box])

    def complete(editor_text, model):
        prefix, suffix = split_editor_text(editor_text)
        request_json = _request_body_json(model, prefix, suffix)
        payload = {"model": model, "prompt": prefix, "suffix": suffix, "max_tokens": DEFAULT_MAX_TOKENS}
        result, error = safe_call(post_json, "/fim/completions", payload)
        if error:
            return request_json, [(f"⚠️ {error}", None)]
        completion = result["choices"][0]["text"]
        return request_json, [(prefix, None), (completion, "inserted"), (suffix, None)]

    complete_button.click(
        complete,
        inputs=[editor_box, model_dropdown],
        outputs=[request_display, result_display],
    )
