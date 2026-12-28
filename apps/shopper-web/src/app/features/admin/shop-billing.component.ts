import { HttpClient } from '@angular/common/http';
import { CommonModule } from '@angular/common';
import { Component, OnInit, inject, signal } from '@angular/core';
import { TranslocoPipe } from '@ngneat/transloco';

import { environment } from '../../../environments/environment';

export interface ShopBilling {
  status: string;
  plan_name: string | null;
  monthly_fee: string | null;
  paid_until: string | null;
  trial_ends_on: string | null;
  ends_on: string | null;
  days_left: number | null;
}

/** A notice is shown from this many days before the trial or the paid time ends. */
export const NOTICE_DAYS = 7;

/** The shop's own plan, for its admin. The settings page shows it to admins only. */
@Component({
  selector: 'app-shop-billing',
  standalone: true,
  imports: [CommonModule, TranslocoPipe],
  template: `
    @if (billing(); as b) {
      @if (b.plan_name || b.ends_on) {
        <section class="rounded-2xl border border-shopper-border p-4 space-y-2" aria-labelledby="shop-billing-title">
          <h2 id="shop-billing-title" class="font-bold">{{ 'settings.billing.title' | transloco }}</h2>
          @if (b.days_left !== null && b.days_left <= noticeDays) {
            <p role="alert" class="notice notice--error">
              @if (b.days_left < 0) {
                {{ 'settings.billing.ended' | transloco }}
              } @else {
                {{ 'settings.billing.endsSoon' | transloco: { count: b.days_left } }}
              }
            </p>
          }
          <dl class="grid grid-cols-2 gap-1 text-sm">
            @if (b.plan_name) {
              <dt class="muted">{{ 'settings.billing.plan' | transloco }}</dt>
              <dd>{{ b.plan_name }} · ৳{{ b.monthly_fee }}</dd>
            }
            @if (b.paid_until) {
              <dt class="muted">{{ 'settings.billing.paidUntil' | transloco }}</dt>
              <dd>{{ b.paid_until | date: 'dd/MM/yyyy' }}</dd>
            }
            @if (b.status === 'trialing' && b.trial_ends_on) {
              <dt class="muted">{{ 'settings.billing.trialEnds' | transloco }}</dt>
              <dd>{{ b.trial_ends_on | date: 'dd/MM/yyyy' }}</dd>
            }
            @if (b.days_left !== null && b.days_left >= 0) {
              <dt class="muted">{{ 'settings.billing.daysLeft' | transloco }}</dt>
              <dd>{{ b.days_left }}</dd>
            }
          </dl>
        </section>
      }
    }
  `,
})
export class ShopBillingComponent implements OnInit {
  private readonly http = inject(HttpClient);
  readonly billing = signal<ShopBilling | null>(null);
  readonly noticeDays = NOTICE_DAYS;

  ngOnInit(): void {
    this.http.get<ShopBilling>(`${environment.apiBaseUrl}/v1/tenant/billing`).subscribe({
      next: (b) => this.billing.set(b),
      error: () => this.billing.set(null),
    });
  }
}
