"""Factory for selecting the configured ADK memory service backend."""

import os


def build_memory_service():
    """Build a memory service from MEMORY_BACKEND ('memory', 'sqlite', or 'vertex')."""
    backend = os.getenv("MEMORY_BACKEND", "memory").strip().lower()

    if backend == "memory":
        from google.adk.memory import InMemoryMemoryService

        return InMemoryMemoryService()

    if backend == "sqlite":
        from .sqlite_memory import SqliteMemoryService

        return SqliteMemoryService(os.getenv("MEMORY_DB", "memories.db"))

    if backend == "vertex":
        # Lazy import keeps Vertex AI optional for OpenAI-only setups.
        from google.adk.memory import VertexAiMemoryBankService

        return VertexAiMemoryBankService(
            project=os.environ["GOOGLE_CLOUD_PROJECT"],
            location=os.environ["GOOGLE_CLOUD_LOCATION"],
            agent_engine_id=os.environ["AGENT_ENGINE_ID"],
        )

    raise ValueError(
        f"Unknown MEMORY_BACKEND {backend!r}. Expected 'memory', 'sqlite', or 'vertex'."
    )
