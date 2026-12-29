"""The agent: a chat loop wrapped around the THINK -> ACT -> OBSERVE loop."""

from google.genai import types

from llm import MODEL, ask_gemini
from tools import TOOL_DECLARATIONS, TOOL_FUNCTIONS, run_tool

SYSTEM_PROMPT = (
    "You are a personal job-application assistant. "
    "Use the tools to add, list and update the user's job applications. "
    "Never invent data: if you need a detail you don't have, ask the user. "
    "After using tools, reply with a short, friendly summary."
)

# Wrap our tool descriptions in the object type the SDK expects
TOOLS = [types.Tool(function_declarations=TOOL_DECLARATIONS)]

# Safety limit: the agent loop may repeat at most this many times per question
MAX_STEPS = 6

# Human-in-the-loop (HITL): tools in this set only run after the human says yes
NEEDS_APPROVAL = {"add_job"}


def ask_approval(name, args):
    """Show what the agent wants to do and ask the human for yes/no."""
    answer = input(f"  >> Approve {name}({args})? [y/n]: ").strip().lower()
    return answer == "y"


def run_agent(user_text, history, system_prompt, tools, tool_functions,
              approve=ask_approval, trace=None):
    """Handle ONE user message. Returns the assistant's final text answer.

    system_prompt and tools are the agent's "details": pass different ones
    to make this same loop behave as a different agent.

    approve -- function(name, args) asked before a tool in NEEDS_APPROVAL runs.
               Return True to allow it, or False / a message string to refuse.
               The terminal asks y/n; a web page can plug in its own button.
    trace   -- optional list; each tool call is appended to it so a UI can
               show what the agent did.
    """
    start = len(history)  # remember where this turn begins
    try:
        return _agent_loop(user_text, history, start, system_prompt, tools, tool_functions, approve, trace)
    except Exception:
        # Something failed halfway (e.g. Gemini unreachable). Remove the half-finished
        # turn, so the NEXT message starts from a clean, valid history.
        del history[start:]
        raise


def _agent_loop(user_text, history, start, system_prompt, tools, tool_functions, approve, trace):
    history.append(types.Content(role="user", parts=[types.Part(text=user_text)]))

    for step in range(1, MAX_STEPS + 1):
        # THINK: send everything to Gemini
        response = ask_gemini(history, system_prompt, tools)

        # Gemini can send back nothing at all (for example if a safety filter blocked it).
        if not response.candidates or response.candidates[0].content is None:
            del history[start:]
            return "Gemini sent an empty answer (it may have been blocked). Please try rephrasing."

        # Save Gemini's reply in the history (whether it's text or a tool request)
        history.append(response.candidates[0].content)

        calls = response.function_calls  # list of tool requests, or None
        if not calls:
            return response.text or "(Gemini sent no text.)"  # the loop is finished

        # ACT + OBSERVE: run each requested tool and collect the results
        result_parts = []
        for call in calls:
            args = dict(call.args or {})
            print(f"  [step {step}] Gemini asks for: {call.name}({args})")
            result = None
            if call.name in NEEDS_APPROVAL:
                decision = approve(call.name, args)
                if decision is not True:
                    message = decision if isinstance(decision, str) else "The user declined this action."
                    result = {"ok": False, "error": message}
            if result is None:
                result = run_tool(call.name, args, tool_functions)
            print(f"  [step {step}] Tool result:     {result}")
            if trace is not None:
                trace.append({"step": step, "tool": call.name, "args": args, "result": result})
            result_parts.append(
                types.Part.from_function_response(name=call.name, response=result)
            )

        # Send the results back to Gemini as the next message, then loop again
        history.append(types.Content(role="user", parts=result_parts))

    return "I stopped because this took too many steps. Please try a simpler request."


if __name__ == "__main__":
    print(f"Job Assistant | model: {MODEL} | type 'quit' to exit")
    history = []
    while True:
        try:
            text = input("\nYou: ").strip()
        except EOFError:
            break
        if text.lower() in ("quit", "exit"):
            break
        if text:
            print(f"\nAssistant: {run_agent(text, history, SYSTEM_PROMPT, TOOLS, TOOL_FUNCTIONS)}")
