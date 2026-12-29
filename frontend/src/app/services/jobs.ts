import { HttpClient } from '@angular/common/http';
import { Service, inject } from '@angular/core';
import { Observable } from 'rxjs';

const API = 'http://localhost:8000/api';

// The five stages, in order. Must match VALID_STATUSES in tools.py.
export const STATUSES = ['Applied', 'Online Assessment', 'Interview', 'Rejected', 'Offer'] as const;

// "typeof STATUSES[number]" means: any ONE of the five strings above.
export type JobStatus = (typeof STATUSES)[number];

// One application, exactly as tools.py returns it.
export interface Job {
  id: number;
  company: string;
  title: string;
  location: string;
  job_link: string;
  notes: string;
  status: JobStatus;
  applied_on: string; // 'YYYY-MM-DD', set by Python on the day you add it
}

export interface JobList {
  ok: boolean;
  count: number;
  jobs: Job[];
}

// What we send to add a job. Matches NewJob in api.py.
export interface NewJob {
  company: string;
  title: string;
  location: string;
  job_link: string;
  notes: string;
}

// What comes back after adding a job or changing its status.
export interface JobResult {
  ok: boolean;
  job?: Job;
  error?: string;
}

// Same idea as services/tasks.ts: the ONLY place that talks to the jobs endpoints.
@Service()
export class Jobs {
  private readonly http = inject(HttpClient);

  getJobs(): Observable<JobList> {
    return this.http.get<JobList>(`${API}/jobs`);
  }

  addJob(job: NewJob): Observable<JobResult> {
    return this.http.post<JobResult>(`${API}/jobs`, job);
  }

  // The id goes in the address; the new status goes in the body: { "status": "Interview" }
  setStatus(id: number, status: JobStatus): Observable<JobResult> {
    return this.http.post<JobResult>(`${API}/jobs/${id}/status`, { status });
  }
}
