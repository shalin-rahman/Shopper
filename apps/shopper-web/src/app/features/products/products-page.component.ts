import { CommonModule } from '@angular/common';
import { Component, computed, inject, OnDestroy, OnInit, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { TranslocoPipe, TranslocoService } from '@ngneat/transloco';

import { AuthService } from '../../core/auth/auth.service';
import { isManager } from '../../core/nav/nav-items';

import { LocaleService } from '../../core/i18n/locale.service';
import { TenantSettingsStore } from '../../core/tenant/tenant-settings.store';
import { ProductEditComponent } from './product-edit.component';
import { Brand, Product, ProductService, isLowStock } from './product.service';
import { ListPagerComponent, ListSearchComponent } from '../../shared/components/list-controls.component';
import { PagedList } from '../../shared/paged-list';

import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { ShopperDataGridComponent } from '../../shared/components/shopper-data-grid.component';

@Component({
  selector: 'app-products-page',
  standalone: true,
  imports: [ListSearchComponent, ListPagerComponent, 
    CommonModule, 
    FormsModule, 
    TranslocoPipe, 
    RouterLink,
    ProductEditComponent,
    ShopperButtonComponent, 
    ShopperDataGridComponent
  ],
  templateUrl: './products-page.component.html',
})
export class ProductsPageComponent implements OnInit, OnDestroy {
  private readonly productsApi = inject(ProductService);
  readonly locale = inject(LocaleService);
  private readonly auth = inject(AuthService);
  private readonly i18n = inject(TranslocoService);

  /** The list, a page at a time; the server does the searching. */
  readonly list = new PagedList<Product>((query) => this.productsApi.page(query));
  readonly items = this.list.items;
  readonly loadError = signal<string | null>(null);
  readonly saving = signal(false);
  readonly formError = signal<string | null>(null);
  /** Ids with a marketplace change in flight, so a second click can't race the first. */
  readonly toggling = signal<ReadonlySet<string>>(new Set());

  /** Products ticked for price tags. None ticked means every product on the page shown. */
  readonly selected = signal<ReadonlySet<string>>(new Set());
  readonly printing = signal(false);
  copies = 1;
  layout: 'roll' | 'a4' = 'a4';

  readonly editing = signal<Product | null>(null);
  readonly isLowStock = isLowStock;
  /** The product variants are being made from. */
  readonly variantOf = signal<Product | null>(null);
  readonly notice = signal<{ created: number; skipped: number } | null>(null);
  variantSizes = '';
  variantColors = '';
  brand = '';
  readonly brands = signal<Brand[]>([]);
  size = '';
  color = '';

  sku = '';
  nameEn = '';
  nameBn = '';
  sellPrice: number | null = null;
  private readonly shop = inject(TenantSettingsStore);
  private typedVat: number | null | undefined;

  /** The shop's default rate, until someone types another one. */
  get vatRate(): number | null {
    return this.typedVat === undefined ? Number(this.shop.settings()?.default_vat_rate_pct ?? 0) : this.typedVat;
  }
  set vatRate(rate: number | null) {
    this.typedVat = rate;
  }

  ngOnInit(): void {
    this.reload();
    this.productsApi.brands().subscribe({ next: (rows) => this.brands.set(rows), error: () => {} });
  }

  reload(): void {
    this.loadError.set(null);
    this.list.load();
  }

  ngOnDestroy(): void {
    this.list.destroy();
  }

  labelName(p: Product): string {
    return this.locale.activeLang() === 'bn' ? p.name_bn : p.name_en;
  }

  /** Adding, editing and importing products. Everyone may look and print price tags. */
  readonly canManage = computed(() => isManager(this.auth.role()));

  toggleSelected(id: string): void {
    this.selected.update((s) => {
      const next = new Set(s);
      if (!next.delete(id)) next.add(id);
      return next;
    });
  }

  tagIds(): string[] {
    const ticked = this.selected();
    return ticked.size ? [...ticked] : this.items().map((p) => p.id);
  }

  printTags(): void {
    const ids = this.tagIds();
    const copies = Math.floor(this.copies);
    if (!ids.length || !(copies >= 1)) return;
    this.loadError.set(null);
    this.printing.set(true);
    this.productsApi.priceTags(ids, copies, this.layout).subscribe({
      next: (pdf) => {
        this.printing.set(false);
        const href = URL.createObjectURL(pdf);
        const a = document.createElement('a');
        a.href = href;
        a.download = 'price-tags.pdf';
        a.click();
        URL.revokeObjectURL(href);
      },
      error: () => {
        this.printing.set(false);
        this.loadError.set('products.tagsFailed');
      },
    });
  }

  onSaved(updated: Product): void {
    this.items.update((rows) => rows.map((r) => (r.id === updated.id ? updated : r)));
    this.editing.set(null);
  }

  openVariants(p: Product): void {
    this.variantSizes = '';
    this.variantColors = '';
    this.notice.set(null);
    this.variantOf.set(p);
  }

  makeVariants(): void {
    const base = this.variantOf();
    // A Bangla keyboard often gives the same comma, so splitting on it covers both.
    const split = (text: string) => text.split(',').map((v) => v.trim()).filter(Boolean);
    const sizes = split(this.variantSizes);
    const colors = split(this.variantColors);
    if (!base || (!sizes.length && !colors.length)) return;
    this.loadError.set(null);
    this.saving.set(true);
    this.productsApi.createVariants(base.id, sizes, colors).subscribe({
      next: (result) => {
        this.saving.set(false);
        this.variantOf.set(null);
        this.notice.set(result);
        this.reload();
      },
      error: () => {
        this.saving.set(false);
        this.loadError.set('products.variantsFailed');
      },
    });
  }

  submit(): void {
    this.formError.set(null);
    const sku = this.sku.trim();
    const nameEn = this.nameEn.trim();
    const nameBn = this.nameBn.trim();
    if (!sku || !nameEn || !nameBn) {
      this.formError.set('products.formRequired');
      return;
    }
    this.saving.set(true);
    this.productsApi
      .create({
        sku,
        name_en: nameEn,
        name_bn: nameBn,
        sell_price: this.sellPrice,
        vat_rate_pct: this.vatRate ?? 0,
        brand: this.brand.trim() || null,
        size: this.size.trim() || null,
        color: this.color.trim() || null,
      })
      .subscribe({
        next: () => {
          this.sku = '';
          this.nameEn = '';
          this.nameBn = '';
          this.sellPrice = null;
          this.brand = this.size = this.color = '';
          this.typedVat = undefined;
          this.saving.set(false);
          this.reload();
        },
        error: () => {
          this.saving.set(false);
          this.formError.set('products.saveFailed');
        },
      });
  }

  toggleMarketplace(p: Product): void {
    if (this.toggling().has(p.id)) return;
    this.toggling.update((s) => new Set(s).add(p.id));
    const done = () =>
      this.toggling.update((s) => {
        const next = new Set(s);
        next.delete(p.id);
        return next;
      });
    this.productsApi.setMarketplace(p.id, !p.marketplace_enabled).subscribe({
      next: (updated) => {
        this.items.update((rows) => rows.map((r) => (r.id === updated.id ? updated : r)));
        done();
      },
      error: () => {
        this.loadError.set('products.marketplaceFailed');
        done();
      },
    });
  }

  deactivate(p: Product): void {
    if (!confirm(this.i18n.translate('products.deactivateConfirm', { sku: p.sku }))) {
      return;
    }
    this.productsApi.deactivate(p.id).subscribe({
      next: () => this.reload(),
      error: () => this.loadError.set('products.loadFailed'),
    });
  }
}
