import { CommonModule } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Subscription } from 'rxjs';
import { Component, EventEmitter, Input, OnChanges, Output, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslocoPipe, TranslocoService } from '@ngneat/transloco';

import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { newRequestId } from '../invoices/invoice.service';
import { AdminPlatformService, PlatformBilling, PlatformPayment, PlatformTenantRow } from './admin-platform.service';

function dhakaToday(): string {
  return new Intl.DateTimeFormat('en-CA', { timeZone: 'Asia/Dhaka' }).format(new Date());
}

/** One shop's plan, trial end and payments, for the platform admin. */
@Component({
  selector: 'app-admin-billing',
  host: { class: 'block my-6' },
  standalone: true,
  imports: [CommonModule, FormsModule, TranslocoPipe, ShopperButtonComponent],
  template: `
    <section class="rounded-3xl border border-shopper-border bg-shopper-bg p-6 space-y-6" aria-labelledby="billing-title">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <h3 id="billing-title" class="text-lg font-black">{{ 'admin.billing.title' | transloco: { code: shop.subdomain } }}</h3>
        <app-shopper-button variant="ghost" (btnClick)="closed.emit()">{{ 'admin.billing.close' | transloco }}</app-shopper-button>
      </div>
      @if (error()) {
        <div role="alert" class="notice notice--error">{{ error()! | transloco }}</div>
      }
      @if (data(); as b) {
        <p class="text-sm text-shopper-muted">
          {{ 'admin.billing.paidUntil' | transloco }}:
          <strong>{{ b.subscription?.paid_until ? (b.subscription!.paid_until | date: 'dd/MM/yyyy' : '+0600') : '—' }}</strong>
        </p>

        <form class="form-row" (ngSubmit)="savePlan()">
          <label class="field"><span>{{ 'admin.billing.plan' | transloco }}</span>
            <input class="field__control" name="plan" [(ngModel)]="plan" required maxlength="100" /></label>
          <label class="field"><span>{{ 'admin.billing.fee' | transloco }}</span>
            <input class="field__control" type="number" min="0" step="0.01" name="fee" [(ngModel)]="fee" required /></label>
          <label class="field"><span>{{ 'admin.billing.trialEnd' | transloco }}</span>
            <input class="field__control" type="date" name="trialEnd" [(ngModel)]="trialEnd" /></label>
          <app-shopper-button type="submit" variant="secondary" [disabled]="busy() || !plan.trim() || fee === null">
            {{ 'admin.billing.savePlan' | transloco }}
          </app-shopper-button>
        </form>

        <form class="form-row" (ngSubmit)="pay()" (input)="requestId = newId()">
          <label class="field"><span>{{ 'admin.billing.amount' | transloco }}</span>
            <input class="field__control" type="number" min="0.01" step="0.01" name="amount" [(ngModel)]="amount" required /></label>
          <label class="field"><span>{{ 'admin.billing.method' | transloco }}</span>
            <input class="field__control" name="method" [(ngModel)]="method" required maxlength="40" /></label>
          <label class="field"><span>{{ 'admin.billing.reference' | transloco }}</span>
            <input class="field__control" name="reference" [(ngModel)]="reference" maxlength="100" /></label>
          <label class="field"><span>{{ 'admin.billing.date' | transloco }}</span>
            <input class="field__control" type="date" name="paidOn" [(ngModel)]="paidOn" required /></label>
          <label class="field"><span>{{ 'admin.billing.months' | transloco }}</span>
            <input class="field__control" type="number" min="1" max="120" step="1" name="months" [(ngModel)]="months" required /></label>
          @if (b.status === 'suspended') {
            <label class="flex items-center gap-2 text-sm">
              <input type="checkbox" name="reactivate" [(ngModel)]="reactivate" />
              {{ 'admin.billing.reactivate' | transloco }}
            </label>
          }
          <app-shopper-button type="submit" [disabled]="busy() || !amount || !method.trim() || !paidOn || !months">
            {{ 'admin.billing.addPayment' | transloco }}
          </app-shopper-button>
        </form>

        <ul class="divide-y divide-shopper-border text-sm">
          @for (p of b.payments; track p.id) {
            <li class="flex flex-wrap items-center justify-between gap-2 py-2">
              <span [class.line-through]="p.cancelled_at">
                {{ p.paid_on }} · ৳{{ p.amount }} · {{ p.method }} {{ p.reference }} ·
                {{ 'admin.billing.monthsCount' | transloco: { count: p.months } }}
              </span>
              @if (p.cancelled_at) {
                <span class="text-shopper-muted">{{ 'admin.billing.cancelled' | transloco }}: {{ p.cancel_reason }}</span>
              } @else {
                <app-shopper-button variant="ghost" [disabled]="busy()" (btnClick)="cancel(p)">
                  {{ 'admin.billing.cancel' | transloco }}
                </app-shopper-button>
              }
            </li>
          } @empty {
            <li class="py-2 text-shopper-muted">{{ 'admin.billing.noPayments' | transloco }}</li>
          }
        </ul>
      }
    </section>
  `,
})
export class AdminBillingComponent implements OnChanges {
  private readonly api = inject(AdminPlatformService);
  private readonly i18n = inject(TranslocoService);

  @Input({ required: true }) shop!: PlatformTenantRow;
  /** A payment or a new trial date can change the shop's status. */
  @Output() readonly changed = new EventEmitter<void>();
  @Output() readonly closed = new EventEmitter<void>();

  readonly data = signal<PlatformBilling | null>(null);
  readonly error = signal<string | null>(null);
  readonly busy = signal(false);
  readonly newId = newRequestId;

  plan = '';
  fee: number | null = 0;
  trialEnd = '';
  amount: number | null = null;
  method = '';
  reference = '';
  paidOn = dhakaToday();
  months = 1;
  reactivate = false;
  requestId = newRequestId();
  private shownId = '';
  private loading?: Subscription;

  ngOnChanges(): void {
    // The list is reloaded after a payment; only another shop starts over.
    if (this.shop.id === this.shownId) return;
    this.shownId = this.shop.id;
    this.data.set(null);
    this.error.set(null);
    this.resetPayment();
    this.loading?.unsubscribe();
    this.loading = this.api.getBilling(this.shop.id).subscribe({
      next: (b) => this.show(b),
      error: () => this.error.set('admin.loadFailed'),
    });
  }

  savePlan(): void {
    this.send(
      this.api.saveBilling(this.shop.id, {
        plan_name: this.plan.trim(),
        monthly_fee: this.fee ?? 0,
        trial_ends_on: this.trialEnd || null,
      }),
    );
  }

  pay(): void {
    this.send(
      this.api.addPayment(this.shop.id, {
        amount: this.amount ?? 0,
        method: this.method.trim(),
        reference: this.reference.trim(),
        paid_on: this.paidOn,
        months: this.months,
        request_id: this.requestId,
        reactivate: this.reactivate,
      }),
      () => this.resetPayment(),
    );
  }

  cancel(payment: PlatformPayment): void {
    const reason = window.prompt(this.i18n.translate('admin.billing.cancelAsk'))?.trim();
    if (!reason) return;
    this.send(this.api.cancelPayment(this.shop.id, payment.id, reason));
  }

  private send(call: ReturnType<AdminPlatformService['getBilling']>, done?: () => void): void {
    this.busy.set(true);
    this.error.set(null);
    const shopId = this.shop.id;
    call.subscribe({
      next: (b) => {
        this.busy.set(false);
        this.changed.emit();
        if (shopId !== this.shownId) return;
        done?.();
        this.show(b);
      },
      error: (err: unknown) => {
        this.busy.set(false);
        if (shopId !== this.shownId) return;
        const conflict = err instanceof HttpErrorResponse && err.status === 409;
        this.error.set(conflict ? 'admin.billing.conflict' : 'admin.saveFailed');
      },
    });
  }

  private show(b: PlatformBilling): void {
    this.data.set(b);
    this.plan = b.subscription?.plan_name ?? 'Standard';
    this.fee = Number(b.subscription?.monthly_fee ?? 0);
    this.trialEnd = b.trial_ends_on ?? '';
  }

  private resetPayment(): void {
    this.amount = null;
    this.reference = '';
    this.paidOn = dhakaToday();
    this.months = 1;
    this.reactivate = false;
    this.requestId = newRequestId();
  }
}
