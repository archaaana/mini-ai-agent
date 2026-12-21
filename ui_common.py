"""Pieces shared by both agent pages: styling, the chat panel, 'how it works'."""

import html

import streamlit as st

from jobagent import run_agent
from tools import run_tool

CSS = """
<style>
.block-container { padding-top: 2rem; max-width: 1150px; }

/* soft card look for bordered containers */
[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 14px; background: #FFFFFF; }

.hero {
  background: linear-gradient(135deg, #E6F0FF 0%, #F1ECFF 100%);
  border: 1px solid #DCE6F7; border-radius: 18px;
  padding: 22px 26px; margin-bottom: 16px;
}
.hero h1 { margin: 0; font-size: 1.7rem; color: #1F2937; }
.hero p  { margin: 4px 0 0; color: #5B6578; }

.chip {
  display: inline-block; padding: 2px 11px; border-radius: 999px;
  font-size: 0.78rem; font-weight: 600; margin-right: 6px;
}
.chip-high    { background: #FDE8E8; color: #B42318; }
.chip-medium  { background: #FFF3D6; color: #9A6700; }
.chip-low     { background: #E3F6E8; color: #1A7F37; }
.chip-due     { background: #E6F0FF; color: #2459B8; }
.chip-over    { background: #FDE8E8; color: #B42318; }
.chip-today   { background: #FFF3D6; color: #9A6700; }
.chip-none    { background: #EEF1F6; color: #5B6578; }
.chip-applied { background: #E6F0FF; color: #2459B8; }
.chip-online-assessment { background: #F1ECFF; color: #6941C6; }
.chip-interview { background: #FFF3D6; color: #9A6700; }
.chip-rejected  { background: #FDE8E8; color: #B42318; }
.chip-offer     { background: #E3F6E8; color: #1A7F37; }
.chip-career-goal { background: #F1ECFF; color: #6941C6; }
.chip-preference  { background: #DDF4F2; color: #0F766E; }
.chip-decision    { background: #FFF3D6; color: #9A6700; }
.chip-learning    { background: #E6F0FF; color: #2459B8; }
.chip-idea        { background: #FDE8F3; color: #BE185D; }
.chip-other       { background: #EEF1F6; color: #5B6578; }

.step {
  background: #F7F9FC; border: 1px solid #E3E8F0; border-radius: 12px;
  padding: 12px 16px; margin-bottom: 8px;
}
</style>
"""


def apply_style():
    st.markdown(CSS, unsafe_allow_html=True)


def hero(title, subtitle):
    st.markdown(
        f'<div class="hero"><h1>{html.escape(title)}</h1><p>{html.escape(subtitle)}</p></div>',
        unsafe_allow_html=True,
    )


def chip(text, kind):
    """A small coloured label. kind picks the colour (see the CSS above)."""
    return f'<span class="chip chip-{kind}">{html.escape(text)}</span>'


# ------------------------------------------------------------------ chat panel

def show_trace(trace):
    """Show what the agent did: each tool it asked for and what came back."""
    if not trace:
        return
    def describe(t):
        return ", ".join(f"{k}={v!r}" for k, v in t["args"].items())

    def outcome(t):
        return "✅ ok" if t["result"].get("ok") else f"⚠️ {t['result'].get('error', 'failed')}"

    with st.expander(f"🔍 What the agent did ({len(trace)} tool call{'s' if len(trace) > 1 else ''})"):
        inside_specialist = []
        for t in trace:
            if "agent" in t:  # a step done INSIDE a specialist; it's recorded just before its parent
                inside_specialist.append(t)
                continue
            st.markdown(f"**Step {t['step']}** · asked for `{t['tool']}({describe(t)})`")
            for sub in inside_specialist:
                st.markdown(f"&nbsp;&nbsp;&nbsp;&nbsp;↳ **{sub['agent']}** used `{sub['tool']}({describe(sub)})` → {outcome(sub)}")
            inside_specialist = []
            st.markdown(f"↳ {outcome(t)}")


def chat_panel(key, get_prompt, tools, tool_functions=None, suggestions=(),
               placeholder="Ask the agent...", make_tool_functions=None, approval_functions=None):
    """A chat box wired to one agent.

    key                 -- unique name, keeps each agent's chat separate
    get_prompt          -- function returning the agent's system prompt
    tools               -- the tool menu for Gemini
    tool_functions      -- the agent's allowlist of runnable functions
    suggestions         -- quick-start buttons shown above the chat
    make_tool_functions -- instead of tool_functions: a function(approve, trace) that
                           builds the allowlist (the orchestrator needs this)
    approval_functions  -- allowlist used to run an action after you click Approve
                           (defaults to tool_functions)
    """
    history_key, msgs_key, pending_key = f"{key}_history", f"{key}_messages", f"{key}_pending"
    st.session_state.setdefault(history_key, [])   # what Gemini sees
    st.session_state.setdefault(msgs_key, [])      # what we display
    st.session_state.setdefault(pending_key, [])   # actions waiting for approval

    def approve(name, args):
        # A web page can't pause and ask "y/n" like the terminal. So we save the
        # action, tell the agent it's waiting, and show Approve / Reject buttons.
        st.session_state[pending_key].append({"name": name, "args": args})
        return (
            "Not run yet: the app is now showing the user an Approve button. "
            "Tell the user you have prepared this action and it needs their approval."
        )

    clicked = None
    if suggestions:
        columns = st.columns(len(suggestions))
        for column, text in zip(columns, suggestions):
            if column.button(text, key=f"{key}_suggest_{text}", width="stretch"):
                clicked = text

    for message in st.session_state[msgs_key]:
        with st.chat_message(message["role"]):
            st.markdown(message["text"])
            show_trace(message.get("trace"))

    # Actions the agent prepared that need a human yes
    for i, action in enumerate(list(st.session_state[pending_key])):
        with st.container(border=True):
            st.markdown(f"**The agent wants to run `{action['name']}`. Approve it?**")
            for k, v in action["args"].items():
                st.markdown(f"- {k}: `{v}`")
            ok_col, no_col, _ = st.columns([1, 1, 4])
            if ok_col.button("✅ Approve", key=f"{key}_ok_{i}"):
                result = run_tool(action["name"], action["args"], approval_functions or tool_functions)
                st.session_state[pending_key].pop(i)
                text = "✅ Approved and done." if result.get("ok") else f"⚠️ {result.get('error')}"
                st.session_state[msgs_key].append({"role": "assistant", "text": text})
                st.rerun()
            if no_col.button("✖ Reject", key=f"{key}_no_{i}"):
                st.session_state[pending_key].pop(i)
                st.session_state[msgs_key].append({"role": "assistant", "text": "Okay, I won't do that."})
                st.rerun()

    typed = st.chat_input(placeholder, key=f"{key}_input")
    prompt = typed or clicked
    if not prompt:
        return

    with st.chat_message("user"):
        st.markdown(prompt)

    history = st.session_state[history_key]
    history_size_before = len(history)
    trace = []
    with st.chat_message("assistant"):
        try:
            with st.spinner("The agent is thinking..."):
                functions = make_tool_functions(approve, trace) if make_tool_functions else tool_functions
                answer = run_agent(
                    prompt, history, get_prompt(), tools, functions,
                    approve=approve, trace=trace,
                )
        except Exception as error:  # e.g. Gemini's free servers are busy
            del history[history_size_before:]  # forget the half-finished turn
            answer = (
                f"⚠️ Gemini didn't answer ({type(error).__name__}). "
                "The free servers are sometimes busy. Please try again in a moment."
            )
        st.markdown(answer)
        show_trace(trace)

    st.session_state[msgs_key] += [
        {"role": "user", "text": prompt},
        {"role": "assistant", "text": answer, "trace": trace},
    ]
    if trace:
        st.rerun()  # the agent may have changed data, so refresh the other tab


# ---------------------------------------------------------------- how it works

def how_it_works(system_prompt, declarations, safety_rules):
    st.markdown("#### The 4 steps behind every chat message")
    steps = [
        ("1 · You ask", "You type a request, for example “Remind me to study Python”."),
        ("2 · Think", "The app sends your message, the agent's instructions and its tool menu to Gemini."),
        ("3 · Act", "Gemini can't run anything itself. It replies with a request like <code>add_task(...)</code>, "
                    "and our Python code runs it, but only if the tool is on this agent's allowed list."),
        ("4 · Observe", "The result goes back to Gemini. It either asks for another tool or writes the final answer. "
                        "This repeats up to 6 times."),
    ]
    for title, text in steps:
        st.markdown(f'<div class="step"><b>{title}</b><br>{text}</div>', unsafe_allow_html=True)

    st.info(
        "The buttons and forms on the other tab call the same Python functions directly, "
        "so they're instant and don't use Gemini. Only the chat uses Gemini."
    )

    st.markdown("#### This agent's instructions (system prompt)")
    st.code(system_prompt, language=None, wrap_lines=True)

    st.markdown("#### Its tools: the only things it can do")
    for d in declarations:
        st.markdown(f"- **`{d['name']}`**: {d['description']}")

    st.markdown("#### Safety rules")
    for rule in safety_rules:
        st.markdown(f"- {rule}")
