import { HttpClient } from '@angular/common/http';
import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { Observable, Subscription } from 'rxjs';

import { AuthService } from '../../core/auth/auth.service';
import { LocaleService } from '../../core/i18n/locale.service';
import { isManager } from '../../core/nav/nav-items';
import { shopToday } from '../../core/shop-date';
import { environment } from '../../../environments/environment';
import { SerialsInputComponent } from '../../shared/components/serials-input.component';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { apiError } from '../invoices/invoice.service';

interface Named {
  sku: string;
  name_en: string | null;
  name_bn: string | null;
}

export interface SerialRow extends Named {
  id: string;
  serial_no: string;
  status: 'in_stock' | 'sold' | 'gone';
  product_id: string;
  branch_name: string | null;
  invoice_no?: string | null;
  sold_at?: string | null;
  customer_name?: string | null;
  warranty_until?: string | null;
}

interface SerialEvent {
  kind: string;
  at: string;
  branch_name?: string | null;
  invoice_no?: string | null;
  customer_name?: string | null;
  po_no?: string | null;
  supplier_name?: string | null;
  note?: string | null;
}

interface MissingLine extends Named {
  line_id: string;
  invoice_no: string;
  sold_at: string;
  customer_name?: string | null;
  product_id: string;
  missing: number;
}

interface Unnumbered extends Named {
  product_id: string;
  branch_id: string;
  branch_name: string;
  missing: number;
}

interface Page<T> {
  items: T[];
  has_more: boolean;
}

/** Find an IMEI or serial number with its history, and write in the numbers that are missing (D55). */
@Component({
  selector: 'app-serials-page',
  standalone: true,
  imports: [FormsModule, TranslocoModule, SerialsInputComponent, ShopperButtonComponent],
  template: `
    <div class="space-y-6">
      <div>
        <h2 class="text-3xl font-black tracking-tighter text-shopper-text uppercase">{{ 'nav.serials' | transloco }}</h2>
        <p class="text-shopper-muted font-medium">{{ 'serials.subtitle' | transloco }}</p>
      </div>

      @if (error()) {
        <p role="alert" class="rounded-2xl border border-shopper-danger/40 px-4 py-3 text-sm font-semibold text-shopper-danger">{{ error() }}</p>
      }
      @if (notice()) {
        <p role="status" class="rounded-2xl border border-shopper-border px-4 py-3 text-sm font-semibold">{{ notice() }}</p>
      }

      <form class="flex flex-wrap items-end gap-3" role="search" (ngSubmit)="search()">
        <label class="field min-w-0 flex-1">
          <span class="field__label">{{ 'serials.find' | transloco }}</span>
          <input class="field__control font-mono" name="q" [(ngModel)]="q" maxlength="60" autocomplete="off" />
        </label>
        <app-shopper-button type="submit" variant="primary">{{ 'serials.search' | transloco }}</app-shopper-button>
      </form>

      <ul class="space-y-3">
        @for (row of rows(); track row.id) {
          <li class="serial space-y-2 rounded-2xl border border-shopper-border bg-shopper-surface p-4 text-sm">
            <div class="flex flex-wrap items-baseline justify-between gap-2">
              <span class="break-all font-mono text-base font-bold">{{ row.serial_no }}</span>
              <span class="font-semibold">{{ 'serials.status.' + row.status | transloco }}</span>
            </div>
            <p class="break-words">{{ name(row) }} <span class="text-shopper-muted">{{ row.sku }}</span></p>
            <p class="break-words text-shopper-muted">{{ where(row) }}</p>
            @if (row.warranty_until) {
              <p class="font-semibold">{{ (row.warranty_until < today ? 'serials.warrantyOver' : 'serials.warranty') | transloco: { date: day(row.warranty_until) } }}</p>
            }
            <div class="flex flex-wrap gap-4 font-bold">
              <button type="button" class="text-shopper-primary" [attr.aria-expanded]="openId() === row.id" (click)="toggle(row)">
                {{ (openId() === row.id ? 'serials.hide' : 'serials.history') | transloco }}
              </button>
              @if (manager()) {
                <button type="button" class="text-shopper-primary" (click)="start(row, 'rename')">{{ 'serials.rename' | transloco }}</button>
                @if (row.status === 'in_stock') {
                  <button type="button" class="text-shopper-danger" (click)="start(row, 'takeOff')">{{ 'serials.takeOff' | transloco }}</button>
                }
              }
            </div>
            @if (editing()?.id === row.id) {
              @if (editing()?.what === 'rename') {
                <form class="flex flex-wrap items-end gap-3" (ngSubmit)="rename(row)">
                  <label class="field min-w-0 flex-1">
                    <span class="field__label">{{ 'serials.newNo' | transloco }}</span>
                    <input class="field__control font-mono" name="newNo" [(ngModel)]="newNo" maxlength="60" required />
                  </label>
                  <app-shopper-button type="submit" variant="primary" [disabled]="saving() || !newNo.trim()">{{ 'serials.save' | transloco }}</app-shopper-button>
                  <app-shopper-button variant="ghost" (btnClick)="editing.set(null)">{{ 'serials.cancel' | transloco }}</app-shopper-button>
                </form>
              } @else {
                <p>{{ 'serials.takeOffSure' | transloco }}</p>
                <div class="flex flex-wrap gap-3">
                  <app-shopper-button variant="primary" [disabled]="saving()" (btnClick)="takeOff(row)">{{ 'serials.takeOffYes' | transloco }}</app-shopper-button>
                  <app-shopper-button variant="ghost" (btnClick)="editing.set(null)">{{ 'serials.cancel' | transloco }}</app-shopper-button>
                </div>
              }
            }
            @if (openId() === row.id) {
              <ol class="space-y-1 border-t border-shopper-border pt-2">
                @for (event of events(); track $index) {
                  <li class="break-words"><span class="font-semibold">{{ 'serials.event.' + event.kind | transloco }}</span> · {{ day(event.at) }}{{ details(event) }}</li>
                }
              </ol>
            }
          </li>
        } @empty {
          @if (loaded()) {
            <li class="text-sm text-shopper-muted">{{ 'serials.none' | transloco }}</li>
          }
        }
      </ul>
      @if (more()) {
        <app-shopper-button variant="outline" (btnClick)="load(page + 1)">{{ 'serials.more' | transloco }}</app-shopper-button>
      }

      @if (missing().items.length) {
        <section class="space-y-3">
          <h3 class="text-lg font-black">{{ 'serials.missing' | transloco }}</h3>
          <p class="text-sm text-shopper-muted">{{ 'serials.missingHint' | transloco }}</p>
          <ul class="space-y-3">
            @for (line of missing().items; track line.line_id) {
              <li class="missing space-y-2 rounded-2xl border border-shopper-border bg-shopper-surface p-4 text-sm">
                <p class="break-words font-semibold">{{ name(line) }} <span class="text-shopper-muted">{{ line.sku }}</span></p>
                <p class="break-words text-shopper-muted">{{ line.invoice_no }} · {{ day(line.sold_at) }}{{ line.customer_name ? ' · ' + line.customer_name : '' }}</p>
                <p>{{ 'serials.pieces' | transloco: { n: line.missing } }}</p>
                @if (manager()) {
                  @if (filling() === line.line_id) {
                    <app-serials-input [productId]="line.product_id" [qty]="line.missing" [fromStock]="true" [(value)]="numbers" />
                    <app-shopper-button variant="primary" [disabled]="saving() || !numbers.length" (btnClick)="fill(line)">{{ 'serials.register' | transloco }}</app-shopper-button>
                  } @else {
                    <button type="button" class="font-bold text-shopper-primary" (click)="open(line.line_id)">{{ 'serials.fill' | transloco }}</button>
                  }
                }
              </li>
            }
          </ul>
          @if (missing().has_more) {
            <app-shopper-button variant="outline" (btnClick)="loadMissing(missingPage + 1)">{{ 'serials.more' | transloco }}</app-shopper-button>
          }
        </section>
      }

      @if (unnumbered().items.length) {
        <section class="space-y-3">
          <h3 class="text-lg font-black">{{ 'serials.unnumbered' | transloco }}</h3>
          <p class="text-sm text-shopper-muted">{{ 'serials.unnumberedHint' | transloco }}</p>
          <ul class="space-y-3">
            @for (item of unnumbered().items; track item.product_id + item.branch_id) {
              <li class="unnumbered space-y-2 rounded-2xl border border-shopper-border bg-shopper-surface p-4 text-sm">
                <p class="break-words font-semibold">{{ name(item) }} <span class="text-shopper-muted">{{ item.sku }}</span></p>
                <p>{{ item.branch_name }} · {{ 'serials.pieces' | transloco: { n: item.missing } }}</p>
                @if (manager()) {
                  @if (filling() === item.product_id + item.branch_id) {
                    <app-serials-input [qty]="item.missing" [(value)]="numbers" />
                    <app-shopper-button variant="primary" [disabled]="saving() || !numbers.length" (btnClick)="register(item)">{{ 'serials.register' | transloco }}</app-shopper-button>
                  } @else {
                    <button type="button" class="font-bold text-shopper-primary" (click)="open(item.product_id + item.branch_id)">{{ 'serials.fill' | transloco }}</button>
                  }
                }
              </li>
            }
          </ul>
          @if (unnumbered().has_more) {
            <app-shopper-button variant="outline" (btnClick)="loadUnnumbered(unnumberedPage + 1)">{{ 'serials.more' | transloco }}</app-shopper-button>
          }
        </section>
      }
    </div>
  `,
})
export class SerialsPageComponent implements OnInit {
  private readonly http = inject(HttpClient);
  private readonly auth = inject(AuthService);
  private readonly locale = inject(LocaleService);
  private readonly transloco = inject(TranslocoService);
  private readonly base = `${environment.apiBaseUrl}/v1/tenant/serials`;

  readonly today = shopToday();
  readonly manager = computed(() => isManager(this.auth.role()));
  readonly rows = signal<SerialRow[]>([]);
  readonly more = signal(false);
  readonly loaded = signal(false);
  readonly missing = signal<Page<MissingLine>>({ items: [], has_more: false });
  readonly unnumbered = signal<Page<Unnumbered>>({ items: [], has_more: false });
  readonly openId = signal<string | null>(null);
  readonly events = signal<SerialEvent[]>([]);
  readonly editing = signal<{ id: string; what: 'rename' | 'takeOff' } | null>(null);
  /** The missing line or product whose numbers are being written. */
  readonly filling = signal<string | null>(null);
  readonly saving = signal(false);
  readonly error = signal<string | null>(null);
  readonly notice = signal<string | null>(null);

  q = '';
  page = 1;
  missingPage = 1;
  unnumberedPage = 1;
  newNo = '';
  numbers: string[] = [];
  /** What `rows` was searched with, so that "more" continues the same search. */
  private asked = '';
  private listing?: Subscription;
  private reading?: Subscription;

  ngOnInit() {
    this.refresh();
  }

  search() {
    this.notice.set(null);
    this.asked = this.q.trim();
    this.load(1);
  }

  load(page: number) {
    this.listing?.unsubscribe();
    this.error.set(null);
    this.listing = this.http.get<Page<SerialRow>>(this.base, { params: { ...(this.asked ? { q: this.asked } : {}), page } }).subscribe({
      next: (found) => {
        this.page = page;
        this.rows.set(page === 1 ? found.items : [...this.rows(), ...found.items]);
        this.more.set(found.has_more);
        this.loaded.set(true);
        if (page === 1) {
          this.openId.set(null);
          this.editing.set(null);
        }
      },
      error: (e) => this.fail(e),
    });
  }

  loadMissing(page: number) {
    this.http.get<Page<MissingLine>>(`${this.base}/missing`, { params: { page } }).subscribe({
      next: (found) => {
        this.missingPage = page;
        this.missing.set({ ...found, items: page === 1 ? found.items : [...this.missing().items, ...found.items] });
      },
      error: (e) => this.fail(e),
    });
  }

  loadUnnumbered(page: number) {
    this.http.get<Page<Unnumbered>>(`${this.base}/unnumbered`, { params: { page } }).subscribe({
      next: (found) => {
        this.unnumberedPage = page;
        this.unnumbered.set({ ...found, items: page === 1 ? found.items : [...this.unnumbered().items, ...found.items] });
      },
      error: (e) => this.fail(e),
    });
  }

  toggle(row: SerialRow) {
    this.reading?.unsubscribe();
    this.events.set([]);
    if (this.openId() === row.id) {
      this.openId.set(null);
      return;
    }
    this.openId.set(row.id);
    this.reading = this.http.get<{ events: SerialEvent[] }>(`${this.base}/${row.id}`).subscribe({
      next: (found) => this.events.set(found.events),
      error: (e) => this.fail(e),
    });
  }

  start(row: SerialRow, what: 'rename' | 'takeOff') {
    this.newNo = row.serial_no;
    this.editing.set({ id: row.id, what });
  }

  open(key: string) {
    this.numbers = [];
    this.filling.set(key);
  }

  rename(row: SerialRow) {
    this.save(this.http.patch(`${this.base}/${row.id}`, { serial_no: this.newNo.trim() }));
  }

  takeOff(row: SerialRow) {
    this.save(this.http.post(`${this.base}/${row.id}/take-off`, {}));
  }

  fill(line: MissingLine) {
    this.save(this.http.post(`${this.base}/lines/${line.line_id}`, { serials: this.numbers }));
  }

  register(item: Unnumbered) {
    this.save(this.http.post(`${this.base}/register`, { product_id: item.product_id, serials: this.numbers }, { headers: { 'X-Shopper-Branch': item.branch_id } }));
  }

  name(row: Named): string {
    const [first, second] = this.locale.activeLang() === 'bn' ? [row.name_bn, row.name_en] : [row.name_en, row.name_bn];
    return first || second || row.sku;
  }

  where(row: SerialRow): string {
    const sold = row.status === 'sold' ? [row.invoice_no, row.sold_at ? this.day(row.sold_at) : null, row.customer_name] : [];
    return [row.branch_name, ...sold].filter(Boolean).join(' · ');
  }

  details(event: SerialEvent): string {
    return [event.branch_name, event.po_no, event.supplier_name, event.invoice_no, event.customer_name, event.note]
      .filter(Boolean)
      .map((text) => ` · ${text}`)
      .join('');
  }

  day(value: string): string {
    return this.locale.formatDate(new Date(value));
  }

  private refresh() {
    this.load(1);
    this.loadMissing(1);
    this.loadUnnumbered(1);
  }

  private save(request: Observable<unknown>) {
    if (this.saving()) return;
    this.saving.set(true);
    this.error.set(null);
    this.notice.set(null);
    request.subscribe({
      next: () => {
        this.saving.set(false);
        this.editing.set(null);
        this.filling.set(null);
        this.notice.set(this.transloco.translate('serials.saved'));
        this.refresh();
      },
      error: (e) => {
        this.saving.set(false);
        this.fail(e);
      },
    });
  }

  private fail(e: unknown) {
    this.error.set(apiError(e) ?? this.transloco.translate('serials.failed'));
  }
}
