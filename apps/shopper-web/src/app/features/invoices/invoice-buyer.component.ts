import {
  ChangeDetectionStrategy, Component, ElementRef, EventEmitter, Input, OnChanges, Output, inject, signal,
} from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';

import { LocaleService } from '../../core/i18n/locale.service';
import { TenantSettingsStore } from '../../core/tenant/tenant-settings.store';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { TaxNumbersComponent, readTax, taxForm } from '../../shared/components/tax-numbers.component';
import { InvoiceRow, InvoiceService, apiError, hasBuyerNumber } from './invoice.service';

/** Fills in who bought, on a sale from the law's limit on, made without a BIN, NID or TIN, or corrects a stored number. */
@Component({
  selector: 'app-invoice-buyer',
  standalone: true,
  imports: [FormsModule, TranslocoModule, ShopperButtonComponent, TaxNumbersComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  styles: [':host { display: block; }'],
  template: `
    <form (ngSubmit)="submit()" class="grid grid-cols-1 md:grid-cols-3 gap-4 p-6 rounded-3xl bg-shopper-surface border border-shopper-border">
      <div class="md:col-span-3">
        <h3 class="text-sm font-black text-shopper-text break-words">
          {{ (fixing ? 'invoices.buyerFix' : 'invoices.buyerAdd') | transloco }} · {{ invoice.invoice_no }}
        </h3>
        <p class="text-xs text-shopper-muted">{{ (fixing ? 'invoices.buyerFixHint' : 'invoices.buyerHint') | transloco: { amount: numberFrom() } }}</p>
      </div>
      <label class="field">
        <span class="field__label">{{ 'invoices.buyerName' | transloco }}</span>
        <input [(ngModel)]="name" name="name" type="text" maxlength="200" class="field__control" />
      </label>
      <label class="field md:col-span-2">
        <span class="field__label">{{ 'customers.address' | transloco }}</span>
        <input [(ngModel)]="address" name="address" type="text" maxlength="500" class="field__control" />
      </label>
      <app-tax-numbers [numbers]="tax" />
      @if (error(); as text) {
        <p class="field__error md:col-span-3" role="alert">{{ text }}</p>
      }
      <div class="md:col-span-3 flex flex-wrap justify-end gap-2">
        <app-shopper-button variant="outline" [disabled]="saving()" (btnClick)="closed.emit()">
          {{ 'branches.cancel' | transloco }}
        </app-shopper-button>
        <app-shopper-button type="submit" variant="primary" [loading]="saving()">
          {{ 'products.save' | transloco }}
        </app-shopper-button>
      </div>
    </form>
  `,
})
export class InvoiceBuyerComponent implements OnChanges {
  private readonly api = inject(InvoiceService);
  private readonly i18n = inject(TranslocoService);
  private readonly locale = inject(LocaleService);
  private readonly shop = inject(TenantSettingsStore);
  private readonly host = inject<ElementRef<HTMLElement>>(ElementRef);

  @Input({ required: true }) invoice!: InvoiceRow;
  /** The invoice's customer, if it has one: their present details are offered. */
  @Input() customer: any = null;
  /** The invoice as the API returns it afterwards. */
  @Output() saved = new EventEmitter<InvoiceRow>();
  @Output() closed = new EventEmitter<void>();

  readonly saving = signal(false);
  readonly error = signal<string | null>(null);

  /** The invoice has a number already: show what it says, not the customer's present details. */
  fixing = false;
  name = '';
  address = '';
  tax = taxForm();

  ngOnChanges() {
    const { invoice } = this;
    this.fixing = hasBuyerNumber(invoice);
    const customer = this.fixing ? null : this.customer;
    this.name = customer?.name_en || invoice.buyer_name_en || '';
    this.address = customer?.billing_address_en || invoice.buyer_address_en || '';
    this.tax = this.fixing
      ? taxForm({ bin: invoice.buyer_bin, nid: invoice.buyer_nid, tin: invoice.buyer_tin })
      : taxForm(customer);
    this.error.set(null);
    // The form opens above the list, out of sight of a button further down.
    setTimeout(() => this.host.nativeElement.scrollIntoView({ block: 'center' }));
  }

  /** From this amount on, a sale needs the number. */
  numberFrom(): string {
    return this.locale.formatWholeTaka(Number(this.shop.settings()?.buyer_number_from ?? 200000));
  }

  submit() {
    if (this.saving()) return;
    const { numbers, wrong } = readTax(this.tax);
    if (wrong || !this.name.trim() || !(numbers.bin || numbers.nid || numbers.tin)) {
      this.error.set(this.i18n.translate(wrong ? `tax.wrong.${wrong}` : 'invoices.buyerRequired'));
      return;
    }
    this.error.set(null);
    this.saving.set(true);
    this.api.setBuyer(this.invoice.id, { name: this.name.trim(), address: this.address.trim() || null, ...numbers }).subscribe({
      next: (invoice) => {
        this.saving.set(false);
        this.saved.emit(invoice);
      },
      error: (err: unknown) => {
        this.saving.set(false);
        this.error.set(apiError(err) ?? this.i18n.translate('invoices.requestFailed'));
      },
    });
  }
}
