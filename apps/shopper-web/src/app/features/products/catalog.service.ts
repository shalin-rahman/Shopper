import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';

export interface CatalogItem {
  sku: string;
  name_en: string;
  name_bn: string;
  unit: string;
  brand?: string | null;
  manufacturer?: string | null;
  imported: boolean;
}

export interface CatalogCategory {
  slug: string;
  name_en: string;
  name_bn: string;
  items: CatalogItem[];
}

export interface Catalog {
  categories: CatalogCategory[];
  expense_categories: { name_en: string; name_bn: string; imported: boolean }[];
}

export interface CatalogImport {
  skus: string[];
  prices: Record<string, number>;
  vat_rate_pct: number;
  expense_categories: boolean;
}

export interface CatalogImportResult {
  created: number;
  skipped: number;
  categories_created: number;
  expense_categories_created: number;
}

@Injectable({ providedIn: 'root' })
export class CatalogService {
  private readonly http = inject(HttpClient);
  private readonly base = `${environment.apiBaseUrl}/v1/tenant/catalog`;

  load(): Observable<Catalog> {
    return this.http.get<Catalog>(this.base);
  }

  import(body: CatalogImport): Observable<CatalogImportResult> {
    return this.http.post<CatalogImportResult>(`${this.base}/import`, body);
  }
}
