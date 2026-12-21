import { HttpClient } from '@angular/common/http';
import { Component, OnInit, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { TranslocoPipe } from '@ngneat/transloco';

import { environment } from '../../../environments/environment';
import { LocaleService } from '../../core/i18n/locale.service';

export interface HomeStatCard {
  label: string;
  value: number;
  isCurrency?: boolean;
  icon: string;
  trend: string;
  trendKey?: string;
}

@Component({
  selector: 'app-home',
  standalone: true,
  imports: [TranslocoPipe, RouterLink],
  templateUrl: './home.component.html',
})
export class HomeComponent implements OnInit {
  private readonly http = inject(HttpClient);
  readonly locale = inject(LocaleService);
  private readonly base = environment.apiBaseUrl;

  readonly stats = signal<HomeStatCard[]>([
    { label: 'home.stats.sales', value: 0, isCurrency: true, icon: '📈', trend: '', trendKey: 'home.trendLive' },
    { label: 'home.stats.activeInvoices', value: 0, isCurrency: false, icon: '📄', trend: '', trendKey: 'home.trendLive' },
    { label: 'home.stats.inventoryValue', value: 0, isCurrency: true, icon: '📦', trend: '', trendKey: 'home.trendStable' },
    { label: 'home.stats.vatDue', value: 0, isCurrency: true, icon: '🏦', trend: '', trendKey: 'home.trendLive' },
  ]);

  readonly sampleAmount = 12_34_567.89;

  ngOnInit(): void {
    this.loadLiveStats();
  }

  loadLiveStats(): void {
    const now = new Date();
    const monthStart = new Date(now.getFullYear(), now.getMonth(), 1).toISOString().slice(0, 10);
    const today = now.toISOString().slice(0, 10);

    this.http.get<any[]>(`${this.base}/v1/tenant/invoices?limit=100`).subscribe({
      next: (rows) => {
        const list = Array.isArray(rows) ? rows : [];
        let monthlySales = 0;
        let activeCount = 0;
        for (const inv of list) {
          if (inv.status !== 'cancelled' && inv.status !== 'draft') {
            activeCount += 1;
            if (typeof inv.created_at === 'string' && inv.created_at.slice(0, 10) >= monthStart) {
              monthlySales += Number(inv.total_amount ?? 0) || 0;
            }
          }
        }
        this.updateCard('home.stats.sales', monthlySales);
        this.updateCard('home.stats.activeInvoices', activeCount);
      },
      error: () => {},
    });

    this.http.get<any>(`${this.base}/v1/tenant/reports/stock-valuation`).subscribe({
      next: (res) => {
        if (res && !Array.isArray(res) && res.total_inventory_value !== undefined) {
          this.updateCard('home.stats.inventoryValue', Number(res.total_inventory_value) || 0);
        }
      },
      error: () => {},
    });

    this.http
      .get<any>(`${this.base}/v1/tenant/reports/vat-register?start_date=${monthStart}&end_date=${today}`)
      .subscribe({
        next: (res) => {
          if (res && !Array.isArray(res) && res.total_vat_amount !== undefined) {
            this.updateCard('home.stats.vatDue', Number(res.total_vat_amount) || 0);
          }
        },
        error: () => {},
      });
  }

  private updateCard(label: string, value: number): void {
    this.stats.update((cards) =>
      cards.map((c) => (c.label === label ? { ...c, value } : c)),
    );
  }

  formattedValue(card: HomeStatCard): string {
    return card.isCurrency === false
      ? this.locale.formatDecimal(card.value, 0)
      : this.locale.formatCurrency(card.value);
  }

  formattedCurrency(amt: number): string {
    return this.locale.formatCurrency(amt);
  }

  formattedDecimal(): string {
    return this.locale.formatDecimal(this.sampleAmount);
  }
}
