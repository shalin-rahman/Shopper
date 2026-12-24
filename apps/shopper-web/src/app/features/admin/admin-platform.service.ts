import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { map } from 'rxjs/operators';
import { environment } from '../../../environments/environment';

export type TenantLifecycleStatus =
  | 'pending'
  | 'active'
  | 'trialing'
  | 'past_due'
  | 'suspended'
  | 'canceled'
  | 'deleted';

export interface PlatformTenantRow {
  id: string;
  subdomain: string;
  display_name_en: string;
  display_name_bn: string;
  status: TenantLifecycleStatus;
  dedicated_database_name: string | null;
  storefront_url?: string;
  created_at: string;
  updated_at: string;
}

@Injectable({ providedIn: 'root' })
export class AdminPlatformService {
  private readonly http = inject(HttpClient);
  private readonly base = environment.apiBaseUrl;

  listTenants(): Observable<PlatformTenantRow[]> {
    return this.http
      .get<{ items: PlatformTenantRow[] }>(`${this.base}/v1/admin/tenants`)
      .pipe(map((r) => r.items));
  }

  setTenantStatus(tenantId: string, status: TenantLifecycleStatus): Observable<PlatformTenantRow> {
    return this.http.patch<PlatformTenantRow>(`${this.base}/v1/admin/tenants/${tenantId}/status`, {
      status,
    });
  }

  provisionDb(tenantId: string, databaseName: string): Observable<{ status: string; database: string }> {
    return this.http.post<{ status: string; database: string }>(`${this.base}/v1/admin/tenants/provision-db`, {
      tenant_id: tenantId,
      database_name: databaseName,
    });
  }

  exportTenant(tenantId: string): Observable<unknown> {
    return this.http.get(`${this.base}/v1/admin/tenants/${tenantId}/export`);
  }

  runDunning(): Observable<{ status: string; processed_actions: { past_due: string[]; suspended: string[] } }> {
    return this.http.post<{ status: string; processed_actions: { past_due: string[]; suspended: string[] } }>(
      `${this.base}/v1/admin/cron/dunning`,
      {},
    );
  }

  /** `confirm` must be the shop code; the API refuses active shops. */
  deleteTenant(tenantId: string, confirm: string): Observable<void> {
    return this.http
      .delete(`${this.base}/v1/admin/tenants/${tenantId}`, { body: { confirm } })
      .pipe(map(() => undefined));
  }
}
