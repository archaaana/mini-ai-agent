"""The Jobs page: your application tracker plus a chat with the Jobs agent."""

import streamlit as st

import tools
import ui_common
from jobagent import SYSTEM_PROMPT, TOOLS
from tools import TOOL_DECLARATIONS, TOOL_FUNCTIONS, VALID_STATUSES

FORM_KEYS = ["new_job_company", "new_job_title", "new_job_location", "new_job_link", "new_job_notes"]


def status_chip(status):
    return ui_common.chip(status, status.lower().replace(" ", "-"))


def submit_job():
    """Runs when you press 'Add application' (before the page redraws)."""
    s = st.session_state
    result = tools.add_job(
        s.get("new_job_company", ""), s.get("new_job_title", ""), s.get("new_job_location", ""),
        s.get("new_job_link", ""), s.get("new_job_notes", ""),
    )
    if result["ok"]:
        job = result["job"]
        s.job_flash = ("ok", f"Added {job['title']} at {job['company']}")
        for key in FORM_KEYS:
            s[key] = ""  # clear the form
    else:
        s.job_flash = ("error", result["error"])


def applications_tab():
    jobs = tools.list_jobs()["jobs"]

    # ---- overview numbers
    columns = st.columns(len(VALID_STATUSES) + 1)
    columns[0].metric("Total", len(jobs))
    for column, status in zip(columns[1:], VALID_STATUSES):
        column.metric(status, sum(1 for j in jobs if j["status"] == status))

    left, right = st.columns([1.7, 1], gap="large")

    with right:
        with st.container(border=True):
            st.subheader("Add an application")
            with st.form("add_job_form", border=False):
                st.text_input("Company *", key="new_job_company")
                st.text_input("Job title *", key="new_job_title")
                st.text_input("Location", key="new_job_location")
                st.text_input("Job link", key="new_job_link")
                st.text_area("Notes", key="new_job_notes")
                st.form_submit_button("Add application", on_click=submit_job, type="primary", width="stretch")
            flash = st.session_state.pop("job_flash", None)
            if flash:
                (st.success if flash[0] == "ok" else st.error)(flash[1])

    with left:
        st.subheader("Applications")
        search_col, filter_col = st.columns([2, 1])
        search = search_col.text_input("Search company or title", label_visibility="collapsed",
                                       placeholder="🔎 Search company or title")
        wanted = filter_col.selectbox("Status", ["All statuses"] + VALID_STATUSES, label_visibility="collapsed")

        shown = [
            j for j in jobs
            if (wanted == "All statuses" or j["status"] == wanted)
            and search.lower() in f"{j['company']} {j['title']}".lower()
        ]
        if not jobs:
            st.info("No applications yet. Add your first one on the right.")
        elif not shown:
            st.info("No applications match your search.")
        for job in shown:
            with st.container(border=True):
                st.markdown(f"**{job['title']}** · {job['company']}")
                place = f" · 📍 {job['location']}" if job["location"] else ""
                st.markdown(
                    status_chip(job["status"]) + f"<span style='color:#5B6578;font-size:0.85rem'>"
                    f"applied {job['applied_on']}{place}</span>",
                    unsafe_allow_html=True,
                )

        if jobs:
            with st.expander("Update a status"):
                c1, c2, c3 = st.columns([2, 2, 1], vertical_alignment="bottom")
                company_choice = c1.selectbox("Company", sorted({j["company"] for j in jobs}))
                new_status = c2.selectbox("New status", VALID_STATUSES)
                if c3.button("Update"):
                    result = tools.update_job_status(company_choice, new_status)
                    if result["ok"]:
                        st.rerun()
                    else:
                        st.error(result["error"])


def render():
    ui_common.hero("Job applications 💼", "Track every application and where it stands")

    tab_apps, tab_chat, tab_how = st.tabs(["📋 Applications", "💬 Ask the agent", "🧠 How it works"])
    with tab_apps:
        applications_tab()
    with tab_chat:
        ui_common.chat_panel(
            key="jobs",
            get_prompt=lambda: SYSTEM_PROMPT,
            tools=TOOLS,
            tool_functions=TOOL_FUNCTIONS,
            suggestions=["Show all my applications", "Show my interview-stage applications"],
            placeholder="e.g. I applied to Amazon as a Backend Engineer in Bangalore",
        )
    with tab_how:
        ui_common.how_it_works(
            SYSTEM_PROMPT,
            TOOL_DECLARATIONS,
            [
                "It can only run the 3 tools above. Anything else it asks for is refused.",
                "Adding an application needs your approval: you'll see an Approve button first.",
                "Statuses are checked, so only Applied, Online Assessment, Interview, Rejected or Offer are accepted.",
                "It stops after 6 steps per message, so it can never loop forever.",
            ],
        )
