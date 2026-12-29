import { Component, ElementRef, inject, signal, viewChild } from '@angular/core';
import { FormControl, ReactiveFormsModule } from '@angular/forms';

import { Chat, PendingAction, TraceStep } from '../../services/chat';

// One bubble in the conversation.
interface Message {
  role: 'user' | 'assistant';
  text: string;
  trace?: TraceStep[];
  pending?: PendingAction[];
  isError?: boolean;
}

// What happened to each approval card: still waiting, or decided.
type Decision = 'waiting' | 'saving' | 'approved' | 'rejected';

@Component({
  selector: 'app-assistant',
  imports: [ReactiveFormsModule],
  templateUrl: './assistant.html',
  styleUrl: './assistant.css',
})
export class Assistant {
  private readonly chat = inject(Chat);

  // A random id for this conversation. The API keeps the history under this id.
  private conversationId = crypto.randomUUID();

  protected readonly messages = signal<Message[]>([]);
  protected readonly thinking = signal(false);
  // Becomes true if the agents take more than 20 seconds (Gemini's free tier can be slow).
  protected readonly slow = signal(false);
  private slowTimer?: ReturnType<typeof setTimeout>;
  protected readonly decisions = signal<Record<string, Decision>>({});
  protected readonly box = new FormControl('', { nonNullable: true });

  protected readonly suggestions = [
    'What should I focus on today?',
    'How are my job applications going?',
    "Add a task to study Python tomorrow, and remember I'm aiming for backend roles",
  ];

  // viewChild: a handle on the scrolling message area in assistant.html (#scroller),
  // so we can scroll it to the newest message.
  private readonly scroller = viewChild<ElementRef<HTMLElement>>('scroller');

  protected send(text: string = this.box.value): void {
    text = text.trim();
    if (!text || this.thinking()) return;

    this.messages.update((list) => [...list, { role: 'user', text }]);
    this.box.setValue('');
    this.setThinking(true);
    this.scrollDown();

    this.chat.send(this.conversationId, text).subscribe({
      next: (reply) => {
        this.setThinking(false);
        if (reply.ok) {
          const pending = reply.pending ?? [];
          this.decisions.update((d) => {
            const copy = { ...d };
            for (const action of pending) copy[action.id] = 'waiting';
            return copy;
          });
          this.addAssistant({ role: 'assistant', text: reply.answer ?? '', trace: reply.trace, pending });
        } else {
          this.addAssistant({ role: 'assistant', text: reply.error ?? 'Something went wrong.', isError: true });
        }
      },
      error: () => {
        this.setThinking(false);
        this.addAssistant({
          role: 'assistant',
          text: "Couldn't reach the API. Is it running on http://localhost:8000?",
          isError: true,
        });
      },
    });
  }

  protected decide(action: PendingAction, approve: boolean): void {
    this.setDecision(action.id, 'saving');
    this.chat.decide(this.conversationId, action.id, approve).subscribe({
      next: (reply) => {
        if (!reply.ok) {
          this.setDecision(action.id, 'waiting');
          this.addAssistant({ role: 'assistant', text: reply.error ?? 'That did not work.', isError: true });
          return;
        }
        this.setDecision(action.id, approve ? 'approved' : 'rejected');
        if (approve && reply.result && reply.result.ok === false) {
          this.addAssistant({ role: 'assistant', text: `It didn't work: ${reply.result.error}`, isError: true });
        } else {
          this.addAssistant({ role: 'assistant', text: approve ? 'Approved and done.' : "Okay, I won't do that." });
        }
      },
      error: () => {
        this.setDecision(action.id, 'waiting');
        this.addAssistant({ role: 'assistant', text: "Couldn't reach the API. Try again.", isError: true });
      },
    });
  }

  // Start over: forget this conversation here AND on the server.
  protected newChat(): void {
    this.chat.reset(this.conversationId).subscribe({ error: () => {} });
    this.conversationId = crypto.randomUUID();
    this.messages.set([]);
    this.decisions.set({});
  }

  // Enter sends; Shift+Enter makes a new line.
  protected onKey(event: KeyboardEvent): void {
    if (event.key === 'Enter' && !event.shiftKey) {
      event.preventDefault();
      this.send();
    }
  }

  // "add_task(title='Study', priority='High')" for the trace list
  protected describe(step: TraceStep): string {
    const args = Object.entries(step.args)
      .map(([k, v]) => `${k}=${JSON.stringify(v)}`)
      .join(', ');
    return `${step.tool}(${args})`;
  }

  // The orchestrator's own steps, each with the specialist steps that happened inside it.
  // (The API lists a specialist's steps just BEFORE the orchestrator step that asked for them.)
  protected group(trace: TraceStep[]): { step: TraceStep; inside: TraceStep[] }[] {
    const groups: { step: TraceStep; inside: TraceStep[] }[] = [];
    let inside: TraceStep[] = [];
    for (const step of trace) {
      if (step.agent) {
        inside.push(step);
      } else {
        groups.push({ step, inside });
        inside = [];
      }
    }
    return groups;
  }

  // Makes Gemini's simple formatting readable: **bold** and "- " / "* " bullet lines.
  // We escape < > & FIRST, so text from the AI can never inject HTML into the page.
  protected format(text: string): string {
    const safe = text.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
    return safe
      .replace(/\*\*(.+?)\*\*/g, '<b>$1</b>')
      .replace(/^\s*[-*] /gm, '• ');
  }

  protected argList(args: Record<string, unknown>): [string, string][] {
    return Object.entries(args).map(([k, v]) => [k, String(v)]);
  }

  private addAssistant(message: Message): void {
    this.messages.update((list) => [...list, message]);
    this.scrollDown();
  }

  private setThinking(on: boolean): void {
    this.thinking.set(on);
    this.slow.set(false);
    clearTimeout(this.slowTimer);
    if (on) this.slowTimer = setTimeout(() => this.slow.set(true), 20_000);
  }

  private setDecision(id: string, value: Decision): void {
    this.decisions.update((d) => ({ ...d, [id]: value }));
  }

  // Wait one moment (so Angular has drawn the new bubble), then scroll to it.
  private scrollDown(): void {
    setTimeout(() => {
      const el = this.scroller()?.nativeElement;
      if (el) el.scrollTop = el.scrollHeight;
    });
  }
}
