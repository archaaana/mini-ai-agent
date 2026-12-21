"""The Memory agent (second brain): same loop, different details."""

from google.genai import types

from jobagent import run_agent
from llm import MODEL
from memory_tools import MEMORY_DECLARATIONS, MEMORY_FUNCTIONS

SYSTEM_PROMPT = (
    "You are the user's personal memory assistant, a 'second brain'. "
    "When the user shares something worth remembering (a goal, preference, decision, "
    "learning note or idea), save it with save_note, choosing the best category. "
    "When the user asks about themselves or asks for advice that depends on their goals, "
    "FIRST retrieve notes: use list_notes with a category (for example 'Career goal') or "
    "search_notes with a few keywords. Then answer using ONLY what the notes say. "
    "If nothing relevant is saved, say so and offer to save it. Never invent memories. "
    "After using tools, reply with a short, friendly answer."
)

TOOLS = [types.Tool(function_declarations=MEMORY_DECLARATIONS)]


if __name__ == "__main__":
    print(f"Memory Agent | model: {MODEL} | type 'quit' to exit")
    history = []
    while True:
        try:
            text = input("\nYou: ").strip()
        except EOFError:
            break
        if text.lower() in ("quit", "exit"):
            break
        if text:
            print(f"\nAssistant: {run_agent(text, history, SYSTEM_PROMPT, TOOLS, MEMORY_FUNCTIONS)}")
