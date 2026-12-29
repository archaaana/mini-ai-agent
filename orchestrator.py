"""The Orchestrator: one agent whose 'tools' are the other agents."""

from datetime import date

from google.genai import types

import jobagent
import memory_agent
import memory_tools
import planner_agent
import planner_tools
import tools
from jobagent import ask_approval, run_agent
from llm import MODEL

# Everything the orchestrator needs to know about each specialist:
# the delegation tool's name, a description Gemini reads, and the specialist's
# own prompt, tool menu and allowlist (exactly what its own page uses).
SPECIALISTS = {
    "ask_jobs_agent": {
        "label": "Jobs agent",
        "description": (
            "Ask the Jobs agent, which manages the user's job applications: add an application, "
            "list or search applications, update an application's status, and answer questions "
            "about application counts and progress."
        ),
        "prompt": lambda: jobagent.SYSTEM_PROMPT,
        "tools": jobagent.TOOLS,
        "functions": tools.TOOL_FUNCTIONS,
    },
    "ask_planner_agent": {
        "label": "Planner agent",
        "description": (
            "Ask the Planner agent, which manages daily tasks: add tasks with a priority and due date, "
            "list pending or completed tasks, mark tasks as done, and suggest what to focus on today."
        ),
        "prompt": planner_agent.get_system_prompt,
        "tools": planner_agent.TOOLS,
        "functions": planner_tools.PLANNER_FUNCTIONS,
    },
    "ask_memory_agent": {
        "label": "Memory agent",
        "description": (
            "Ask the Memory agent, the user's second brain: save goals, preferences, decisions, "
            "learning notes and ideas, and retrieve or answer questions from the saved notes."
        ),
        "prompt": lambda: memory_agent.SYSTEM_PROMPT,
        "tools": memory_agent.TOOLS,
        "functions": memory_tools.MEMORY_FUNCTIONS,
    },
}


def get_system_prompt():
    return (
        "You are the coordinator of a personal assistant. You cannot see or change the user's data yourself. "
        "Instead you delegate to three specialist agents using your tools: the Jobs agent "
        "(job applications), the Planner agent (daily tasks) and the Memory agent (saved notes about "
        "the user's goals, preferences and decisions). "
        "Pick the right specialist for each part of the user's message. One message can need several "
        "specialists, for example 'what should I focus on today?' can need the Planner (pending tasks), "
        "the Memory agent (goals) and the Jobs agent (applications). "
        "Specialists cannot see this conversation, so write each request as a complete, self-contained "
        "instruction with every detail they need (names, dates, priorities). "
        f"Today's date is {date.today().isoformat()}. "
        "Never invent facts about the user: use only what the specialists report. "
        "Some actions (like adding a job) wait for the user's Approve click. If a specialist says an "
        "action is prepared or waiting for approval, tell the user it is ready for their approval. "
        "Never say it is done or added. "
        "For greetings or general questions that need no user data, answer directly. "
        "Finish with one short, friendly reply that combines what the specialists said."
    )


ORCHESTRATOR_DECLARATIONS = [
    {
        "name": name,
        "description": spec["description"],
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "request": {
                    "type": "STRING",
                    "description": (
                        "A complete, self-contained instruction for this specialist. "
                        "It cannot see the chat, so include every detail it needs."
                    ),
                },
            },
            "required": ["request"],
        },
    }
    for name, spec in SPECIALISTS.items()
]

TOOLS = [types.Tool(function_declarations=ORCHESTRATOR_DECLARATIONS)]


def _make_delegate(spec, approve, trace):
    """Build the function that runs ONE specialist when the orchestrator asks."""

    def delegate(request):
        request = request.strip()
        if not request:
            return {"ok": False, "error": "request is required"}
        steps = []
        try:
            # A fresh, empty history each time: the specialist only sees this request.
            answer = run_agent(
                request, [], spec["prompt"](), spec["tools"], spec["functions"],
                approve=approve, trace=steps,
            )
        except Exception as error:  # e.g. Gemini's servers are busy
            return {"ok": False, "error": f"{spec['label']} failed ({type(error).__name__}). Try again."}
        if trace is not None:  # record what the specialist did, labelled with its name
            trace.extend({**step, "agent": spec["label"]} for step in steps)
        return {"ok": True, "answer": answer}

    return delegate


def make_tool_functions(approve=ask_approval, trace=None):
    """The orchestrator's allowlist: only the three delegation tools.

    approve and trace are handed down, so a specialist's approval prompts and
    steps still reach the person using the app."""
    return {name: _make_delegate(spec, approve, trace) for name, spec in SPECIALISTS.items()}


if __name__ == "__main__":
    print(f"Orchestrator | model: {MODEL} | type 'quit' to exit")
    history = []
    functions = make_tool_functions()
    while True:
        try:
            text = input("\nYou: ").strip()
        except EOFError:
            break
        if text.lower() in ("quit", "exit"):
            break
        if text:
            print(f"\nAssistant: {run_agent(text, history, get_system_prompt(), TOOLS, functions)}")
