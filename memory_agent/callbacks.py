"""ADK callbacks for automatic long-term memory persistence."""


async def save_session_to_memory(callback_context) -> None:
    """Save the current session to memory if a memory service is configured."""
    ctx = callback_context._invocation_context
    if ctx.memory_service is not None:
        await ctx.memory_service.add_session_to_memory(ctx.session)
    return None
