import { HttpClient } from '@angular/common/http';
import { Component, OnInit, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { TranslocoPipe } from '@ngneat/transloco';

import { environment } from '../../../environments/environment';
import { AuthService } from '../../core/auth/auth.service';
import { LocaleService } from '../../core/i18n/locale.service';
import { OFFICE_ROLES } from '../../core/nav/nav-items';
import { shopToday } from '../../core/shop-date';
import { TenantSettingsStore } from '../../core/tenant/tenant-settings.store';

type StatKey = 'sales' | 'salesCount' | 'returns' | 'collected' | 'dueCreated' | 'inventoryValue' | 'vatDue';

interface HomeStatCard {
  key: StatKey;
  icon: string;
  trendKey: string;
}

/** What the page reads of GET /v1/tenant/reports/summary. */
interface SalesSummary {
  sales_count: number;
  sales_total: string;
  after_returns?: boolean;
  returns_total: string;
  due_created: string;
  collected: { received: string; refunded: string }[];
  stock_value: string;
  over_limit_count: number;
  review_count: number;
}

/** A row of GET /v1/tenant/inventory/low-stock. */
interface LowStock {
  product_id: string;
  name_en: string;
  name_bn: string | null;
  unit: string | null;
  quantity: string;
  suggested_qty: string;
}

@Component({
  selector: 'app-home',
  standalone: true,
  imports: [TranslocoPipe, RouterLink],
  templateUrl: './home.component.html',
})
export class HomeComponent implements OnInit {
  private readonly http = inject(HttpClient);
  private readonly auth = inject(AuthService);
  readonly locale = inject(LocaleService);
  private readonly settings = inject(TenantSettingsStore);
  private readonly reports = `${environment.apiBaseUrl}/v1/tenant/reports`;

  /** The API gives these totals only to the office roles. */
  readonly showStats = (OFFICE_ROLES as (string | null)[]).includes(this.auth.role());

  readonly cards: HomeStatCard[] = [
    { key: 'sales', icon: '📈', trendKey: 'home.trendLive' },
    { key: 'salesCount', icon: '📄', trendKey: 'home.trendLive' },
    { key: 'returns', icon: '↩️', trendKey: 'home.trendLive' },
    { key: 'collected', icon: '💵', trendKey: 'home.trendLive' },
    { key: 'dueCreated', icon: '⏳', trendKey: 'home.trendLive' },
    { key: 'inventoryValue', icon: '📦', trendKey: 'home.trendStable' },
    { key: 'vatDue', icon: '🏦', trendKey: 'home.trendLive' },
  ];
  /** A total that has not arrived is missing here, so it is never shown as 0. */
  readonly stats = signal<Partial<Record<StatKey, number>>>({});
  /** This month's sales above a customer's credit limit, and the list of them. */
  readonly overLimit = signal(0);
  /** The key of the text that says which sales the card counts. */
  readonly salesNote = signal<string | null>(null);
  readonly review = signal(0);
  readonly overLimitList = { over_limit: true, date_from: `${shopToday().slice(0, 8)}01`, date_to: shopToday() };
  readonly reviewList = { review: true, date_from: this.overLimitList.date_from, date_to: this.overLimitList.date_to };

  /** Products of the branch to order again. */
  readonly lowStock = signal<LowStock[]>([]);

  ngOnInit(): void {
    if (!this.showStats) return;
    this.loadStats();
    if (this.settings.moduleOn('inventory')) this.loadLowStock();
  }

  private loadLowStock(): void {
    this.http.get<LowStock[]>(`${environment.apiBaseUrl}/v1/tenant/inventory/low-stock`).subscribe({
      next: (rows) => this.lowStock.set(Array.isArray(rows) ? rows : []),
      error: () => {},
    });
  }

  productName(row: LowStock): string {
    return (this.locale.activeLang() === 'bn' && row.name_bn) || row.name_en;
  }

  private loadStats(): void {
    const today = shopToday();
    const monthStart = `${today.slice(0, 8)}01`;

    this.http
      .get<SalesSummary>(`${this.reports}/summary`, { params: { date_from: monthStart, date_to: today } })
      .subscribe({
        next: (s) => {
          this.salesNote.set(s.after_returns ? 'reports.sales.afterReturns' : 'reports.sales.beforeReturns');
          this.overLimit.set(s.over_limit_count ?? 0);
          this.review.set(s.review_count ?? 0);
          this.add({
            sales: Number(s.sales_total),
            salesCount: s.sales_count,
            returns: Number(s.returns_total),
            collected: s.collected.reduce((sum, m) => sum + Number(m.received) - Number(m.refunded), 0),
            dueCreated: Number(s.due_created),
            inventoryValue: Number(s.stock_value),
          });
        },
        error: () => {},
      });

    this.http
      .get<{ total_vat_amount: string }>(`${this.reports}/vat-register`, {
        params: { start_date: monthStart, end_date: today },
      })
      .subscribe({
        next: (vat) => this.add({ vatDue: Number(vat.total_vat_amount) }),
        error: () => {},
      });
  }

  private add(values: Partial<Record<StatKey, number>>): void {
    this.stats.update((all) => ({ ...all, ...values }));
  }

  formattedValue(key: StatKey): string {
    const value = this.stats()[key];
    if (value === undefined) return '—';
    return key === 'salesCount' ? this.locale.formatDecimal(value, 0) : this.locale.formatCurrency(value);
  }
}
