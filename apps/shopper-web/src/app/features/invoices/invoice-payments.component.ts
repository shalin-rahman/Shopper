import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { Component, EventEmitter, Input, OnChanges, Output, inject, signal } from '@angular/core';
import { TranslocoModule } from '@ngneat/transloco';
import { environment } from '../../../environments/environment';
import { EntryActionsComponent, EntryField, foldEdited } from '../../shared/components/entry-actions.component';
import { InvoiceRow, PAY_METHODS } from './invoice.service';

/** The money taken on one invoice: a payment taken at the shop can be cancelled or corrected here. */
@Component({
  selector: 'app-invoice-payments',
  standalone: true,
  imports: [CommonModule, TranslocoModule, EntryActionsComponent],
  template: `
    <section class="space-y-3 p-4 md:p-6 rounded-3xl bg-shopper-surface border border-shopper-border">
      <div class="flex justify-between gap-3">
        <h3 class="text-sm font-black text-shopper-text break-words">{{ 'invoices.payments' | transloco }} · {{ invoice.invoice_no }}</h3>
        <button type="button" class="text-sm font-semibold text-shopper-muted" (click)="closed.emit()">{{ 'entry.back' | transloco }}</button>
      </div>
      @for (row of rows(); track row.id) {
        <div class="flex flex-wrap items-center justify-between gap-2 text-sm text-shopper-text">
          <span [class.line-through]="row.voided_at">
            ৳ {{ row.amount | number: '1.2-2' }} · {{ 'invoices.methods.' + row.payment_method | transloco }} · {{ row.created_at | date: 'mediumDate' }}
          </span>
          <app-entry-actions [row]="row" [url]="base + row.id" [fields]="fields" [canEdit]="row.source === 'counter'" [canVoid]="row.source === 'counter'" (changed)="load(); changed.emit()" />
        </div>
      } @empty {
        <p class="text-sm text-shopper-muted">{{ 'invoices.noPayments' | transloco }}</p>
      }
    </section>
  `,
})
export class InvoicePaymentsComponent implements OnChanges {
  private readonly http = inject(HttpClient);
  private readonly invoices = `${environment.apiBaseUrl}/v1/tenant/invoices`;
  readonly base = `${this.invoices}/payments/`;

  @Input({ required: true }) invoice!: InvoiceRow;
  @Output() changed = new EventEmitter<void>();
  @Output() closed = new EventEmitter<void>();
  readonly rows = signal<any[]>([]);
  readonly fields: EntryField[] = [
    { key: 'amount', label: 'invoices.moneyAmount', type: 'number' },
    { key: 'payment_method', label: 'invoices.method', type: 'select', options: PAY_METHODS.map((m) => ({ value: m, label: `invoices.methods.${m}` })) },
    { key: 'reference_no', label: 'invoices.reference', type: 'text' },
  ];

  ngOnChanges() {
    this.load();
  }

  load() {
    this.http.get<any[]>(`${this.invoices}/${this.invoice.id}/payments`).subscribe({
      next: (rows) => this.rows.set(foldEdited(Array.isArray(rows) ? rows : [])),
      error: () => this.rows.set([]),
    });
  }
}
