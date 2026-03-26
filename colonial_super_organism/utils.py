from __future__ import annotations

import re
from typing import Iterable, List, Sequence, TypeVar

T = TypeVar("T")

STOPWORDS = {
    "a",
    "an",
    "and",
    "are",
    "as",
    "at",
    "be",
    "by",
    "for",
    "from",
    "i",
    "if",
    "in",
    "into",
    "is",
    "it",
    "of",
    "on",
    "or",
    "please",
    "that",
    "the",
    "their",
    "then",
    "this",
    "to",
    "we",
    "with",
    "would",
    "you",
}

FILLER_PATTERNS = (
    r"\bplease\b",
    r"\bcan you\b",
    r"\bcould you\b",
    r"\bwould you\b",
    r"\bi need\b",
    r"\bi want\b",
    r"\blet'?s\b",
)


def clamp(value: float, minimum: float = 0.0, maximum: float = 1.0) -> float:
    return max(minimum, min(maximum, value))


def dedupe_preserve_order(items: Iterable[T]) -> List[T]:
    seen = set()
    ordered: List[T] = []
    for item in items:
        if item in seen:
            continue
        seen.add(item)
        ordered.append(item)
    return ordered


def normalize_text(text: str) -> str:
    return re.sub(r"\s+", " ", text.strip())


def strip_conversational_filler(text: str) -> str:
    cleaned = text
    for pattern in FILLER_PATTERNS:
        cleaned = re.sub(pattern, "", cleaned, flags=re.IGNORECASE)
    return normalize_text(cleaned)


def split_task_tokens(text: str) -> List[str]:
    normalized = strip_conversational_filler(text)
    chunks = re.split(r"[.;\n]+|\band then\b|\bthen\b|\balso\b", normalized, flags=re.IGNORECASE)
    cleaned = [normalize_text(chunk) for chunk in chunks if normalize_text(chunk)]
    if len(cleaned) <= 1:
        chunks = re.split(r",|\band\b", normalized, flags=re.IGNORECASE)
        cleaned = [normalize_text(chunk) for chunk in chunks if normalize_text(chunk)]
    return dedupe_preserve_order(cleaned or [normalized])


def extract_significant_words(text: str, limit: int = 6) -> List[str]:
    words = re.findall(r"[A-Za-z0-9][A-Za-z0-9_-]*", text.lower())
    filtered = [word for word in words if len(word) > 2 and word not in STOPWORDS]
    return dedupe_preserve_order(filtered)[:limit]


def first_sentence(text: str, fallback_limit: int = 180) -> str:
    parts = re.split(r"(?<=[.!?])\s+", normalize_text(text), maxsplit=1)
    if parts and parts[0]:
        return parts[0][:fallback_limit]
    return normalize_text(text)[:fallback_limit]


def format_words(words: Sequence[str]) -> str:
    return ", ".join(words) if words else "none"
