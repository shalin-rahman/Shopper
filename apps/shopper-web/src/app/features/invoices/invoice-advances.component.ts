import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { Component, EventEmitter, Input, OnChanges, Output, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';

import { environment } from '../../../environments/environment';
import { AuthService } from '../../core/auth/auth.service';
import { isManager } from '../../core/nav/nav-items';
import { bankRef, isBankMethod } from '../../shared/bank-accounts';
import { BankAccountPickerComponent } from '../../shared/components/bank-account-picker.component';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { InvoiceRow, PAY_METHODS, PayMethod, apiError, moneyText, newRequestId } from './invoice.service';

export interface InvoiceAdvance {
  id: string;
  advance_no: string;
  amount: string;
  vat_amount: string;
  payment_method: string;
  status: 'held' | 'applied' | 'returned';
  created_at: string;
}

/** Money taken on a draft sale before it is issued. VAT is charged on it when it is taken. */
@Component({
  selector: 'app-invoice-advances',
  standalone: true,
  imports: [CommonModule, FormsModule, TranslocoModule, ShopperButtonComponent, BankAccountPickerComponent],
  template: `
    <section class="space-y-3 p-4 md:p-6 rounded-3xl bg-shopper-surface border border-shopper-border">
      <div class="flex justify-between gap-3">
        <h3 class="text-sm font-black text-shopper-text break-words">{{ 'invoices.advances' | transloco }} · {{ invoice.invoice_no }}</h3>
        <button type="button" class="text-sm font-semibold text-shopper-muted" (click)="closed.emit()">{{ 'entry.back' | transloco }}</button>
      </div>
      <p class="text-sm text-shopper-muted">{{ 'invoices.advanceHint' | transloco }}</p>
      @for (row of rows(); track row.id) {
        <div class="flex flex-wrap items-center justify-between gap-2 text-sm text-shopper-text">
          <span class="break-words">
            {{ row.advance_no }} · ৳ {{ row.amount | number: '1.2-2' }} ({{ 'invoices.advanceVat' | transloco }} ৳ {{ row.vat_amount | number: '1.2-2' }})
            · {{ 'invoices.methods.' + row.payment_method | transloco }} · {{ row.created_at | date: 'mediumDate' }}
            · {{ 'invoices.advanceStatus.' + row.status | transloco }}
          </span>
          <span class="flex gap-2">
            <app-shopper-button variant="outline" size="sm" (btnClick)="print(row)">{{ 'invoices.mushak63' | transloco }}</app-shopper-button>
            @if (row.status === 'held' && manager()) {
              <app-shopper-button variant="ghost" size="sm" [disabled]="saving()" (btnClick)="giveBack(row)">
                {{ 'invoices.advanceGiveBack' | transloco }}
              </app-shopper-button>
            }
          </span>
        </div>
      } @empty {
        <p class="text-sm text-shopper-muted">{{ 'invoices.noAdvances' | transloco }}</p>
      }
      @if (invoice.status === 'draft') {
        <form (ngSubmit)="submit()" class="grid grid-cols-1 md:grid-cols-3 gap-4">
          @if (returning(); as row) {
            <p class="md:col-span-3 text-sm font-semibold text-shopper-text">{{ 'invoices.advanceGiveBack' | transloco }}: {{ row.advance_no }} · ৳ {{ row.amount | number: '1.2-2' }}</p>
          } @else {
            <label class="field">
              <span class="field__label">{{ 'invoices.moneyAmount' | transloco }}</span>
              <input [(ngModel)]="amount" name="amount" type="number" min="0.01" step="0.01" class="field__control field__control--figures" />
            </label>
          }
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
          <div class="md:col-span-3 flex flex-wrap justify-end gap-2">
            @if (returning()) {
              <app-shopper-button variant="outline" [disabled]="saving()" (btnClick)="reset()">{{ 'branches.cancel' | transloco }}</app-shopper-button>
            }
            <app-shopper-button type="submit" variant="primary" [loading]="saving()">
              {{ (returning() ? 'invoices.advanceGiveBack' : 'invoices.advanceTake') | transloco }}
            </app-shopper-button>
          </div>
        </form>
      }
    </section>
  `,
})
export class InvoiceAdvancesComponent implements OnChanges {
  private readonly http = inject(HttpClient);
  private readonly i18n = inject(TranslocoService);
  private readonly auth = inject(AuthService);
  private readonly invoices = `${environment.apiBaseUrl}/v1/tenant/invoices`;

  @Input({ required: true }) invoice!: InvoiceRow;
  /** The invoice as the API returns it after money moved. */
  @Output() changed = new EventEmitter<InvoiceRow>();
  @Output() closed = new EventEmitter<void>();

  readonly rows = signal<InvoiceAdvance[]>([]);
  readonly saving = signal(false);
  readonly error = signal<string | null>(null);
  /** The advance being given back; null while the form takes money. */
  readonly returning = signal<InvoiceAdvance | null>(null);
  readonly manager = computed(() => isManager(this.auth.role()));
  readonly methods = PAY_METHODS;
  readonly isBank = isBankMethod;

  amount: number | null = null;
  method: PayMethod = 'cash';
  bankAccount: string | null = null;
  reference = '';
  private requestId = '';
  private shownId = '';

  ngOnChanges() {
    // The same invoice comes back after each payment, with new figures.
    if (this.invoice.id === this.shownId) return;
    this.shownId = this.invoice.id;
    this.rows.set([]);
    this.reset();
    this.load();
  }

  reset() {
    this.returning.set(null);
    this.amount = null;
    this.method = 'cash';
    this.bankAccount = null;
    this.reference = '';
    this.requestId = newRequestId();
    this.error.set(null);
  }

  giveBack(row: InvoiceAdvance) {
    this.reset();
    this.returning.set(row);
  }

  submit() {
    if (this.saving()) return;
    const returned = this.returning();
    const amount = moneyText(this.amount);
    if (!returned) {
      const left = Number(this.invoice.balance_due) - Number(this.invoice.advance_held ?? 0);
      if (!amount) return this.error.set(this.i18n.translate('invoices.amountRequired'));
      if (Number(amount) > Number(left.toFixed(2))) {
        return this.error.set(this.i18n.translate('invoices.amountTooHigh', { max: `৳ ${left.toFixed(2)}` }));
      }
    }
    this.error.set(null);
    this.saving.set(true);
    const body = {
      ...(returned ? {} : { amount }),
      payment_method: this.method,
      ...bankRef(this.method, this.bankAccount),
      reference_no: this.reference.trim() || null,
      request_id: this.requestId,
    };
    const base = `${this.invoices}/${this.invoice.id}/advances`;
    this.http.post<InvoiceRow>(returned ? `${base}/${returned.id}/return` : base, body).subscribe({
      next: (invoice) => {
        this.saving.set(false);
        this.reset();
        this.load();
        this.changed.emit(invoice);
      },
      error: (err: unknown) => {
        this.saving.set(false);
        this.error.set(apiError(err) ?? this.i18n.translate('invoices.requestFailed'));
      },
    });
  }

  print(row: InvoiceAdvance) {
    this.http.get(`${this.invoices}/${this.invoice.id}/advances/${row.id}/mushak`, { responseType: 'blob' }).subscribe({
      next: (blob) => {
        const href = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = href;
        a.download = `mushak_6_3_${row.advance_no}.pdf`;
        a.click();
        URL.revokeObjectURL(href);
      },
      error: (err: unknown) => this.error.set(apiError(err) ?? this.i18n.translate('invoices.requestFailed')),
    });
  }

  private load() {
    this.http.get<InvoiceAdvance[]>(`${this.invoices}/${this.invoice.id}/advances`).subscribe({
      next: (rows) => this.rows.set(Array.isArray(rows) ? rows : []),
      error: (err: unknown) => this.error.set(apiError(err) ?? this.i18n.translate('invoices.requestFailed')),
    });
  }
}
