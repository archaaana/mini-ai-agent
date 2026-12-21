"""The Planner agent: the same loop as the jobs agent, with different details."""

from datetime import date

from google.genai import types

from jobagent import run_agent
from llm import MODEL
from planner_tools import PLANNER_DECLARATIONS, PLANNER_FUNCTIONS

def get_system_prompt():
    """Built fresh each time, because Gemini doesn't know today's date.
    (A web app can stay open for days, so a fixed date would go stale.)"""
    return (
        f"You are a personal daily-planning assistant. Today's date is {date.today().isoformat()}. "
        "Use the tools to add tasks, list tasks and mark tasks as done. "
        "Convert words like 'tomorrow' into a YYYY-MM-DD date. "
        "To complete a task, first call list_tasks to find its id. "
        "When asked what to focus on, list the pending tasks and suggest a short order, "
        "highest priority and earliest due date first. "
        "Never invent tasks. After using tools, reply with a short, friendly summary."
    )


SYSTEM_PROMPT = get_system_prompt()

TOOLS = [types.Tool(function_declarations=PLANNER_DECLARATIONS)]


if __name__ == "__main__":
    print(f"Planner Agent | model: {MODEL} | type 'quit' to exit")
    history = []
    while True:
        try:
            text = input("\nYou: ").strip()
        except EOFError:
            break
        if text.lower() in ("quit", "exit"):
            break
        if text:
            print(f"\nAssistant: {run_agent(text, history, SYSTEM_PROMPT, TOOLS, PLANNER_FUNCTIONS)}")
