"""The Planner page: your daily to-do board plus a chat with the Planner agent."""

import html
from datetime import date, datetime

import streamlit as st

import planner_tools
import ui_common
from planner_agent import TOOLS, get_system_prompt
from planner_tools import PLANNER_DECLARATIONS, PLANNER_FUNCTIONS, PRIORITY_ORDER, VALID_PRIORITIES


def due_chip(task):
    if not task["due_date"]:
        return ui_common.chip("No date", "none")
    due = date.fromisoformat(task["due_date"])
    if due < date.today():
        return ui_common.chip(f"Overdue · {due:%b %d}", "over")
    if due == date.today():
        return ui_common.chip("Due today", "today")
    return ui_common.chip(f"Due {due:%b %d}", "due")


def mark_done(task_id):
    planner_tools.complete_task(task_id)


def submit_task():
    """Runs when you press 'Add task' (before the page redraws)."""
    s = st.session_state
    due = s.get("new_task_due")
    result = planner_tools.add_task(
        s.get("new_task_title", ""), s.get("new_task_priority", "Medium"),
        due.isoformat() if due else "",
    )
    if result["ok"]:
        s.task_flash = ("ok", f"Added “{result['task']['title']}”")
        s.new_task_title = ""
        s.new_task_due = None
    else:
        s.task_flash = ("error", result["error"])


def today_tab():
    all_tasks = planner_tools.list_tasks("all")["tasks"]
    pending = sorted(
        (t for t in all_tasks if not t["done"]),
        key=lambda t: (PRIORITY_ORDER[t["priority"]], t["due_date"] or "9999-99-99"),
    )
    done = [t for t in all_tasks if t["done"]]

    # progress
    total = len(all_tasks)
    if total:
        st.progress(len(done) / total, text=f"{len(done)} of {total} tasks done")
    else:
        st.caption("No tasks yet. Add your first one on the right.")

    left, right = st.columns([1.7, 1], gap="large")

    with left:
        st.subheader("To do")
        if not pending:
            st.info("Nothing left to do. Enjoy your day! 🎉" if done else "Your list is empty.")
        for task in pending:
            with st.container(border=True):
                box, text = st.columns([0.08, 0.92], vertical_alignment="center")
                box.checkbox(
                    "Done", key=f"done_{task['id']}", label_visibility="collapsed",
                    on_change=mark_done, args=(task["id"],),
                )
                text.markdown(f"**{task['title']}**")
                text.markdown(
                    ui_common.chip(task["priority"], task["priority"].lower()) + due_chip(task),
                    unsafe_allow_html=True,
                )
        if done:
            with st.expander(f"✅ Completed ({len(done)})"):
                for task in done:
                    st.markdown(f"~~{task['title']}~~")

    with right:
        with st.container(border=True):
            st.subheader("Add a task")
            with st.form("add_task_form", border=False):
                st.text_input("What needs doing?", key="new_task_title")
                st.selectbox("Priority", VALID_PRIORITIES, index=1, key="new_task_priority")
                st.date_input("Due date (optional)", value=None, key="new_task_due")
                st.form_submit_button("Add task", on_click=submit_task, type="primary", width="stretch")
            flash = st.session_state.pop("task_flash", None)
            if flash:
                (st.success if flash[0] == "ok" else st.error)(flash[1])


def render():
    hour = datetime.now().hour
    greeting = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"
    ui_common.hero(f"{greeting} 👋", f"{date.today():%A, %B %d} · your daily planner")

    tab_today, tab_chat, tab_how = st.tabs(["📅 Today", "💬 Ask the agent", "🧠 How it works"])
    with tab_today:
        today_tab()
    with tab_chat:
        ui_common.chat_panel(
            key="planner",
            get_prompt=get_system_prompt,
            tools=TOOLS,
            tool_functions=PLANNER_FUNCTIONS,
            suggestions=["What should I focus on today?", "Organize my tasks for today", "What did I complete?"],
            placeholder="e.g. Add a high priority task: finish the report, due tomorrow",
        )
    with tab_how:
        ui_common.how_it_works(
            get_system_prompt(),
            PLANNER_DECLARATIONS,
            [
                "It can only run the 3 tools above. Anything else it asks for is refused.",
                "Priorities and dates are checked before a task is saved.",
                "It can't delete tasks.",
                "It stops after 6 steps per message, so it can never loop forever.",
            ],
        )
