from __future__ import annotations

import re

STOPWORDS = {
    "a",
    "an",
    "and",
    "api",
    "are",
    "be",
    "can",
    "do",
    "for",
    "from",
    "get",
    "how",
    "i",
    "in",
    "is",
    "me",
    "of",
    "on",
    "or",
    "please",
    "show",
    "tell",
    "the",
    "to",
    "using",
    "what",
    "with",
}


def tokenize(text: str) -> list[str]:
    return re.findall(r"[a-z0-9_]+", text.lower())


def normalized_terms(text: str) -> list[str]:
    return [term for term in tokenize(text) if len(term) > 2 and term not in STOPWORDS]


def unique_preserve_order(items: list[str]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for item in items:
        if item not in seen:
            seen.add(item)
            ordered.append(item)
    return ordered
