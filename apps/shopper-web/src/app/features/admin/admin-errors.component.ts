import { DatePipe } from '@angular/common';
import { Component, OnInit, inject, signal } from '@angular/core';
import { TranslocoPipe } from '@ngneat/transloco';

import { AdminPlatformService, PlatformErrorRow } from './admin-platform.service';

/** Errors of the API, the web app and the till, newest first (D23). */
@Component({
  selector: 'app-admin-errors',
  standalone: true,
  imports: [DatePipe, TranslocoPipe],
  template: `
    <section class="space-y-3">
      <h3 class="text-xl font-black text-shopper-text">
        {{ 'admin.errors.title' | transloco }} ({{ 'admin.errors.open' | transloco: { count: open() } }})
      </h3>
      @if (failed()) {
        <p role="alert">{{ 'admin.errors.failed' | transloco }}</p>
      } @else if (!items().length) {
        <p class="text-shopper-muted">{{ 'admin.errors.empty' | transloco }}</p>
      }
      @if (finishFailed()) {
        <p role="alert">{{ 'admin.errors.finishFailed' | transloco }}</p>
      }
      <ul>
        @for (row of items(); track row.id) {
          <li [class.done]="row.done_at">
            <div class="min">
              <strong>{{ row.error_type }}</strong> · {{ row.source }} {{ row.app_version }} · {{ row.place }}
              <div>{{ row.message }}</div>
              <div class="text-shopper-muted">
                {{ row.shop || '-' }} · {{ row.last_seen | date: 'medium' }} · × {{ row.count }}
              </div>
              @if (row.stack) {
                <details>
                  <summary>{{ 'admin.errors.details' | transloco }}</summary>
                  <pre>{{ row.stack }}</pre>
                  <div>{{ row.trace_id }}</div>
                </details>
              }
            </div>
            @if (!row.done_at) {
              <button type="button" (click)="finish(row)">{{ 'admin.errors.done' | transloco }}</button>
            }
          </li>
        }
      </ul>
    </section>
  `,
  styles: [
    `
      li { display: flex; gap: 0.75rem; padding: 0.75rem 0; border-bottom: 1px solid var(--shopper-border); }
      .min { flex: 1; min-width: 0; overflow-wrap: anywhere; }
      .done { opacity: 0.55; }
      pre { overflow-x: auto; font-size: 0.75rem; }
      button { align-self: start; min-height: 2.75rem; padding: 0 0.75rem; border: 1px solid var(--shopper-border); border-radius: 0.5rem; }
    `,
  ],
})
export class AdminErrorsComponent implements OnInit {
  private readonly api = inject(AdminPlatformService);

  readonly items = signal<PlatformErrorRow[]>([]);
  readonly open = signal(0);
  readonly failed = signal(false);
  readonly finishFailed = signal(false);

  ngOnInit(): void {
    this.load();
  }

  load(): void {
    this.api.listErrors().subscribe({
      next: (r) => {
        this.failed.set(false);
        this.items.set(r.items);
        this.open.set(r.open);
      },
      error: () => this.failed.set(true),
    });
  }

  finish(row: PlatformErrorRow): void {
    this.finishFailed.set(false);
    this.api.finishError(row.id).subscribe({ next: () => this.load(), error: () => this.finishFailed.set(true) });
  }
}
