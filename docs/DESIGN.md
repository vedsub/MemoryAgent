# Design: State vs. Memory Boundaries

Project 9 (Long-Term Memory Assistant) separates small, structured session state from searchable, free-form long-term memory. Both layers are accessed through Google ADK with OpenAI via `LiteLlm`.

## 1. State (`user:`)

Structured, exact-key-lookup data scoped to the user. Kept intentionally tiny and deterministic.

| Key | Purpose | Access Pattern |
| --- | --- | --- |
| `user:name` | User's preferred display name | Exact key lookup |
| `user:timezone` | User's IANA timezone (e.g., `UTC`, `America/Los_Angeles`) | Exact key lookup |

Use `user:` state when a value is small, has a known schema, and must always be read or overwritten by exact key without semantic search.

## 2. Memory

Unstructured or semi-structured long-term knowledge retrieved by relevance rather than exact key.

Examples stored in memory:
- Food preferences (e.g., likes ramen, avoids shellfish)
- Hobbies and interests
- Past decisions and rationale
- Free-form facts shared across sessions

Use memory when data grows over time, varies in phrasing, or benefits from keyword/semantic recall.

## 3. Write Path: Session -> Memory

Memories are written from completed or active sessions in three progressive stages:

1. **Whole session**: Persist the full session into the memory service (baseline ADK flow).
2. **Selective**: Filter out ephemeral or low-value turns before writing so noise does not pollute long-term memory.
3. **Automatic**: Trigger memory persistence automatically via ADK callbacks (e.g., after-agent callback) rather than relying on manual calls.

## 4. Read Path: `load_memory` vs. `preload_memory`

| Tool | Trigger | Trade-offs |
| --- | --- | --- |
| `load_memory` | **Model decides** when to invoke it based on the user's request | Lower latency/token overhead when memory is unnecessary; depends on tool-calling reliability |
| `preload_memory` | **Always** runs before each turn and injects matching memories into context | Guaranteed recall without extra tool call; higher prompt token usage on turns that do not need memory |

## 5. Backends

The memory backend evolves across three tiers behind a common factory interface:

1. **InMemory** (`InMemoryMemoryService`): Zero-setup, ephemeral backend for local development and quick tests.
2. **SQLite** (`backends/sqlite_memory.py`): Persistent local storage using SQLite (no external cloud dependency; `*.db` files are never committed).
3. **Vertex AI Memory Bank**: Optional cloud backend for managed, scalable semantic memory in production deployments.
