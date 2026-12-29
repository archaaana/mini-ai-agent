import { HttpClient } from '@angular/common/http';
import { Service, inject } from '@angular/core';
import { Observable } from 'rxjs';

const API = 'http://localhost:8000/api';

// One tool call the agents made. "agent" is set when a SPECIALIST made the call
// (inside a delegation); it's missing for the orchestrator's own calls.
export interface TraceStep {
  step: number;
  tool: string;
  args: Record<string, unknown>;
  result: { ok?: boolean; error?: string; [key: string]: unknown };
  agent?: string;
}

// An action the agent prepared that needs your Approve / Reject click.
export interface PendingAction {
  id: string;
  name: string;
  args: Record<string, unknown>;
}

// The answer from POST /api/chat
export interface ChatReply {
  ok: boolean;
  answer?: string;
  trace?: TraceStep[];
  pending?: PendingAction[];
  error?: string;
}

// The answer from POST /api/chat/decide
export interface DecisionReply {
  ok: boolean;
  approved?: boolean;
  result?: { ok?: boolean; error?: string };
  error?: string;
}

@Service()
export class Chat {
  private readonly http = inject(HttpClient);

  send(conversationId: string, message: string): Observable<ChatReply> {
    return this.http.post<ChatReply>(`${API}/chat`, {
      conversation_id: conversationId,
      message,
    });
  }

  decide(conversationId: string, actionId: string, approve: boolean): Observable<DecisionReply> {
    return this.http.post<DecisionReply>(`${API}/chat/decide`, {
      conversation_id: conversationId,
      action_id: actionId,
      approve,
    });
  }

  reset(conversationId: string): Observable<{ ok: boolean }> {
    return this.http.post<{ ok: boolean }>(`${API}/chat/${conversationId}/reset`, {});
  }
}
