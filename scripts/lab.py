"""Lab experiments for the long-term memory assistant."""

import asyncio
import sys

from dotenv import load_dotenv

# Load environment variables before importing memory_agent.agent so
# OPENAI_API_KEY and OPENAI_MODEL are already present in os.environ.
load_dotenv("memory_agent/.env")

from google.adk.runners import Runner  # noqa: E402
from google.adk.sessions import InMemorySessionService  # noqa: E402
from google.genai import types  # noqa: E402

from backends.factory import build_memory_service  # noqa: E402
from memory_agent.agent import make_agent  # noqa: E402
from memory_agent.filters import select_memorable  # noqa: E402

APP = "memory_lab"
USER = "asha"


async def chat(runner: Runner, session_id: str, text: str) -> str:
    """Send a user turn to the runner, print tool calls and final reply."""
    print(f"[{session_id}] user: {text}")
    message = types.Content(role="user", parts=[types.Part(text=text)])
    final_text = ""

    async for event in runner.run_async(
        user_id=USER,
        session_id=session_id,
        new_message=message,
    ):
        for call in event.get_function_calls() or []:
            print(f"[{session_id}] tool call: {call.name}({call.args})")
        if event.is_final_response() and event.content and event.content.parts:
            final_text = "".join(
                part.text for part in event.content.parts if getattr(part, "text", None)
            )
            print(f"[{session_id}] mem: {final_text}")

    return final_text


async def baseline() -> None:
    """Amnesia baseline: two separate sessions with no long-term memory."""
    sessions = InMemorySessionService()
    runner = Runner(
        agent=make_agent("none"),
        app_name=APP,
        session_service=sessions,
    )

    await sessions.create_session(app_name=APP, user_id=USER, session_id="monday")
    await chat(
        runner,
        "monday",
        "Hi! I'm vegetarian and I have two cats.",
    )

    await sessions.create_session(app_name=APP, user_id=USER, session_id="tuesday")
    await chat(
        runner,
        "tuesday",
        "Can you suggest a lunch place for me?",
    )


async def save_and_inspect() -> None:
    """Save the 'monday' session into InMemoryMemoryService and test keyword queries."""
    sessions = InMemorySessionService()
    memory = build_memory_service()
    runner = Runner(
        agent=make_agent("none"),
        app_name=APP,
        session_service=sessions,
        memory_service=memory,
    )

    await sessions.create_session(app_name=APP, user_id=USER, session_id="monday")
    await chat(
        runner,
        "monday",
        "Hi! I'm vegetarian and I have two cats.",
    )

    monday = await sessions.get_session(
        app_name=APP,
        user_id=USER,
        session_id="monday",
    )
    await memory.add_session_to_memory(monday)

    for query in ("vegetarian", "feline", "morning meetings"):
        result = await memory.search_memory(
            app_name=APP,
            user_id=USER,
            query=query,
        )
        print(f"[search] query={query!r} -> {len(result.memories)} hit(s)")
        for item in result.memories:
            text = ""
            if item.content and item.content.parts:
                text = "".join(
                    part.text for part in item.content.parts if getattr(part, "text", None)
                )
            print(f"  - {text}")


async def recall(mode: str = "load") -> None:
    """Save 'monday' to memory and ask 'tuesday' about food and favourite animals."""
    sessions = InMemorySessionService()
    memory = build_memory_service()
    runner = Runner(
        agent=make_agent(mode),
        app_name=APP,
        session_service=sessions,
        memory_service=memory,
    )

    await sessions.create_session(app_name=APP, user_id=USER, session_id="monday")
    await chat(
        runner,
        "monday",
        "Hi! I'm vegetarian and I have two cats.",
    )

    monday = await sessions.get_session(
        app_name=APP,
        user_id=USER,
        session_id="monday",
    )
    await memory.add_session_to_memory(monday)

    await sessions.create_session(app_name=APP, user_id=USER, session_id="tuesday")
    await chat(
        runner,
        "tuesday",
        "Can you suggest a lunch place and remind me what my favourite animals are?",
    )


async def selective() -> None:
    """Save only memorable user events from 'monday' via add_events_to_memory."""
    sessions = InMemorySessionService()
    memory = build_memory_service()
    runner = Runner(
        agent=make_agent("none"),
        app_name=APP,
        session_service=sessions,
        memory_service=memory,
    )

    await sessions.create_session(app_name=APP, user_id=USER, session_id="monday")
    await chat(runner, "monday", "Hi there!")
    await chat(runner, "monday", "I am vegetarian and I love spicy ramen.")
    await chat(runner, "monday", "What is the weather like today?")

    monday = await sessions.get_session(
        app_name=APP,
        user_id=USER,
        session_id="monday",
    )
    memorable = select_memorable(monday.events)
    print(f"[selective] kept {len(memorable)}/{len(monday.events)} event(s)")
    await memory.add_events_to_memory(
        app_name=APP,
        user_id=USER,
        events=memorable,
        session_id="monday",
    )

    result = await memory.search_memory(
        app_name=APP,
        user_id=USER,
        query="vegetarian",
    )
    print(f"[search] query='vegetarian' -> {len(result.memories)} hit(s)")


async def monday() -> None:
    """Save vegetarian and morning-meetings preferences using preload mode."""
    sessions = InMemorySessionService()
    memory = build_memory_service()
    runner = Runner(
        agent=make_agent("preload"),
        app_name=APP,
        session_service=sessions,
        memory_service=memory,
    )

    await sessions.create_session(app_name=APP, user_id=USER, session_id="monday")
    await chat(
        runner,
        "monday",
        "Hi! I'm vegetarian and I prefer morning meetings.",
    )

    session = await sessions.get_session(
        app_name=APP,
        user_id=USER,
        session_id="monday",
    )
    await memory.add_session_to_memory(session)


async def tuesday() -> None:
    """Fresh process recalling both preferences from the configured memory backend."""
    sessions = InMemorySessionService()
    memory = build_memory_service()
    runner = Runner(
        agent=make_agent("preload"),
        app_name=APP,
        session_service=sessions,
        memory_service=memory,
    )

    await sessions.create_session(app_name=APP, user_id=USER, session_id="tuesday")
    await chat(
        runner,
        "tuesday",
        "What food should I get for lunch, and when do I prefer meetings?",
    )


EXPERIMENTS = {
    "baseline": lambda _args: baseline(),
    "save": lambda _args: save_and_inspect(),
    "recall": lambda args: recall(args[0] if args else "load"),
    "selective": lambda _args: selective(),
    "monday": lambda _args: monday(),
    "tuesday": lambda _args: tuesday(),
}


def main(argv: list[str]) -> None:
    """Dispatch CLI experiment selection."""
    experiment = argv[1] if len(argv) > 1 else "baseline"
    if experiment not in EXPERIMENTS:
        valid = ", ".join(repr(name) for name in EXPERIMENTS)
        raise SystemExit(f"Unknown experiment {experiment!r}. Expected one of: {valid}.")
    extra = argv[2:]
    if experiment == "recall" and extra and extra[0] not in ("load", "preload"):
        raise SystemExit(f"Invalid mode {extra[0]!r}. Expected 'load' or 'preload'.")
    asyncio.run(EXPERIMENTS[experiment](extra))


if __name__ == "__main__":
    main(sys.argv)
