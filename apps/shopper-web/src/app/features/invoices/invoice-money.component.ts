import {
  ChangeDetectionStrategy, Component, ElementRef, EventEmitter, Input, OnChanges, Output, inject, signal,
} from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';

import { LocaleService } from '../../core/i18n/locale.service';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { InvoiceRow, InvoiceService, PAY_METHODS, PayMethod, apiError, moneyText, newRequestId } from './invoice.service';

export type MoneyMode = 'pay' | 'refund';

/** Takes money for one invoice, or gives back what the shop holds above its total. */
@Component({
  selector: 'app-invoice-money',
  standalone: true,
  imports: [FormsModule, TranslocoModule, ShopperButtonComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  styles: [':host { display: block; }'],
  template: `
    <form (ngSubmit)="submit()" class="grid grid-cols-1 md:grid-cols-3 gap-4 p-6 rounded-3xl bg-shopper-surface border border-shopper-border">
      <h3 class="md:col-span-3 text-sm font-black text-shopper-text break-words">
        {{ (mode === 'pay' ? 'invoices.takePayment' : 'invoices.refund') | transloco }} · {{ invoice.invoice_no }}
      </h3>
      <label class="field">
        <span class="field__label">{{ 'invoices.moneyAmount' | transloco }}</span>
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
      <label class="field">
        <span class="field__label">{{ 'invoices.reference' | transloco }}</span>
        <input [(ngModel)]="reference" name="reference" type="text" maxlength="128" class="field__control" />
      </label>
      @if (error(); as text) {
        <p class="field__error md:col-span-3" role="alert">{{ text }}</p>
      }
      <div class="md:col-span-3 flex flex-wrap justify-end gap-2">
        <app-shopper-button variant="outline" [disabled]="saving()" (btnClick)="closed.emit()">
          {{ 'branches.cancel' | transloco }}
        </app-shopper-button>
        <app-shopper-button type="submit" variant="primary" [loading]="saving()">
          {{ (mode === 'pay' ? 'invoices.takePayment' : 'invoices.refund') | transloco }}
        </app-shopper-button>
      </div>
    </form>
  `,
})
export class InvoiceMoneyComponent implements OnChanges {
  private readonly api = inject(InvoiceService);
  private readonly i18n = inject(TranslocoService);
  private readonly locale = inject(LocaleService);
  private readonly host = inject<ElementRef<HTMLElement>>(ElementRef);

  @Input({ required: true }) invoice!: InvoiceRow;
  @Input({ required: true }) mode!: MoneyMode;
  /** The invoice as the API returns it afterwards. */
  @Output() saved = new EventEmitter<InvoiceRow>();
  @Output() closed = new EventEmitter<void>();
  /** True while a request runs: the page must keep this form open until it ends. */
  @Output() busy = new EventEmitter<boolean>();

  readonly methods = PAY_METHODS;
  readonly saving = signal(false);
  readonly error = signal<string | null>(null);

  amount: number | null = null;
  method: PayMethod = 'cash';
  reference = '';
  private requestId = '';

  ngOnChanges() {
    this.amount = Number(moneyText(this.limit()));
    this.method = 'cash';
    this.reference = '';
    this.requestId = newRequestId();
    this.error.set(null);
    // The form opens above the list, out of sight of a button further down.
    setTimeout(() => this.host.nativeElement.scrollIntoView({ block: 'center' }));
  }

  private limit(): number {
    return Number(this.mode === 'pay' ? this.invoice.balance_due : this.invoice.refund_due);
  }

  submit() {
    if (this.saving()) return;
    const amount = moneyText(this.amount);
    const max = moneyText(this.limit());
    if (!amount) {
      this.error.set(this.i18n.translate('invoices.amountRequired'));
      return;
    }
    if (Number(amount) > Number(max)) {
      this.error.set(this.i18n.translate('invoices.amountTooHigh', { max: this.locale.formatCurrency(Number(max)) }));
      return;
    }
    this.error.set(null);
    this.setSaving(true);
    const body = {
      amount,
      payment_method: this.method,
      reference_no: this.reference.trim() || null,
      request_id: this.requestId,
    };
    const call = this.mode === 'pay' ? this.api.takePayment(this.invoice.id, body) : this.api.refund(this.invoice.id, body);
    call.subscribe({
      next: (invoice) => {
        this.setSaving(false);
        this.saved.emit(invoice);
      },
      error: (err: unknown) => {
        this.setSaving(false);
        this.error.set(apiError(err) ?? this.i18n.translate('invoices.requestFailed'));
      },
    });
  }

  private setSaving(on: boolean) {
    this.saving.set(on);
    this.busy.emit(on);
  }
}
