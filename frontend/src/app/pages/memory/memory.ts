import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormControl, FormGroup, ReactiveFormsModule, Validators } from '@angular/forms';

import { CATEGORIES, Category, Note, Notes } from '../../services/notes';

@Component({
  selector: 'app-memory',
  imports: [ReactiveFormsModule],
  templateUrl: './memory.html',
  styleUrl: './memory.css',
})
export class Memory implements OnInit {
  private readonly notesService = inject(Notes);

  protected readonly categories = CATEGORIES;

  // All saved notes (newest first, as Python sends them).
  protected readonly notes = signal<Note[]>([]);
  protected readonly loading = signal(true);
  protected readonly error = signal('');

  // The category chip that's picked. 'All' shows every category.
  protected readonly filter = signal<Category | 'All'>('All');

  // ------------------------------------------------------------------ search
  // A search box that ISN'T part of a form group: one FormControl on its own.
  protected readonly searchBox = new FormControl('', { nonNullable: true });
  // The results of the last search, or null when we're not searching.
  protected readonly results = signal<Note[] | null>(null);
  protected readonly searchedFor = signal('');
  protected readonly searchError = signal('');

  // What the page shows: search results if there's a search, otherwise all notes,
  // then filtered by the picked category.
  protected readonly visible = computed(() => {
    const source = this.results() ?? this.notes();
    const picked = this.filter();
    return source.filter((note) => picked === 'All' || note.category === picked);
  });

  // How many notes each category has (for the numbers on the chips).
  protected readonly counts = computed(() => {
    const counts: Record<string, number> = {};
    for (const c of CATEGORIES) counts[c] = 0;
    for (const note of this.notes()) counts[note.category]++;
    return counts;
  });

  ngOnInit(): void {
    this.load();
  }

  protected load(): void {
    this.loading.set(true);
    this.error.set('');
    this.notesService.getNotes().subscribe({
      next: (answer) => {
        this.notes.set(answer.notes ?? []);
        this.loading.set(false);
      },
      error: () => {
        this.error.set("Couldn't reach the API. Is it running on http://localhost:8000?");
        this.loading.set(false);
      },
    });
  }

  protected search(): void {
    const words = this.searchBox.value.trim();
    if (!words) {
      this.clearSearch();
      return;
    }
    this.searchError.set('');
    this.notesService.search(words).subscribe({
      next: (answer) => {
        if (answer.ok) {
          this.results.set(answer.notes ?? []);
          this.searchedFor.set(words);
        } else {
          // e.g. "give at least one meaningful keyword" when you only typed 'the what'
          this.searchError.set(answer.error ?? 'Search failed.');
        }
      },
      error: () => this.searchError.set("Couldn't reach the API to search."),
    });
  }

  protected clearSearch(): void {
    this.searchBox.setValue('');
    this.results.set(null);
    this.searchedFor.set('');
    this.searchError.set('');
  }

  protected pick(category: Category): void {
    this.filter.update((current) => (current === category ? 'All' : category));
  }

  // 'Career goal' -> 'career-goal' (for CSS colour classes)
  protected catClass(category: string): string {
    return category.toLowerCase().replace(/ /g, '-');
  }

  protected pretty(date: string): string {
    return new Date(date + 'T00:00').toLocaleDateString('en-US', {
      month: 'short',
      day: 'numeric',
      year: 'numeric',
    });
  }

  // ---------------------------------------------------------------- add a note
  protected readonly form = new FormGroup({
    content: new FormControl('', {
      nonNullable: true,
      validators: [Validators.required, Validators.maxLength(500)],
    }),
    category: new FormControl<Category>('Other', { nonNullable: true }),
  });
  protected readonly saving = signal(false);
  protected readonly formError = signal('');
  protected readonly justSaved = signal(false);

  protected addNote(): void {
    if (this.form.invalid) {
      this.form.markAllAsTouched();
      return;
    }
    this.saving.set(true);
    this.formError.set('');
    this.justSaved.set(false);

    const { content, category } = this.form.getRawValue();
    this.notesService.addNote(content.trim(), category).subscribe({
      next: (answer) => {
        this.saving.set(false);
        if (answer.ok && answer.note) {
          this.notes.update((list) => [answer.note!, ...list]); // newest first
          this.justSaved.set(true);
          this.clearSearch(); // so the new note is visible
          this.filter.set('All');
          this.form.reset();
        } else {
          this.formError.set(answer.error ?? 'The note was not saved.');
        }
      },
      error: () => {
        this.saving.set(false);
        this.formError.set("Couldn't reach the API. Is it running on http://localhost:8000?");
      },
    });
  }
}
