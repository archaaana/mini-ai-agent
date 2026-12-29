"""The job-application tools: the functions, their descriptions for Gemini,
and a safe dispatcher that runs them."""

from datetime import date

import db

VALID_STATUSES = ["Applied", "Online Assessment", "Interview", "Rejected", "Offer"]

db.init_db()  # make sure the tables exist


# ---------------------------------------------------------------- the functions
# Each returns a dict. Errors are returned as data (not crashes), so Gemini can
# read the error and recover, e.g. by asking you for the missing detail.

def add_job(company, title, location="", job_link="", notes=""):
    company, title = company.strip(), title.strip()
    if not company or not title:
        return {"ok": False, "error": "company and title are required"}
    job_id = db.execute(
        "INSERT INTO jobs (company, title, location, job_link, notes, status, applied_on) "
        "VALUES (?, ?, ?, ?, ?, 'Applied', ?)",
        (company, title, location.strip(), job_link.strip(), notes.strip(), date.today().isoformat()),
    )
    job = db.query("SELECT * FROM jobs WHERE id = ?", (job_id,))[0]
    return {"ok": True, "job": job}


def list_jobs(status=None):
    if status is not None and status not in VALID_STATUSES:
        return {"ok": False, "error": f"status must be one of {VALID_STATUSES}"}
    if status is None:
        found = db.query("SELECT * FROM jobs ORDER BY id")
    else:
        found = db.query("SELECT * FROM jobs WHERE status = ? ORDER BY id", (status,))
    return {"ok": True, "count": len(found), "jobs": found}


def update_job_status(company, new_status):
    if new_status not in VALID_STATUSES:
        return {"ok": False, "error": f"new_status must be one of {VALID_STATUSES}"}
    matches = db.query(
        "SELECT * FROM jobs WHERE lower(company) = ?", (company.strip().lower(),)
    )
    if not matches:
        return {"ok": False, "error": f"no application found for company '{company}'"}
    if len(matches) > 1:
        titles = [m["title"] for m in matches]
        return {"ok": False, "error": f"several applications at '{company}': {titles}. Ask the user which one."}
    db.execute("UPDATE jobs SET status = ? WHERE id = ?", (new_status, matches[0]["id"]))
    return {"ok": True, "job": {**matches[0], "status": new_status}}


def set_job_status(job_id, new_status):
    """Change a status by the job's id. Used by the web app (api.py), where each
    application has an id, so two jobs at the same company are never confused.
    Not on Gemini's tool menu: the agent keeps using update_job_status."""
    if new_status not in VALID_STATUSES:
        return {"ok": False, "error": f"new_status must be one of {VALID_STATUSES}"}
    rows = db.query("SELECT * FROM jobs WHERE id = ?", (job_id,))
    if not rows:
        return {"ok": False, "error": f"no application with id {job_id}"}
    db.execute("UPDATE jobs SET status = ? WHERE id = ?", (new_status, job_id))
    return {"ok": True, "job": {**rows[0], "status": new_status}}


# ------------------------------------------- what Gemini sees (the "tool menu")
# Gemini never sees our Python code. It only sees these descriptions, and it
# decides which tool to use by reading them. Clear descriptions = better choices.

TOOL_DECLARATIONS = [
    {
        "name": "add_job",
        "description": "Add a new job application. The status starts as 'Applied' and the date is set automatically.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "company": {"type": "STRING", "description": "Company name, e.g. Amazon"},
                "title": {"type": "STRING", "description": "Job title, e.g. Backend Engineer"},
                "location": {"type": "STRING", "description": "City or 'Remote' (optional)"},
                "job_link": {"type": "STRING", "description": "URL of the job posting (optional)"},
                "notes": {"type": "STRING", "description": "Any extra notes (optional)"},
            },
            "required": ["company", "title"],
        },
    },
    {
        "name": "list_jobs",
        "description": "List the user's job applications, optionally only those with one status.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "status": {
                    "type": "STRING",
                    "description": f"Only return applications with this status. One of {VALID_STATUSES}. Leave out for all.",
                },
            },
        },
    },
    {
        "name": "update_job_status",
        "description": "Change the status of an existing application, found by company name.",
        "parameters": {
            "type": "OBJECT",
            "properties": {
                "company": {"type": "STRING", "description": "Company of the application to update"},
                "new_status": {"type": "STRING", "description": f"New status. One of {VALID_STATUSES}"},
            },
            "required": ["company", "new_status"],
        },
    },
]


# ------------------------------------------------------------- the dispatcher
# An ALLOWLIST: Gemini can only ever trigger functions listed here.
TOOL_FUNCTIONS = {
    "add_job": add_job,
    "list_jobs": list_jobs,
    "update_job_status": update_job_status,
}


def run_tool(name, args, tool_functions):
    """Run the tool Gemini asked for, safely. Always returns a dict.

    tool_functions is the calling agent's own allowlist (name -> function),
    so an agent can only ever run its own tools.
    """
    function = tool_functions.get(name)
    if function is None:
        return {"ok": False, "error": f"unknown tool '{name}'"}
    try:
        return function(**args)
    except TypeError as e:  # wrong or missing arguments
        return {"ok": False, "error": f"bad arguments: {e}"}
    except Exception as e:  # any other problem (e.g. None.strip()): tell Gemini instead of crashing
        return {"ok": False, "error": f"{name} failed: {type(e).__name__}: {e}"}
