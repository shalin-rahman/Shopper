import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { TranslocoPipe } from '@ngneat/transloco';

import { environment } from '../../../environments/environment';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';

export interface MarketplaceItem {
  id: string;
  sku: string;
  name_en: string;
  name_bn: string;
  sell_price?: string | number | null;
  mrp?: string | number | null;
  unit?: string;
  tenant_subdomain: string;
}

@Component({
  selector: 'app-marketplace-page',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink, TranslocoPipe, ShopperButtonComponent],
  template: `
    <div class="min-h-screen bg-shopper-bg px-4 py-10">
      <div class="mx-auto max-w-6xl space-y-8">
        <div class="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 class="text-3xl font-black tracking-tighter text-shopper-text uppercase">{{ 'marketplace.title' | transloco }}</h1>
            <p class="text-sm font-medium text-shopper-muted">{{ 'marketplace.subtitle' | transloco }}</p>
          </div>
          <a routerLink="/login" class="text-sm font-bold text-shopper-primary hover:underline">
            {{ 'login.submit' | transloco }}
          </a>
        </div>

        <form class="flex flex-wrap gap-3" (ngSubmit)="search()">
          <input
            type="search"
            name="q"
            [(ngModel)]="query"
            [placeholder]="'marketplace.searchPlaceholder' | transloco"
            class="field__control flex-1 min-w-[220px]"
          />
          <app-shopper-button type="submit" [loading]="loading()">
            {{ 'marketplace.searchBtn' | transloco }}
          </app-shopper-button>
        </form>

        @if (loading()) {
          <div class="flex justify-center py-16">
            <div class="h-8 w-8 animate-spin rounded-full border-b-2 border-shopper-primary"></div>
          </div>
        } @else if (items().length === 0) {
          <div class="rounded-3xl border border-shopper-border bg-shopper-surface p-12 text-center text-sm text-shopper-muted">
            {{ 'marketplace.empty' | transloco }}
          </div>
        } @else {
          <div class="grid gap-6 sm:grid-cols-2 lg:grid-cols-3">
            @for (item of items(); track item.id) {
              <div class="rounded-3xl border border-shopper-border bg-shopper-surface p-6 shadow-sm space-y-3">
                <div class="flex items-center justify-between gap-2">
                  <span class="rounded-full bg-shopper-primary/10 px-3 py-1 text-xs font-bold text-shopper-primary">
                    {{ item.tenant_subdomain }}
                  </span>
                  <span class="font-mono text-xs text-shopper-muted">{{ item.sku }}</span>
                </div>
                <h2 class="text-lg font-extrabold text-shopper-text">{{ item.name_en }}</h2>
                <p class="text-sm text-shopper-muted">{{ item.name_bn }}</p>
                <div class="flex items-baseline justify-between pt-2 border-t border-shopper-border">
                  <span class="text-xl font-black text-shopper-primary">৳ {{ (item.sell_price ?? item.mrp ?? 0) | number:'1.2-2' }}</span>
                  <span class="text-xs font-semibold text-shopper-muted">{{ item.unit || 'pcs' }}</span>
                </div>
              </div>
            }
          </div>
        }
      </div>
    </div>
  `,
})
export class MarketplacePageComponent implements OnInit {
  private readonly http = inject(HttpClient);
  private readonly base = environment.apiBaseUrl;

  query = '';
  readonly loading = signal(false);
  readonly items = signal<MarketplaceItem[]>([]);

  ngOnInit(): void {
    this.search();
  }

  search(): void {
    this.loading.set(true);
    const q = this.query.trim();
    const url = q
      ? `${this.base}/v1/marketplace/search?q=${encodeURIComponent(q)}`
      : `${this.base}/v1/marketplace/search`;

    this.http.get<{ items: MarketplaceItem[] } | MarketplaceItem[]>(url).subscribe({
      next: (res) => {
        const list = Array.isArray(res) ? res : res?.items ?? [];
        this.items.set(list);
        this.loading.set(false);
      },
      error: () => {
        this.items.set([]);
        this.loading.set(false);
      },
    });
  }
}
