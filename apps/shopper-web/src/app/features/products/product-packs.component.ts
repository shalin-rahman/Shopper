import { Component, Input, OnInit, inject, signal } from '@angular/core';
import { HttpErrorResponse } from '@angular/common/http';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';

import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { Pack, Product, ProductService, packLabel } from './product.service';

const EMPTY = { name_en: '', name_bn: '', factor: '', sell_price: '', barcode: '' };

/** The boxes, cartons and sacks one product is bought and sold in. Each is saved by itself. */
@Component({
  selector: 'app-product-packs',
  standalone: true,
  imports: [FormsModule, TranslocoModule, ShopperButtonComponent],
  template: `
    <h4 class="field__label mt-5">{{ 'packs.title' | transloco }}</h4>
    <p class="text-xs text-shopper-muted">{{ 'packs.hint' | transloco }}</p>
    @if (error(); as err) {
      <div class="notice notice--error mt-2" role="alert">{{ err | transloco }}</div>
    }
    @for (pack of packs(); track pack.id) {
      <div class="mt-2 flex flex-wrap items-center justify-between gap-2 text-sm" [class.opacity-60]="!pack.is_active">
        <span class="min-w-0 break-words">
          <strong>{{ label(pack) }}</strong>
          @if (pack.sell_price) { · ৳{{ +pack.sell_price }} }
          @if (pack.barcode) { · {{ pack.barcode }} }
        </span>
        <span class="flex gap-2">
          @if (pack.is_active) {
            <app-shopper-button variant="ghost" size="sm" [disabled]="busy()" (btnClick)="edit(pack)">
              {{ 'products.edit' | transloco }}
            </app-shopper-button>
          }
          <app-shopper-button variant="ghost" size="sm" [disabled]="busy()" (btnClick)="setActive(pack, !pack.is_active)">
            {{ (pack.is_active ? 'packs.off' : 'packs.on') | transloco }}
          </app-shopper-button>
        </span>
      </div>
    }
    <div class="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-3">
      @for (f of fields; track f.key) {
        <label class="field min-w-0">
          <span class="field__label">{{ f.label | transloco: { unit: product.unit } }}</span>
          <input class="field__control min-w-0" [name]="'pack-' + f.key" [type]="f.number ? 'number' : 'text'"
            [attr.min]="f.number ? 0 : null" step="any" [(ngModel)]="form[f.key]" [ngModelOptions]="{ standalone: true }" />
        </label>
      }
      <div class="col-span-2 flex flex-wrap items-end gap-2 sm:col-span-1">
        <app-shopper-button variant="outline" [loading]="busy()" (btnClick)="save()">
          {{ (editing() ? 'packs.change' : 'packs.add') | transloco }}
        </app-shopper-button>
        @if (editing()) {
          <app-shopper-button variant="ghost" (btnClick)="clear()">{{ 'branches.cancel' | transloco }}</app-shopper-button>
        }
      </div>
    </div>
  `,
})
export class ProductPacksComponent implements OnInit {
  private readonly api = inject(ProductService);
  private readonly i18n = inject(TranslocoService);

  @Input({ required: true }) product!: Product;

  readonly fields: { key: keyof typeof EMPTY; label: string; number?: boolean }[] = [
    { key: 'name_en', label: 'products.nameEn' },
    { key: 'name_bn', label: 'products.nameBn' },
    { key: 'factor', label: 'packs.factor', number: true },
    { key: 'sell_price', label: 'packs.price', number: true },
    { key: 'barcode', label: 'products.barcode' },
  ];
  readonly packs = signal<Pack[]>([]);
  readonly editing = signal<Pack | null>(null);
  readonly busy = signal(false);
  readonly error = signal<string | null>(null);
  form = { ...EMPTY };

  ngOnInit(): void {
    this.load();
  }

  label(pack: Pack): string {
    return packLabel(pack, this.product.unit, this.i18n.getActiveLang());
  }

  edit(pack: Pack): void {
    this.error.set(null);
    this.editing.set(pack);
    this.form = {
      name_en: pack.name_en,
      name_bn: pack.name_bn,
      factor: String(Number(pack.factor)),
      sell_price: pack.sell_price ? String(Number(pack.sell_price)) : '',
      barcode: pack.barcode ?? '',
    };
  }

  clear(): void {
    this.editing.set(null);
    this.form = { ...EMPTY };
  }

  save(): void {
    // A number input hands back a number.
    const text = (key: keyof typeof EMPTY) => String(this.form[key] ?? '').trim();
    if (!text('name_en') || !(Number(text('factor')) > 1)) {
      this.error.set('packs.required');
      return;
    }
    const body = {
      name_en: text('name_en'),
      name_bn: text('name_bn') || text('name_en'),
      factor: text('factor'),
      sell_price: text('sell_price') || null,
      barcode: text('barcode') || null,
    };
    const pack = this.editing();
    this.send(pack ? this.api.updatePack(this.product.id, pack.id, body) : this.api.createPack(this.product.id, body));
  }

  setActive(pack: Pack, active: boolean): void {
    this.send(this.api.updatePack(this.product.id, pack.id, { is_active: active }));
  }

  private send(call: ReturnType<ProductService['createPack']>): void {
    this.error.set(null);
    this.busy.set(true);
    call.subscribe({
      next: () => {
        this.busy.set(false);
        this.clear();
        this.load();
      },
      error: (err: unknown) => {
        this.busy.set(false);
        const detail = err instanceof HttpErrorResponse ? err.error?.detail : null;
        this.error.set(typeof detail === 'string' ? detail : 'packs.failed');
      },
    });
  }

  private load(): void {
    this.api.packs(this.product.id).subscribe({
      next: (rows) => this.packs.set(Array.isArray(rows) ? rows : []),
      error: () => this.error.set('packs.failed'),
    });
  }
}
