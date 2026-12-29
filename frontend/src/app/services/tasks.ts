import { HttpClient } from '@angular/common/http';
import { Service, inject } from '@angular/core';
import { Observable } from 'rxjs';

// The address of our FastAPI "waiter" (api.py).
const API = 'http://localhost:8000/api';

// The shape of ONE task, exactly as planner_tools.py returns it.
// TypeScript uses this to catch typos like task.titel before the app even runs.
export interface Task {
  id: number;
  title: string;
  priority: 'High' | 'Medium' | 'Low';
  due_date: string; // 'YYYY-MM-DD', or '' when there is no due date
  done: boolean;
}

// The whole answer from GET /api/tasks.
export interface TaskList {
  ok: boolean;
  count: number;
  tasks: Task[];
}

// What we SEND to add a task (POST /api/tasks). Matches NewTask in api.py.
export interface NewTask {
  title: string;
  priority: 'High' | 'Medium' | 'Low';
  due_date: string;
}

// What comes BACK after adding: the new task, or an error message from Python.
export interface AddTaskResult {
  ok: boolean;
  task?: Task; // the ? means "might be missing" (it is, when ok is false)
  error?: string;
}

// A SERVICE is the part of an Angular app that fetches and sends data.
// Pages never talk to the server themselves: they ask this service.
// That way every page that needs tasks uses the same code.
@Service()
export class Tasks {
  // inject(): "Angular, give me the tool that makes HTTP requests".
  private readonly http = inject(HttpClient);

  // Asks FastAPI for all tasks. Returns an Observable: an answer that arrives LATER.
  getTasks(): Observable<TaskList> {
    return this.http.get<TaskList>(`${API}/tasks`);
  }

  // Sends a new task to FastAPI. Same address as getTasks, but POST instead of GET,
  // and the task travels in the request "body" as JSON.
  addTask(task: NewTask): Observable<AddTaskResult> {
    return this.http.post<AddTaskResult>(`${API}/tasks`, task);
  }

  // Marks one task as done. The task's id goes INSIDE the address: /api/tasks/3/done
  // There's nothing else to send, so the body is empty ({}).
  completeTask(id: number): Observable<AddTaskResult> {
    return this.http.post<AddTaskResult>(`${API}/tasks/${id}/done`, {});
  }
}
