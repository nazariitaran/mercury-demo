import gradio as gr

from tabs import chat, edit, fim, structured, tool_calling

CSS = """
.code-font, .code-font * {
    font-family: Consolas, "SFMono-Regular", Menlo, monospace !important;
    white-space: pre-wrap !important;
    line-height: 1.4 !important;
}
/* gr.HighlightedText emits one "line-break" span per newline, all hardcoded to height:0.
   A blank source line produces two *consecutive* line-break spans (the end of the
   previous line, then the empty line itself) — only style that second one, or every
   ordinary line-ending would also gain height, not just genuinely blank lines. */
.code-font .line-break + .line-break {
    height: 1.4em !important;
}
"""

with gr.Blocks(title="Mercury (Inception Labs) — API Demo") as demo:
    gr.Markdown("# Mercury Diffusion LLM — Feature Demo")
    with gr.Tabs():
        with gr.Tab("Chat"):
            chat.build()
        with gr.Tab("Tool calling"):
            tool_calling.build()
        with gr.Tab("Structured output"):
            structured.build()
        with gr.Tab("Fill-in-the-middle"):
            fim.build()
        with gr.Tab("Code edit completion"):
            edit.build()

if __name__ == "__main__":
    demo.launch(css=CSS)
