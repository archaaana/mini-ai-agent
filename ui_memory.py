"""The Memory page: browse and add notes, plus a chat with the Memory agent."""

import streamlit as st

import memory_tools
import ui_common
from memory_agent import SYSTEM_PROMPT, TOOLS
from memory_tools import CATEGORIES, MEMORY_DECLARATIONS, MEMORY_FUNCTIONS


def submit_note():
    """Runs when you press 'Save note' (before the page redraws)."""
    s = st.session_state
    result = memory_tools.save_note(s.get("new_note_content", ""), s.get("new_note_category", "Other"))
    if result["ok"]:
        s.note_flash = ("ok", "Saved to your second brain")
        s.new_note_content = ""
    else:
        s.note_flash = ("error", result["error"])


def notes_tab():
    left, right = st.columns([1.7, 1], gap="large")

    with right:
        with st.container(border=True):
            st.subheader("Save a note")
            with st.form("add_note_form", border=False):
                st.text_area("What should I remember?", key="new_note_content",
                             placeholder="e.g. My career goal is to move into an AI or backend role")
                st.selectbox("Category", CATEGORIES, index=len(CATEGORIES) - 1, key="new_note_category")
                st.form_submit_button("Save note", on_click=submit_note, type="primary", width="stretch")
            flash = st.session_state.pop("note_flash", None)
            if flash:
                (st.success if flash[0] == "ok" else st.error)(flash[1])

    with left:
        st.subheader("My notes")
        search_col, filter_col = st.columns([2, 1])
        search = search_col.text_input("Search notes", label_visibility="collapsed", placeholder="🔎 Search your notes")
        wanted = filter_col.selectbox("Category", ["All categories"] + CATEGORIES, label_visibility="collapsed")

        result = memory_tools.search_notes(search) if search.strip() else {"ok": False}
        notes = result["notes"] if result["ok"] else memory_tools.list_notes()["notes"]
        notes = [n for n in notes if wanted == "All categories" or n["category"] == wanted]

        if not notes:
            st.info("No notes yet. Save your first one on the right." if not search and wanted == "All categories"
                    else "No notes match.")
        for note in notes:
            with st.container(border=True):
                st.markdown(note["content"])
                kind = note["category"].lower().replace(" ", "-")
                st.markdown(
                    ui_common.chip(note["category"], kind)
                    + f"<span style='color:#5B6578;font-size:0.85rem'>{note['created_on']}</span>",
                    unsafe_allow_html=True,
                )


def render():
    ui_common.hero("Second brain 🧠", "Your goals, preferences and ideas, remembered")

    tab_notes, tab_chat, tab_how = st.tabs(["🗂️ My notes", "💬 Chat with my notes", "🧠 How it works"])
    with tab_notes:
        notes_tab()
    with tab_chat:
        ui_common.chat_panel(
            key="memory",
            get_prompt=lambda: SYSTEM_PROMPT,
            tools=TOOLS,
            tool_functions=MEMORY_FUNCTIONS,
            suggestions=["What do you know about my career goals?", "Based on my goals, what should I learn next?"],
            placeholder="e.g. Remember that I prefer learning with small hands-on projects",
        )
    with tab_how:
        ui_common.how_it_works(
            SYSTEM_PROMPT,
            MEMORY_DECLARATIONS,
            [
                "It can only run the 3 tools above. Anything else it asks for is refused.",
                "Search is keyword-based for now. Searching by meaning (embeddings) is a later upgrade.",
                "It's told to answer only from your saved notes, and to say so when it finds nothing.",
                "It can't delete notes.",
                "It stops after 6 steps per message, so it can never loop forever.",
            ],
        )
