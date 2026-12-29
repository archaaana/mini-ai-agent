"""The waiter: a small web server that lets the Angular screen use our Python code.

Run with:  .venv/bin/uvicorn api:app --reload --port 8000
Then open: http://localhost:8000/api/tasks   (or http://localhost:8000/docs)

Each endpoint is just a normal function with a web address on top.
It calls a function we ALREADY have, and FastAPI sends the result back as JSON.
"""

import uuid

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from google.genai import types
from pydantic import BaseModel

import jobagent
import memory_tools
import orchestrator
import planner_tools
import tools  # the job-application functions

# The app object. uvicorn (the program that runs the server) looks for this name.
app = FastAPI(title="AI Life Assistant API")

# CORS: browsers block a page on one address (localhost:4200, Angular) from reading
# answers from another address (localhost:8000, this API) unless the API says it's OK.
# This line says: "pages from the Angular app are allowed".
app.add_middleware(
    CORSMiddleware,
    # localhost and 127.0.0.1 are the same computer, but the browser treats them
    # as different addresses, so we allow both.
    allow_origins=["http://localhost:4200", "http://127.0.0.1:4200"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# @app.get(...) means: "when a browser asks for this address, run the function below".
# GET is the request type for READING data.
@app.get("/api/tasks")
def get_tasks():
    return planner_tools.list_tasks("all")


# The shape of the data Angular sends when it adds a task.
# FastAPI checks it for us: if "title" is missing, it refuses the request (error 422)
# before our function even runs.
class NewTask(BaseModel):
    title: str
    priority: str = "Medium"
    due_date: str = ""  # 'YYYY-MM-DD', or empty for no due date


# POST is the request type for SENDING new data. Same address, different request type:
#   GET  /api/tasks  -> list the tasks
#   POST /api/tasks  -> add a task
@app.post("/api/tasks")
def create_task(task: NewTask):
    # add_task already checks the priority and the date format, and returns
    # {"ok": False, "error": ...} if something is wrong. We just pass it on.
    return planner_tools.add_task(task.title, task.priority, task.due_date)


# {task_id} is a PATH PARAMETER: a changing part of the address.
#   POST /api/tasks/3/done  -> task_id = 3
# Because we wrote "task_id: int", FastAPI turns "3" into the number 3,
# and refuses addresses like /api/tasks/abc/done (error 422).
@app.post("/api/tasks/{task_id}/done")
def complete_task(task_id: int):
    return planner_tools.complete_task(task_id)


# ===================================================================== jobs
# The same three patterns as tasks: list (GET), add (POST), change one (POST + id).

@app.get("/api/jobs")
def get_jobs():
    return tools.list_jobs()


class NewJob(BaseModel):
    company: str
    title: str
    location: str = ""
    job_link: str = ""
    notes: str = ""


@app.post("/api/jobs")
def create_job(job: NewJob):
    # The chat agent must ASK before adding a job (human-in-the-loop).
    # Here no approval is needed: you are the human, filling in the form yourself.
    return tools.add_job(job.company, job.title, job.location, job.job_link, job.notes)


class StatusChange(BaseModel):
    status: str


@app.post("/api/jobs/{job_id}/status")
def change_job_status(job_id: int, change: StatusChange):
    return tools.set_job_status(job_id, change.status)


# ==================================================================== notes

@app.get("/api/notes")
def get_notes():
    return memory_tools.list_notes()


# q is a QUERY PARAMETER: it comes after a "?" in the address.
#   GET /api/notes/search?q=python backend   ->  q = "python backend"
# A function argument that is NOT in the path becomes a query parameter automatically.
@app.get("/api/notes/search")
def search_notes(q: str):
    return memory_tools.search_notes(q)


class NewNote(BaseModel):
    content: str
    category: str = "Other"


@app.post("/api/notes")
def create_note(note: NewNote):
    return memory_tools.save_note(note.content, note.category)


# ===================================================================== chat
# The Assistant page talks to the ORCHESTRATOR, which delegates to the three agents.
#
# Gemini needs the whole conversation every time, but a web request only carries ONE
# message. So the server keeps each conversation's history in memory, under an id
# that Angular makes up and sends with every message.
# (It's forgotten when the API restarts. Saving it in SQLite would be a next step.)

CHATS = {}  # conversation_id -> {"history": [...], "pending": [...]}

# Used only to run an action after you click Approve (add_job lives in the Jobs allowlist).
APPROVAL_FUNCTIONS = {
    **tools.TOOL_FUNCTIONS,
    **planner_tools.PLANNER_FUNCTIONS,
    **memory_tools.MEMORY_FUNCTIONS,
}


def _get_chat(conversation_id):
    return CHATS.setdefault(conversation_id, {"history": [], "pending": []})


class ChatMessage(BaseModel):
    conversation_id: str
    message: str


@app.post("/api/chat")
def chat(msg: ChatMessage):
    text = msg.message.strip()
    if not text:
        return {"ok": False, "error": "Please type a message."}

    conversation = _get_chat(msg.conversation_id)
    trace = []    # every tool call, so the page can show "what the agents did"
    pending = []  # actions waiting for your Approve / Reject click

    def approve(name, args):
        # A web request can't stop and wait for a click. So we park the action,
        # tell Gemini it's waiting, and the page shows Approve / Reject buttons.
        pending.append({"id": uuid.uuid4().hex, "name": name, "args": args})
        return (
            "NOT DONE YET: this action is waiting for the user's approval. The app is showing "
            "an Approve button. Tell the user it is prepared and waiting for their approval. "
            "Do not say it has been done."
        )

    try:
        answer = jobagent.run_agent(
            text,
            conversation["history"],
            orchestrator.get_system_prompt(),
            orchestrator.TOOLS,
            orchestrator.make_tool_functions(approve, trace),
            approve=approve,
            trace=trace,
        )
    except Exception as error:  # e.g. Gemini's free servers are busy even after retries
        # run_agent already removed the half-finished turn from the history.
        return {
            "ok": False,
            "error": f"Gemini didn't answer ({type(error).__name__}). "
                     "The free servers are sometimes busy. Please try again in a moment.",
        }

    conversation["pending"].extend(pending)
    return {"ok": True, "answer": answer, "trace": trace, "pending": pending}


class Decision(BaseModel):
    conversation_id: str
    action_id: str
    approve: bool


@app.post("/api/chat/decide")
def decide(decision: Decision):
    conversation = _get_chat(decision.conversation_id)
    action = next((a for a in conversation["pending"] if a["id"] == decision.action_id), None)
    if action is None:
        return {"ok": False, "error": "This action is no longer waiting (maybe the API restarted)."}
    conversation["pending"].remove(action)

    if decision.approve:
        result = tools.run_tool(action["name"], action["args"], APPROVAL_FUNCTIONS)
    else:
        result = {"ok": False, "error": "The user rejected this action."}

    # Tell Gemini what happened. Without this, its history still says "waiting for
    # approval", and its next answer could be wrong. We add a user note AND a short
    # model reply, so the history keeps its user / model / user / model rhythm.
    verb = "approved" if decision.approve else "rejected"
    conversation["history"] += [
        types.Content(role="user", parts=[types.Part(
            text=f"[Note from the app: the user {verb} {action['name']}({action['args']}). Result: {result}]"
        )]),
        types.Content(role="model", parts=[types.Part(text="Noted.")]),
    ]
    return {"ok": True, "approved": decision.approve, "result": result}


@app.post("/api/chat/{conversation_id}/reset")
def reset_chat(conversation_id: str):
    CHATS.pop(conversation_id, None)
    return {"ok": True}
