# Mercury Diffusion LLM — Feature Demo

Companion demo for an article on **diffusion LLMs (dLLMs)**. It is a Gradio app that exercises the commercial dLLM Mercury from [Inception Labs](https://www.inceptionlabs.ai/) across chat, tools, structured output, and code completion.

Full article available here - https://medium.com/@nazariitaran/intro-to-diffusion-llms-for-curious-like-me-0213cd3ccd7c

## Autoregressive vs diffusion LLMs

Most LLMs today are **autoregressive (AR)**: they generate text left to right, one token at a time, each conditioned on everything before it. That sequential loop is simple and strong, but it also caps how much work you can do in parallel per step.

**Diffusion LLMs** take a different route. They start from a noisy (or masked) sequence and refine the whole draft over a small number of denoising steps, updating many positions at once. The result is often faster generation and a generation process you can watch unfold.

<p align="center">
  <img src="assets/how_llm_generates_text.gif" alt="How does an LLM generate text? Autoregressive vs diffusion" width="720" />
</p>

<p align="center"><em>Autoregressive models emit tokens one by one; diffusion models refine a full sequence in parallel.</em></p>

Mercury is Inception Labs’ commercial dLLM. This repo shows what that looks like in practice through their API — including a **diffusion visualization** mode that streams the denoising process into the chat UI instead of only appending finished tokens.

## What’s in the demo

Five tabs in one Gradio process:

| Tab | What it shows |
| --- | --- |
| **Chat** | Streaming replies vs diffusion visualization (watch denoising live) |
| **Tool calling** | Multi-round function calling over a document |
| **Structured output** | JSON constrained by an editable schema |
| **Fill-in-the-middle** | Prefix/suffix code completion |
| **Code edit completion** | Next-edit prediction from a cursor + edit history |

![Mercury demo UI](assets/demo_screenshot.png)

## Setup

You need an Inception API key ([free tier available](https://www.inceptionlabs.ai/models)).

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env   # set INCEPTION_API_KEY
.venv/bin/python app.py
```

For hot reload while developing:

```bash
.venv/bin/gradio app.py
```


## Project layout

```
app.py              # Gradio Blocks + tab wiring
api/                # HTTP client, errors, model listing
tabs/               # One module per feature tab
tools/              # Tool definitions for the tool-calling tab
examples/           # Sample inputs for FIM and edit tabs
assets/             # README media
```

This is a thin UI over the Mercury HTTP API (`requests` + Gradio callbacks). There is no separate backend server.
