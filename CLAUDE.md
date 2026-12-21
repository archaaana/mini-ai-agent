# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A beginner-friendly learning project: a personal "AI Life Assistant" built on Google Gemini (free tier, via `google-genai`), with three features — job application tracking, daily task planning, and a personal-notes "second brain". The code is deliberately simple and heavily commented to teach agentic patterns; keep new code in the same plain, explained style rather than adding frameworks or abstractions.

## Commands

All commands use the project venv (`.venv`). Dependencies are pinned in `requirements.txt`.

```bash
.venv/bin/pip install -r requirements.txt
```

```bash
.venv/bin/streamlit run app.py          # the web UI (all agents)
```

```bash
.venv/bin/python orchestrator.py        # terminal chat with the orchestrator
```

Each specialist also runs as its own terminal chat: `jobagent.py`, `planner_agent.py`, `memory_agent.py`. `chat.py` / `main.py` are early standalone Gemini examples (Phase 1), not part of the app. `mcp_server.py` is a stdio MCP server started by an MCP client, never by hand.

There is no test suite or linter configured. To try things against a throwaway database, set `ASSISTANT_DB=/path/to/test.db` (read in `db.py`) so the real `assistant.db` is never touched.

## Configuration

- `.env` holds `GEMINI_API_KEY` (and optionally `GEMINI_MODEL`). Never read or print it.
- Default model is `gemini-3.1-flash-lite` (set in `llm.py`); other models have returned 404/503 on the free tier.

## Architecture

**One agent loop, many agents.** `jobagent.run_agent()` is the single THINK → ACT → OBSERVE loop used by every agent. An "agent" is just a combination of: a system prompt, a `TOOLS` menu (Gemini function declarations), and an allowlist dict of name → Python function. Passing different combos to `run_agent` makes a different agent. SDK automatic function calling is intentionally disabled in `llm.py` so the loop is hand-written.

**Layers:**
- `llm.py` — the only Gemini-specific code (`ask_gemini`, with manual retry on 5xx).
- `db.py` — the only SQLite code: `init_db()` (tables `jobs`, `tasks`, `notes`), `query()`, `execute()`. Always use `?` params.
- `tools.py`, `planner_tools.py`, `memory_tools.py` — each defines plain functions, a `*_DECLARATIONS` list (what Gemini sees), and a `*_FUNCTIONS` allowlist. Tool functions return `{"ok": True, ...}` / `{"ok": False, "error": ...}` dicts instead of raising, so Gemini can read errors and recover. `tools.run_tool()` is the shared safe dispatcher for every agent's allowlist.
- `jobagent.py`, `planner_agent.py`, `memory_agent.py` — specialist prompt + tools. Planner's prompt is a function (`get_system_prompt`) because it embeds today's date.
- `orchestrator.py` — a coordinator agent whose only tools are `ask_jobs_agent` / `ask_planner_agent` / `ask_memory_agent`. Each delegation runs the specialist via `run_agent` with a **fresh empty history**, so requests must be self-contained. Specialist steps are appended to the parent `trace` tagged with `"agent"`.
- `mcp_server.py` — exposes the planner tools (plus a `tasks://pending` resource and a `daily_briefing` prompt) over MCP. No `print()` there: stdout is the protocol channel.

**Human-in-the-loop approval.** `jobagent.NEEDS_APPROVAL` lists tools (currently `add_job`) that require a yes before running. `run_agent` calls an `approve(name, args)` callback: the terminal asks y/n; the Streamlit UI (`ui_common.chat_panel`) instead queues the action in `session_state`, tells Gemini it's pending, and runs it via `run_tool` when the user clicks Approve. The orchestrator threads `approve` and `trace` down into specialists so approvals still surface.

**UI.** `app.py` is the Streamlit entry point with a sidebar switching between pages `ui_assistant.py` (orchestrator), `ui_jobs.py`, `ui_planner.py`, `ui_memory.py`. Shared styling, the reusable `chat_panel`, trace display, and the "how it works" tab live in `ui_common.py`. Page forms/buttons call the tool functions directly (no Gemini); only chat goes through the agent loop.

**Adding a tool:** write the function in the relevant `*_tools.py`, add its declaration, and add it to that module's allowlist dict. Add to `NEEDS_APPROVAL` if it should require confirmation.
