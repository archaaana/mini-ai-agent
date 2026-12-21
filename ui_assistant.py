"""The Assistant page: one chat box. The orchestrator picks the right agent(s)."""

import streamlit as st

import memory_tools
import orchestrator
import planner_tools
import tools
import ui_common

# Used only to run an action after you click Approve (add_job lives in the Jobs allowlist)
APPROVAL_FUNCTIONS = {**tools.TOOL_FUNCTIONS, **planner_tools.PLANNER_FUNCTIONS, **memory_tools.MEMORY_FUNCTIONS}


def render():
    ui_common.hero("Ask me anything ✨", "One chat box. I'll pass your request to the right agent, or several.")

    tab_chat, tab_how = st.tabs(["💬 Chat", "🧠 How it works"])
    with tab_chat:
        ui_common.chat_panel(
            key="assistant",
            get_prompt=orchestrator.get_system_prompt,
            tools=orchestrator.TOOLS,
            make_tool_functions=orchestrator.make_tool_functions,
            approval_functions=APPROVAL_FUNCTIONS,
            suggestions=[
                "What should I focus on today?",
                "How are my job applications going?",
                "Add a task to study Python tomorrow, and remember I'm aiming for backend roles",
            ],
            placeholder="Ask anything about your jobs, tasks or goals...",
        )
    with tab_how:
        st.markdown("#### The orchestrator")
        st.markdown(
            '<div class="step"><b>Its tools are the other agents.</b><br>'
            "Instead of tools like <code>add_task</code>, the orchestrator has three tools: "
            "<code>ask_jobs_agent</code>, <code>ask_planner_agent</code> and <code>ask_memory_agent</code>. "
            "Asking one means <b>delegating</b>: the specialist runs its own loop with its own tools "
            "and sends back an answer. The orchestrator can delegate to several specialists for one message, "
            "then combines their answers.</div>",
            unsafe_allow_html=True,
        )
        ui_common.how_it_works(
            orchestrator.get_system_prompt(),
            orchestrator.ORCHESTRATOR_DECLARATIONS,
            [
                "The orchestrator can't touch your data. It can only ask the three specialists.",
                "Each specialist can only use its own tools, exactly as on its own page.",
                "Adding a job still needs your approval: you'll see an Approve button.",
                "Specialists don't see your chat, so the orchestrator writes each request in full.",
                "Every agent stops after 6 steps per request.",
            ],
        )
