import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { environment } from '../../../environments/environment';
import { AuthService } from '../../core/auth/auth.service';
import { OFFICE_ROLES } from '../../core/nav/nav-items';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { DayEndComponent } from './day-end.component';
import { CASH_LINES, Shift } from './shift.model';

@Component({
  selector: 'app-shifts-page',
  standalone: true,
  imports: [CommonModule, FormsModule, TranslocoModule, ShopperButtonComponent, DayEndComponent],
  template: `
    <div class="space-y-8">
      <div class="print:hidden">
        <h2 class="text-3xl font-black tracking-tighter text-shopper-text uppercase">{{ 'nav.shifts' | transloco }}</h2>
        <p class="text-shopper-muted font-medium">{{ 'shifts.subtitle' | transloco }}</p>
      </div>

      @if (error(); as message) {
        <div class="rounded-2xl border border-shopper-danger/40 px-4 py-3 text-sm font-semibold text-shopper-danger">{{ message }}</div>
      }

      @if (loaded()) {
        <section class="rounded-3xl bg-shopper-surface border border-shopper-border p-4 sm:p-6 space-y-4 print:hidden">
          @if (current(); as s) {
            <p class="text-sm text-shopper-muted">
              {{ 'shifts.openedAt' | transloco }} {{ s.opened_at | date: 'medium' }} · {{ s.branch_name }}
            </p>
            <dl class="max-w-sm space-y-1 text-sm">
              <div class="flex justify-between gap-4">
                <dt>{{ 'shifts.openingCash' | transloco }}</dt><dd>৳ {{ s.opening_cash | number: '1.2-2' }}</dd>
              </div>
              @for (line of cashLines; track line) {
                @if (+s.cash[line]) {
                  <div class="flex justify-between gap-4">
                    <dt>{{ 'shifts.cash.' + line | transloco }}</dt><dd>৳ {{ s.cash[line] | number: '1.2-2' }}</dd>
                  </div>
                }
              }
              <div class="flex justify-between gap-4 border-t border-shopper-border pt-1 font-black">
                <dt>{{ 'shifts.expected' | transloco }}</dt><dd>৳ {{ s.expected_cash | number: '1.2-2' }}</dd>
              </div>
            </dl>
            <form (ngSubmit)="close(s)" class="flex flex-wrap items-end gap-3">
              <label class="text-xs font-bold uppercase text-shopper-muted">
                {{ 'shifts.counted' | transloco }}
                <input [(ngModel)]="counted" name="counted" type="number" min="0" step="0.01" class="mt-1 block w-40 rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
              </label>
              <label class="text-xs font-bold uppercase text-shopper-muted">
                {{ 'shifts.note' | transloco }}
                <input [(ngModel)]="note" name="note" type="text" maxlength="500" class="mt-1 block w-64 max-w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
              </label>
              <app-shopper-button type="submit" variant="primary" [loading]="saving()">{{ 'shifts.close' | transloco }}</app-shopper-button>
              <app-shopper-button variant="outline" (btnClick)="load()">{{ 'products.refresh' | transloco }}</app-shopper-button>
            </form>
          } @else {
            <p class="text-sm text-shopper-muted">{{ 'shifts.none' | transloco }}</p>
            <form (ngSubmit)="open()" class="flex flex-wrap items-end gap-3">
              <label class="text-xs font-bold uppercase text-shopper-muted">
                {{ 'shifts.openingCash' | transloco }}
                <input [(ngModel)]="opening" name="opening" type="number" min="0" step="0.01" class="mt-1 block w-40 rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
              </label>
              <app-shopper-button type="submit" variant="primary" [loading]="saving()">{{ 'shifts.open' | transloco }}</app-shopper-button>
            </form>
          }
        </section>
      }

      <section class="print:hidden">
        <h3 class="mb-2 text-sm font-bold uppercase tracking-tighter">{{ 'shifts.history' | transloco }}</h3>
        <div class="overflow-x-auto rounded-3xl border border-shopper-border bg-shopper-surface/50">
          <table class="w-full whitespace-nowrap text-sm">
            <thead>
              <tr class="text-left text-xs uppercase text-shopper-muted">
                @for (key of columns; track key) {
                  <th class="px-3 py-2">{{ 'shifts.' + key | transloco }}</th>
                }
              </tr>
            </thead>
            <tbody>
              @for (s of shifts(); track s.id) {
                <tr class="border-t border-shopper-border">
                  <td class="px-3 py-2">{{ s.staff_name }}</td>
                  <td class="px-3 py-2">{{ s.opened_at | date: 'short' }}</td>
                  <td class="px-3 py-2">{{ s.closed_at ? (s.closed_at | date: 'short') : ('shifts.stillOpen' | transloco) }}</td>
                  <td class="px-3 py-2 text-right">{{ s.late_expected_cash ?? s.expected_cash | number: '1.2-2' }}</td>
                  <td class="px-3 py-2 text-right">{{ s.counted_cash | number: '1.2-2' }}</td>
                  <td class="px-3 py-2 text-right" [class.text-shopper-danger]="+(s.late_difference ?? s.difference ?? 0) < 0">
                    {{ s.late_difference ?? s.difference | number: '1.2-2' }}
                    @if (s.changed_after_close) {
                      <span class="block text-xs text-shopper-muted">
                        {{ 'shifts.changed' | transloco }} {{ s.difference | number: '1.2-2' }}
                      </span>
                    }
                  </td>
                </tr>
              } @empty {
                <tr><td class="px-3 py-4 text-shopper-muted" colspan="6">{{ 'shifts.empty' | transloco }}</td></tr>
              }
            </tbody>
          </table>
        </div>
      </section>

      @if (office()) {
        <app-day-end class="mt-6 block" />
      }
    </div>
  `,
})
export class ShiftsPageComponent implements OnInit {
  private http = inject(HttpClient);
  private auth = inject(AuthService);
  private transloco = inject(TranslocoService);
  private url = `${environment.apiBaseUrl}/v1/tenant/shifts`;

  readonly cashLines = CASH_LINES;
  readonly columns = ['cashier', 'openedAt', 'closedAt', 'expected', 'counted', 'difference'];
  readonly office = computed(() => (OFFICE_ROLES as string[]).includes(this.auth.role() ?? ''));
  readonly current = signal<Shift | null>(null);
  readonly shifts = signal<Shift[]>([]);
  readonly loaded = signal(false);
  readonly saving = signal(false);
  readonly error = signal<string | null>(null);
  opening: number | null = null;
  counted: number | null = null;
  note = '';

  ngOnInit(): void {
    this.load();
  }

  load(): void {
    this.http.get<{ shift: Shift | null }>(`${this.url}/current`).subscribe({
      next: (res) => {
        this.current.set(res?.shift ?? null);
        this.loaded.set(true);
      },
      error: (e: HttpErrorResponse) => this.fail(e),
    });
    this.http.get<{ items: Shift[] }>(this.url).subscribe({
      next: (res) => this.shifts.set(res?.items ?? []),
      error: (e: HttpErrorResponse) => this.fail(e),
    });
  }

  open(): void {
    this.send(this.url, { opening_cash: this.opening ?? 0 });
  }

  close(shift: Shift): void {
    if (this.counted === null || this.counted < 0) {
      this.error.set(this.transloco.translate('shifts.countFirst'));
      return;
    }
    this.send(`${this.url}/${shift.id}/close`, { counted_cash: this.counted, note: this.note.trim() || null });
  }

  private send(url: string, body: object): void {
    if (this.saving()) return;
    this.saving.set(true);
    this.error.set(null);
    this.http.post(url, body).subscribe({
      next: () => {
        this.saving.set(false);
        this.opening = this.counted = null;
        this.note = '';
        this.load();
      },
      error: (e: HttpErrorResponse) => {
        this.saving.set(false);
        this.fail(e);
      },
    });
  }

  private fail(e: HttpErrorResponse): void {
    const detail = e.error?.detail;
    this.error.set(typeof detail === 'string' ? detail : this.transloco.translate('shifts.failed'));
  }
}
