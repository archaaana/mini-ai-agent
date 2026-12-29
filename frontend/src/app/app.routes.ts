import { Routes } from '@angular/router';

import { Assistant } from './pages/assistant/assistant';
import { Jobs } from './pages/jobs/jobs';
import { Memory } from './pages/memory/memory';
import { Planner } from './pages/planner/planner';

// The address book of the app: "for this address, show this page component".
// Example: http://localhost:4200/planner shows the Planner component.
export const routes: Routes = [
  { path: 'assistant', component: Assistant, title: 'Assistant · Life Assistant' },
  { path: 'planner', component: Planner, title: 'Planner · Life Assistant' },
  { path: 'jobs', component: Jobs, title: 'Jobs · Life Assistant' },
  { path: 'memory', component: Memory, title: 'Memory · Life Assistant' },

  // An empty address (just http://localhost:4200) goes to the Assistant page.
  { path: '', redirectTo: 'assistant', pathMatch: 'full' },
  // Any unknown address also goes back to the Assistant page.
  { path: '**', redirectTo: 'assistant' },
];
