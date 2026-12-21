import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { Component, OnInit, inject, signal } from '@angular/core';
import { TranslocoPipe } from '@ngneat/transloco';

import { environment } from '../../../environments/environment';

export interface BackendHealthResponse {
  status: 'ok' | 'degraded' | 'down' | string;
  mode?: string;
  services?: Record<string, string>;
}

@Component({
  selector: 'app-api-health-status',
  standalone: true,
  imports: [CommonModule, TranslocoPipe],
  template: `
    <div class="inline-flex flex-wrap items-center gap-2 rounded-full border border-shopper-border bg-shopper-bg px-3 py-1 text-xs">
      <button
        type="button"
        class="inline-flex items-center gap-1.5 font-bold text-shopper-text hover:text-shopper-primary focus:outline-none"
        (click)="refresh()"
        [attr.aria-label]="'health.refresh' | transloco"
      >
        <span
          class="h-2 w-2 rounded-full"
          [class.bg-shopper-success]="health().status === 'ok'"
          [class.bg-shopper-warning]="health().status === 'degraded'"
          [class.bg-shopper-danger]="health().status === 'down'"
          [class.bg-shopper-muted]="health().status === 'checking'"
        ></span>
        <span>{{ 'health.label' | transloco }}:</span>
        <span
          [class.text-shopper-success]="health().status === 'ok'"
          [class.text-shopper-warning]="health().status === 'degraded'"
          [class.text-shopper-danger]="health().status === 'down'"
          [class.text-shopper-muted]="health().status === 'checking'"
        >
          {{ statusKey() | transloco }}
        </span>
      </button>
      @if (serviceEntries().length > 0) {
        <span class="text-shopper-border">|</span>
        @for (svc of serviceEntries(); track svc.name) {
          <span class="inline-flex items-center gap-1 text-[11px] font-semibold text-shopper-muted">
            <span>{{ svc.name }}</span>
            <span
              [class.text-shopper-success]="svc.state === 'up' || svc.state === 'testing'"
              [class.text-shopper-danger]="svc.state === 'down'"
            >
              ({{ svc.state }})
            </span>
          </span>
        }
      }
    </div>
  `,
})
export class ApiHealthStatusComponent implements OnInit {
  private readonly http = inject(HttpClient);
  private readonly base = environment.apiBaseUrl;

  readonly health = signal<BackendHealthResponse>({ status: 'checking' });

  ngOnInit(): void {
    this.refresh();
  }

  refresh(): void {
    this.http.get<BackendHealthResponse>(`${this.base}/health`).subscribe({
      next: (res) => {
        if (res && typeof res === 'object' && 'status' in res) {
          this.health.set(res);
        } else {
          this.health.set({ status: 'ok' });
        }
      },
      error: () => {
        this.health.set({ status: 'down', services: { api: 'down' } });
      },
    });
  }

  statusKey(): string {
    const s = this.health().status;
    if (s === 'ok') return 'health.ok';
    if (s === 'degraded') return 'health.degraded';
    if (s === 'down') return 'health.down';
    return 'health.checking';
  }

  serviceEntries(): { name: string; state: string }[] {
    const services = this.health().services;
    if (!services || typeof services !== 'object') return [];
    return Object.entries(services).map(([name, state]) => ({ name, state }));
  }
}
