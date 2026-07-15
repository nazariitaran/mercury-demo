"""Tab 5 — Structured output. Same document Q&A shape as the tool-calling tab, but the
response is constrained to a JSON schema instead of allowing tool calls."""

import json

import gradio as gr

from api.client import post_json
from api.errors import safe_call
from api.models import list_model_choices
from tabs._common import build_document_picker

DOCUMENT_ANSWER_SCHEMA = {
    "type": "object",
    "properties": {
        "answer": {"type": "string", "description": "The direct answer to the question, in plain language."},
        "confidence": {
            "type": "string",
            "enum": ["low", "medium", "high"],
            "description": "Self-assessed confidence that the answer is fully supported by the document.",
        },
        "supporting_quote": {
            "type": "string",
            "description": "A short verbatim quote from the document supporting the answer, or an empty string if none applies.",
        },
    },
    "required": ["answer", "confidence", "supporting_quote"],
    "additionalProperties": False,
}
DEFAULT_SCHEMA_TEXT = json.dumps(DOCUMENT_ANSWER_SCHEMA, indent=2)


def build():
    model_choices = list_model_choices("chat")

    gr.Markdown(
        "Ask questions about a document. Responses are constrained to the JSON schema "
        "defined in the sidebar — edit it to change the shape of the answer."
    )

    picker, text_box, commit_button, document_state = build_document_picker()

    with gr.Row(equal_height=False):
        with gr.Column(scale=3):
            text_box.render()
            commit_button.render()
            with gr.Row():
                question_box = gr.Textbox(
                    placeholder="Ask a question about the document...",
                    scale=6,
                    show_label=False,
                    container=False,
                )
                ask_button = gr.Button("Ask", scale=1, variant="primary")
            json_output = gr.JSON(label="Structured response")

        with gr.Column(scale=1, min_width=220):
            model_dropdown = gr.Dropdown(model_choices, value=model_choices[0], label="Model")
            picker.render()
            schema_box = gr.Code(
                value=DEFAULT_SCHEMA_TEXT, language="json", label="JSON schema"
            )

    def ask(question, document_text, model, schema_text):
        if not question.strip():
            return {}

        try:
            schema = json.loads(schema_text)
        except json.JSONDecodeError as exc:
            return {"error": f"Invalid JSON schema: {exc}"}

        response_format = {
            "type": "json_schema",
            "json_schema": {"name": "structured_response", "strict": True, "schema": schema},
        }
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": f"Answer questions about this document:\n\n{document_text}"},
                {"role": "user", "content": question},
            ],
            "max_tokens": 800,
            "response_format": response_format,
        }
        completion, error = safe_call(post_json, "/chat/completions", payload)
        if error:
            return {"error": error}

        choice = completion["choices"][0]
        content = choice["message"]["content"] or ""
        if not content and choice.get("finish_reason") == "length":
            return {"error": "Response was cut off — reasoning consumed the token budget. Try raising max_tokens."}

        try:
            return json.loads(content)
        except json.JSONDecodeError:
            return {"error": "Model did not return valid JSON", "raw_content": content}

    ask_inputs = [question_box, document_state, model_dropdown, schema_box]
    ask_button.click(ask, inputs=ask_inputs, outputs=[json_output])
    question_box.submit(ask, inputs=ask_inputs, outputs=[json_output])
