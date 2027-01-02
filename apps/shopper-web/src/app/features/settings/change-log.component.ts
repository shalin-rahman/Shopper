import { HttpClient, HttpParams } from '@angular/common/http';
import { environment } from '../../../environments/environment';
import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslocoPipe, TranslocoService } from '@ngneat/transloco';
import { Subscription } from 'rxjs';

import { LocaleService } from '../../core/i18n/locale.service';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';

export const CHANGE_PAGE = 25;
const KINDS = ['price', 'stock', 'payment', 'cancelled', 'staff', 'party', 'settings'] as const;

interface Change {
  field: string;
  old: string | null;
  new: string | null;
}
interface Entry {
  id: string;
  changed_at: string;
  actor_type: 'staff' | 'system' | 'not_recorded' | 'other';
  actor_name: string | null;
  table: string;
  action: 'INSERT' | 'UPDATE' | 'DELETE';
  subject: string | null;
  changes: Change[];
}

const ACTIONS = { INSERT: 'added', UPDATE: 'changed', DELETE: 'removed' } as const;
const ACTORS = { system: 'system', not_recorded: 'notRecorded', other: 'platform' } as const;

@Component({
  selector: 'app-change-log',
  standalone: true,
  imports: [FormsModule, TranslocoPipe, ShopperButtonComponent],
  template: `
    <div class="space-y-6 p-1">
      <div>
        <h2 class="text-3xl font-bold tracking-tight text-shopper-text">{{ 'changeLog.title' | transloco }}</h2>
        <p class="muted mt-1">{{ 'changeLog.hint' | transloco }}</p>
      </div>

      <form (ngSubmit)="search()" class="form-card form-row">
        <label class="field">
          <span class="field__label">{{ 'changeLog.who' | transloco }}</span>
          <select name="staff_id" [(ngModel)]="filter.staff_id" class="field__control">
            <option value="">{{ 'changeLog.everyone' | transloco }}</option>
            @for (person of staff(); track person.id) {
              <option [value]="person.id">{{ person.full_name || person.username }}</option>
            }
          </select>
        </label>
        <label class="field">
          <span class="field__label">{{ 'changeLog.kind' | transloco }}</span>
          <select name="kind" [(ngModel)]="filter.kind" class="field__control">
            <option value="">{{ 'changeLog.all' | transloco }}</option>
            @for (kind of kinds; track kind) {
              <option [value]="kind">{{ 'changeLog.kinds.' + kind | transloco }}</option>
            }
          </select>
        </label>
        <label class="field">
          <span class="field__label">{{ 'changeLog.search' | transloco }}</span>
          <input name="q" maxlength="100" [(ngModel)]="filter.q" class="field__control" />
        </label>
        <label class="field">
          <span class="field__label">{{ 'reports.startDate' | transloco }}</span>
          <input type="date" name="date_from" [(ngModel)]="filter.date_from" class="field__control field__control--figures" />
        </label>
        <label class="field">
          <span class="field__label">{{ 'reports.endDate' | transloco }}</span>
          <input type="date" name="date_to" [(ngModel)]="filter.date_to" class="field__control field__control--figures" />
        </label>
        <label class="flex items-center gap-2 text-sm text-shopper-text">
          <input type="checkbox" name="sales" [(ngModel)]="filter.sales" />
          {{ 'changeLog.sales' | transloco }}
        </label>
        <app-shopper-button type="submit" variant="secondary">{{ 'changeLog.apply' | transloco }}</app-shopper-button>
      </form>

      @if (failed()) {
        <p class="notice" role="alert">{{ 'changeLog.failed' | transloco }}</p>
      } @else if (loaded() && !items().length) {
        <p class="muted">{{ 'changeLog.empty' | transloco }}</p>
      }

      @if (items().length) {
        <p class="muted">{{ 'changeLog.count' | transloco: { count: total() } }}</p>
        <ul class="divide-list rounded-2xl border border-shopper-border bg-shopper-bg">
          @for (item of items(); track item.id) {
            <li class="space-y-1 break-words p-4 text-sm text-shopper-text">
              <p class="muted">{{ when(item) }} · {{ who(item) }}</p>
              <p class="font-semibold">
                {{ 'changeLog.table.' + item.table | transloco }} {{ 'changeLog.' + actions[item.action] | transloco }}
                @if (item.subject) {
                  · {{ item.subject }}
                }
              </p>
              @for (change of item.changes; track change.field) {
                <p>
                  <span class="text-shopper-muted">{{ 'changeLog.field.' + change.field | transloco }}:</span>
                  @if (item.action === 'UPDATE' && !noOld.has(change.field)) {
                    {{ show(change.old) }} →
                  }
                  {{ show(item.action === 'DELETE' ? change.old : change.new) }}
                </p>
              }
            </li>
          }
        </ul>
        <div class="flex justify-between gap-4">
          <app-shopper-button variant="secondary" [disabled]="page() === 0" (btnClick)="go(page() - 1)">
            {{ 'changeLog.prev' | transloco }}
          </app-shopper-button>
          <app-shopper-button variant="secondary" [disabled]="(page() + 1) * size >= total()" (btnClick)="go(page() + 1)">
            {{ 'changeLog.next' | transloco }}
          </app-shopper-button>
        </div>
      }
    </div>
  `,
})
export class ChangeLogComponent implements OnInit {
  private http = inject(HttpClient);
  private locale = inject(LocaleService);
  private transloco = inject(TranslocoService);

  readonly kinds = KINDS;
  readonly actions = ACTIONS;
  readonly size = CHANGE_PAGE;
  private reading?: Subscription;

  staff = signal<{ id: string; full_name?: string; username: string }[]>([]);
  items = signal<Entry[]>([]);
  total = signal(0);
  page = signal(0);
  loaded = signal(false);
  failed = signal(false);

  filter = { staff_id: '', kind: '', q: '', date_from: '', date_to: '', sales: false };
  private asked = { ...this.filter };

  ngOnInit(): void {
    this.http.get<{ id: string; full_name?: string; username: string }[]>(`${environment.apiBaseUrl}/v1/tenant/staff`).subscribe({
      next: (rows) => this.staff.set(rows),
      error: () => this.staff.set([]),
    });
    this.go(0);
  }

  search(): void {
    this.asked = { ...this.filter, q: this.filter.q.trim() };
    this.go(0);
  }

  go(page: number): void {
    let params = new HttpParams().set('offset', page * CHANGE_PAGE).set('limit', CHANGE_PAGE);
    for (const [key, value] of Object.entries(this.asked)) {
      if (value) params = params.set(key, value);
    }
    this.failed.set(false);
    this.reading?.unsubscribe();
    this.reading = this.http.get<{ total: number; items: Entry[] }>(`${environment.apiBaseUrl}/v1/tenant/audit`, { params }).subscribe({
      next: (res) => {
        this.page.set(page);
        this.total.set(res.total);
        this.items.set(res.items);
        this.loaded.set(true);
      },
      error: () => {
        this.items.set([]);
        this.failed.set(true);
      },
    });
  }

  when(item: Entry): string {
    return this.locale.formatDate(new Date(item.changed_at), 'short');
  }

  who(item: Entry): string {
    if (item.actor_type === 'staff') return item.actor_name ?? '';
    return this.transloco.translate('changeLog.' + ACTORS[item.actor_type]);
  }

  /** Fields that say what happened, not what a value was. */
  readonly noOld = new Set(['secrets_changed', 'data_downloaded']);

  /** A stored value in plain words. */
  show(value: string | null): string {
    if (value === null || value === '') return '—';
    if (/^-?\d+\.\d+$/.test(value)) return value.replace(/\.?0+$/, '');
    if (/^\d{4}-\d\d-\d\d[T ]\d\d:/.test(value)) return this.locale.formatDate(new Date(value), 'short');
    if (/^[[{]/.test(value)) {
      try {
        return this.plain(JSON.parse(value));
      } catch {
        return value;
      }
    }
    const key = 'changeLog.value.' + value;
    const word = /^[a-z]+(_[a-z]+)*$/.test(value) ? this.transloco.translate(key) : key;
    return word === key ? value : word;
  }

  private plain(value: unknown): string {
    if (value === null || typeof value !== 'object') return this.show(value === null ? null : String(value));
    if (Array.isArray(value)) return value.map((v) => this.plain(v)).join('; ') || '—';
    return Object.entries(value).map(([k, v]) => `${k}: ${this.plain(v)}`).join(', ') || '—';
  }
}
