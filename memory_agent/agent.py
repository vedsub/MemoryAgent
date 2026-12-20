"""Agent factory for Mem, the long-term memory assistant."""

import os

from google.adk.agents import Agent
from google.adk.models.lite_llm import LiteLlm
from google.adk.tools import load_memory
from google.adk.tools.preload_memory_tool import PreloadMemoryTool

from .callbacks import save_session_to_memory

MODEL = LiteLlm(model=os.getenv("OPENAI_MODEL", "openai/gpt-4o-mini"))

INSTRUCTION = (
    "You are Mem, a helpful personal assistant with long-term memory. "
    "Before answering any question about the user's past, preferences, or "
    "previously shared facts, search long-term memory with a short keyword "
    "query. If nothing relevant is found, honestly say you don't remember. "
    "Keep your answers short and concise."
)

_MODE_TOOLS = {
    "none": lambda: [],
    "load": lambda: [load_memory],
    "preload": lambda: [PreloadMemoryTool()],
}


def make_agent(mode: str = "none", callbacks: dict | None = None) -> Agent:
    """Create a Mem ADK Agent configured for the requested memory mode."""
    if mode not in _MODE_TOOLS:
        valid = ", ".join(sorted(_MODE_TOOLS))
        raise ValueError(f"Unknown memory mode {mode!r}. Expected one of: {valid}")

    return Agent(
        name="mem",
        model=MODEL,
        instruction=INSTRUCTION,
        tools=_MODE_TOOLS[mode](),
        **(callbacks or {}),
    )


root_agent = make_agent(
    os.getenv("MEMORY_MODE", "load"),
    callbacks={"after_agent_callback": save_session_to_memory},
)
