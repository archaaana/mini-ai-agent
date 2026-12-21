"""The Memory agent's tools: save and find personal notes (the 'second brain')."""

import re
from datetime import date

import db

CATEGORIES = ["Career goal", "Preference", "Decision", "Learning", "Idea", "Other"]

# Common words that say nothing about a topic, so we ignore them when searching
STOPWORDS = {
    "the", "and", "for", "what", "who", "how", "are", "was", "with", "that", "this",
    "have", "has", "about", "from", "your", "should", "next", "based", "can", "you",
    "did", "does", "which", "when", "where", "why", "not", "but", "all", "any", "our",
    "its", "his", "her", "they", "them", "then", "than", "into", "over", "out", "use",
    "get", "know", "tell", "show", "remember", "saved",
}

db.init_db()  # make sure the tables exist


# ---------------------------------------------------------------- the functions

def save_note(content, category="Other"):
    content = content.strip()
    if not content:
        return {"ok": False, "error": "content is required"}
    if category not in CATEGORIES:
        return {"ok": False, "error": f"category must be one of {CATEGORIES}"}
    note_id = db.execute(
        "INSERT INTO notes (content, category, created_on) VALUES (?, ?, ?)",
        (content, category, date.today().isoformat()),
    )
    note = db.query("SELECT * FROM notes WHERE id = ?", (note_id,))[0]
    return {"ok": True, "note": note}


def list_notes(category=None):
    if category is not None and category not in CATEGORIES:
        return {"ok": False, "error": f"category must be one of {CATEGORIES}"}
    if category is None:
        notes = db.query("SELECT * FROM notes ORDER BY id DESC")
    else:
        notes = db.query("SELECT * FROM notes WHERE category = ? ORDER BY id DESC", (category,))
    return {"ok": True, "count": len(notes), "notes": notes}


def search_notes(query):
    """Keyword search: score each note by how many of the query's words it contains."""
    words = {w for w in re.findall(r"[a-z0-9+#]+", query.lower()) if len(w) > 2 and w not in STOPWORDS}
    if not words:
        return {"ok": False, "error": "give at least one meaningful keyword, e.g. 'python' or 'career'"}
    scored = []
    for note in db.query("SELECT * FROM notes"):
        text = f"{note['content']} {note['category']}".lower()
        score = sum(1 for w in words if w in text)  # 'learn' also matches 'learning'
        if score:
            scored.append((score, note))
    scored.sort(key=lambda pair: (-pair[0], -pair[1]["id"]))  # best match first, then newest
    best = [note for _, note in scored[:10]]
    return {"ok": True, "count": len(best), "notes": best}


# ------------------------------------------- what Gemini sees (the "tool menu")

MEMORY_DECLARATIONS = [
    {
        "name": "save_note",
        "description": (
            "Save a piece of personal information the user wants remembered: a goal, preference, "
            "decision, learning note or idea. Write the content as one clear, standalone sentence."
        ),
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "content": {"type": "STRING", "description": "The thing to remember, as a clear sentence"},
                "category": {"type": "STRING", "description": f"One of {CATEGORIES}. Default Other."},
            },
            "required": ["content"],
        },
    },
    {
        "name": "list_notes",
        "description": "List saved notes, newest first. Optionally only one category, e.g. all 'Career goal' notes.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "category": {"type": "STRING", "description": f"Only this category. One of {CATEGORIES}. Leave out for all."},
            },
        },
    },
    {
        "name": "search_notes",
        "description": "Find saved notes that match a few keywords (not a full sentence), best match first.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "query": {"type": "STRING", "description": "A few keywords, e.g. 'python backend'"},
            },
            "required": ["query"],
        },
    },
]

# The Memory agent's allowlist: it can run these and nothing else
MEMORY_FUNCTIONS = {
    "save_note": save_note,
    "list_notes": list_notes,
    "search_notes": search_notes,
}
