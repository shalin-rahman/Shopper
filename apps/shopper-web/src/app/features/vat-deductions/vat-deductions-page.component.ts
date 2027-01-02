import { HttpClient } from '@angular/common/http';
import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { Subscription, map } from 'rxjs';

import { LocaleService } from '../../core/i18n/locale.service';
import { shopToday } from '../../core/shop-date';
import { TenantSettingsService } from '../../core/tenant/tenant-settings.service';
import { environment } from '../../../environments/environment';
import { DateRange, DateRangeComponent, quickRange } from '../../shared/components/date-range.component';
import { EntryActionsComponent } from '../../shared/components/entry-actions.component';
import { PickerComponent } from '../../shared/components/picker.component';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { getPage } from '../../shared/paged-list';
import { RequestKey, apiError } from '../invoices/invoice.service';
import { saveBlob } from '../reports/save-blob';

export const DEPOSIT_METHODS = ['return_adjustment', 'treasury_challan', 'book_transfer'] as const;
export type DepositMethod = (typeof DEPOSIT_METHODS)[number];

export interface VatDeduction {
  id: string;
  payment_id: string;
  payment_no: string;
  supplier_name_en: string | null;
  supplier_name_bn: string | null;
  supplier_bin: string;
  po_no: string | null;
  deducted_on: string;
  lines: { invoice_no: string; invoice_date: string; value: string; vat: string; deducted: string }[];
  total_value: string;
  total_vat: string;
  total_deducted: string;
  certificate_no: string | null;
  issued_on: string | null;
  cancelled: boolean;
}

interface DeductionPage {
  items: VatDeduction[];
  total: number;
  page: number;
  page_size: number;
  totals: { total_value: string; total_vat: string; total_deducted: string; waiting: number };
}

export interface Candidate {
  receipt_id: string;
  po_id: string;
  po_no: string;
  invoice_no: string | null;
  invoice_date: string;
  value: string;
  vat: string;
  already_deducted: string;
}

interface Line {
  receipt_id?: string;
  invoice_no: string;
  invoice_date: string;
  value: string;
  vat: string;
  deducted: string;
}

/** VAT the shop kept back from suppliers, with the Mushak 6.6 certificate of each (D55). */
@Component({
  selector: 'app-vat-deductions-page',
  standalone: true,
  imports: [
    FormsModule, RouterLink, TranslocoModule, DateRangeComponent, EntryActionsComponent, PickerComponent, ShopperButtonComponent,
  ],
  template: `
    <div class="space-y-6">
      <div>
        <h2 class="text-3xl font-black tracking-tighter text-shopper-text uppercase">{{ 'nav.vatDeductions' | transloco }}</h2>
        <p class="text-shopper-muted font-medium">{{ 'vatDeductions.subtitle' | transloco }}</p>
        <p class="muted mt-1 text-sm">{{ 'vatDeductions.unconfirmed' | transloco }}</p>
      </div>

      @if (error()) {
        <p role="alert" class="rounded-2xl border border-shopper-danger/40 px-4 py-3 text-sm font-semibold text-shopper-danger">{{ error() }}</p>
      }
      @if (notice()) {
        <p role="status" class="rounded-2xl border border-shopper-border px-4 py-3 text-sm font-semibold">{{ notice() }}</p>
      }

      @if (registered()) {
        <form class="space-y-4 rounded-3xl border border-shopper-border bg-shopper-surface p-4 sm:p-5" (ngSubmit)="save()">
          <h3 class="text-lg font-black">{{ 'vatDeductions.add' | transloco }}</h3>
          <app-picker [heading]="'procurement.cols.supplier' | transloco" [find]="findSuppliers" [show]="supplierLabel"
            [value]="supplier()" (picked)="choose($event)" />

          @if (supplier() && !supplier().bin) {
            <p class="text-sm font-semibold text-shopper-danger">
              {{ 'vatDeductions.noBin' | transloco }} <a routerLink="/suppliers" class="underline">{{ 'nav.suppliers' | transloco }}</a>
            </p>
          }

          @if (offers().length) {
            <div class="space-y-2">
              <p class="field__label">{{ 'vatDeductions.fromPurchases' | transloco }}</p>
              <ul class="space-y-2 text-sm">
                @for (c of offers(); track c.receipt_id) {
                  <li class="flex flex-wrap items-center justify-between gap-2 rounded-2xl border border-shopper-border px-3 py-2">
                    <span class="min-w-0 break-words">
                      {{ c.invoice_no || c.po_no }} · {{ day(c.invoice_date) }} · {{ 'vatDeductions.vat' | transloco }} ৳{{ money(c.vat) }}
                    </span>
                    <button type="button" class="font-bold text-shopper-primary" (click)="take(c)">{{ 'vatDeductions.take' | transloco }}</button>
                  </li>
                }
              </ul>
            </div>
          }

          @for (line of lines; track line; let i = $index) {
            <fieldset class="space-y-3 rounded-2xl border border-shopper-border p-3">
              <div class="form-row">
                <label class="field">
                  <span class="field__label">{{ 'vatDeductions.invoiceNo' | transloco }}</span>
                  <input class="field__control" [name]="'no' + i" [(ngModel)]="line.invoice_no" maxlength="64" required />
                </label>
                <label class="field">
                  <span class="field__label">{{ 'vatDeductions.invoiceDate' | transloco }}</span>
                  <input type="date" class="field__control field__control--figures" [name]="'date' + i" [max]="today" [(ngModel)]="line.invoice_date" required />
                </label>
              </div>
              <div class="form-row">
                @for (key of amounts; track key) {
                  <label class="field">
                    <span class="field__label">{{ 'vatDeductions.' + key | transloco }}</span>
                    <input type="number" inputmode="decimal" min="0.01" step="0.01" class="field__control field__control--figures"
                      [name]="key + i" [(ngModel)]="line[key]" required />
                  </label>
                }
              </div>
              @if (lines.length > 1) {
                <button type="button" class="text-sm font-bold text-shopper-danger" (click)="drop(i)">{{ 'vatDeductions.remove' | transloco }}</button>
              }
            </fieldset>
          }
          <button type="button" class="text-sm font-bold text-shopper-primary" (click)="addLine()">{{ 'vatDeductions.addInvoice' | transloco }}</button>

          @if (orders().length) {
            <label class="field">
              <span class="field__label">{{ 'vatDeductions.purchase' | transloco }}</span>
              <select name="po" class="field__control" [(ngModel)]="poId">
                <option value="">{{ 'vatDeductions.noPurchase' | transloco }}</option>
                @for (o of orders(); track o.id) {
                  <option [value]="o.id">{{ o.no }}</option>
                }
              </select>
            </label>
          }
          <p class="muted text-sm">{{ 'vatDeductions.effect' | transloco }}</p>
          <div class="form-actions">
            <app-shopper-button type="submit" [disabled]="saving() || !ready()">{{ 'vatDeductions.save' | transloco }}</app-shopper-button>
          </div>
        </form>
      } @else if (registered() === false) {
        <p class="rounded-2xl border border-shopper-border px-4 py-3 text-sm">{{ 'vatDeductions.notRegistered' | transloco }}</p>
      }

      <div class="space-y-3">
        <app-date-range class="block" [range]="range()" (rangeChange)="setRange($event)" />
        <div class="flex flex-wrap gap-3">
          <app-shopper-button variant="outline" (btnClick)="download('xlsx')">Excel</app-shopper-button>
          <app-shopper-button variant="outline" (btnClick)="download('pdf')">PDF</app-shopper-button>
        </div>
      </div>

      @if (register(); as r) {
        <dl class="grid grid-cols-1 gap-3 text-sm sm:grid-cols-3">
          <div><dt class="muted">{{ 'vatDeductions.vat' | transloco }}</dt><dd class="font-black">৳{{ money(r.totals.total_vat) }}</dd></div>
          <div><dt class="muted">{{ 'vatDeductions.deducted' | transloco }}</dt><dd class="font-black">৳{{ money(r.totals.total_deducted) }}</dd></div>
          <div><dt class="muted">{{ 'vatDeductions.waiting' | transloco }}</dt><dd class="font-black">{{ money(r.totals.waiting, 0) }}</dd></div>
        </dl>

        <ul class="space-y-3">
          @for (d of r.items; track d.id) {
            <li class="space-y-3 rounded-3xl border border-shopper-border bg-shopper-surface p-4 sm:p-5 text-sm">
              <div class="flex flex-wrap items-start justify-between gap-2">
                <div class="min-w-0">
                  <p class="break-words font-bold">{{ supplierName(d) }}</p>
                  <p class="muted">{{ d.certificate_no || d.payment_no }} · {{ day(d.deducted_on) }}</p>
                </div>
                <p class="text-right font-black">৳{{ money(d.total_deducted) }}</p>
              </div>
              <ul class="muted">
                @for (l of d.lines; track $index) {
                  <li class="break-words">{{ l.invoice_no }} · {{ day(l.invoice_date) }} · ৳{{ money(l.value) }}</li>
                }
              </ul>
              @if (d.cancelled) {
                <p class="font-bold text-shopper-danger">{{ 'vatDeductions.cancelled' | transloco }}</p>
              }
              <div class="flex flex-wrap items-center gap-4">
                @if (d.certificate_no) {
                  <button type="button" class="font-bold text-shopper-primary" (click)="pdf(d)">{{ 'vatDeductions.certificate' | transloco }}</button>
                } @else if (!d.cancelled) {
                  <button type="button" class="font-bold text-shopper-primary" (click)="startIssue(d)">{{ 'vatDeductions.issue' | transloco }}</button>
                }
                @if (!d.cancelled) {
                  <app-entry-actions [row]="d" [url]="tenant + '/procurement/payments/' + d.payment_id" [canEdit]="false" (changed)="load()" />
                }
              </div>
              @if (issuing() === d.id) {
                <form class="space-y-3 border-t border-shopper-border pt-3" (ngSubmit)="issue(d)">
                  <p class="muted">{{ 'vatDeductions.issueHint' | transloco }}</p>
                  <label class="field">
                    <span class="field__label">{{ 'vatDeductions.depositMethod' | transloco }}</span>
                    <select name="method" class="field__control" [(ngModel)]="method">
                      @for (m of methods; track m) {
                        <option [value]="m">{{ 'vatDeductions.deposits.' + m | transloco }}</option>
                      }
                    </select>
                  </label>
                  <div class="form-row">
                    <label class="field">
                      <span class="field__label">{{ 'vatDeductions.depositedOn' | transloco }}</span>
                      <input type="date" name="on" class="field__control field__control--figures" [min]="d.deducted_on" [max]="today" [(ngModel)]="depositedOn" required />
                    </label>
                    @if (method !== 'return_adjustment') {
                      <label class="field">
                        <span class="field__label">{{ 'vatDeductions.depositRef' | transloco }}</span>
                        <input name="ref" class="field__control" [(ngModel)]="depositRef" required />
                      </label>
                    }
                  </div>
                  <div class="form-actions !gap-4 font-bold">
                    <button type="button" (click)="issuing.set(null)">{{ 'entry.back' | transloco }}</button>
                    <button type="submit" class="text-shopper-primary" [disabled]="saving() || !canIssue()">{{ 'vatDeductions.issueNow' | transloco }}</button>
                  </div>
                </form>
              }
            </li>
          } @empty {
            <li class="muted text-sm">{{ 'vatDeductions.empty' | transloco }}</li>
          }
        </ul>

        @if (r.total > r.page_size) {
          <div class="flex items-center justify-between gap-3 text-sm font-bold">
            <button type="button" [disabled]="r.page <= 1" (click)="load(r.page - 1)">{{ 'vatDeductions.previous' | transloco }}</button>
            <button type="button" [disabled]="r.page * r.page_size >= r.total" (click)="load(r.page + 1)">{{ 'vatDeductions.next' | transloco }}</button>
          </div>
        }
      }
    </div>
  `,
})
export class VatDeductionsPageComponent implements OnInit {
  private readonly http = inject(HttpClient);
  private readonly i18n = inject(TranslocoService);
  private readonly locale = inject(LocaleService);
  private readonly shop = inject(TenantSettingsService);
  readonly tenant = `${environment.apiBaseUrl}/v1/tenant`;
  private readonly base = `${this.tenant}/vat-deductions`;

  readonly amounts = ['value', 'vat', 'deducted'] as const;
  readonly methods = DEPOSIT_METHODS;
  readonly today = shopToday();

  /** Null until the settings are read. */
  readonly registered = signal<boolean | null>(null);
  readonly error = signal<string | null>(null);
  readonly notice = signal<string | null>(null);
  readonly saving = signal(false);
  readonly range = signal<DateRange>(quickRange('thisMonth'));
  readonly register = signal<DeductionPage | null>(null);
  readonly supplier = signal<any>(null);
  readonly candidates = signal<Candidate[]>([]);
  readonly offers = signal<Candidate[]>([]);
  /** The purchases whose due a deduction can lower. */
  readonly orders = computed(() => [...new Map(this.candidates().map((c) => [c.po_id, { id: c.po_id, no: c.po_no }])).values()]);
  readonly issuing = signal<string | null>(null);

  lines: Line[] = [this.blank()];
  poId = '';
  method: DepositMethod = 'return_adjustment';
  depositedOn = this.today;
  depositRef = '';
  private readonly request = new RequestKey();
  private reading?: Subscription;
  private offering?: Subscription;

  readonly findSuppliers = (q: string) =>
    getPage<any>(this.http, `${this.tenant}/suppliers`, { q, limit: 20 }).pipe(map((page) => page.items));
  readonly supplierLabel = (s: any): string => this.name(s.name_en, s.name_bn);

  ngOnInit(): void {
    this.load();
    this.shop.load().subscribe({
      next: (s) => this.registered.set(!!s.vat_registered),
      error: (e) => this.error.set(apiError(e) ?? this.i18n.translate('vatDeductions.failed')),
    });
  }

  money(value: string | number, decimals?: number): string {
    return this.locale.formatDecimal(Number(value), decimals);
  }

  day(value: string): string {
    return this.locale.formatDate(new Date(value));
  }

  supplierName(d: VatDeduction): string {
    return this.name(d.supplier_name_en, d.supplier_name_bn);
  }

  choose(supplier: any): void {
    this.supplier.set(supplier);
    this.clear();
    this.offering?.unsubscribe();
    if (supplier) this.readCandidates(supplier.id);
  }

  addLine(): void {
    this.lines.push(this.blank());
  }

  drop(index: number): void {
    this.lines.splice(index, 1);
    this.sortOffers();
  }

  /** Fill a line from an arrival of goods, with what is not deducted yet. */
  take(c: Candidate): void {
    const line: Line = {
      receipt_id: c.receipt_id, invoice_no: c.invoice_no ?? '', invoice_date: c.invoice_date, value: c.value, vat: c.vat,
      deducted: (Number(c.vat) - Number(c.already_deducted)).toFixed(2),
    };
    const kept = this.lines.filter((l) => l.invoice_no || l.value || l.vat || l.deducted);
    const first = !kept.length;
    this.lines = [...kept, line];
    // A deduction lowers the due of one purchase, or of the supplier as a whole.
    this.poId = first || this.poId === c.po_id ? c.po_id : '';
    this.sortOffers();
  }

  ready(): boolean {
    return !!this.supplier()?.bin && this.lines.every((l) =>
      l.invoice_no.trim() && l.invoice_date && Number(l.deducted) > 0 && Number(l.vat) >= Number(l.deducted) && Number(l.value) > Number(l.vat));
  }

  save(): void {
    if (this.saving() || !this.ready()) return;
    const body = {
      supplier_id: this.supplier().id,
      po_id: this.poId || null,
      lines: this.lines.map((l) => ({
        invoice_no: l.invoice_no.trim(), invoice_date: l.invoice_date,
        value: String(l.value), vat: String(l.vat), deducted: String(l.deducted),
      })),
    };
    this.begin();
    this.http.post<VatDeduction>(this.base, { request_id: this.request.for(body), ...body }).subscribe({
      next: (done) => {
        this.saving.set(false);
        this.request.reset();
        this.notice.set(this.i18n.translate('vatDeductions.saved', { no: done.payment_no }));
        this.supplier.set(null);
        this.clear();
        this.load();
      },
      error: (e: unknown) => this.fail(e),
    });
  }

  startIssue(d: VatDeduction): void {
    this.method = 'return_adjustment';
    this.depositedOn = this.today;
    this.depositRef = '';
    this.issuing.set(d.id);
  }

  canIssue(): boolean {
    return !!this.depositedOn && (this.method === 'return_adjustment' || !!this.depositRef.trim());
  }

  issue(d: VatDeduction): void {
    if (this.saving() || !this.canIssue()) return;
    this.begin();
    this.http.post<VatDeduction>(`${this.base}/${d.id}/certificate`, {
      deposit_method: this.method,
      deposited_on: this.depositedOn,
      deposit_ref: this.method === 'return_adjustment' ? null : this.depositRef.trim(),
    }).subscribe({
      next: (done) => {
        this.saving.set(false);
        this.issuing.set(null);
        this.notice.set(this.i18n.translate('vatDeductions.issued', { no: done.certificate_no }));
        this.load(this.register()?.page);
      },
      error: (e: unknown) => this.fail(e),
    });
  }

  setRange(range: DateRange): void {
    this.range.set(range);
    this.load();
  }

  load(page = 1): void {
    this.reading?.unsubscribe();
    this.reading = this.http.get<DeductionPage>(this.base, { params: { ...this.period(), page } }).subscribe({
      next: (found) => this.register.set(found),
      error: (e: unknown) => this.fail(e),
    });
  }

  download(format: 'xlsx' | 'pdf'): void {
    const { date_from, date_to } = this.period();
    this.file(this.base, { ...this.period(), format, lang: this.i18n.getActiveLang() }, `vat-deductions_${date_from}_${date_to}.${format}`);
  }

  pdf(d: VatDeduction): void {
    this.file(`${this.base}/${d.id}/pdf`, {}, `mushak-6.6_${d.certificate_no}.pdf`);
  }

  private file(url: string, params: Record<string, string>, name: string): void {
    this.error.set(null);
    this.http.get(url, { params, responseType: 'blob' }).subscribe({
      next: (blob) => saveBlob(blob, name),
      error: (e: unknown) => this.fail(e),
    });
  }

  private readCandidates(supplierId: string): void {
    this.offering = this.http.get<Candidate[]>(`${this.base}/candidates`, { params: { supplier_id: supplierId } }).subscribe({
      next: (rows) => {
        this.candidates.set(rows);
        this.sortOffers();
      },
      // The invoices can still be typed.
      error: (e: unknown) => this.fail(e),
    });
  }

  private sortOffers(): void {
    const used = new Set(this.lines.map((l) => l.receipt_id));
    this.offers.set(this.candidates().filter((c) => !used.has(c.receipt_id) && Number(c.vat) > Number(c.already_deducted)));
  }

  private period(): { date_from: string; date_to: string } {
    return { date_from: this.range().from, date_to: this.range().to };
  }

  private name(en: string | null, bn: string | null): string {
    return (this.i18n.getActiveLang() === 'bn' ? bn || en : en || bn) ?? '';
  }

  private blank(): Line {
    return { invoice_no: '', invoice_date: shopToday(), value: '', vat: '', deducted: '' };
  }

  private clear(): void {
    this.lines = [this.blank()];
    this.poId = '';
    this.candidates.set([]);
    this.offers.set([]);
  }

  private begin(): void {
    this.saving.set(true);
    this.error.set(null);
    this.notice.set(null);
  }

  private fail(e: unknown): void {
    this.saving.set(false);
    this.error.set(apiError(e) ?? this.i18n.translate('vatDeductions.failed'));
  }
}
