import { CommonModule } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { Observable, concat, last, tap } from 'rxjs';

import { environment } from '../../../environments/environment';
import { AuthService } from '../../core/auth/auth.service';
import { isManager } from '../../core/nav/nav-items';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';

export interface CountLine {
  product_id: string;
  sku: string;
  name_en: string;
  name_bn: string | null;
  unit: string | null;
  snapshot_qty: string;
  counted_qty: string | null;
  moved_qty: string | null;
  difference: string | null;
}

export interface StockCount {
  id: string;
  status: 'open' | 'approved' | 'cancelled';
  note: string | null;
  created_at: string;
  closed_at: string | null;
  lines?: CountLine[];
}

/** The API takes at most this many lines at once. */
const CHUNK = 500;

@Component({
  selector: 'app-stock-count-page',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink, TranslocoModule, ShopperButtonComponent],
  template: `
    <div class="space-y-6">
      <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 class="text-3xl font-black tracking-tighter text-shopper-text uppercase">{{ 'stockCount.title' | transloco }}</h2>
          <p class="text-shopper-muted font-medium">{{ 'stockCount.subtitle' | transloco }}</p>
        </div>
        <a routerLink="/inventory" class="font-bold underline">{{ 'nav.inventory' | transloco }}</a>
      </div>

      @if (notice(); as n) {
        <p class="notice" [class.notice--error]="n.error" role="status">{{ n.text }}</p>
      }

      @if (count(); as c) {
        <p class="break-words text-sm text-shopper-muted">
          {{ 'stockCount.status.' + c.status | transloco }} · {{ c.created_at | date: 'medium' }}
          @if (c.note) { · {{ c.note }} }
        </p>
        <div class="flex flex-wrap items-end gap-3">
          <label class="field">
            <span class="field__label">{{ 'stockCount.find' | transloco }}</span>
            <input class="field__control" name="find" [ngModel]="find()" (ngModelChange)="find.set($event)" />
          </label>
          @if (c.status === 'open') {
            <app-shopper-button variant="secondary" [loading]="saving()" (btnClick)="save()">{{ 'stockCount.save' | transloco }}</app-shopper-button>
            @if (canApprove()) {
              <app-shopper-button variant="primary" [loading]="saving()" (btnClick)="approve()">{{ 'stockCount.approve' | transloco }}</app-shopper-button>
              <app-shopper-button variant="outline" [disabled]="saving()" (btnClick)="cancel()">{{ 'stockCount.cancel' | transloco }}</app-shopper-button>
            }
          } @else {
            <app-shopper-button variant="outline" (btnClick)="close()">{{ 'stockCount.back' | transloco }}</app-shopper-button>
          }
        </div>

        <ul class="divide-y divide-shopper-border rounded-2xl border border-shopper-border">
          @for (l of shown(); track l.product_id) {
            <li class="flex flex-wrap items-center justify-between gap-3 p-3">
              <div class="min-w-0">
                <p class="font-bold break-words">{{ name(l) }}</p>
                <p class="break-words text-xs text-shopper-muted">
                  {{ l.sku }} · {{ 'stockCount.atStart' | transloco }}: {{ +l.snapshot_qty }} {{ l.unit }}
                  @if (l.moved_qty !== null && +l.moved_qty !== 0) { · {{ 'stockCount.moved' | transloco }}: {{ +l.moved_qty }} }
                </p>
              </div>
              <div class="flex items-center gap-3">
                @if (l.difference !== null && +l.difference !== 0) {
                  <span class="text-sm font-bold" [class.text-shopper-danger]="+l.difference < 0" [class.text-shopper-success]="+l.difference > 0">
                    {{ +l.difference > 0 ? '+' : '' }}{{ +l.difference }}
                  </span>
                }
                <input
                  class="field__control max-w-[7rem]"
                  type="number"
                  min="0"
                  step="any"
                  [name]="'qty-' + l.product_id"
                  [attr.aria-label]="('stockCount.counted' | transloco) + ' ' + name(l)"
                  [disabled]="c.status !== 'open'"
                  [ngModel]="value(l)"
                  (ngModelChange)="enter(l, $event)"
                />
              </div>
            </li>
          } @empty {
            <li class="p-3 text-shopper-muted">{{ 'stockCount.noProducts' | transloco }}</li>
          }
        </ul>
      } @else if (loaded()) {
        <form class="form-row" (ngSubmit)="start()">
          <label class="field">
            <span class="field__label">{{ 'inventory.notes' | transloco }}</span>
            <input class="field__control" name="note" maxlength="200" [(ngModel)]="note" />
          </label>
          <app-shopper-button type="submit" variant="primary" [loading]="saving()">{{ 'stockCount.start' | transloco }}</app-shopper-button>
        </form>
        <ul class="space-y-2">
          @for (c of past(); track c.id) {
            <li>
              <button type="button" class="underline" (click)="open(c.id)">
                {{ c.created_at | date: 'medium' }} · {{ 'stockCount.status.' + c.status | transloco }}
              </button>
            </li>
          }
        </ul>
      }
    </div>
  `,
})
export class StockCountPageComponent implements OnInit {
  private readonly http = inject(HttpClient);
  private readonly i18n = inject(TranslocoService);
  private readonly auth = inject(AuthService);
  private readonly url = `${environment.apiBaseUrl}/v1/tenant/inventory/counts`;

  /** An accountant counts; a manager writes the differences to the stock. */
  readonly canApprove = computed(() => isManager(this.auth.role()));

  readonly count = signal<StockCount | null>(null);
  readonly past = signal<StockCount[]>([]);
  readonly loaded = signal(false);
  readonly saving = signal(false);
  readonly notice = signal<{ text: string; error: boolean } | null>(null);
  readonly find = signal('');
  readonly shown = computed(() => {
    const q = this.find().trim().toLowerCase();
    const lines = this.count()?.lines ?? [];
    return q ? lines.filter((l) => `${l.sku} ${l.name_en} ${l.name_bn ?? ''}`.toLowerCase().includes(q)) : lines;
  });

  note = '';
  /** Typed and not yet saved, by product. Null takes a line back to "not counted". */
  private entered = new Map<string, number | null>();

  ngOnInit(): void {
    this.load();
  }

  name(line: CountLine): string {
    return (this.i18n.getActiveLang() === 'bn' && line.name_bn) || line.name_en;
  }

  value(line: CountLine): number | null {
    const typed = this.entered.get(line.product_id);
    if (typed !== undefined) return typed;
    return line.counted_qty === null ? null : Number(line.counted_qty);
  }

  enter(line: CountLine, qty: number | null): void {
    this.entered.set(line.product_id, qty);
  }

  start(): void {
    this.run(this.http.post<StockCount>(this.url, { note: this.note.trim() || null }), (c) => this.show(c));
  }

  open(id: string): void {
    this.run(this.http.get<StockCount>(`${this.url}/${id}`), (c) => this.show(c));
  }

  close(): void {
    this.count.set(null);
    this.load();
  }

  save(): void {
    if (!this.entered.size) return;
    this.run(this.send(), (c) => {
      this.show(c);
      this.say('stockCount.saved');
    });
  }

  /** What is typed is saved first, so it is approved too. */
  approve(): void {
    const id = this.count()!.id;
    if (!confirm(this.i18n.translate('stockCount.confirmApprove'))) return;
    const approve = this.http.post<StockCount>(`${this.url}/${id}/approve`, {});
    this.run(this.entered.size ? concat(this.send(), approve).pipe(last()) : approve, (c) => {
      this.show(c);
      this.say('stockCount.approved');
    });
  }

  cancel(): void {
    if (!confirm(this.i18n.translate('stockCount.confirmCancel'))) return;
    this.run(this.http.post(`${this.url}/${this.count()!.id}/cancel`, {}), () => this.close());
  }

  private send(): Observable<StockCount> {
    const sent = new Map(this.entered);
    const lines = [...sent].map(([product_id, counted_qty]) => ({ product_id, counted_qty }));
    const url = `${this.url}/${this.count()!.id}/lines`;
    const parts = [];
    for (let i = 0; i < lines.length; i += CHUNK) {
      parts.push(this.http.put<StockCount>(url, { lines: lines.slice(i, i + CHUNK) }));
    }
    // Only what was sent, and not typed over since, stops being unsaved.
    return concat(...parts).pipe(
      last(),
      tap(() => sent.forEach((qty, id) => this.entered.get(id) === qty && this.entered.delete(id))),
    );
  }

  private load(): void {
    this.http.get<StockCount[]>(this.url).subscribe({
      next: (rows) => {
        const list = Array.isArray(rows) ? rows : [];
        this.past.set(list);
        this.loaded.set(true);
        const running = list.find((c) => c.status === 'open');
        if (running) this.open(running.id);
      },
      error: (err) => this.fail(err),
    });
  }

  private show(count: StockCount): void {
    if (count.id !== this.count()?.id || count.status !== 'open') this.entered.clear();
    this.count.set(count);
  }

  private run<T>(request: Observable<T>, done: (value: T) => void): void {
    this.notice.set(null);
    this.saving.set(true);
    request.subscribe({
      next: (value) => {
        this.saving.set(false);
        done(value);
      },
      error: (err) => this.fail(err),
    });
  }

  private say(key: string): void {
    this.notice.set({ text: this.i18n.translate(key), error: false });
  }

  private fail(err: unknown): void {
    this.saving.set(false);
    const detail = err instanceof HttpErrorResponse ? err.error?.detail : null;
    this.notice.set({ text: typeof detail === 'string' ? detail : this.i18n.translate('stockCount.failed'), error: true });
  }
}
