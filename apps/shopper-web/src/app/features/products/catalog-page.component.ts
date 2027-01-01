import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { TranslocoPipe } from '@ngneat/transloco';

import { LocaleService } from '../../core/i18n/locale.service';
import { TenantSettingsStore } from '../../core/tenant/tenant-settings.store';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { Catalog, CatalogCategory, CatalogImportResult, CatalogService } from './catalog.service';

/** Standard items the shop can copy into its own products: all, by category or one by one. */
@Component({
  selector: 'app-catalog-page',
  standalone: true,
  imports: [FormsModule, RouterLink, TranslocoPipe, ShopperButtonComponent],
  templateUrl: './catalog-page.component.html',
})
export class CatalogPageComponent implements OnInit {
  private readonly api = inject(CatalogService);
  readonly locale = inject(LocaleService);

  readonly catalog = signal<Catalog | null>(null);
  readonly query = signal('');
  /** A brand name, '' for every item, or '-' for items without a brand. */
  readonly brand = signal('');
  readonly selected = signal<ReadonlySet<string>>(new Set());
  readonly saving = signal(false);
  readonly error = signal<string | null>(null);
  readonly result = signal<CatalogImportResult | null>(null);

  readonly brands = computed(() => {
    const items = (this.catalog()?.categories ?? []).flatMap((c) => c.items);
    return [...new Set(items.flatMap((i) => i.brand ?? []))].sort((a, b) => a.localeCompare(b));
  });

  /** Categories with the items that match the search and the brand. */
  readonly shown = computed<CatalogCategory[]>(() => {
    const needle = this.query().trim().toLowerCase();
    const all = this.catalog()?.categories ?? [];
    const brand = this.brand();
    if (!needle && !brand) return all;
    return all
      .map((c) => ({
        ...c,
        items: c.items.filter(
          (i) =>
            (!brand || (i.brand ?? '-') === brand) &&
            [i.name_en, i.name_bn, i.sku, i.brand, i.manufacturer].some((v) => v?.toLowerCase().includes(needle)),
        ),
      }))
      .filter((c) => c.items.length);
  });

  prices: Record<string, number | null> = {};
  private readonly shop = inject(TenantSettingsStore);
  private typedVat: number | null | undefined;

  /** The shop's default rate, until someone types another one. */
  get vatRate(): number | null {
    return this.typedVat === undefined ? Number(this.shop.settings()?.default_vat_rate_pct ?? 0) : this.typedVat;
  }
  set vatRate(rate: number | null) {
    this.typedVat = rate;
  }
  expenseCategories = false;

  ngOnInit(): void {
    this.load();
  }

  load(): void {
    this.api.load().subscribe({
      next: (catalog) => this.catalog.set(catalog),
      error: () => this.error.set('catalog.loadFailed'),
    });
  }

  name(row: { name_en: string; name_bn: string }): string {
    return this.locale.activeLang() === 'bn' ? row.name_bn : row.name_en;
  }

  /** SKUs in these categories that the shop does not have yet. */
  private open(categories: CatalogCategory[]): string[] {
    return categories.flatMap((c) => c.items.filter((i) => !i.imported).map((i) => i.sku));
  }

  selectedIn(category: CatalogCategory): number {
    return category.items.filter((i) => this.selected().has(i.sku)).length;
  }

  allSelected(category: CatalogCategory): boolean {
    const open = this.open([category]);
    return open.length > 0 && open.every((sku) => this.selected().has(sku));
  }

  hasOpen(category: CatalogCategory): boolean {
    return this.open([category]).length > 0;
  }

  toggle(sku: string): void {
    this.selected.update((s) => {
      const next = new Set(s);
      if (!next.delete(sku)) next.add(sku);
      return next;
    });
  }

  private setMany(skus: string[], on: boolean): void {
    this.selected.update((s) => {
      const next = new Set(s);
      for (const sku of skus) {
        if (on) next.add(sku);
        else next.delete(sku);
      }
      return next;
    });
  }

  toggleCategory(category: CatalogCategory): void {
    this.setMany(this.open([category]), !this.allSelected(category));
  }

  selectAll(): void {
    this.setMany(this.open(this.shown()), true);
  }

  clear(): void {
    this.selected.set(new Set());
  }

  submit(): void {
    const skus = [...this.selected()];
    if (!skus.length && !this.expenseCategories) return;
    const prices: Record<string, number> = {};
    for (const sku of skus) {
      const price = this.prices[sku];
      if (price != null && price > 0) prices[sku] = price;
    }
    this.error.set(null);
    this.result.set(null);
    this.saving.set(true);
    this.api
      .import({ skus, prices, vat_rate_pct: this.vatRate ?? Number(this.shop.settings()?.default_vat_rate_pct ?? 0), expense_categories: this.expenseCategories })
      .subscribe({
        next: (result) => {
          this.saving.set(false);
          this.result.set(result);
          this.selected.set(new Set());
          this.prices = {};
          this.expenseCategories = false;
          this.load();
        },
        error: () => {
          this.saving.set(false);
          this.error.set('catalog.importFailed');
        },
      });
  }
}
