"""Selective filters for deciding which session events belong in memory."""

import re
from typing import Iterable

MEMORABLE_PATTERNS: tuple[re.Pattern[str], ...] = (
    re.compile(r"\bi(?:\s+am|'m)\b", re.IGNORECASE),
    re.compile(r"\bi\s+love\b", re.IGNORECASE),
    re.compile(r"\bi\s+like\b", re.IGNORECASE),
    re.compile(r"\bi\s+prefer\b", re.IGNORECASE),
    re.compile(r"\bmy\s+name\s+is\b", re.IGNORECASE),
    re.compile(r"\bmy\s+favou?rite\b", re.IGNORECASE),
    re.compile(r"\ballergic\b", re.IGNORECASE),
    re.compile(r"\bi\s+(?:do\s+not|don'?t)\s+(?:like|eat)\b", re.IGNORECASE),
)


def event_text(event) -> str:
    """Extract concatenated text parts from an ADK-style event."""
    content = getattr(event, "content", None)
    if content is None:
        return ""
    parts = getattr(content, "parts", None) or []
    return "".join(
        text for part in parts if isinstance((text := getattr(part, "text", None)), str)
    )


def is_memorable(event) -> bool:
    """Return True if a user event contains a preference or fact statement."""
    if getattr(event, "author", None) != "user":
        return False
    text = event_text(event).strip()
    if not text:
        return False
    return any(pattern.search(text) for pattern in MEMORABLE_PATTERNS)


def select_memorable(events: Iterable) -> list:
    """Filter an iterable of events down to memorable user statements."""
    return [event for event in events if is_memorable(event)]
