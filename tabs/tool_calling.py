"""Tab 4 — Tool calling. Mercury decides on its own whether to call a tool (there's no
`tool_choice` in this request schema to force it), so the round trip loops until the
model returns a plain answer or a small round cap is hit."""

import json

import gradio as gr

from api.client import post_json
from api.errors import safe_call
from api.models import list_model_choices
from tabs._common import build_document_picker
from tools.definitions import TOOLS, describe_tools, execute_tool

MAX_ROUNDS = 3


def _tools_info_markdown() -> str:
    lines = []
    lines += [f"- `{tool['signature']}`" for tool in describe_tools()]
    return "\n".join(lines)


def build():
    model_choices = list_model_choices("chat")

    gr.Markdown(
        "Ask questions about a document. Mercury can call the provided tools (word "
        "frequency, document stats, keyword counts, longest sentence) when helpful — "
        "tool use is always model-decided, never forced."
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
            chatbot = gr.Chatbot(height=350)

        with gr.Column(scale=1, min_width=220):
            model_dropdown = gr.Dropdown(model_choices, value=model_choices[0], label="Model")
            picker.render()
            with gr.Accordion("Available tools", open=True):
                gr.Markdown(_tools_info_markdown())

    def ask(question, document_text, model, display_history):
        if not question.strip():
            yield display_history, question
            return

        display_history = [*display_history, {"role": "user", "content": question}]
        yield display_history, ""

        messages = [
            {
                "role": "system",
                "content": f"Answer questions about this document using the provided tools when helpful:\n\n{document_text}",
            },
            {"role": "user", "content": question},
        ]

        for _ in range(MAX_ROUNDS):
            payload = {"model": model, "messages": messages, "tools": TOOLS}
            completion, error = safe_call(post_json, "/chat/completions", payload)
            if error:
                display_history = [*display_history, {"role": "assistant", "content": f"⚠️ {error}"}]
                yield display_history, ""
                return

            message = completion["choices"][0]["message"]
            tool_calls = message.get("tool_calls")
            if not tool_calls:
                display_history = [
                    *display_history,
                    {"role": "assistant", "content": message.get("content") or ""},
                ]
                yield display_history, ""
                return

            messages.append(message)
            for tool_call in tool_calls:
                name = tool_call["function"]["name"]
                arguments = json.loads(tool_call["function"]["arguments"] or "{}")
                result = execute_tool(name, arguments, document_text)
                call_repr = ", ".join(f"{k}={v!r}" for k, v in arguments.items())
                display_history = [
                    *display_history,
                    {
                        "role": "assistant",
                        "content": json.dumps(result, indent=2),
                        "metadata": {"title": f"🔧 {name}({call_repr})", "status": "done"},
                    },
                ]
                yield display_history, ""
                messages.append({"role": "tool", "tool_call_id": tool_call["id"], "content": json.dumps(result)})

        display_history = [
            *display_history,
            {"role": "assistant", "content": "⚠️ Stopped after multiple tool-call rounds without a final answer."},
        ]
        yield display_history, ""

    ask_inputs = [question_box, document_state, model_dropdown, chatbot]
    ask_outputs = [chatbot, question_box]
    ask_button.click(ask, inputs=ask_inputs, outputs=ask_outputs)
    question_box.submit(ask, inputs=ask_inputs, outputs=ask_outputs)
