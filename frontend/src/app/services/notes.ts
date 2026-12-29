import { HttpClient, HttpParams } from '@angular/common/http';
import { Service, inject } from '@angular/core';
import { Observable } from 'rxjs';

const API = 'http://localhost:8000/api';

// Must match CATEGORIES in memory_tools.py.
export const CATEGORIES = ['Career goal', 'Preference', 'Decision', 'Learning', 'Idea', 'Other'] as const;
export type Category = (typeof CATEGORIES)[number];

// One saved note, exactly as memory_tools.py returns it.
export interface Note {
  id: number;
  content: string;
  category: Category;
  created_on: string; // 'YYYY-MM-DD'
}

// The answer from listing OR searching notes (same shape for both).
// On a failed search, ok is false and error says why.
export interface NoteList {
  ok: boolean;
  count?: number;
  notes?: Note[];
  error?: string;
}

export interface NoteResult {
  ok: boolean;
  note?: Note;
  error?: string;
}

@Service()
export class Notes {
  private readonly http = inject(HttpClient);

  getNotes(): Observable<NoteList> {
    return this.http.get<NoteList>(`${API}/notes`);
  }

  // HttpParams builds the "?q=..." part of the address for us, and safely encodes
  // spaces and symbols: 'python backend' becomes ?q=python+backend
  search(words: string): Observable<NoteList> {
    const params = new HttpParams().set('q', words);
    return this.http.get<NoteList>(`${API}/notes/search`, { params });
  }

  addNote(content: string, category: Category): Observable<NoteResult> {
    return this.http.post<NoteResult>(`${API}/notes`, { content, category });
  }
}
