import { CommonModule } from '@angular/common';
import { HttpErrorResponse } from '@angular/common/http';
import { Component, HostListener, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslocoPipe } from '@ngneat/transloco';

import {
  GATEWAY_IDS,
  GATEWAY_SECRETS,
  GatewayId,
  GatewaySecret,
  PROFILE_FIELDS,
  ProfileField,
  TenantSettingsDto,
  TenantSettingsService,
  TenantSettingsUpdate,
} from '../../core/tenant/tenant-settings.service';
import { AuthService } from '../../core/auth/auth.service';
import { TenantSettingsStore } from '../../core/tenant/tenant-settings.store';
import { ADDRESS_ON_63, AddressOn63, DEFAULT_VAT_FORMS, VAT_FORMS, VatForm } from '../../core/tenant/vat-forms';
import { ProfitType } from '../../shared/line-money';
import { SHOPPER_THEMES, ShopperTheme, ThemeService } from '../../core/theme/theme.service';
import { LegalLinksComponent } from '../../shared/components/legal-links.component';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { MODULE_KEYS, isModuleKey } from '../../core/nav/nav-items';
import { HasUnsavedChanges } from '../../core/nav/unsaved-changes.guard';
import { LEGAL_INFO } from '../legal/legal-info';
import { DataDownloadComponent } from './data-download.component';
import { ReceiptPreviewComponent } from './receipt-preview.component';

const ROUNDING_FIELDS = ['sale_line_decimals', 'purchase_line_decimals', 'bill_total_decimals'] as const;
type RoundingField = (typeof ROUNDING_FIELDS)[number];

interface SettingsForm extends Record<ProfileField | GatewayId, string>, Record<RoundingField, number> {
  /** A newly typed secret; empty leaves the saved one, null removes it. */
  sslcommerz_store_password: string | null;
  bkash_app_secret: string | null;
  bkash_password: string | null;
  nagad_private_key: string | null;
  theme_id: string;
  default_language: 'en' | 'bn';
  logo_url: string;
  legal_title_en: string;
  legal_title_bn: string;
  bin: string;
  default_vat_rate_pct: number | null;
  /** Null: no limit. */
  default_credit_limit: number | null;
  cashier_discount_limit_pct: number | null;
  catalog_note_hours: number | null;
  catalog_warn_hours: number | null;
  phone_sale_days: number;
  quotation_days: number | null;
  vat_forms: VatForm[];
  address_on_63: AddressOn63;
  till_receipt_63: boolean;
  sales_after_returns: boolean;
  vat_registered: boolean;
  prices_include_vat: boolean;
  orders_enabled: boolean;
  delivery_enabled: boolean;
  delivery_fee: number | null;
  /** Null: the shop's standard rate. */
  delivery_vat_rate_pct: number | null;
  default_profit_type: ProfitType;
  default_profit_value: number | null;
  module_access: Record<string, boolean>;
}

/** Known modules first, then any extra keys. A missing key means on (D3). */
function toForm(s: TenantSettingsDto): SettingsForm {
  const saved = s.module_access ?? {};
  const extra = Object.keys(saved).filter((k) => !isModuleKey(k)).sort();
  const modules: Record<string, boolean> = {};
  for (const key of [...MODULE_KEYS, ...extra]) {
    modules[key] = saved[key] !== false;
  }
  return {
    theme_id: s.theme_id,
    default_language: s.default_language === 'bn' ? 'bn' : 'en',
    logo_url: s.logo_url ?? '',
    legal_title_en: s.legal_title_en ?? '',
    legal_title_bn: s.legal_title_bn ?? '',
    bin: s.bin ?? '',
    default_vat_rate_pct: Number(s.default_vat_rate_pct),
    default_credit_limit: s.default_credit_limit == null ? null : Number(s.default_credit_limit),
    cashier_discount_limit_pct: Number(s.cashier_discount_limit_pct ?? 5),
    catalog_note_hours: s.catalog_note_hours ?? 1,
    catalog_warn_hours: s.catalog_warn_hours ?? 24,
    phone_sale_days: s.phone_sale_days ?? 30,
    quotation_days: s.quotation_days ?? 7,
    sale_line_decimals: s.sale_line_decimals ?? 2,
    purchase_line_decimals: s.purchase_line_decimals ?? 2,
    bill_total_decimals: s.bill_total_decimals ?? 2,
    vat_forms: VAT_FORMS.filter((form) => (s.vat_forms ?? DEFAULT_VAT_FORMS).includes(form)),
    address_on_63: s.address_on_63 ?? 'registered_branch',
    till_receipt_63: s.till_receipt_63 ?? true,
    sales_after_returns: s.sales_after_returns ?? false,
    vat_registered: s.vat_registered ?? false,
    prices_include_vat: s.prices_include_vat ?? false,
    orders_enabled: s.orders_enabled ?? false,
    delivery_enabled: s.delivery_enabled ?? false,
    delivery_fee: Number(s.delivery_fee ?? 0),
    delivery_vat_rate_pct: s.delivery_vat_rate_pct == null ? null : Number(s.delivery_vat_rate_pct),
    default_profit_type: s.default_profit_type ?? 'none',
    default_profit_value: Number(s.default_profit_value ?? 0),
    module_access: modules,
    ...(Object.fromEntries([...PROFILE_FIELDS, ...GATEWAY_IDS].map((k) => [k, s[k] ?? ''])) as Record<ProfileField | GatewayId, string>),
    ...(Object.fromEntries(GATEWAY_SECRETS.map((k) => [k, ''])) as Record<GatewaySecret, string>),
  };
}

interface TextField {
  key: ProfileField;
  max: number;
  type?: 'email' | 'tel';
}

const SHOP_FIELDS: TextField[] = [
  { key: 'address_en', max: 500 },
  { key: 'address_bn', max: 500 },
  { key: 'phone', max: 64, type: 'tel' },
  { key: 'email', max: 254, type: 'email' },
  { key: 'website', max: 254 },
  { key: 'tin', max: 64 },
  { key: 'trade_license_no', max: 64 },
  { key: 'invoice_footer_en', max: 500 },
  { key: 'invoice_footer_bn', max: 500 },
  { key: 'invoice_terms', max: 300 },
];

const PAYMENT_FIELDS: TextField[] = [
  { key: 'bank_name', max: 120 },
  { key: 'bank_branch', max: 120 },
  { key: 'bank_account_name', max: 120 },
  { key: 'bank_account_no', max: 64 },
  { key: 'bank_routing_no', max: 32 },
  { key: 'pay_bkash_no', max: 32, type: 'tel' },
  { key: 'pay_nagad_no', max: 32, type: 'tel' },
  { key: 'pay_rocket_no', max: 32, type: 'tel' },
];

interface GatewayField {
  key: GatewayId | GatewaySecret;
  secret?: boolean;
  /** A key file, which has several lines. */
  long?: boolean;
}

const GATEWAYS: { name: string; fields: GatewayField[] }[] = [
  { name: 'SSLCommerz', fields: [{ key: 'sslcommerz_store_id' }, { key: 'sslcommerz_store_password', secret: true }] },
  {
    name: 'bKash',
    fields: [
      { key: 'bkash_app_key' },
      { key: 'bkash_app_secret', secret: true },
      { key: 'bkash_username' },
      { key: 'bkash_password', secret: true },
    ],
  },
  {
    name: 'Nagad',
    fields: [
      { key: 'nagad_merchant_id' },
      { key: 'nagad_public_key', long: true },
      { key: 'nagad_private_key', secret: true, long: true },
    ],
  },
];

/** Suggestions only; any name can be typed. */
const BANKS = [
  'AB Bank', 'Agrani Bank', 'Al-Arafah Islami Bank', 'Bangladesh Commerce Bank', 'Bangladesh Development Bank',
  'Bangladesh Krishi Bank', 'Bank Asia', 'BASIC Bank', 'BRAC Bank', 'Citizens Bank', 'City Bank',
  'Community Bank Bangladesh', 'Dhaka Bank', 'Dutch-Bangla Bank', 'Eastern Bank', 'HSBC', 'IFIC Bank',
  'Islami Bank Bangladesh', 'Jamuna Bank', 'Janata Bank', 'Meghna Bank', 'Mercantile Bank', 'Midland Bank',
  'Modhumoti Bank', 'Mutual Trust Bank', 'National Bank', 'NCC Bank', 'NRB Bank', 'NRBC Bank', 'One Bank',
  'Padma Bank', 'Premier Bank', 'Prime Bank', 'Pubali Bank', 'Rajshahi Krishi Unnayan Bank', 'Rupali Bank',
  'Sammilito Islami Bank', 'SBAC Bank', 'Shahjalal Islami Bank', 'Shimanto Bank', 'Sonali Bank',
  'Southeast Bank', 'Standard Chartered Bank', 'Trust Bank', 'United Commercial Bank', 'Uttara Bank',
];

/** Longest side of a stored logo, enough for a sharp print. */
const LOGO_PIXELS = 400;

/** Shrinks a picked image and returns it as a PNG data URL, which the invoices print. */
export async function logoDataUrl(file: Blob): Promise<string> {
  const image = await createImageBitmap(file);
  const scale = Math.min(1, LOGO_PIXELS / Math.max(image.width, image.height));
  const canvas = document.createElement('canvas');
  canvas.width = Math.max(1, Math.round(image.width * scale));
  canvas.height = Math.max(1, Math.round(image.height * scale));
  canvas.getContext('2d')!.drawImage(image, 0, 0, canvas.width, canvas.height);
  return canvas.toDataURL('image/png');
}

/** Empty text means "clear it", which the API stores as null. */
function textOrNull(value: string): string | null {
  const trimmed = value.trim();
  return trimmed ? trimmed : null;
}
import { ShopBillingComponent } from '../admin/shop-billing.component';

@Component({
  selector: 'app-settings-page',
  standalone: true,
  imports: [LegalLinksComponent, CommonModule, FormsModule, TranslocoPipe, ShopperButtonComponent, ReceiptPreviewComponent, ShopBillingComponent, DataDownloadComponent],
  templateUrl: './settings-page.component.html',
  styleUrl: './settings-page.component.scss',
})
export class SettingsPageComponent implements OnInit, HasUnsavedChanges {
  readonly shopLink = `${location.origin}/shop`;
  private readonly api = inject(TenantSettingsService);
  private readonly auth = inject(AuthService);
  readonly isAdmin = computed(() => this.auth.role() === 'admin');
  private readonly theme = inject(ThemeService);
  private readonly store = inject(TenantSettingsStore);

  readonly themes = SHOPPER_THEMES;
  readonly shopFields = SHOP_FIELDS;
  readonly gateways = GATEWAYS;
  /** Which secrets the server has. */
  readonly savedSecrets = signal<Partial<Record<GatewayField['key'], boolean>>>({});
  readonly paymentFields = PAYMENT_FIELDS;
  readonly roundingFields = ROUNDING_FIELDS;
  readonly banks = BANKS;
  readonly loaded = signal(false);
  /** The logo URL that last failed to load, so the preview can say so. */
  readonly brokenLogo = signal<string | null>(null);
  readonly saving = signal(false);
  readonly agreeing = signal(false);
  /** Undefined until the settings are loaded. */
  private readonly termsVersion = signal<string | null | undefined>(undefined);
  readonly askTerms = computed(() => this.isAdmin() && this.termsVersion() !== undefined && this.termsVersion() !== LEGAL_INFO.version);
  /** `text` is the API's own reason and wins over `key`. */
  readonly message = signal<{ key: string; text?: string; error: boolean } | null>(null);

  form: SettingsForm | null = null;
  private original: SettingsForm | null = null;

  ngOnInit(): void {
    this.api.load().subscribe({
      next: (s) => {
        this.termsVersion.set(s.terms_version ?? null);
        this.reset(s);
      },
      error: () => this.message.set({ key: 'settings.loadFailed', error: true }),
    });
  }

  /** Leaves the form alone, so changes not saved yet stay. */
  agree(): void {
    this.agreeing.set(true);
    this.message.set(null);
    this.api.agree(LEGAL_INFO.version).subscribe({
      next: (s) => {
        this.agreeing.set(false);
        this.termsVersion.set(s.terms_version ?? null);
        this.message.set({ key: 'settings.terms.done', error: false });
      },
      error: () => {
        this.agreeing.set(false);
        this.message.set({ key: 'settings.terms.failed', error: true });
      },
    });
  }

  pickLogo(input: HTMLInputElement): void {
    const file = input.files?.[0];
    input.value = '';
    if (!file || !this.form) return;
    const form = this.form;
    this.message.set(null);
    logoDataUrl(file).then(
      (url) => {
        this.brokenLogo.set(null);
        form.logo_url = url;
      },
      () => this.message.set({ key: 'settings.logoBroken', error: true }),
    );
  }

  /** The receipt's address and contact lines, in the server's order. */
  receiptLines(): string[] {
    const f = this.form;
    if (!f) return [];
    const bn = f.default_language === 'bn';
    const address = (bn && f.address_bn.trim()) || f.address_en.trim();
    return [address, f.phone.trim(), f.email.trim(), f.website.trim()].filter(Boolean);
  }

  readonly vatForms = VAT_FORMS;
  readonly addresses = ADDRESS_ON_63;

  removeSecret(key: GatewayField['key']): void {
    this.form![key as GatewaySecret] = null;
  }

  toggleVatForm(form: VatForm, on: boolean): void {
    const f = this.form!;
    f.vat_forms = VAT_FORMS.filter((x) => (x === form ? on : f.vat_forms.includes(x)));
  }

  moduleKeys(): string[] {
    return this.form ? Object.keys(this.form.module_access) : [];
  }

  /** Translation key for a module's name, or null when only the raw key is known. */
  moduleLabel(key: string): string | null {
    return isModuleKey(key) ? `settings.moduleNames.${key}` : null;
  }

  /**
   * The name the receipt prints, by the same rule as the server: Bangla falls back
   * to English; empty means the shop's web address prints instead.
   */
  receiptTitle(): string {
    const f = this.form;
    if (!f) {
      return '';
    }
    const en = f.legal_title_en.trim();
    return f.default_language === 'bn' ? f.legal_title_bn.trim() || en : en;
  }

  /** A cleared VAT field counts too, so Save stays enabled and can report the range error. */
  dirtyCount(): number {
    const vatCleared = this.form?.default_vat_rate_pct === null ? 1 : 0;
    return Object.keys(this.changes()).length + vatCleared;
  }

  hasUnsavedChanges(): boolean {
    return this.dirtyCount() > 0;
  }

  /** The browser shows its own wording; custom text is ignored there. */
  @HostListener('window:beforeunload', ['$event'])
  onBeforeUnload(event: BeforeUnloadEvent): void {
    if (this.hasUnsavedChanges()) {
      event.preventDefault();
    }
  }

  discard(): void {
    if (this.original) {
      this.form = structuredClone(this.original);
    }
    this.message.set(null);
  }

  /** Builds a PATCH body with only the fields the user changed. */
  changes(): TenantSettingsUpdate {
    const f = this.form;
    const o = this.original;
    if (!f || !o) {
      return {};
    }
    const out: TenantSettingsUpdate = {};
    if (f.theme_id !== o.theme_id) out.theme_id = f.theme_id;
    if (f.default_language !== o.default_language) out.default_language = f.default_language;
    for (const key of ['logo_url', 'legal_title_en', 'legal_title_bn', 'bin', ...PROFILE_FIELDS, ...GATEWAY_IDS] as const) {
      if (f[key].trim() !== o[key]) out[key] = textOrNull(f[key]);
    }
    for (const key of GATEWAY_SECRETS) {
      const value = f[key];
      if (value === null) out[key] = null;
      else if (value.trim()) out[key] = value.trim();
    }
    if (f.default_vat_rate_pct !== o.default_vat_rate_pct && f.default_vat_rate_pct !== null) {
      out.default_vat_rate_pct = f.default_vat_rate_pct;
    }
    if (f.default_credit_limit !== o.default_credit_limit) out.default_credit_limit = f.default_credit_limit;
    const limit = f.cashier_discount_limit_pct;
    if (limit !== o.cashier_discount_limit_pct && limit !== null) out.cashier_discount_limit_pct = limit;
    for (const key of ['catalog_note_hours', 'catalog_warn_hours'] as const) {
      const hours = f[key];
      if (hours !== o[key] && hours !== null) out[key] = hours;
    }
    if (f.phone_sale_days !== o.phone_sale_days) out.phone_sale_days = f.phone_sale_days;
    if (f.quotation_days !== o.quotation_days && f.quotation_days !== null) out.quotation_days = f.quotation_days;
    if (f.vat_forms.join() !== o.vat_forms.join()) out.vat_forms = f.vat_forms;
    if (f.address_on_63 !== o.address_on_63) out.address_on_63 = f.address_on_63;
    if (f.till_receipt_63 !== o.till_receipt_63) out.till_receipt_63 = f.till_receipt_63;
    if (f.sales_after_returns !== o.sales_after_returns) out.sales_after_returns = f.sales_after_returns;
    if (f.vat_registered !== o.vat_registered) out.vat_registered = f.vat_registered;
    if (f.prices_include_vat !== o.prices_include_vat) out.prices_include_vat = f.prices_include_vat;
    if (f.orders_enabled !== o.orders_enabled) out.orders_enabled = f.orders_enabled;
    if (f.delivery_enabled !== o.delivery_enabled) out.delivery_enabled = f.delivery_enabled;
    if (f.delivery_fee !== o.delivery_fee) out.delivery_fee = f.delivery_fee ?? 0;
    if (f.delivery_vat_rate_pct !== o.delivery_vat_rate_pct) out.delivery_vat_rate_pct = f.delivery_vat_rate_pct;
    if (f.default_profit_type !== o.default_profit_type) out.default_profit_type = f.default_profit_type;
    if (f.default_profit_value !== o.default_profit_value) out.default_profit_value = f.default_profit_value ?? 0;
    for (const key of ROUNDING_FIELDS) {
      if (f[key] !== o[key]) out[key] = f[key];
    }
    if (JSON.stringify(f.module_access) !== JSON.stringify(o.module_access)) {
      out.module_access = { ...f.module_access };
    }
    return out;
  }

  save(): void {
    this.message.set(null);
    const f = this.form;
    if (!f) {
      return;
    }
    const vat = f.default_vat_rate_pct;
    if (vat === null || !(vat >= 0 && vat <= 100)) {
      this.message.set({ key: 'settings.vatRange', error: true });
      return;
    }
    if (f.default_credit_limit !== null && !(f.default_credit_limit >= 0)) {
      this.message.set({ key: 'settings.creditRange', error: true });
      return;
    }
    const discount = f.cashier_discount_limit_pct;
    if (discount === null || !(discount >= 0 && discount <= 100)) {
      this.message.set({ key: 'settings.discountRange', error: true });
      return;
    }
    const [note, warn] = [f.catalog_note_hours, f.catalog_warn_hours];
    if (!Number.isInteger(note) || !Number.isInteger(warn) || note! < 1 || note! >= warn! || warn! > 720) {
      this.message.set({ key: 'settings.catalogRange', error: true });
      return;
    }
    if (!((f.default_profit_value ?? 0) >= 0)) {
      this.message.set({ key: 'settings.profitRange', error: true });
      return;
    }
    const body = this.changes();
    if (!Object.keys(body).length) {
      this.message.set({ key: 'settings.noChanges', error: false });
      return;
    }
    this.saving.set(true);
    this.api.update(body).subscribe({
      next: (s) => {
        this.reset(s);
        // Through the service, so the header's theme picker and the saved choice follow.
        this.theme.setTheme(s.theme_id as ShopperTheme);
        this.store.settings.set(s);
        this.message.set({ key: 'settings.saved', error: false });
        this.saving.set(false);
      },
      error: (err: unknown) => {
        const detail = err instanceof HttpErrorResponse ? err.error?.detail : undefined;
        this.message.set({
          key: 'settings.saveFailed',
          text: typeof detail === 'string' ? detail : undefined,
          error: true,
        });
        this.saving.set(false);
      },
    });
  }

  private reset(s: TenantSettingsDto): void {
    this.form = toForm(s);
    this.original = toForm(s);
    this.savedSecrets.set(Object.fromEntries(GATEWAY_SECRETS.map((k) => [k, !!s[`${k}_set`]])));
    this.loaded.set(true);
  }
}
