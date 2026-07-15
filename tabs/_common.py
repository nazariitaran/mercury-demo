"""Shared document-picker for the tool-calling and structured-output tabs: pick a
sample document or paste a custom one, then explicitly commit it before asking
questions. The commit step deliberately decouples "what's being edited" from "what
the ongoing Q&A session is about" — mid-conversation textbox edits shouldn't
retroactively change context for a question already in flight.

Components are built with `render=False` and returned unlaid-out, since the picker
belongs in a tab's sidebar (as the last control) while the textbox/commit button
belong in the main content column — callers place each with `.render()`."""

import gradio as gr

from tools.sample_documents import SAMPLE_DOCUMENTS

CUSTOM_LABEL = "Custom (paste below)"


def build_document_picker():
    """Returns `(picker, text_box, commit_button, document_state)`, none of them laid
    out yet. Tab-specific code should read questions against `document_state`, never
    the live textbox."""
    choices = [*SAMPLE_DOCUMENTS.keys(), CUSTOM_LABEL]
    default_text = SAMPLE_DOCUMENTS[choices[0]]
    document_state = gr.State(default_text)

    picker = gr.Dropdown(choices=choices, value=choices[0], label="Load example", render=False)
    text_box = gr.Textbox(value=default_text, lines=10, label="Document text", render=False)
    commit_button = gr.Button("Update document", render=False)

    picker.change(lambda choice: SAMPLE_DOCUMENTS.get(choice, ""), inputs=picker, outputs=text_box)
    commit_button.click(lambda text: text, inputs=text_box, outputs=document_state)

    return picker, text_box, commit_button, document_state
