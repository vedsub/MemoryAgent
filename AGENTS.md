# Project Rules

1. **Goal**: Build Project 9 (Long-Term Memory Assistant) using Google ADK with OpenAI via `LiteLlm` (`from google.adk.models.lite_llm import LiteLlm`).
2. **Model configuration**:
   - Never hardcode Gemini models.
   - Always instantiate the model as `LiteLlm(model=os.getenv('OPENAI_MODEL', 'openai/gpt-4o-mini'))`.
3. **Target layout**:
   - `.env.example`
   - `docs/DESIGN.md`
   - `memory_agent/` (`__init__.py`, `agent.py`, `callbacks.py`, `filters.py`)
   - `backends/` (`__init__.py`, `sqlite_memory.py`, `factory.py`)
   - `scripts/` (`lab.py`, `create_memory_bank.py`)
   - `tests/` (`test_filters.py`, `test_callbacks.py`, `test_sqlite_memory.py`, `test_factory.py`)
4. **Secrets**: Never create or commit a real `.env` file or `*.db` files. Only create `.env.example` containing `OPENAI_API_KEY` and `OPENAI_MODEL`.
5. **Testing**: Always run offline unit tests from `p09_memory_assistant/` using `python -m pytest -q` after creating or editing code. Do not make live OpenAI API calls unless explicitly asked.
6. **Git**: Use Conventional Commits (`docs(p09): ...`, `feat(p09): ...`) and make one commit per step only after checks/tests pass.
7. **Scope**: Only create or modify files inside `p09_memory_assistant/`.
