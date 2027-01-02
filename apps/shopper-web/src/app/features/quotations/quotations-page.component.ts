import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { Subscription } from 'rxjs';

import { LocaleService } from '../../core/i18n/locale.service';
import { environment } from '../../../environments/environment';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { apiError } from '../invoices/invoice.service';

export interface QuotationLine {
  description: string | null;
  name_en: string | null;
  name_bn: string | null;
  qty: string;
  pack_qty: string | null;
  pack_name_en: string | null;
  pack_name_bn: string | null;
  price: string;
}

export interface Quotation {
  id: string;
  quotation_no: string;
  customer_name_en: string | null;
  customer_name_bn: string | null;
  customer_phone: string | null;
  lines: QuotationLine[];
  total_amount: string;
  valid_until: string;
  expired: boolean;
  invoice_no: string | null;
  invoice_status: string | null;
  created_at: string;
}

@Component({
  selector: 'app-quotations-page',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink, TranslocoModule, ShopperButtonComponent],
  template: `
    <div class="space-y-6">
      <div>
        <h2 class="text-3xl font-black tracking-tighter text-shopper-text uppercase">{{ 'nav.quotations' | transloco }}</h2>
        <p class="text-shopper-muted font-medium">{{ 'quotations.subtitle' | transloco }}</p>
        <p class="muted mt-1 text-sm">{{ 'quotations.howTo' | transloco }} <a routerLink="/invoices" class="underline">{{ 'nav.invoices' | transloco }}</a></p>
      </div>

      <div class="flex flex-wrap items-end gap-3">
        <label class="field">
          <span class="field__label">{{ 'quotations.show' | transloco }}</span>
          <select name="filter" [(ngModel)]="filter" (ngModelChange)="load()" class="field__control">
            @for (s of ['', 'open', 'expired', 'invoiced']; track s) {
              <option [value]="s">{{ 'quotations.status.' + (s || 'all') | transloco }}</option>
            }
          </select>
        </label>
        <app-shopper-button variant="outline" (btnClick)="load()">{{ 'products.refresh' | transloco }}</app-shopper-button>
      </div>

      @if (error(); as message) {
        <p role="alert" class="rounded-2xl border border-shopper-danger/40 px-4 py-3 text-sm font-semibold text-shopper-danger">{{ message }}</p>
      }
      @if (made(); as no) {
        <p role="status" class="rounded-2xl border border-shopper-success/40 px-4 py-3 text-sm font-semibold text-shopper-success">
          {{ 'quotations.made' | transloco: { no } }} <a routerLink="/invoices" class="underline">{{ 'nav.invoices' | transloco }}</a>
        </p>
      }

      <ul class="space-y-3">
        @for (q of quotations(); track q.id) {
          <li class="space-y-3 rounded-3xl border border-shopper-border bg-shopper-surface p-4 sm:p-5 text-sm">
            <div class="flex flex-wrap justify-between gap-2">
              <p class="min-w-0 break-words text-base font-black">
                {{ name(q.customer_name_en, q.customer_name_bn) || ('quotations.walkIn' | transloco) }}
                @if (q.customer_phone) { · <a [href]="'tel:' + q.customer_phone" class="underline">{{ q.customer_phone }}</a> }
              </p>
              <p class="muted">{{ q.quotation_no }} · {{ day(q.created_at) }}</p>
            </div>
            <ul>
              @for (line of q.lines; track $index) {
                <li class="flex justify-between gap-3">
                  <span class="min-w-0 break-words">{{ name(line.name_en, line.name_bn) || line.description }}</span>
                  <span class="text-right">{{ qty(line.pack_qty ?? line.qty) }} {{ name(line.pack_name_en, line.pack_name_bn) }} × ৳ {{ money(line.price) }}</span>
                </li>
              }
            </ul>
            <p class="font-black">{{ 'formTotals.total' | transloco }}: ৳ {{ money(q.total_amount) }}</p>
            @if (invoiced(q)) {
              <p>{{ 'quotations.status.invoiced' | transloco }}: <a routerLink="/invoices" class="underline">{{ q.invoice_no }}</a></p>
            } @else {
              <p [class.text-shopper-danger]="q.expired">
                {{ 'quotations.validUntil' | transloco }}: {{ day(q.valid_until) }}
                @if (q.expired) { · {{ 'quotations.status.expired' | transloco }} }
              </p>
            }
            <div class="flex flex-wrap items-center gap-2">
              @if (!invoiced(q)) {
                <app-shopper-button [loading]="busy().has(q.id)" (btnClick)="makeInvoice(q)">{{ 'quotations.makeInvoice' | transloco }}</app-shopper-button>
              }
              <app-shopper-button variant="outline" (btnClick)="pdf(q)">PDF</app-shopper-button>
            </div>
          </li>
        } @empty {
          @if (loaded()) { <li class="muted">{{ 'common.noResults' | transloco }}</li> }
        }
      </ul>
    </div>
  `,
})
export class QuotationsPageComponent implements OnInit {
  private readonly http = inject(HttpClient);
  private readonly i18n = inject(TranslocoService);
  private readonly locale = inject(LocaleService);
  private readonly base = `${environment.apiBaseUrl}/v1/tenant/quotations`;

  readonly quotations = signal<Quotation[]>([]);
  readonly loaded = signal(false);
  readonly error = signal<string | null>(null);
  /** The number of the draft invoice just made. */
  readonly made = signal<string | null>(null);
  readonly busy = signal<ReadonlySet<string>>(new Set());
  private reading?: Subscription;
  filter: '' | 'open' | 'expired' | 'invoiced' = '';

  money(value: string): string {
    return this.locale.formatDecimal(Number(value));
  }

  qty(value: string): string {
    const decimals = String(Number(value)).split('.')[1]?.length ?? 0;
    return this.locale.formatDecimal(Number(value), decimals);
  }

  day(value: string): string {
    return this.locale.formatDate(new Date(value));
  }

  name(en: string | null, bn: string | null): string {
    return (this.i18n.getActiveLang() === 'bn' ? bn || en : en || bn) ?? '';
  }

  ngOnInit(): void {
    this.load();
  }

  load(): void {
    this.error.set(null);
    this.made.set(null);
    this.fetch();
  }

  /** A cancelled invoice leaves the quotation free for another one. */
  invoiced(q: Quotation): boolean {
    return !!q.invoice_no && q.invoice_status !== 'cancelled';
  }

  makeInvoice(q: Quotation, acceptExpired = false): void {
    if (this.busy().has(q.id)) return;
    if (q.expired && !acceptExpired) {
      if (!confirm(this.i18n.translate('quotations.confirmExpired', { no: q.quotation_no }))) return;
      acceptExpired = true;
    }
    this.error.set(null);
    this.made.set(null);
    this.setBusy(q.id, true);
    this.http.post<Quotation>(`${this.base}/${q.id}/invoice`, { accept_expired: acceptExpired }).subscribe({
      next: (done) => {
        this.setBusy(q.id, false);
        this.made.set(done.invoice_no);
        this.fetch();
      },
      error: (e: unknown) => {
        this.setBusy(q.id, false);
        this.fail(e);
        // It may have expired, or been made into an invoice, since the list was read.
        this.fetch();
      },
    });
  }

  pdf(q: Quotation): void {
    const url = `${this.base}/${q.id}/pdf?lang=${this.i18n.getActiveLang()}`;
    this.http.get(url, { responseType: 'blob' }).subscribe({
      next: (blob) => {
        const href = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = href;
        a.download = `quotation_${q.quotation_no}.pdf`;
        a.click();
        URL.revokeObjectURL(href);
      },
      error: (e: unknown) => this.fail(e),
    });
  }

  private fetch(): void {
    this.reading?.unsubscribe();
    this.reading = this.http.get<Quotation[]>(this.base + (this.filter ? `?status=${this.filter}` : '')).subscribe({
      next: (rows) => {
        this.quotations.set(rows);
        this.loaded.set(true);
      },
      error: (e: unknown) => this.fail(e),
    });
  }

  private fail(e: unknown): void {
    this.error.set(apiError(e) ?? this.i18n.translate('common.loadFailed'));
  }

  private setBusy(id: string, on: boolean): void {
    const next = new Set(this.busy());
    if (on) next.add(id);
    else next.delete(id);
    this.busy.set(next);
  }
}
