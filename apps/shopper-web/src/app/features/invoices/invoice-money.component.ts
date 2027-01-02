import {
  ChangeDetectionStrategy, Component, DestroyRef, ElementRef, EventEmitter, Input, OnChanges, Output, computed, inject, signal,
} from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { Subject, Subscription, catchError, of, switchMap } from 'rxjs';

import { AuthService } from '../../core/auth/auth.service';
import { LocaleService } from '../../core/i18n/locale.service';
import { isManager } from '../../core/nav/nav-items';
import { SerialsInputComponent } from '../../shared/components/serials-input.component';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import {
  InvoiceLineOut,
  InvoiceRow, InvoiceService, MoneyPayload, PAY_METHODS, PayMethod, apiError, creditRefusal, moneyText, RequestKey, lostResponse,
} from './invoice.service';
import { BankAccountPickerComponent } from '../../shared/components/bank-account-picker.component';
import { bankRef, isBankMethod } from '../../shared/bank-accounts';

export type MoneyMode = 'pay' | 'refund' | 'issue';

const TITLES: Record<MoneyMode, string> = { pay: 'invoices.takePayment', refund: 'invoices.refund', issue: 'invoices.issue' };

/** Takes money for one invoice, gives back what the shop holds above its total, or issues a draft with what is paid now. */
@Component({
  selector: 'app-invoice-money',
  standalone: true,
  imports: [FormsModule, TranslocoModule, ShopperButtonComponent, BankAccountPickerComponent, SerialsInputComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  styles: [':host { display: block; }'],
  template: `
    <form (ngSubmit)="submit()" class="form-card form-grid md:grid-cols-3">
      <h3 class="md:col-span-3 text-sm font-black text-shopper-text break-words">
        {{ titles[mode] | transloco }} · {{ invoice.invoice_no }}
      </h3>
      @if (mode === 'issue') {
        <p class="md:col-span-3 text-sm text-shopper-muted">{{ 'invoices.issueHint' | transloco: { total: taka(invoice.balance_due) } }}</p>
        @if (+(invoice.advance_held ?? 0) > 0) {
          <p class="md:col-span-3 text-sm font-semibold text-shopper-text">{{ 'invoices.advanceHeld' | transloco }}: {{ taka(invoice.advance_held ?? 0) }}</p>
        }
        @for (line of numbered(); track line.id) {
          <div class="md:col-span-3">
            <p class="text-sm font-semibold text-shopper-text break-words">{{ line.description }}</p>
            <app-serials-input [productId]="line.product_id" [qty]="+line.qty" [fromStock]="true" [(value)]="serials[line.id]" />
          </div>
        }
      }
      <label class="field">
        <span class="field__label">{{ (mode === 'issue' ? 'invoices.paidNow' : 'invoices.moneyAmount') | transloco }}</span>
        <input [(ngModel)]="amount" (change)="loadQr()" name="amount" type="number" min="0.01" step="0.01" class="field__control field__control--figures" />
      </label>
      <label class="field">
        <span class="field__label">{{ 'invoices.method' | transloco }}</span>
        <select [(ngModel)]="method" (ngModelChange)="loadQr()" name="method" class="field__control">
          @for (m of methods; track m) {
            <option [value]="m">{{ 'invoices.methods.' + m | transloco }}</option>
          }
        </select>
      </label>
      @if (isBank(method)) {
      <app-bank-account-picker [(accountId)]="bankAccount" />
      }
      <label class="field">
        <span class="field__label">{{ 'invoices.reference' | transloco }}</span>
        <input [(ngModel)]="reference" name="reference" type="text" maxlength="128" class="field__control" />
      </label>
      @if (qr(); as src) {
        <div class="md:col-span-3 flex flex-wrap items-center gap-3">
          <img [src]="src" [alt]="'invoices.banglaQr' | transloco" class="h-48 w-48 rounded-xl border border-shopper-border bg-white p-2" />
          <p class="min-w-0 flex-1 text-sm text-shopper-muted">{{ 'invoices.banglaQrHint' | transloco }}</p>
        </div>
      }
      @if (error(); as text) {
        <p class="field__error md:col-span-3" role="alert">{{ text }}</p>
      }
      <div class="form-actions">
        <app-shopper-button variant="outline" [disabled]="saving()" (btnClick)="closed.emit()">
          {{ 'branches.cancel' | transloco }}
        </app-shopper-button>
        @if (limitPassed() && manager()) {
          <app-shopper-button variant="outline" [disabled]="saving()" (btnClick)="submit(true)">
            {{ 'invoices.issueAnyway' | transloco }}
          </app-shopper-button>
        }
        <app-shopper-button type="submit" variant="primary" [loading]="saving()">
          {{ titles[mode] | transloco }}
        </app-shopper-button>
      </div>
    </form>
  `,
})
export class InvoiceMoneyComponent implements OnChanges {
  private readonly api = inject(InvoiceService);
  private readonly i18n = inject(TranslocoService);
  private readonly locale = inject(LocaleService);
  private readonly auth = inject(AuthService);
  private readonly host = inject<ElementRef<HTMLElement>>(ElementRef);

  @Input({ required: true }) invoice!: InvoiceRow;
  @Input({ required: true }) mode!: MoneyMode;
  /** The invoice as the API returns it afterwards. */
  @Output() saved = new EventEmitter<InvoiceRow>();
  @Output() closed = new EventEmitter<void>();
  /** The answer was lost: the money may have been recorded. */
  @Output() unsure = new EventEmitter<void>();
  /** True while a request runs: the page must keep this form open until it ends. */
  @Output() busy = new EventEmitter<boolean>();

  readonly methods = PAY_METHODS;
  bankAccount: string | null = null;
  readonly isBank = isBankMethod;
  readonly saving = signal(false);
  readonly error = signal<string | null>(null);
  /** The last answer was that the customer's credit limit is passed. */
  readonly limitPassed = signal(false);
  readonly manager = computed(() => isManager(this.auth.role()));
  readonly titles = TITLES;

  amount: number | null = null;
  method: PayMethod = 'cash';
  reference = '';
  private readonly request = new RequestKey();

  /** Lines of a draft whose product has serial numbers. They must be complete when it is issued. */
  readonly numbered = signal<InvoiceLineOut[]>([]);
  serials: Record<string, string[]> = {};
  private reading?: Subscription;

  /** The shop's Bangla QR with the amount, as an object URL. */
  readonly qr = signal<string | null>(null);
  private readonly qrAmount = new Subject<string | null>();

  constructor() {
    this.qrAmount.pipe(
      switchMap((amount) => amount
        ? this.api.getBanglaQr(this.invoice.id, amount).pipe(catchError(() => of(null)))
        : of(null)),
      takeUntilDestroyed(),
    ).subscribe((image) => this.showQr(image?.size ? URL.createObjectURL(image) : null));
    inject(DestroyRef).onDestroy(() => this.showQr(null));
  }

  /** For a payment by app only: a card goes through the shop's own machine. */
  loadQr() {
    this.showQr(null);
    const byApp = this.mode === 'pay' && this.method !== 'cash' && this.method !== 'card';
    const amount = Number(this.amount);
    this.qrAmount.next(byApp && amount > 0 && amount <= this.limit() ? moneyText(amount) : null);
  }

  private showQr(url: string | null) {
    const old = this.qr();
    if (old) URL.revokeObjectURL(old);
    this.qr.set(url);
  }

  ngOnChanges() {
    // An issue may go without any payment, so nothing is filled in.
    this.amount = this.mode === 'issue' ? null : Number(moneyText(this.limit()));
    this.method = 'cash';
    this.bankAccount = null;
    this.reference = '';
    this.request.reset();
    this.error.set(null);
    this.limitPassed.set(false);
    this.loadQr();
    this.loadSerials();
    // The form opens above the list, out of sight of a button further down.
    setTimeout(() => this.host.nativeElement.scrollIntoView({ block: 'center' }));
  }

  /** The list and a new draft do not say which lines need numbers; the invoice itself does. */
  private loadSerials() {
    this.reading?.unsubscribe();
    this.numbered.set([]);
    this.serials = {};
    if (this.mode !== 'issue') return;
    this.reading = this.api.get(this.invoice.id).subscribe({
      next: (invoice) => {
        const lines = (invoice?.lines ?? []).filter((line) => line.has_serials);
        this.serials = Object.fromEntries(lines.map((line) => [line.id, line.serials ?? []]));
        this.numbered.set(lines);
      },
      // The server still refuses an issue without the numbers, and says so.
      error: () => undefined,
    });
  }

  private limit(): number {
    if (this.mode === 'refund') return Number(this.invoice.refund_due);
    // Money already held on the draft comes off when it is issued.
    return Number((Number(this.invoice.balance_due) - Number(this.invoice.advance_held ?? 0)).toFixed(2));
  }

  taka(amount: string | number): string {
    return this.locale.formatCurrency(Number(amount));
  }

  submit(overLimit = false) {
    if (this.saving()) return;
    this.limitPassed.set(false);
    const amount = moneyText(this.amount);
    const nothingPaid = this.mode === 'issue' && !this.amount;
    const max = moneyText(this.limit());
    if (!amount && !nothingPaid) {
      this.error.set(this.i18n.translate('invoices.amountRequired'));
      return;
    }
    if (Number(amount) > Number(max)) {
      this.error.set(this.i18n.translate('invoices.amountTooHigh', { max: this.taka(max ?? 0) }));
      return;
    }
    this.error.set(null);
    this.setSaving(true);
    const values = {
      amount: amount ?? '',
      payment_method: this.method,
      ...bankRef(this.method, this.bankAccount),
      reference_no: this.reference.trim() || null,
    };
    const body: MoneyPayload = { ...values, request_id: this.request.for(values) };
    const id = this.invoice.id;
    const call =
      this.mode === 'issue' ? this.api.issue(id, {
          payment: nothingPaid ? null : body,
          over_limit: overLimit,
          ...(this.numbered().length ? { serials: this.serials } : {}),
        })
      : this.mode === 'pay' ? this.api.takePayment(id, body)
      : this.api.refund(id, body);
    call.subscribe({
      next: (invoice) => {
        this.setSaving(false);
        this.saved.emit(invoice);
      },
      error: (err: unknown) => {
        this.setSaving(false);
        if (lostResponse(err)) this.unsure.emit();
        const refused = creditRefusal(err);
        if (refused) {
          this.limitPassed.set(true);
          const figures = { owed: this.taka(refused.owed), unpaid: this.taka(refused.unpaid), limit: this.taka(refused.limit) };
          const advice = this.manager() ? 'invoices.overLimitAllow' : 'invoices.overLimitAsk';
          this.error.set(`${this.i18n.translate('invoices.overLimit', figures)} ${this.i18n.translate(advice)}`);
          return;
        }
        this.error.set(apiError(err) ?? this.i18n.translate('invoices.requestFailed'));
      },
    });
  }

  private setSaving(on: boolean) {
    this.saving.set(on);
    this.busy.emit(on);
  }
}
