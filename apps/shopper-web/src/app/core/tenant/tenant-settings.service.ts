import { HttpClient } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable } from 'rxjs';
import { environment } from '../../../environments/environment';
import { AddressOn63, VatForm } from './vat-forms';
import { ProfitType } from '../../shared/line-money';

/** What a shop prints on its invoices: contact, licences, bank and mobile wallet numbers. */
export const PROFILE_FIELDS = [
  'address_en',
  'address_bn',
  'phone',
  'email',
  'website',
  'tin',
  'trade_license_no',
  'invoice_footer_en',
  'invoice_footer_bn',
  'invoice_terms',
  'bank_name',
  'bank_branch',
  'bank_account_name',
  'bank_account_no',
  'bank_routing_no',
  'pay_bkash_no',
  'pay_nagad_no',
  'pay_rocket_no',
  'bangla_qr',
] as const;
export type ProfileField = (typeof PROFILE_FIELDS)[number];

/** The shop's own payment gateway accounts. Only the admin is sent these. */
export const GATEWAY_IDS = ['sslcommerz_store_id', 'bkash_app_key', 'bkash_username', 'nagad_merchant_id', 'nagad_public_key'] as const;
export type GatewayId = (typeof GATEWAY_IDS)[number];
/** Saved encrypted and never sent back; `<name>_set` says whether one is saved. */
export const GATEWAY_SECRETS = ['sslcommerz_store_password', 'bkash_app_secret', 'bkash_password', 'nagad_private_key'] as const;
export type GatewaySecret = (typeof GATEWAY_SECRETS)[number];

export interface TenantSettingsDto
  extends Partial<Record<ProfileField | GatewayId, string | null>>, Partial<Record<`${GatewaySecret}_set`, boolean>> {
  tenant_id: string;
  theme_id: string;
  default_language: string;
  logo_url: string | null;
  legal_title_en: string | null;
  legal_title_bn: string | null;
  bin: string | null;
  default_vat_rate_pct: string;
  /** What a customer without a limit of their own may owe. Null: no limit. */
  default_credit_limit?: string | null;
  cashier_discount_limit_pct?: string;
  /** Hours after which a till shows the time of its product list, and after which it warns. */
  catalog_note_hours?: number;
  catalog_warn_hours?: number;
  /** Days a sale the server has stays on the phone: 30, 90, 365, or 0 for ever. */
  phone_sale_days?: number;
  quotation_days?: number;
  vat_forms?: VatForm[];
  address_on_63?: AddressOn63;
  till_receipt_63?: boolean;
  sales_after_returns?: boolean;
  /** Decimals an amount is rounded to (0 to 2), for new papers only. Missing: 2. */
  sale_line_decimals?: number;
  purchase_line_decimals?: number;
  bill_total_decimals?: number;
  /** Registered: VAT paid on purchases is claimed back. Not: it is part of what the goods cost. */
  vat_registered?: boolean;
  /** Sale prices are typed with their VAT inside. */
  prices_include_vat?: boolean;
  /** The public page takes orders; with delivery, for the fee and its VAT rate (null: the shop's rate). */
  orders_enabled?: boolean;
  delivery_enabled?: boolean;
  delivery_fee?: string;
  delivery_vat_rate_pct?: string | null;
  /** What is added to a cost when a sale price is suggested. */
  default_profit_type?: ProfitType;
  default_profit_value?: string;
  module_access: Record<string, unknown>;
  /** The law's amount, not a setting: from it on, a sale needs the buyer's BIN, NID or TIN. Read only. */
  buyer_number_from?: string;
  /** The version of the terms this shop's admin agreed to; null before that. */
  terms_version?: string | null;
  terms_accepted_at?: string | null;
  created_at: string;
  updated_at: string;
}

export interface TenantSettingsUpdate extends Partial<Record<ProfileField | GatewayId | GatewaySecret, string | null>> {
  theme_id?: string;
  default_language?: 'en' | 'bn';
  logo_url?: string | null;
  legal_title_en?: string | null;
  legal_title_bn?: string | null;
  bin?: string | null;
  default_vat_rate_pct?: number;
  default_credit_limit?: number | null;
  cashier_discount_limit_pct?: number;
  catalog_note_hours?: number;
  catalog_warn_hours?: number;
  phone_sale_days?: number;
  quotation_days?: number;
  vat_forms?: VatForm[];
  address_on_63?: AddressOn63;
  till_receipt_63?: boolean;
  sales_after_returns?: boolean;
  sale_line_decimals?: number;
  purchase_line_decimals?: number;
  bill_total_decimals?: number;
  /** Admin only. */
  vat_registered?: boolean;
  prices_include_vat?: boolean;
  orders_enabled?: boolean;
  delivery_enabled?: boolean;
  delivery_fee?: number;
  delivery_vat_rate_pct?: number | null;
  default_profit_type?: ProfitType;
  default_profit_value?: number;
  module_access?: Record<string, boolean>;
}

@Injectable({ providedIn: 'root' })
export class TenantSettingsService {
  private readonly http = inject(HttpClient);
  private readonly base = environment.apiBaseUrl;

  load(): Observable<TenantSettingsDto> {
    return this.http.get<TenantSettingsDto>(`${this.base}/v1/tenant/settings`);
  }

  /** Admin only. */
  agree(version: string): Observable<TenantSettingsDto> {
    return this.http.post<TenantSettingsDto>(`${this.base}/v1/tenant/settings/terms`, { terms_version: version });
  }

  /** Manager only. Send only the fields that changed. */
  update(changes: TenantSettingsUpdate): Observable<TenantSettingsDto> {
    return this.http.patch<TenantSettingsDto>(`${this.base}/v1/tenant/settings`, changes);
  }
}
