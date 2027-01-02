import { Component, EventEmitter, Input, OnInit, Output, inject, signal } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { FormsModule } from '@angular/forms';
import { TranslocoPipe, TranslocoService } from '@ngneat/transloco';

import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { ProductPacksComponent } from './product-packs.component';
import { Brand, Category, Product, ProductService, SupplierName } from './product.service';
import { PickerComponent } from '../../shared/components/picker.component';

type Kind = 'text' | 'number';

/** Fields edited as one input each. `required` ones are never sent empty. */
const FIELDS: { key: keyof Product; label: string; kind: Kind; required?: boolean }[] = [
  { key: 'name_en', label: 'products.nameEn', kind: 'text', required: true },
  { key: 'name_bn', label: 'products.nameBn', kind: 'text', required: true },
  { key: 'unit', label: 'products.unit', kind: 'text', required: true },
  { key: 'barcode', label: 'products.barcode', kind: 'text' },
  { key: 'sell_price', label: 'products.sellPrice', kind: 'number' },
  { key: 'buy_price', label: 'products.buyPrice', kind: 'number' },
  { key: 'mrp', label: 'products.mrp', kind: 'number' },
  { key: 'vat_rate_pct', label: 'products.vatPct', kind: 'number', required: true },
  { key: 'brand', label: 'products.brand', kind: 'text' },
  { key: 'manufacturer', label: 'products.manufacturer', kind: 'text' },
  { key: 'model', label: 'products.model', kind: 'text' },
  { key: 'size', label: 'products.size', kind: 'text' },
  { key: 'color', label: 'products.color', kind: 'text' },
  { key: 'material', label: 'products.material', kind: 'text' },
  { key: 'hs_code', label: 'products.hsCode', kind: 'text' },
  { key: 'shelf_location', label: 'products.shelf', kind: 'text' },
  { key: 'reorder_level', label: 'products.reorderLevel', kind: 'number' },
  { key: 'warranty_months', label: 'products.warranty', kind: 'number' },
];

@Component({
  selector: 'app-product-edit',
  standalone: true,
  imports: [PickerComponent, FormsModule, TranslocoPipe, ShopperButtonComponent, ProductPacksComponent],
  templateUrl: './product-edit.component.html',
})
export class ProductEditComponent implements OnInit {
  private readonly api = inject(ProductService);
  private readonly i18n = inject(TranslocoService);

  @Input({ required: true }) product!: Product;
  @Output() saved = new EventEmitter<Product>();
  @Output() closed = new EventEmitter<void>();

  readonly fields = FIELDS;
  readonly brands = signal<Brand[]>([]);
  readonly categories = signal<Category[]>([]);
  readonly supplier = signal<SupplierName | null>(null);
  readonly findSuppliers = (q: string) => this.api.suppliers(q);
  readonly supplierName = (s: SupplierName) => s.name_en;
  readonly saving = signal(false);
  readonly error = signal<string | null>(null);

  values: Record<string, string> = {};
  categoryId = '';
  supplierId = '';
  hasSerials = false;
  newCategory = '';
  custom: { name: string; value: string }[] = [];

  ngOnInit(): void {
    for (const f of FIELDS) this.values[f.key] = String(this.product[f.key] ?? '');
    this.categoryId = this.product.category_id ?? '';
    this.supplierId = this.product.supplier_id ?? '';
    this.hasSerials = !!this.product.has_serials;
    this.custom = Object.entries(this.product.attributes ?? {}).map(([name, value]) => ({ name, value }));
    this.api.categories().subscribe({ next: (rows) => this.categories.set(rows), error: () => {} });
    this.api.brands().subscribe({ next: (rows) => this.brands.set(rows), error: () => {} });
    if (this.supplierId) this.api.supplier(this.supplierId).subscribe({ next: (s) => this.supplier.set(s), error: () => {} });
  }

  /** A known brand fills in its maker. */
  edited(key: string): void {
    if (key !== 'brand') return;
    const name = this.values['brand'].trim().toLowerCase();
    const maker = this.brands().find((b) => b.name.toLowerCase() === name)?.manufacturer;
    if (maker) this.values['manufacturer'] = maker;
  }

  addCustom(): void {
    this.custom.push({ name: '', value: '' });
  }

  addCategory(): void {
    const name = this.newCategory.trim();
    if (!name) return;
    this.api.createCategory(name).subscribe({
      next: (category) => {
        this.categories.update((rows) => [...rows, category]);
        this.categoryId = category.id;
        this.newCategory = '';
      },
      error: (err: unknown) => this.fail(err),
    });
  }

  chosenCategory(): Category | undefined {
    return this.categories().find((c) => c.id === this.categoryId);
  }

  renameCategory(id: string, nameEn: string, nameBn: string): void {
    if (!nameEn.trim()) return;
    const body = { name_en: nameEn.trim(), ...(nameBn.trim() ? { name_bn: nameBn.trim() } : {}) };
    this.api.renameCategory(id, body).subscribe({
      next: (category) => this.categories.update((rows) => rows.map((c) => (c.id === id ? category : c))),
      error: (err: unknown) => this.fail(err),
    });
  }

  /** The API refuses while a product still uses it. */
  deleteCategory(category: Category): void {
    if (!window.confirm(this.i18n.translate('products.confirmDeleteCategory', { name: category.name_en }))) return;
    this.api.deleteCategory(category.id).subscribe({
      next: () => {
        this.categories.update((rows) => rows.filter((c) => c.id !== category.id));
        // The select goes back to the product's own category, unless that is the one deleted.
        const own = this.product.category_id ?? '';
        if (this.categoryId === category.id) this.categoryId = own === category.id ? '' : own;
      },
      error: (err: unknown) => this.fail(err),
    });
  }

  /** Only what changed, so an edit never overwrites a field the user did not touch. */
  changes(): Record<string, unknown> {
    const out: Record<string, unknown> = {};
    for (const f of FIELDS) {
      // A number input hands back a number, so compare as text.
      const text = String(this.values[f.key] ?? '').trim();
      const before = String(this.product[f.key] ?? '');
      if (text === before || (!text && f.required)) continue;
      // Prices arrive as "120.0000", so an untouched or retyped number is compared by value.
      if (f.kind === 'number' && text && before && Number(text) === Number(before)) continue;
      out[f.key] = text || null;
    }
    if (this.categoryId !== (this.product.category_id ?? '')) out['category_id'] = this.categoryId || null;
    if (this.hasSerials !== !!this.product.has_serials) out['has_serials'] = this.hasSerials;
    if (this.supplierId !== (this.product.supplier_id ?? '')) out['supplier_id'] = this.supplierId || null;
    const attributes = Object.fromEntries(
      this.custom.map((c) => [c.name.trim(), c.value.trim()]).filter(([name, value]) => name && value),
    );
    if (JSON.stringify(attributes) !== JSON.stringify(this.product.attributes ?? {})) {
      out['attributes'] = attributes;
    }
    return out;
  }

  save(): void {
    const changes = this.changes();
    if (!Object.keys(changes).length) {
      this.closed.emit();
      return;
    }
    this.error.set(null);
    this.saving.set(true);
    this.api.update(this.product.id, changes).subscribe({
      next: (updated) => {
        this.saving.set(false);
        this.saved.emit(updated);
      },
      error: (err: unknown) => this.fail(err),
    });
  }

  private fail(err: unknown): void {
    this.saving.set(false);
    const detail = err instanceof HttpErrorResponse ? err.error?.detail : null;
    this.error.set(typeof detail === 'string' ? detail : 'products.saveFailed');
  }
}
