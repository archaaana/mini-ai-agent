import { Component } from '@angular/core';
import { RouterLink, RouterLinkActive, RouterOutlet } from '@angular/router';

// One menu entry in the sidebar.
interface NavItem {
  path: string;   // the address it opens, from app.routes.ts
  label: string;  // the text you see
  hint: string;   // the small line under it
  mark: string;   // the letter in the round badge
}

// The root component: the frame around every page (sidebar + page area).
@Component({
  selector: 'app-root',
  imports: [RouterOutlet, RouterLink, RouterLinkActive],
  templateUrl: './app.html',
  styleUrl: './app.css',
})
export class App {
  // The sidebar menu is DATA, not copy-pasted HTML.
  // app.html loops over this list with @for, so adding a page = adding one line here.
  protected readonly nav: NavItem[] = [
    { path: 'assistant', label: 'Assistant', hint: 'One chat for everything', mark: 'A' },
    { path: 'planner', label: 'Planner', hint: 'Tasks for today', mark: 'P' },
    { path: 'jobs', label: 'Jobs', hint: 'Your applications', mark: 'J' },
    { path: 'memory', label: 'Memory', hint: 'Your second brain', mark: 'M' },
  ];
}
