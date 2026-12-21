"""The Planner agent's tools: daily tasks. Same structure as tools.py."""

from datetime import date

import db

VALID_PRIORITIES = ["High", "Medium", "Low"]
PRIORITY_ORDER = {"High": 0, "Medium": 1, "Low": 2}

db.init_db()  # make sure the tables exist


def _as_task(row):
    """The database stores done as 0/1. Turn it back into True/False."""
    return {**row, "done": bool(row["done"])}


# ---------------------------------------------------------------- the functions

def add_task(title, priority="Medium", due_date=""):
    title = title.strip()
    if not title:
        return {"ok": False, "error": "title is required"}
    if priority not in VALID_PRIORITIES:
        return {"ok": False, "error": f"priority must be one of {VALID_PRIORITIES}"}
    if due_date:
        try:
            date.fromisoformat(due_date)  # checks the format is YYYY-MM-DD
        except ValueError:
            return {"ok": False, "error": "due_date must look like 2026-11-25"}
    task_id = db.execute(
        "INSERT INTO tasks (title, priority, due_date) VALUES (?, ?, ?)",
        (title, priority, due_date),
    )
    task = _as_task(db.query("SELECT * FROM tasks WHERE id = ?", (task_id,))[0])
    return {"ok": True, "task": task}


def list_tasks(show="pending"):
    if show not in ("pending", "completed", "all"):
        return {"ok": False, "error": "show must be 'pending', 'completed' or 'all'"}
    rows = [_as_task(r) for r in db.query("SELECT * FROM tasks ORDER BY id")]
    found = [
        t for t in rows
        if show == "all" or (show == "pending") == (not t["done"])
    ]
    found.sort(key=lambda t: PRIORITY_ORDER[t["priority"]])  # High first
    return {"ok": True, "count": len(found), "tasks": found}


def complete_task(task_id):
    try:
        task_id = int(task_id)  # Gemini may send 2.0 instead of 2
    except (TypeError, ValueError):
        return {"ok": False, "error": "task_id must be a number"}
    rows = db.query("SELECT * FROM tasks WHERE id = ?", (task_id,))
    if not rows:
        return {"ok": False, "error": f"no task with id {task_id}"}
    db.execute("UPDATE tasks SET done = 1 WHERE id = ?", (task_id,))
    return {"ok": True, "task": {**_as_task(rows[0]), "done": True}}


# ------------------------------------------- what Gemini sees (the "tool menu")

PLANNER_DECLARATIONS = [
    {
        "name": "add_task",
        "description": "Add a new to-do task for the user.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "title": {"type": "STRING", "description": "What needs to be done"},
                "priority": {"type": "STRING", "description": f"One of {VALID_PRIORITIES}. Default Medium."},
                "due_date": {"type": "STRING", "description": "Due date as YYYY-MM-DD (optional)"},
            },
            "required": ["title"],
        },
    },
    {
        "name": "list_tasks",
        "description": "List the user's tasks, highest priority first.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "show": {"type": "STRING", "description": "'pending' (default), 'completed' or 'all'"},
            },
        },
    },
    {
        "name": "complete_task",
        "description": "Mark a task as done, using its id number (use list_tasks to find the id).",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "task_id": {"type": "INTEGER", "description": "The id of the task to complete"},
            },
            "required": ["task_id"],
        },
    },
]

# The Planner's allowlist: it can run these and nothing else
PLANNER_FUNCTIONS = {
    "add_task": add_task,
    "list_tasks": list_tasks,
    "complete_task": complete_task,
}
