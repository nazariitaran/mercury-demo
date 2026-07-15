"""Demo tools for the tool-calling tab: JSON Schema definitions plus the local Python
functions that execute them. The document text is never a model-controlled argument —
it's always supplied by the caller from committed UI state, so the model can't invent
or alter what it's supposedly analyzing."""

import re
from collections import Counter

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "word_frequency_top_n",
            "description": "Return the N most frequent words in the document and their counts.",
            "parameters": {
                "type": "object",
                "properties": {
                    "top_n": {
                        "type": "integer",
                        "description": "How many of the most frequent words to return.",
                        "default": 5,
                    }
                },
                "required": [],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "document_stats",
            "description": "Return character count, word count, sentence count, and average word length.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "count_keyword_occurrences",
            "description": "Count how many times a given keyword or phrase appears (case-insensitive).",
            "parameters": {
                "type": "object",
                "properties": {
                    "keyword": {"type": "string", "description": "The word or phrase to count occurrences of."}
                },
                "required": ["keyword"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "longest_sentence",
            "description": "Return the longest sentence in the document and its word count.",
            "parameters": {"type": "object", "properties": {}, "required": []},
        },
    },
]

_WORD_RE = re.compile(r"[A-Za-z']+")
_SENTENCE_RE = re.compile(r"[^.!?]+[.!?]*")


def _words(text: str) -> list[str]:
    return [w.lower() for w in _WORD_RE.findall(text)]


def _sentences(text: str) -> list[str]:
    return [s.strip() for s in _SENTENCE_RE.findall(text) if s.strip()]


def _word_frequency_top_n(document_text: str, top_n: int = 5) -> dict:
    counts = Counter(_words(document_text))
    return {"top_words": [{"word": w, "count": c} for w, c in counts.most_common(top_n)]}


def _document_stats(document_text: str) -> dict:
    words = _words(document_text)
    sentences = _sentences(document_text)
    avg_word_length = sum(len(w) for w in words) / len(words) if words else 0
    return {
        "character_count": len(document_text),
        "word_count": len(words),
        "sentence_count": len(sentences),
        "average_word_length": round(avg_word_length, 2),
    }


def _count_keyword_occurrences(document_text: str, keyword: str) -> dict:
    count = len(re.findall(re.escape(keyword), document_text, flags=re.IGNORECASE))
    return {"keyword": keyword, "occurrences": count}


def _longest_sentence(document_text: str) -> dict:
    sentences = _sentences(document_text)
    if not sentences:
        return {"sentence": "", "word_count": 0}
    longest = max(sentences, key=lambda s: len(_words(s)))
    return {"sentence": longest, "word_count": len(_words(longest))}


_EXECUTORS = {
    "word_frequency_top_n": _word_frequency_top_n,
    "document_stats": _document_stats,
    "count_keyword_occurrences": _count_keyword_occurrences,
    "longest_sentence": _longest_sentence,
}


def execute_tool(name: str, arguments: dict, document_text: str) -> dict:
    executor = _EXECUTORS.get(name)
    if executor is None:
        return {"error": f"unknown tool {name}"}
    return executor(document_text, **arguments)


def _format_param(name: str, schema: dict) -> str:
    return f"{name}={schema['default']!r}" if "default" in schema else name


def describe_tools() -> list[dict]:
    """Human-readable name/signature/description per tool, derived straight from the
    JSON Schema in TOOLS so the info panel can't drift out of sync with the real definitions."""
    described = []
    for tool in TOOLS:
        fn = tool["function"]
        params = fn["parameters"].get("properties", {})
        signature = ", ".join(_format_param(name, schema) for name, schema in params.items())
        described.append(
            {
                "name": fn["name"],
                "signature": f"{fn['name']}({signature})",
                "description": fn["description"],
            }
        )
    return described
