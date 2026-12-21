"""Our own MCP server: offers the Planner's tools, one resource and one prompt.

Run by an MCP client, never by hand. Do NOT print() in this file: with stdio,
stdout carries the protocol messages, so printing would corrupt them."""

import json

from mcp.server.mcpserver import MCPServer

import planner_tools

mcp = MCPServer(
    "life-assistant",
    instructions="Tools for managing the user's daily tasks (add, list, complete).",
)


# ---------------------------------------------------------------------- tools
# MCP builds each tool's menu entry from the function's name, type hints and
# docstring, so we don't write a declaration dict by hand like in tools.py.

@mcp.tool()
def add_task(title: str, priority: str = "Medium", due_date: str = "") -> dict:
    """Add a new to-do task. priority is High, Medium or Low. due_date is YYYY-MM-DD (optional)."""
    return planner_tools.add_task(title, priority, due_date)


@mcp.tool()
def list_tasks(show: str = "pending") -> dict:
    """List tasks, highest priority first. show is 'pending' (default), 'completed' or 'all'."""
    return planner_tools.list_tasks(show)


@mcp.tool()
def complete_task(task_id: int) -> dict:
    """Mark a task as done, using its id number (use list_tasks to find the id)."""
    return planner_tools.complete_task(task_id)


# ------------------------------------------------------------------- resource
# A resource is read-only data with an address (a URI) that a client can read.

@mcp.resource("tasks://pending", mime_type="application/json")
def pending_tasks() -> str:
    """All pending tasks as JSON, highest priority first."""
    return json.dumps(planner_tools.list_tasks("pending")["tasks"], indent=2)


# --------------------------------------------------------------------- prompt
# A prompt is a reusable instruction template the user can pick in a client.

@mcp.prompt()
def daily_briefing() -> str:
    """A ready-made request for a short daily briefing."""
    return (
        "Use the list_tasks tool to see my pending tasks. Then give me a short daily briefing: "
        "what to do first, what is overdue, and anything I can safely postpone."
    )


if __name__ == "__main__":
    mcp.run()  # starts the server and waits for a client (stdio)
