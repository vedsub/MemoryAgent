"""Offline unit tests for SqliteMemoryService."""

import asyncio
from dataclasses import dataclass, field
import sys
import types as pytypes
from types import SimpleNamespace

try:
    from backends.sqlite_memory import SqliteMemoryService
except ModuleNotFoundError:
    # Provide minimal ADK/GenAI stubs when google-adk is absent offline.
    @dataclass
    class _StubMemoryEntry:
        content: object
        author: str | None = None
        timestamp: str | None = None

    @dataclass
    class _StubSearchMemoryResponse:
        memories: list = field(default_factory=list)

    class _StubBaseMemoryService:
        pass

    @dataclass
    class _StubPart:
        text: str = ""

    @dataclass
    class _StubContent:
        role: str = "user"
        parts: list = field(default_factory=list)

    google_mod = pytypes.ModuleType("google")
    adk_mod = pytypes.ModuleType("google.adk")
    memory_mod = pytypes.ModuleType("google.adk.memory")
    base_mod = pytypes.ModuleType("google.adk.memory.base_memory_service")
    base_mod.BaseMemoryService = _StubBaseMemoryService
    base_mod.SearchMemoryResponse = _StubSearchMemoryResponse
    entry_mod = pytypes.ModuleType("google.adk.memory.memory_entry")
    entry_mod.MemoryEntry = _StubMemoryEntry
    genai_mod = pytypes.ModuleType("google.genai")
    types_mod = pytypes.ModuleType("google.genai.types")
    types_mod.Content = _StubContent
    types_mod.Part = _StubPart
    genai_mod.types = types_mod

    sys.modules.setdefault("google", google_mod)
    sys.modules.setdefault("google.adk", adk_mod)
    sys.modules.setdefault("google.adk.memory", memory_mod)
    sys.modules.setdefault("google.adk.memory.base_memory_service", base_mod)
    sys.modules.setdefault("google.adk.memory.memory_entry", entry_mod)
    sys.modules.setdefault("google.genai", genai_mod)
    sys.modules.setdefault("google.genai.types", types_mod)

    from backends.sqlite_memory import SqliteMemoryService


def _make_event(event_id: str, author: str, text: str, timestamp: float = 1700000000.0):
    return SimpleNamespace(
        id=event_id,
        author=author,
        timestamp=timestamp,
        content=SimpleNamespace(parts=[SimpleNamespace(text=text)]),
    )


def _make_session(app_name: str, user_id: str, session_id: str, events: list):
    return SimpleNamespace(
        app_name=app_name,
        user_id=user_id,
        id=session_id,
        events=events,
    )


def test_survives_restart(tmp_path):
    db_file = tmp_path / "memory.db"
    svc1 = SqliteMemoryService(db_file)
    session = _make_session(
        "memory_lab",
        "asha",
        "monday",
        [_make_event("e1", "user", "I am vegetarian and love ramen.")],
    )
    asyncio.run(svc1.add_session_to_memory(session))

    svc2 = SqliteMemoryService(db_file)
    result = asyncio.run(
        svc2.search_memory(app_name="memory_lab", user_id="asha", query="vegetarian")
    )
    assert len(result.memories) == 1
    assert "vegetarian" in result.memories[0].content.parts[0].text
    assert result.memories[0].timestamp.endswith("+00:00")


def test_ingesting_twice_does_not_duplicate(tmp_path):
    db_file = tmp_path / "memory.db"
    svc = SqliteMemoryService(db_file)
    session = _make_session(
        "memory_lab",
        "asha",
        "monday",
        [_make_event("e1", "user", "I prefer green tea.")],
    )
    asyncio.run(svc.add_session_to_memory(session))
    asyncio.run(svc.add_session_to_memory(session))

    result = asyncio.run(
        svc.search_memory(app_name="memory_lab", user_id="asha", query="green tea")
    )
    assert len(result.memories) == 1


def test_users_are_isolated(tmp_path):
    db_file = tmp_path / "memory.db"
    svc = SqliteMemoryService(db_file)
    asha_session = _make_session(
        "memory_lab",
        "asha",
        "s1",
        [_make_event("e1", "user", "I love spicy ramen.")],
    )
    ravi_session = _make_session(
        "memory_lab",
        "ravi",
        "s2",
        [_make_event("e1", "user", "I love pasta.")],
    )
    asyncio.run(svc.add_session_to_memory(asha_session))
    asyncio.run(svc.add_session_to_memory(ravi_session))

    asha_hits = asyncio.run(
        svc.search_memory(app_name="memory_lab", user_id="asha", query="ramen pasta")
    )
    ravi_hits = asyncio.run(
        svc.search_memory(app_name="memory_lab", user_id="ravi", query="ramen pasta")
    )

    assert len(asha_hits.memories) == 1
    assert "ramen" in asha_hits.memories[0].content.parts[0].text
    assert len(ravi_hits.memories) == 1
    assert "pasta" in ravi_hits.memories[0].content.parts[0].text


def test_keyword_search_misses_synonyms(tmp_path):
    db_file = tmp_path / "memory.db"
    svc = SqliteMemoryService(db_file)
    asyncio.run(
        svc.add_events_to_memory(
            app_name="memory_lab",
            user_id="asha",
            session_id="monday",
            events=[_make_event("e1", "user", "I have two cats.")],
        )
    )

    result = asyncio.run(
        svc.search_memory(app_name="memory_lab", user_id="asha", query="felines")
    )
    assert result.memories == []
