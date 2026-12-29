import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';

import { Task, Tasks } from '../../services/tasks';

// Sort order for priorities: High first.
const PRIORITY_ORDER = { High: 0, Medium: 1, Low: 2 };

@Component({
  selector: 'app-planner',
  imports: [ReactiveFormsModule], // the tools for [formGroup] and formControlName in the HTML
  templateUrl: './planner.html',
  styleUrl: './planner.css',
})
export class Planner implements OnInit {
  private readonly tasksService = inject(Tasks);

  // SIGNALS hold data that the screen shows.
  // When a signal changes, Angular redraws only the parts of planner.html that use it.
  protected readonly tasks = signal<Task[]>([]);
  protected readonly loading = signal(true);
  protected readonly error = signal('');

  // COMPUTED signals are worked out from other signals, and update by themselves.
  protected readonly pending = computed(() =>
    this.tasks()
      .filter((t) => !t.done)
      .sort(
        (a, b) =>
          PRIORITY_ORDER[a.priority] - PRIORITY_ORDER[b.priority] ||
          (a.due_date || '9999').localeCompare(b.due_date || '9999'),
      ),
  );
  protected readonly done = computed(() => this.tasks().filter((t) => t.done));

  // ---------------------------------------------------------------- mark as done
  // The ids of tasks being saved right now, so their checkbox can't be clicked twice.
  protected readonly finishing = signal<number[]>([]);

  // checkbox: the <input> itself (from #checkbox in planner.html), so we can un-tick it
  // if saving fails.
  protected markDone(task: Task, checkbox: HTMLInputElement): void {
    this.finishing.update((ids) => [...ids, task.id]);
    this.listError.set('');

    this.tasksService.completeTask(task.id).subscribe({
      next: (answer) => {
        this.finishing.update((ids) => ids.filter((id) => id !== task.id));
        if (answer.ok) {
          // Replace that one task with a copy where done = true.
          // The computed lists see the change: the task moves from "to do" to "Done".
          this.tasks.update((list) =>
            list.map((t) => (t.id === task.id ? { ...t, done: true } : t)),
          );
        } else {
          checkbox.checked = false;
          this.listError.set(answer.error ?? 'The task was not updated.');
        }
      },
      error: () => {
        this.finishing.update((ids) => ids.filter((id) => id !== task.id));
        checkbox.checked = false;
        this.listError.set("Couldn't reach the API, so the task is still open.");
      },
    });
  }

  // A small message above the list (separate from "error", which hides the whole list).
  protected readonly listError = signal('');

  // ---------------------------------------------------------------- the add form
  // A REACTIVE FORM: the form's fields and rules live here in TypeScript,
  // and planner.html just connects each input to one of these controls.
  protected readonly form = new FormGroup({
    title: new FormControl('', {
      nonNullable: true,
      validators: [Validators.required, Validators.maxLength(120)],
    }),
    priority: new FormControl<'High' | 'Medium' | 'Low'>('Medium', { nonNullable: true }),
    due_date: new FormControl('', { nonNullable: true }),
  });
  protected readonly priorities = ['High', 'Medium', 'Low'] as const;
  protected readonly saving = signal(false);
  protected readonly formError = signal('');
  protected readonly justAdded = signal('');

  protected addTask(): void {
    // Check the rules first. markAllAsTouched() makes the red messages appear.
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    this.saving.set(true);
    this.formError.set('');
    this.justAdded.set('');

    const newTask = this.form.getRawValue(); // { title, priority, due_date }
    newTask.title = newTask.title.trim();

    this.tasksService.addTask(newTask).subscribe({
      next: (answer) => {
        this.saving.set(false);
        if (answer.ok && answer.task) {
          // Put the new task into our list: the computed "pending" list updates by itself.
          this.tasks.update((list) => [...list, answer.task!]);
          this.justAdded.set(answer.task.title);
          this.form.reset(); // back to the starting values ('' and 'Medium')
        } else {
          // Python said no, e.g. "due_date must look like 2026-11-25"
          this.formError.set(answer.error ?? 'The task was not added.');
        }
      },
      error: () => {
        this.saving.set(false);
        this.formError.set("Couldn't reach the API. Is it running on http://localhost:8000?");
      },
    });
  }

  // ngOnInit runs once, when the page first opens.
  ngOnInit(): void {
    this.load();
  }

  protected load(): void {
    this.loading.set(true);
    this.error.set('');
    // subscribe(): "when the answer arrives, run one of these"
    this.tasksService.getTasks().subscribe({
      next: (answer) => {
        this.tasks.set(answer.tasks);
        this.loading.set(false);
      },
      error: () => {
        this.error.set("Couldn't reach the API. Is it running on http://localhost:8000?");
        this.loading.set(false);
      },
    });
  }

  // Turns '2026-12-24' into a friendly label like 'Due today' or 'Overdue · Dec 20'.
  protected dueLabel(task: Task): string {
    if (!task.due_date) return 'No due date';
    const today = new Date().toLocaleDateString('en-CA'); // local date as YYYY-MM-DD
    const pretty = new Date(task.due_date + 'T00:00').toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
    });
    if (task.due_date < today) return `Overdue · ${pretty}`;
    if (task.due_date === today) return 'Due today';
    return `Due ${pretty}`;
  }

  protected isOverdue(task: Task): boolean {
    return !!task.due_date && task.due_date < new Date().toLocaleDateString('en-CA');
  }
}
