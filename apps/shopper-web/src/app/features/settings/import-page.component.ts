import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, computed, inject, signal } from '@angular/core';
import { TranslocoPipe } from '@ngneat/transloco';

import { environment } from '../../../environments/environment';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { saveBlob } from '../reports/save-blob';

interface ImportCount {
  new: number;
  skipped: number;
}

export interface ImportReport {
  saved: boolean;
  products: ImportCount;
  customers: ImportCount;
  suppliers: ImportCount;
  errors: { sheet: string; row: number; column: string; message: string }[];
}

const SHOWN = 100;

/** Products, customers and suppliers from the shop's Excel file: checked first, then saved all or nothing. */
@Component({
  selector: 'app-import-page',
  standalone: true,
  imports: [TranslocoPipe, ShopperButtonComponent],
  template: `
    <div class="space-y-6 p-1">
      <header class="max-w-prose">
        <h2 class="text-3xl font-bold text-shopper-text">{{ 'import.title' | transloco }}</h2>
        <p class="muted mt-1 text-sm">{{ 'import.hint' | transloco }}</p>
      </header>

      <app-shopper-button variant="outline" (btnClick)="template()">{{ 'import.template' | transloco }}</app-shopper-button>

      <label class="field max-w-md">
        <span class="field__label">{{ 'import.file' | transloco }}</span>
        <input type="file" accept=".xlsx" class="field__control" [disabled]="busy()" (change)="pick($event)" />
      </label>

      @if (error(); as err) {
        <div class="notice notice--error" role="alert">{{ err | transloco }}</div>
      }
      @if (busy()) {
        <p class="muted" role="status">{{ 'import.working' | transloco }}</p>
      }

      @if (report(); as r) {
        @if (r.saved) {
          <div class="notice" role="status">{{ 'import.saved' | transloco }}</div>
        }
        <ul class="divide-list max-w-md">
          @for (kind of kinds; track kind) {
            <li class="py-2">
              <span class="font-bold">{{ 'import.kinds.' + kind | transloco }}</span>
              <span class="block text-sm">
                {{ (r.saved ? 'import.added' : 'import.counts') | transloco: { new: r[kind].new, skipped: r[kind].skipped } }}
              </span>
            </li>
          }
        </ul>

        @if (r.errors.length) {
          <div class="notice notice--error" role="alert">
            {{ 'import.errors' | transloco: { count: r.errors.length } }}
          </div>
          <ul class="divide-list">
            @for (e of shown(); track $index) {
              <li class="break-words py-2 text-sm">
                <span class="font-bold">{{ e.sheet }} · {{ 'import.row' | transloco: { row: e.row } }} · {{ e.column }}</span>
                <span class="block">{{ e.message }}</span>
              </li>
            }
          </ul>
          @if (r.errors.length > shown().length) {
            <p class="muted text-sm">{{ 'import.more' | transloco: { count: r.errors.length - shown().length } }}</p>
          }
        }

        @if (ready()) {
          <app-shopper-button [loading]="busy()" [disabled]="busy()" (btnClick)="save()">
            {{ 'import.save' | transloco }}
          </app-shopper-button>
        }
      }
    </div>
  `,
})
export class ImportPageComponent {
  private readonly http = inject(HttpClient);
  private readonly base = `${environment.apiBaseUrl}/v1/tenant/import`;
  readonly kinds = ['products', 'customers', 'suppliers'] as const;

  private file: File | null = null;
  readonly busy = signal(false);
  readonly error = signal<string | null>(null);
  readonly report = signal<ImportReport | null>(null);
  readonly shown = computed(() => this.report()?.errors.slice(0, SHOWN) ?? []);
  /** Checked, nothing wrong, and there is something to add. */
  readonly ready = computed(() => {
    const r = this.report();
    return !!r && !r.saved && !r.errors.length && this.kinds.some((k) => r[k].new > 0);
  });

  template(): void {
    this.http.get(`${this.base}/template`, { responseType: 'blob' }).subscribe({
      next: (blob) => saveBlob(blob, 'shopper-import.xlsx'),
      error: () => this.error.set('import.templateFailed'),
    });
  }

  pick(event: Event): void {
    const input = event.target as HTMLInputElement;
    const file = input.files?.[0];
    // So that picking the same file again, after a correction, checks it again.
    input.value = '';
    if (!file) return;
    this.file = file;
    this.report.set(null);
    this.send(true);
  }

  save(): void {
    this.send(false);
  }

  private send(dryRun: boolean): void {
    if (!this.file) return;
    const body = new FormData();
    body.append('file', this.file);
    this.error.set(null);
    this.busy.set(true);
    this.http.post<ImportReport>(`${this.base}?dry_run=${dryRun}`, body).subscribe({
      next: (report) => {
        this.busy.set(false);
        this.report.set(report);
      },
      error: (e: HttpErrorResponse) => {
        this.busy.set(false);
        // A save that found a wrong row answers with the same report.
        const report = e.status === 422 && e.error?.detail?.errors ? (e.error.detail as ImportReport) : null;
        this.report.set(report);
        if (!report) this.error.set(e.status === 413 ? 'import.tooLarge' : 'import.failed');
      },
    });
  }
}
