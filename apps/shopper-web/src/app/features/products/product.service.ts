import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { map, Observable } from 'rxjs';

import { getPage, Page } from '../../shared/paged-list';
import { environment } from '../../../environments/environment';

export interface Product {
  id: string;
  tenant_id: string;
  category_id: string | null;
  sku: string;
  name_en: string;
  name_bn: string;
  description_en: string | null;
  description_bn: string | null;
  unit: string;
  buy_price: string | null;
  sell_price: string | null;
  mrp: string | null;
  vat_rate_pct: string;
  barcode: string | null;
  qr_payload: string | null;
  is_active: boolean;
  marketplace_enabled: boolean;
  stock_quantity: string;
  brand?: string | null;
  manufacturer?: string | null;
  size?: string | null;
  color?: string | null;
  variant_group?: string | null;
  model?: string | null;
  material?: string | null;
  supplier_id?: string | null;
  hs_code?: string | null;
  shelf_location?: string | null;
  /** Each piece has its own number (IMEI, serial number). */
  has_serials?: boolean;
  warranty_months?: number | null;
  reorder_level?: string | null;
  attributes?: Record<string, string>;
  created_at: string;
  updated_at: string;
}

export interface ProductCreateBody {
  sku: string;
  name_en: string;
  name_bn: string;
  unit?: string;
  sell_price?: number | null;
  vat_rate_pct?: number;
  brand?: string | null;
  size?: string | null;
  color?: string | null;
}

export interface Category {
  id: string;
  name_en: string;
  name_bn: string;
}

export interface Brand {
  name: string;
  manufacturer: string | null;
}

/** A named number of a product's units, such as a box of 24. */
export interface Pack {
  id: string;
  product_id: string;
  name_en: string;
  name_bn: string;
  factor: string;
  /** Empty: the factor times the product's price. */
  sell_price: string | null;
  barcode: string | null;
  is_active: boolean;
}

export type PackBody = Partial<Omit<Pack, 'id' | 'product_id'>>;

/** "box (24 pcs)" */
export function packLabel(pack: Pack, unit: string, lang: string): string {
  return `${lang === 'bn' ? pack.name_bn : pack.name_en} (${Number(pack.factor)} ${unit})`.replace(' )', ')');
}

/** What one pack sells for, as a number for a price field. */
export function packPrice(pack: Pack, sellPrice: string | null): number {
  return Number(pack.sell_price ?? (Number(pack.factor) * Number(sellPrice ?? 0)).toFixed(2));
}

export interface SupplierName {
  id: string;
  name_en: string;
}

/** What the list endpoint narrows by; `code` is an exact barcode, SKU or QR payload. */
export interface ProductQuery {
  q?: string;
  limit?: number;
  offset?: number;
  code?: string;
  ids?: string[];
  sellable?: boolean;
  with_packs?: boolean;
}

/** Below the level the shop wants to reorder at. */
export function isLowStock(p: Product): boolean {
  return p.reorder_level != null && Number(p.stock_quantity) <= Number(p.reorder_level);
}

@Injectable({ providedIn: 'root' })
export class ProductService {
  private readonly http = inject(HttpClient);
  private readonly base = environment.apiBaseUrl;

  page(query: ProductQuery): Observable<Page<Product>> {
    return getPage<Product>(this.http, `${this.base}/v1/tenant/products`, query);
  }

  create(body: ProductCreateBody): Observable<Product> {
    return this.http.post<Product>(`${this.base}/v1/tenant/products`, body);
  }

  update(id: string, changes: Record<string, unknown>): Observable<Product> {
    return this.http.patch<Product>(`${this.base}/v1/tenant/products/${id}`, changes);
  }

  categories(): Observable<Category[]> {
    return this.http.get<Category[]>(`${this.base}/v1/tenant/products/categories`);
  }

  createCategory(name: string): Observable<Category> {
    return this.http.post<Category>(`${this.base}/v1/tenant/products/categories`, { name_en: name });
  }

  renameCategory(id: string, body: { name_en: string; name_bn?: string }): Observable<Category> {
    return this.http.patch<Category>(`${this.base}/v1/tenant/products/categories/${id}`, body);
  }

  deleteCategory(id: string): Observable<unknown> {
    return this.http.delete(`${this.base}/v1/tenant/products/categories/${id}`);
  }

  brands(): Observable<Brand[]> {
    return this.http.get<Brand[]>(`${this.base}/v1/tenant/products/brands`);
  }

  packs(productId: string): Observable<Pack[]> {
    return this.http.get<Pack[]>(`${this.base}/v1/tenant/products/${productId}/packs`);
  }

  createPack(productId: string, body: PackBody): Observable<Pack> {
    return this.http.post<Pack>(`${this.base}/v1/tenant/products/${productId}/packs`, body);
  }

  updatePack(productId: string, packId: string, body: PackBody): Observable<Pack> {
    return this.http.patch<Pack>(`${this.base}/v1/tenant/products/${productId}/packs/${packId}`, body);
  }

  suppliers(q: string): Observable<SupplierName[]> {
    return getPage<SupplierName>(this.http, `${this.base}/v1/tenant/suppliers`, { q, limit: 20 }).pipe(
      map((page) => page.items),
    );
  }

  supplier(id: string): Observable<SupplierName> {
    return this.http.get<SupplierName>(`${this.base}/v1/tenant/suppliers/${id}`);
  }

  /** A PDF of price tags: one per page for a label printer, or 24 on an A4 sheet. */
  priceTags(ids: string[], copies: number, layout: 'roll' | 'a4'): Observable<Blob> {
    const items = ids.map((product_id) => ({ product_id, copies }));
    return this.http.post(`${this.base}/v1/tenant/products/labels`, { items, layout }, { responseType: 'blob' });
  }

  createVariants(id: string, sizes: string[], colors: string[]): Observable<{ created: number; skipped: number }> {
    return this.http.post<{ created: number; skipped: number }>(`${this.base}/v1/tenant/products/${id}/variants`, {
      sizes,
      colors,
    });
  }

  setMarketplace(id: string, enabled: boolean): Observable<Product> {
    return this.http.patch<Product>(`${this.base}/v1/tenant/products/${id}`, {
      marketplace_enabled: enabled,
    });
  }

  deactivate(id: string): Observable<void> {
    return this.http.delete<void>(`${this.base}/v1/tenant/products/${id}`);
  }
}
