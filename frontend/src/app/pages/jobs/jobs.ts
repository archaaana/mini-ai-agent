import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';

import { Job, JobStatus, Jobs as JobsService, STATUSES } from '../../services/jobs';

// The Jobs page. It follows the same recipe as the Planner page:
//   signals hold the data -> computed signals work things out -> the HTML shows them.
@Component({
  selector: 'app-jobs',
  imports: [ReactiveFormsModule],
  templateUrl: './jobs.html',
  styleUrl: './jobs.css',
})
export class Jobs implements OnInit {
  // "JobsService" is the service from services/jobs.ts. We renamed it on import
  // because this page component is ALSO called Jobs.
  private readonly jobsService = inject(JobsService);

  protected readonly statuses = STATUSES;

  protected readonly jobs = signal<Job[]>([]);
  protected readonly loading = signal(true);
  protected readonly error = signal('');
  protected readonly listError = signal('');

  // Which stage is picked in the pipeline. 'All' shows everything.
  protected readonly filter = signal<JobStatus | 'All'>('All');

  // How many applications are in each stage, e.g. { Applied: 3, Interview: 1, ... }
  protected readonly counts = computed(() => {
    const counts: Record<string, number> = {};
    for (const status of STATUSES) counts[status] = 0;
    for (const job of this.jobs()) counts[job.status]++;
    return counts;
  });

  // The jobs to show: filtered by the picked stage, newest first.
  protected readonly visible = computed(() => {
    const picked = this.filter();
    return this.jobs()
      .filter((job) => picked === 'All' || job.status === picked)
      .sort((a, b) => b.id - a.id);
  });

  ngOnInit(): void {
    this.load();
  }

  protected load(): void {
    this.loading.set(true);
    this.error.set('');
    this.jobsService.getJobs().subscribe({
      next: (answer) => {
        this.jobs.set(answer.jobs);
        this.loading.set(false);
      },
      error: () => {
        this.error.set("Couldn't reach the API. Is it running on http://localhost:8000?");
        this.loading.set(false);
      },
    });
  }

  // Clicking a stage picks it; clicking it again goes back to 'All'.
  protected pick(status: JobStatus): void {
    this.filter.update((current) => (current === status ? 'All' : status));
  }

  // --------------------------------------------------------- change a status
  // select: the <select> itself, so we can put the old value back if saving fails.
  protected changeStatus(job: Job, select: HTMLSelectElement): void {
    const newStatus = select.value as JobStatus;
    this.listError.set('');

    this.jobsService.setStatus(job.id, newStatus).subscribe({
      next: (answer) => {
        if (answer.ok) {
          this.jobs.update((list) =>
            list.map((j) => (j.id === job.id ? { ...j, status: newStatus } : j)),
          );
        } else {
          select.value = job.status; // undo the change on screen
          this.listError.set(answer.error ?? 'The status was not changed.');
        }
      },
      error: () => {
        select.value = job.status;
        this.listError.set("Couldn't reach the API, so the status wasn't changed.");
      },
    });
  }

  // A CSS-friendly name for a status: 'Online Assessment' -> 'online-assessment'
  protected statusClass(status: string): string {
    return status.toLowerCase().replace(/ /g, '-');
  }

  // '2026-12-21' -> 'Dec 21'
  protected pretty(date: string): string {
    return new Date(date + 'T00:00').toLocaleDateString('en-US', { month: 'short', day: 'numeric' });
  }

  // ------------------------------------------------------------ the add form
  protected readonly form = new FormGroup({
    company: new FormControl('', { nonNullable: true, validators: [Validators.required] }),
    title: new FormControl('', { nonNullable: true, validators: [Validators.required] }),
    location: new FormControl('', { nonNullable: true }),
    job_link: new FormControl('', { nonNullable: true }),
    notes: new FormControl('', { nonNullable: true }),
  });
  protected readonly saving = signal(false);
  protected readonly formError = signal('');
  protected readonly justAdded = signal('');

  protected addJob(): void {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    this.saving.set(true);
    this.formError.set('');
    this.justAdded.set('');

    this.jobsService.addJob(this.form.getRawValue()).subscribe({
      next: (answer) => {
        this.saving.set(false);
        if (answer.ok && answer.job) {
          this.jobs.update((list) => [...list, answer.job!]);
          this.justAdded.set(`${answer.job.title} at ${answer.job.company}`);
          this.filter.set('All'); // so the new job is visible
          this.form.reset();
        } else {
          this.formError.set(answer.error ?? 'The application was not added.');
        }
      },
      error: () => {
        this.saving.set(false);
        this.formError.set("Couldn't reach the API. Is it running on http://localhost:8000?");
      },
    });
  }
}
