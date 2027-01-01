import {
  ChangeDetectionStrategy, Component, ElementRef, EventEmitter, Input, OnChanges, Output, computed, inject, signal,
} from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';

import { AuthService } from '../../core/auth/auth.service';
import { LocaleService } from '../../core/i18n/locale.service';
import { isManager } from '../../core/nav/nav-items';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import {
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
  imports: [FormsModule, TranslocoModule, ShopperButtonComponent, BankAccountPickerComponent],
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
      }
      <label class="field">
        <span class="field__label">{{ (mode === 'issue' ? 'invoices.paidNow' : 'invoices.moneyAmount') | transloco }}</span>
        <input [(ngModel)]="amount" name="amount" type="number" min="0.01" step="0.01" class="field__control field__control--figures" />
      </label>
      <label class="field">
        <span class="field__label">{{ 'invoices.method' | transloco }}</span>
        <select [(ngModel)]="method" name="method" class="field__control">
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

  ngOnChanges() {
    // An issue may go without any payment, so nothing is filled in.
    this.amount = this.mode === 'issue' ? null : Number(moneyText(this.limit()));
    this.method = 'cash';
    this.bankAccount = null;
    this.reference = '';
    this.request.reset();
    this.error.set(null);
    this.limitPassed.set(false);
    // The form opens above the list, out of sight of a button further down.
    setTimeout(() => this.host.nativeElement.scrollIntoView({ block: 'center' }));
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
      this.mode === 'issue' ? this.api.issue(id, { payment: nothingPaid ? null : body, over_limit: overLimit })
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
