"""Offline unit tests for ADK memory callbacks."""

import asyncio
import importlib.util
from pathlib import Path
from types import SimpleNamespace

try:
    from memory_agent.callbacks import save_session_to_memory
except ModuleNotFoundError:
    _path = Path(__file__).resolve().parents[1] / "memory_agent" / "callbacks.py"
    _spec = importlib.util.spec_from_file_location("memory_agent_callbacks", _path)
    _mod = importlib.util.module_from_spec(_spec)
    _spec.loader.exec_module(_mod)
    save_session_to_memory = _mod.save_session_to_memory


class _FakeMemoryService:
    def __init__(self):
        self.saved = []

    async def add_session_to_memory(self, session):
        self.saved.append(session)


def test_saves_session_when_memory_service_exists():
    session = SimpleNamespace(id="monday")
    service = _FakeMemoryService()
    ctx = SimpleNamespace(memory_service=service, session=session)
    callback_context = SimpleNamespace(_invocation_context=ctx)

    result = asyncio.run(save_session_to_memory(callback_context))

    assert result is None
    assert service.saved == [session]


def test_returns_none_safely_when_memory_service_is_none():
    session = SimpleNamespace(id="tuesday")
    ctx = SimpleNamespace(memory_service=None, session=session)
    callback_context = SimpleNamespace(_invocation_context=ctx)

    result = asyncio.run(save_session_to_memory(callback_context))

    assert result is None
