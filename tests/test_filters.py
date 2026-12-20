"""Offline unit tests for selective memory filtering."""

import importlib.util
from pathlib import Path
from types import SimpleNamespace

try:
    from memory_agent.filters import is_memorable, select_memorable
except ModuleNotFoundError:
    _path = Path(__file__).resolve().parents[1] / "memory_agent" / "filters.py"
    _spec = importlib.util.spec_from_file_location("memory_agent_filters", _path)
    _mod = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_mod)
    is_memorable = _mod.is_memorable
    select_memorable = _mod.select_memorable


def _make_event(author: str, text: str):
    return SimpleNamespace(
        author=author,
        content=SimpleNamespace(parts=[SimpleNamespace(text=text)]),
    )


def test_keeps_preferences():
    events = [
        _make_event("user", "I am vegetarian."),
        _make_event("user", "I love ramen."),
        _make_event("user", "I like green tea."),
        _make_event("user", "I prefer window seats."),
        _make_event("user", "My name is Asha."),
        _make_event("user", "My favourite animal is a cat."),
        _make_event("user", "My favorite color is blue."),
        _make_event("user", "I am allergic to peanuts."),
        _make_event("user", "I do not eat shellfish."),
        _make_event("user", "I dont like mushrooms."),
    ]
    assert all(is_memorable(ev) for ev in events)


def test_drops_chitchat_and_model_text():
    events = [
        _make_event("user", "Hi there!"),
        _make_event("user", "What is the weather today?"),
        _make_event("user", "Thanks a lot."),
        _make_event("mem", "I like that idea, and my name is Mem."),
        _make_event("assistant", "I am happy to help you!"),
    ]
    assert not any(is_memorable(ev) for ev in events)


def test_filters_mixed_list_to_one_item():
    mixed = [
        _make_event("user", "Hello!"),
        _make_event("mem", "I love helping with lunch ideas."),
        _make_event("user", "I prefer spicy noodles for lunch."),
        _make_event("user", "Sounds good, bye."),
    ]
    kept = select_memorable(mixed)
    assert len(kept) == 1
    assert kept[0] is mixed[2]
