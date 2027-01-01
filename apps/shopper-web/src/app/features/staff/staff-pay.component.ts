import { CommonModule } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { environment } from '../../../environments/environment';
import { shopToday } from '../../core/shop-date';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { PAY_METHODS, PayMethod, RequestKey, lostResponse } from '../invoices/invoice.service';
import { BankAccountPickerComponent } from '../../shared/components/bank-account-picker.component';
import { bankRef, isBankMethod } from '../../shared/bank-accounts';

export interface PayLine {
  staff_id: string;
  full_name: string;
  monthly_salary: number | string | null;
  paid: number | string;
  left: number | string | null;
}

/** Admin only: salary, paid and left per person for one month, and paying it. */
@Component({
  selector: 'app-staff-pay',
  standalone: true,
  imports: [CommonModule, FormsModule, TranslocoModule, ShopperButtonComponent, BankAccountPickerComponent],
  styles: [':host { display: block; }'],
  template: `
    <section class="form-card space-y-3">
      <div class="flex flex-wrap items-end justify-between gap-3">
        <h3 class="text-lg font-bold text-shopper-text">{{ 'staff.pay.title' | transloco }}</h3>
        <label class="field">
          <span class="field__label">{{ 'staff.pay.month' | transloco }}</span>
          <input type="month" name="payMonth" [ngModel]="month()" (ngModelChange)="setMonth($event)" class="field__control field__control--figures" />
        </label>
      </div>

      @if (notice(); as n) {
        <p role="alert" class="text-sm font-semibold" [ngClass]="n.error ? 'text-shopper-danger' : 'text-shopper-success'">{{ n.text }}</p>
      }

      <ul class="divide-y divide-shopper-border">
        @for (line of lines(); track line.staff_id) {
          <li class="flex flex-wrap items-center justify-between gap-3 py-3">
            <span class="min-w-[8rem] flex-1 break-words font-bold text-shopper-text">{{ line.full_name }}</span>
            <dl class="flex flex-wrap gap-4 text-sm text-shopper-text">
              <div><dt class="text-xs text-shopper-muted">{{ 'staff.pay.salary' | transloco }}</dt><dd>{{ line.monthly_salary === null ? '—' : (line.monthly_salary | number:'1.2-2') }}</dd></div>
              <div><dt class="text-xs text-shopper-muted">{{ 'staff.pay.paid' | transloco }}</dt><dd>{{ line.paid | number:'1.2-2' }}</dd></div>
              <div><dt class="text-xs text-shopper-muted">{{ 'staff.pay.left' | transloco }}</dt><dd>{{ line.left === null ? '—' : (line.left | number:'1.2-2') }}</dd></div>
            </dl>
            <app-shopper-button variant="outline" size="sm" (btnClick)="open(line)">{{ 'staff.pay.pay' | transloco }}</app-shopper-button>
          </li>
        }
      </ul>

      @if (paying(); as line) {
        <form (ngSubmit)="pay()" class="form-grid md:grid-cols-3 border-t border-shopper-border pt-3">
          <p class="md:col-span-3 break-words font-bold text-shopper-text">{{ line.full_name }}</p>
          <label class="field">
            <span class="field__label">{{ 'staff.pay.kind' | transloco }}</span>
            <select [(ngModel)]="kind" name="payKind" class="field__control">
              <option value="salary">{{ 'staff.pay.kinds.salary' | transloco }}</option>
              <option value="advance">{{ 'staff.pay.kinds.advance' | transloco }}</option>
            </select>
          </label>
          <label class="field">
            <span class="field__label">{{ 'invoices.moneyAmount' | transloco }}</span>
            <input [(ngModel)]="amount" name="payAmount" type="number" min="0" step="0.01" class="field__control field__control--figures" />
          </label>
          <label class="field">
            <span class="field__label">{{ 'expenses.paidFrom' | transloco }}</span>
            <select [(ngModel)]="method" name="payMethod" class="field__control">
              @for (m of methods; track m) {
                <option [value]="m">{{ 'invoices.methods.' + m | transloco }}</option>
              }
            </select>
          </label>
          @if (isBank(method)) {
          <app-bank-account-picker [(accountId)]="bankAccount" />
          }
          <div class="form-actions">
            <app-shopper-button variant="outline" [disabled]="saving()" (btnClick)="paying.set(null)">{{ 'branches.cancel' | transloco }}</app-shopper-button>
            <app-shopper-button type="submit" variant="primary" [loading]="saving()">{{ 'products.save' | transloco }}</app-shopper-button>
          </div>
        </form>
      }
    </section>
  `,
})
export class StaffPayComponent implements OnInit {
  private readonly http = inject(HttpClient);
  private readonly i18n = inject(TranslocoService);
  private readonly base = `${environment.apiBaseUrl}/v1/tenant/staff`;

  readonly methods = PAY_METHODS;
  bankAccount: string | null = null;
  readonly isBank = isBankMethod;
  month = signal(shopToday().slice(0, 7));
  lines = signal<PayLine[]>([]);
  paying = signal<PayLine | null>(null);
  saving = signal(false);
  notice = signal<{ text: string; error: boolean } | null>(null);
  kind: 'salary' | 'advance' = 'salary';
  method: PayMethod = 'cash';
  amount: number | null = null;
  /** Made when the form opens and kept on a retry, so the API records it once. */
  private readonly request = new RequestKey();

  ngOnInit() {
    this.load();
  }

  setMonth(month: string) {
    if (!month) return;
    this.month.set(month);
    this.lines.set([]);
    this.paying.set(null);
    this.notice.set(null);
    this.load();
  }

  load() {
    const month = this.month();
    this.http.get<{ items: PayLine[] }>(`${this.base}/pay`, { params: { month: `${month}-01` } }).subscribe({
      // A late answer for another month must not replace this one.
      next: (res) => { if (month === this.month()) this.lines.set(res?.items ?? []); },
      error: () => {
        if (month !== this.month()) return;
        this.lines.set([]);
        this.notice.set({ text: this.i18n.translate('staff.pay.loadFailed'), error: true });
      },
    });
  }

  open(line: PayLine) {
    this.request.reset();
    this.kind = 'salary';
    this.method = 'cash';
    this.bankAccount = null;
    this.amount = Number(line.left) > 0 ? Number(line.left) : null;
    this.notice.set(null);
    this.paying.set(line);
  }

  pay() {
    const line = this.paying();
    if (!line || this.saving()) return;
    if (!this.amount || this.amount <= 0) {
      this.notice.set({ text: this.i18n.translate('staff.pay.validation'), error: true });
      return;
    }
    // Paying more than is left is allowed, after a question.
    if (line.left !== null && this.amount > Number(line.left)
      && !window.confirm(this.i18n.translate('staff.pay.confirmMore', { left: Math.max(0, Number(line.left)) }))) {
      return;
    }
    this.saving.set(true);
    this.notice.set(null);
    const values = {
      amount: this.amount,
      pay_kind: this.kind,
      pay_month: `${this.month()}-01`,
      payment_method: this.method,
      ...bankRef(this.method, this.bankAccount),
    };
    this.http.post(`${this.base}/${line.staff_id}/payments`, {
      ...values,
      request_id: this.request.for({ staff: line.staff_id, ...values }),
    }).subscribe({
      next: () => {
        this.saving.set(false);
        this.paying.set(null);
        this.notice.set({ text: this.i18n.translate('staff.pay.saved'), error: false });
        this.load();
      },
      error: (err: unknown) => {
        this.saving.set(false);
        if (lostResponse(err)) this.load();
        const detail = err instanceof HttpErrorResponse && typeof err.error?.detail === 'string' ? err.error.detail : null;
        this.notice.set({ text: detail ?? this.i18n.translate('staff.pay.saveFailed'), error: true });
      },
    });
  }
}
