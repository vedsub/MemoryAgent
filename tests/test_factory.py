"""Offline unit tests for the memory backend factory."""

from dataclasses import dataclass, field
import sys
import types as pytypes

import pytest


def _ensure_adk_stubs() -> None:
    """Install minimal ADK/GenAI stubs only when google-adk is absent offline."""
    try:
        from google.adk.memory import InMemoryMemoryService  # noqa: F401
        return
    except ModuleNotFoundError:
        pass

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

    class _StubInMemoryMemoryService(_StubBaseMemoryService):
        pass

    @dataclass
    class _StubPart:
        text: str = ""

    @dataclass
    class _StubContent:
        role: str = "user"
        parts: list = field(default_factory=list)

    google_mod = sys.modules.setdefault("google", pytypes.ModuleType("google"))
    adk_mod = sys.modules.setdefault("google.adk", pytypes.ModuleType("google.adk"))
    memory_mod = sys.modules.setdefault(
        "google.adk.memory", pytypes.ModuleType("google.adk.memory")
    )
    if not hasattr(memory_mod, "InMemoryMemoryService"):
        memory_mod.InMemoryMemoryService = _StubInMemoryMemoryService

    base_mod = sys.modules.setdefault(
        "google.adk.memory.base_memory_service",
        pytypes.ModuleType("google.adk.memory.base_memory_service"),
    )
    base_mod.BaseMemoryService = _StubBaseMemoryService
    base_mod.SearchMemoryResponse = _StubSearchMemoryResponse

    entry_mod = sys.modules.setdefault(
        "google.adk.memory.memory_entry",
        pytypes.ModuleType("google.adk.memory.memory_entry"),
    )
    entry_mod.MemoryEntry = _StubMemoryEntry

    genai_mod = sys.modules.setdefault(
        "google.genai", pytypes.ModuleType("google.genai")
    )
    types_mod = sys.modules.setdefault(
        "google.genai.types", pytypes.ModuleType("google.genai.types")
    )
    types_mod.Content = _StubContent
    types_mod.Part = _StubPart
    genai_mod.types = types_mod
    google_mod.adk = adk_mod
    google_mod.genai = genai_mod


_ensure_adk_stubs()

from google.adk.memory import InMemoryMemoryService  # noqa: E402

from backends.factory import build_memory_service  # noqa: E402
from backends.sqlite_memory import SqliteMemoryService  # noqa: E402


def test_default_is_in_memory_service(monkeypatch):
    monkeypatch.delenv("MEMORY_BACKEND", raising=False)
    service = build_memory_service()
    assert isinstance(service, InMemoryMemoryService)


def test_sqlite_backend_returns_sqlite_memory_service(monkeypatch, tmp_path):
    db_file = tmp_path / "test_factory.db"
    monkeypatch.setenv("MEMORY_BACKEND", "sqlite")
    monkeypatch.setenv("MEMORY_DB", str(db_file))
    service = build_memory_service()
    assert isinstance(service, SqliteMemoryService)
    assert service.db_path == db_file


def test_unknown_backend_raises_value_error(monkeypatch):
    monkeypatch.setenv("MEMORY_BACKEND", "unknown_backend")
    with pytest.raises(ValueError, match="Unknown MEMORY_BACKEND"):
        build_memory_service()
