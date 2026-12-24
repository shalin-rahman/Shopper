import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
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

/** Below the level the shop wants to reorder at. */
export function isLowStock(p: Product): boolean {
  return p.reorder_level != null && Number(p.stock_quantity) <= Number(p.reorder_level);
}

/** Search is client-side: the list endpoint has no query param. */
export function filterProducts(items: Product[], q: string): Product[] {
  const needle = q.trim().toLowerCase();
  if (!needle) return items;
  return items.filter((p) =>
    [p.sku, p.name_en, p.name_bn, p.barcode, p.brand, p.manufacturer, p.size, p.color].some((v) => v?.toLowerCase().includes(needle)),
  );
}

@Injectable({ providedIn: 'root' })
export class ProductService {
  private readonly http = inject(HttpClient);
  private readonly base = environment.apiBaseUrl;

  list(): Observable<Product[]> {
    return this.http.get<Product[]>(`${this.base}/v1/tenant/products`);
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

  brands(): Observable<Brand[]> {
    return this.http.get<Brand[]>(`${this.base}/v1/tenant/products/brands`);
  }

  suppliers(): Observable<{ id: string; name_en: string }[]> {
    return this.http.get<{ id: string; name_en: string }[]>(`${this.base}/v1/tenant/suppliers`);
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
