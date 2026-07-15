"""Tab 1 — Chat. Streaming vs. diffusion visualization is one 2-way mode selector
rather than two independent toggles: `diffusing=True` only ever makes sense combined
with `stream=True`, so there's no "diffusion without streaming" request to expose."""

import requests
import gradio as gr

from api.client import post_stream
from api.errors import ApiError, friendly_message
from api.models import list_models

SYSTEM_PROMPT = "You are a helpful assistant."
REASONING_EFFORTS = ["instant", "low", "medium", "high"]
MODES = ["Diffusion visualization", "Streaming"]
DEFAULT_MAX_TOKENS = 5000
DEFAULT_TEMPERATURE = 0.75  # Inception's documented recommended default
DEFAULT_CONTEXT_LENGTH = 128000


def _initial_history():
    return [{"role": "system", "content": SYSTEM_PROMPT}]


def _visible(history):
    return [m for m in history if m["role"] != "system"]


def _context_label(used_tokens, context_length):
    return f"Context: {used_tokens:,} / {context_length:,} tokens"


def build():
    models = list_models("chat")
    model_choices = [m["id"] for m in models]
    context_lengths = {m["id"]: m.get("context_length", DEFAULT_CONTEXT_LENGTH) for m in models}
    default_context_length = context_lengths.get(model_choices[0], DEFAULT_CONTEXT_LENGTH)

    gr.Markdown(
        "Chat with Mercury. Compare a normal streaming reply against the diffusion "
        "visualization, which shows the model's denoising process as it happens."
    )

    history_state = gr.State(_initial_history())

    with gr.Row(equal_height=False):
        with gr.Column(scale=3):
            chatbot = gr.Chatbot(height=500, label=_context_label(0, default_context_length))
            with gr.Row():
                message_box = gr.Textbox(
                    placeholder="Ask Mercury something...",
                    scale=6,
                    show_label=False,
                    container=False,
                )
                send_button = gr.Button("Send", scale=1, variant="primary")
                clear_button = gr.Button("Clear chat", scale=1)

        with gr.Column(scale=1, min_width=220):
            model_dropdown = gr.Dropdown(model_choices, value=model_choices[0], label="Model")
            mode_radio = gr.Radio(MODES, value="Diffusion visualization", label="Response mode")
            effort_dropdown = gr.Dropdown(REASONING_EFFORTS, value="low", label="Reasoning effort")
            temperature_slider = gr.Slider(0.0, 1.5, value=DEFAULT_TEMPERATURE, step=0.05, label="Temperature")
            max_tokens_slider = gr.Slider(64, 24000, value=DEFAULT_MAX_TOKENS, step=1, label="Max tokens")

    def respond(message, history, mode, effort, model, max_tokens, temperature):
        if not message.strip():
            yield history, _visible(history), message
            return

        history = [*history, {"role": "user", "content": message}]
        diffusing = mode == "Diffusion visualization"
        payload = {
            "model": model,
            "messages": history,
            "max_tokens": int(max_tokens),
            "reasoning_effort": effort,
            "temperature": float(temperature),
            "diffusing": diffusing,
            "stream_options": {"include_usage": True},
        }
        history = [*history, {"role": "assistant", "content": ""}]
        finish_reason = None
        usage = None
        context_length = context_lengths.get(model, DEFAULT_CONTEXT_LENGTH)
        try:
            for chunk in post_stream("/chat/completions", payload):
                usage = chunk.get("usage") or usage
                choices = chunk.get("choices") or []
                if not choices:
                    continue
                choice = choices[0]
                delta = choice.get("delta", {}).get("content")
                finish_reason = choice.get("finish_reason") or finish_reason
                if not delta:
                    continue
                history[-1]["content"] = delta if diffusing else history[-1]["content"] + delta
                yield history, _visible(history), ""
        except (ApiError, requests.RequestException) as exc:
            history[-1]["content"] = f"⚠️ {friendly_message(exc)}"
            yield history, _visible(history), ""
            return

        if not history[-1]["content"] and finish_reason == "length":
            history[-1]["content"] = (
                "⚠️ Response was cut off — reasoning consumed the token budget. "
                "Try a lower reasoning effort or raise max_tokens."
            )

        used_tokens = usage.get("prompt_tokens", 0) + usage.get("completion_tokens", 0) if usage else 0
        label = _context_label(used_tokens, context_length)
        yield history, gr.update(value=_visible(history), label=label), ""

    respond_inputs = [message_box, history_state, mode_radio, effort_dropdown, model_dropdown, max_tokens_slider, temperature_slider]
    respond_outputs = [history_state, chatbot, message_box]
    send_button.click(respond, inputs=respond_inputs, outputs=respond_outputs)
    message_box.submit(respond, inputs=respond_inputs, outputs=respond_outputs)

    def clear_chat(model):
        fresh = _initial_history()
        context_length = context_lengths.get(model, DEFAULT_CONTEXT_LENGTH)
        return fresh, gr.update(value=_visible(fresh), label=_context_label(0, context_length))

    clear_button.click(clear_chat, inputs=[model_dropdown], outputs=[history_state, chatbot])
