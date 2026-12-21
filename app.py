
"""The front door. Run with:  .venv/bin/streamlit run app.py"""

import streamlit as st

# set_page_config must be the first Streamlit call
st.set_page_config(page_title="AI Life Assistant", page_icon="✨", layout="wide")

import ui_assistant  # noqa: E402
import ui_common  # noqa: E402
import ui_jobs  # noqa: E402
import ui_memory  # noqa: E402
import ui_planner  # noqa: E402

ui_common.apply_style()

AGENTS = {
    "✨ Assistant (all agents)": {
        "page": ui_assistant.render,
        "can_do": [
            "One chat box for everything",
            "Picks the right agent for each request",
            "Can use several agents for one message",
            "Shows which agent did what",
        ],
    },
    "📅 Planner agent": {
        "page": ui_planner.render,
        "can_do": [
            "Add tasks with a priority and due date",
            "Show what's pending, highest priority first",
            "Mark tasks as done",
            "Suggest what to focus on today",
        ],
    },
    "💼 Jobs agent": {
        "page": ui_jobs.render,
        "can_do": [
            "Add job applications (you approve first)",
            "Show and search your applications",
            "Update an application's status",
            "Answer questions like “which are in interview stage?”",
        ],
    },
    "🧠 Memory agent": {
        "page": ui_memory.render,
        "can_do": [
            "Remember your goals, preferences and decisions",
            "Save learning notes and ideas",
            "Find notes by keywords",
            "Answer using what you've saved, like “what should I learn next?”",
        ],
    },
}

with st.sidebar:
    st.markdown("## ✨ AI Life Assistant")
    choice = st.radio("Choose an agent", list(AGENTS))

    st.markdown("**What it can do**")
    for line in AGENTS[choice]["can_do"]:
        st.markdown(f"- {line}")

    st.divider()
    st.caption("💾 Your data is saved in the file assistant.db on this computer.")

AGENTS[choice]["page"]()
