import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { map } from 'rxjs/operators';
import { environment } from '../../../environments/environment';

export type TenantLifecycleStatus =
  | 'pending'
  | 'refused'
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
  /** Set for a canceled or deleted shop: the day its data must be deleted, and the days until then. */
  closed_at?: string | null;
  delete_due?: string | null;
  days_to_delete?: number | null;
  created_at: string;
  updated_at: string;
}

export interface PlatformErrorRow {
  id: string;
  source: 'api' | 'web' | 'mobile';
  app_version: string;
  place: string;
  error_type: string;
  message: string;
  stack: string;
  shop: string | null;
  trace_id: string | null;
  last_seen: string;
  count: number;
  done_at: string | null;
}

export interface PlatformPayment {
  id: string;
  amount: string;
  method: string;
  reference: string;
  paid_on: string;
  months: number;
  cancelled_at: string | null;
  cancel_reason: string | null;
}

export interface PlatformBilling {
  status: TenantLifecycleStatus;
  trial_ends_on: string | null;
  subscription: { plan_name: string; monthly_fee: string; paid_until: string | null } | null;
  payments: PlatformPayment[];
}

export interface DunningResult {
  status: string;
  processed_actions: { past_due: string[]; suspended: string[] };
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

  /** A dry run changes nothing and returns the shops a run would change. */
  runDunning(dryRun = false): Observable<DunningResult> {
    return this.http.post<DunningResult>(`${this.base}/v1/admin/cron/dunning${dryRun ? '?dry_run=true' : ''}`, {});
  }

  getBilling(tenantId: string): Observable<PlatformBilling> {
    return this.http.get<PlatformBilling>(`${this.base}/v1/admin/tenants/${tenantId}/billing`);
  }

  saveBilling(
    tenantId: string,
    body: { plan_name: string; monthly_fee: number; trial_ends_on: string | null },
  ): Observable<PlatformBilling> {
    return this.http.patch<PlatformBilling>(`${this.base}/v1/admin/tenants/${tenantId}/billing`, body);
  }

  addPayment(
    tenantId: string,
    body: {
      amount: number;
      method: string;
      reference: string;
      paid_on: string;
      months: number;
      request_id: string;
      reactivate: boolean;
    },
  ): Observable<PlatformBilling> {
    return this.http.post<PlatformBilling>(`${this.base}/v1/admin/tenants/${tenantId}/payments`, body);
  }

  cancelPayment(tenantId: string, paymentId: string, reason: string): Observable<PlatformBilling> {
    return this.http.post<PlatformBilling>(
      `${this.base}/v1/admin/tenants/${tenantId}/payments/${paymentId}/cancel`,
      { reason },
    );
  }

  listErrors(): Observable<{ items: PlatformErrorRow[]; open: number }> {
    return this.http.get<{ items: PlatformErrorRow[]; open: number }>(`${this.base}/v1/admin/errors`);
  }

  finishError(id: string): Observable<void> {
    return this.http.post<void>(`${this.base}/v1/admin/errors/${id}/done`, {});
  }

  /** `confirm` must be the shop code; the API refuses active shops. */
  deleteTenant(tenantId: string, confirm: string): Observable<void> {
    return this.http
      .delete(`${this.base}/v1/admin/tenants/${tenantId}`, { body: { confirm } })
      .pipe(map(() => undefined));
  }
}
