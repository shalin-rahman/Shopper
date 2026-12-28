import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { Component, OnInit, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { TranslocoPipe, TranslocoService } from '@ngneat/transloco';

import { environment } from '../../../environments/environment';
import { platformToken } from '../../core/auth/auth.service';
import { SHOPPER_ADMIN_KEY_STORAGE } from '../../core/http/shopper-admin.interceptor';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';

interface Shops { statuses: Record<string, number>; months: { month: string; new: number; suspended: number; deleted: number }[] }
interface Billing {
  income: { month: string; plan: string | null; amount: string }[];
  expected_monthly: string;
  trials_ending: { code: string; name: string; ends_on: string }[];
  past_due: { code: string; name: string; days_overdue: number | null; suspends_on: string | null }[];
}
interface Activity {
  sales_months: string[];
  shops: {
    code: string; name: string; status: string; database: 'own' | 'shared'; available: boolean;
    last_sale: string | null; invoices_30d: number | null; active_staff: number | null;
    branches: number | null; products: number | null;
    agreed: boolean; sales: { month: string; amount: string }[] | null;
  }[];
}
interface Changes { changes: { at: string; code: string | null; from_status: string | null; to_status: string; by: string | null }[] }

type ReportName = 'shops' | 'billing' | 'activity' | 'changes';

@Component({
  selector: 'app-admin-reports',
  standalone: true,
  imports: [CommonModule, RouterLink, TranslocoPipe, ShopperButtonComponent],
  template: `
    <div class="space-y-8">
      <div class="flex flex-wrap items-center justify-between gap-4">
        <h2 class="text-3xl font-black tracking-tighter text-shopper-text">{{ 'admin.reports.title' | transloco }}</h2>
        <a routerLink="/admin/tenants" class="font-bold text-shopper-primary underline">{{ 'admin.reports.back' | transloco }}</a>
      </div>
      @if (!signedIn) {
        <p class="notice">{{ 'admin.reports.needKey' | transloco }}</p>
      }
      @if (failed()) {
        <p class="notice notice--error" role="alert">{{ 'admin.reports.failed' | transloco }}</p>
      }

      @if (shops(); as r) {
        <section class="space-y-3">
          <ng-container *ngTemplateOutlet="head; context: { $implicit: 'shops' }" />
          <p class="flex flex-wrap gap-x-4">
            @for (s of r.statuses | keyvalue; track s.key) {
              <span class="whitespace-nowrap">{{ 'admin.reports.status.' + s.key | transloco }}: <strong>{{ s.value }}</strong></span>
            }
          </p>
          <div class="overflow-x-auto">
            <table class="w-full text-sm text-left">
              <tr><th>{{ 'admin.reports.month' | transloco }}</th><th>{{ 'admin.reports.new' | transloco }}</th>
                <th>{{ 'admin.reports.status.suspended' | transloco }}</th><th>{{ 'admin.reports.status.deleted' | transloco }}</th></tr>
              @for (m of r.months; track m.month) {
                <tr><td>{{ m.month }}</td><td>{{ m.new }}</td><td>{{ m.suspended }}</td><td>{{ m.deleted }}</td></tr>
              }
            </table>
          </div>
        </section>
      }

      @if (billing(); as r) {
        <section class="space-y-3">
          <ng-container *ngTemplateOutlet="head; context: { $implicit: 'billing' }" />
          <p>{{ 'admin.reports.expected' | transloco }}: <strong>৳{{ r.expected_monthly }}</strong></p>
          <div class="overflow-x-auto">
            <table class="w-full text-sm text-left">
              <tr><th>{{ 'admin.reports.month' | transloco }}</th><th>{{ 'admin.reports.plan' | transloco }}</th>
                <th>{{ 'admin.reports.income' | transloco }}</th></tr>
              @for (i of r.income; track $index) {
                <tr><td>{{ i.month }}</td><td>{{ i.plan ?? '—' }}</td><td>৳{{ i.amount }}</td></tr>
              }
            </table>
          </div>
          <h4 class="font-bold">{{ 'admin.reports.trials' | transloco }}</h4>
          <ul>
            @for (t of r.trials_ending; track t.code) {
              <li><strong>{{ t.code }}</strong> · {{ t.ends_on | date: 'dd/MM/yyyy' }}</li>
            } @empty { <li class="muted">{{ 'admin.reports.none' | transloco }}</li> }
          </ul>
          <h4 class="font-bold">{{ 'admin.reports.pastDue' | transloco }}</h4>
          <ul>
            @for (p of r.past_due; track p.code) {
              <li><strong>{{ p.code }}</strong>
                @if (p.suspends_on) {
                  · {{ 'admin.reports.overdue' | transloco: { days: p.days_overdue } }}
                  · {{ 'admin.reports.suspendsOn' | transloco: { date: (p.suspends_on | date: 'dd/MM/yyyy') } }}
                }
              </li>
            } @empty { <li class="muted">{{ 'admin.reports.none' | transloco }}</li> }
          </ul>
        </section>
      }

      @if (activity(); as r) {
        <section class="space-y-3">
          <ng-container *ngTemplateOutlet="head; context: { $implicit: 'activity' }" />
          <div class="overflow-x-auto">
            <table class="w-full text-sm text-left whitespace-nowrap">
              <tr>
                @for (column of columns; track column) { <th class="pr-3">{{ 'admin.reports.' + column | transloco }}</th> }
                @for (month of r.sales_months; track month) { <th class="pr-3">{{ 'admin.reports.sales' | transloco }} {{ month }}</th> }
              </tr>
              @for (s of r.shops; track s.code) {
                <tr>
                  <td class="pr-3"><strong>{{ s.code }}</strong></td>
                  <td class="pr-3">{{ 'admin.reports.status.' + s.status | transloco }}</td>
                  <td class="pr-3">{{ 'admin.reports.' + s.database | transloco }}</td>
                  @if (s.available) {
                    <td class="pr-3">{{ s.last_sale ? (s.last_sale | date: 'dd/MM/yyyy') : '—' }}</td>
                    <td class="pr-3">{{ s.invoices_30d }}</td><td class="pr-3">{{ s.active_staff }}</td>
                    <td class="pr-3">{{ s.branches }}</td><td class="pr-3">{{ s.products }}</td>
                    @if (s.sales) {
                      @for (m of s.sales; track m.month) { <td class="pr-3">৳{{ m.amount }}</td> }
                    } @else {
                      <td [attr.colspan]="r.sales_months.length">{{ 'admin.reports.notAgreed' | transloco }}</td>
                    }
                  } @else {
                    <td [attr.colspan]="5 + r.sales_months.length">{{ 'admin.reports.notAvailable' | transloco }}</td>
                  }
                </tr>
              }
            </table>
          </div>
        </section>
      }

      @if (changes(); as r) {
        <section class="space-y-3">
          <ng-container *ngTemplateOutlet="head; context: { $implicit: 'changes' }" />
          <ul class="divide-list">
            @for (c of r.changes; track $index) {
              <li class="py-2 text-sm">
                <strong>{{ c.code ?? '—' }}</strong> ·
                {{ c.from_status ? ('admin.reports.status.' + c.from_status | transloco) : '—' }} →
                {{ 'admin.reports.status.' + c.to_status | transloco }} ·
                {{ c.at | date: 'dd/MM/yyyy HH:mm' : '+0600' }} · {{ c.by ?? '—' }}
              </li>
            } @empty { <li class="muted">{{ 'admin.reports.none' | transloco }}</li> }
          </ul>
        </section>
      }
    </div>

    <ng-template #head let-name>
      <div class="flex flex-wrap items-center justify-between gap-2">
        <h3 class="section-title">{{ 'admin.reports.' + name + 'Title' | transloco }}</h3>
        <app-shopper-button variant="secondary" [disabled]="downloading() === name" (btnClick)="download(name)">
          {{ 'admin.reports.excel' | transloco }}
        </app-shopper-button>
      </div>
    </ng-template>
  `,
})
export class AdminReportsComponent implements OnInit {
  private readonly http = inject(HttpClient);
  private readonly transloco = inject(TranslocoService);
  private readonly base = `${environment.apiBaseUrl}/v1/admin/reports`;

  readonly columns = ['code', 'state', 'database', 'lastSale', 'invoices', 'staff', 'branches', 'products'];
  readonly signedIn = platformToken() !== null || !!sessionStorage.getItem(SHOPPER_ADMIN_KEY_STORAGE);
  readonly shops = signal<Shops | null>(null);
  readonly billing = signal<Billing | null>(null);
  readonly activity = signal<Activity | null>(null);
  readonly changes = signal<Changes | null>(null);
  readonly failed = signal(false);
  readonly downloading = signal<ReportName | null>(null);

  ngOnInit(): void {
    if (!this.signedIn) return;
    this.load<Shops>('shops', (r) => this.shops.set(r));
    this.load<Billing>('billing', (r) => this.billing.set(r));
    this.load<Activity>('activity', (r) => this.activity.set(r));
    this.load<Changes>('changes', (r) => this.changes.set(r));
  }

  download(name: ReportName): void {
    this.downloading.set(name);
    const params = { format: 'xlsx', lang: this.transloco.getActiveLang() };
    this.http.get(`${this.base}/${name}`, { params, responseType: 'blob' }).subscribe({
      next: (blob) => {
        const href = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = href;
        link.download = `platform-${name}.xlsx`;
        link.click();
        URL.revokeObjectURL(href);
        this.downloading.set(null);
      },
      error: () => {
        this.failed.set(true);
        this.downloading.set(null);
      },
    });
  }

  private load<T>(name: ReportName, keep: (report: T) => void): void {
    this.http.get<T>(`${this.base}/${name}`).subscribe({ next: keep, error: () => this.failed.set(true) });
  }
}
