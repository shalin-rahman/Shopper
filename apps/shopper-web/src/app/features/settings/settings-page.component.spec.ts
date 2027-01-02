import { provideRouter } from '@angular/router';
import { TestBed } from '@angular/core/testing';
import { HttpErrorResponse, provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { AuthService } from '../../core/auth/auth.service';
import { provideTransloco } from '@ngneat/transloco';
import { of, throwError } from 'rxjs';

import { ShopperTranslocoHttpLoader } from '../../core/i18n/transloco-loader';
import { TenantSettingsDto, TenantSettingsService } from '../../core/tenant/tenant-settings.service';
import { TenantSettingsStore } from '../../core/tenant/tenant-settings.store';
import { ThemeService } from '../../core/theme/theme.service';
import { LEGAL_INFO } from '../legal/legal-info';
import { SettingsPageComponent } from './settings-page.component';

function settings(over: Partial<TenantSettingsDto> = {}): TenantSettingsDto {
  return {
    tenant_id: 't1',
    theme_id: 'default',
    default_language: 'en',
    logo_url: null,
    legal_title_en: 'Acme Ltd',
    legal_title_bn: null,
    bin: '123',
    default_vat_rate_pct: '15.00',
    module_access: { pos: true, inventory: false },
    created_at: '2026-11-01T00:00:00Z',
    updated_at: '2026-11-01T00:00:00Z',
    ...over,
  };
}

describe('SettingsPageComponent', () => {
  let api: jasmine.SpyObj<TenantSettingsService>;

  beforeEach(async () => {
    api = jasmine.createSpyObj<TenantSettingsService>('TenantSettingsService', ['load', 'update', 'agree']);
    api.load.and.returnValue(of(settings()));
    await TestBed.configureTestingModule({
      imports: [SettingsPageComponent],
      providers: [provideRouter([]),
        provideHttpClient(),
        provideHttpClientTesting(),
        provideTransloco({
          config: { availableLangs: ['en', 'bn'], defaultLang: 'en', prodMode: true },
          loader: ShopperTranslocoHttpLoader,
        }),
        { provide: TenantSettingsService, useValue: api },
      ],
    }).compileComponents();
  });

  afterEach(() => {
    document.documentElement.removeAttribute('data-theme');
    localStorage.removeItem('shopper_web_theme');
  });

  function create() {
    const fixture = TestBed.createComponent(SettingsPageComponent);
    fixture.detectChanges();
    return fixture.componentInstance;
  }

  it('fills the form from the API and lists modules', () => {
    const page = create();
    expect(page.form?.default_vat_rate_pct).toBe(15);
    expect(page.form?.logo_url).toBe('');
    expect(page.moduleKeys()).toEqual(['inventory', 'procurement', 'expenses', 'accounting', 'customers', 'pos']);
    expect(page.form?.module_access['inventory']).toBeFalse();
    expect(page.form?.module_access['accounting']).toBeTrue();
  });

  it('asks only the admin of a shop that has not agreed, and keeps unsaved changes', () => {
    const role = spyOn(TestBed.inject(AuthService), 'role').and.returnValue('manager');
    const open = () => {
      const fixture = TestBed.createComponent(SettingsPageComponent);
      fixture.detectChanges();
      return fixture;
    };
    const notice = (f: ReturnType<typeof open>) => f.nativeElement.querySelector('[aria-labelledby="settings-terms"]');
    expect(notice(open())).toBeNull();

    role.and.returnValue('admin');
    api.load.and.returnValue(of(settings({ terms_version: LEGAL_INFO.version })));
    expect(notice(open())).toBeNull();

    api.load.and.returnValue(of(settings({ terms_version: null })));
    api.agree.and.returnValue(of(settings({ terms_version: LEGAL_INFO.version })));
    const fixture = open();
    fixture.componentInstance.form!.phone = '01700000000';
    notice(fixture).querySelector('button').click();
    fixture.detectChanges();
    expect(api.agree).toHaveBeenCalledOnceWith(LEGAL_INFO.version);
    expect(notice(fixture)).toBeNull();
    expect(fixture.componentInstance.form!.phone).toBe('01700000000');
  });

  it('shows six switches, all on, when module_access is empty', () => {
    api.load.and.returnValue(of(settings({ module_access: {} })));
    const fixture = TestBed.createComponent(SettingsPageComponent);
    fixture.detectChanges();
    const page = fixture.componentInstance;
    expect(page.moduleKeys().length).toBe(6);
    expect(Object.values(page.form!.module_access).every((on) => on)).toBeTrue();
    expect(fixture.nativeElement.querySelectorAll('[aria-labelledby="settings-modules"] input[role="switch"]').length).toBe(6);
    page.save();
    expect(api.update).not.toHaveBeenCalled();
  });

  it('keeps extra module keys after the known ones', () => {
    api.load.and.returnValue(of(settings({ module_access: { loyalty: false } })));
    const page = create();
    expect(page.moduleKeys()).toEqual(['inventory', 'procurement', 'expenses', 'accounting', 'customers', 'pos', 'loyalty']);
    expect(page.form!.module_access['loyalty']).toBeFalse();
  });

  it('does not call the API when nothing changed', () => {
    const page = create();
    page.save();
    expect(api.update).not.toHaveBeenCalled();
    expect(page.message()).toEqual({ key: 'settings.noChanges', error: false });
  });

  it('sends only changed fields, and empty text as null', () => {
    api.update.and.returnValue(of(settings({ theme_id: 'ruby', bin: null })));
    const page = create();
    page.form!.theme_id = 'ruby';
    page.form!.bin = '   ';
    page.form!.module_access['inventory'] = true;
    page.save();

    expect(api.update).toHaveBeenCalledWith({
      theme_id: 'ruby',
      bin: null,
      module_access: {
        inventory: true, procurement: true, expenses: true, accounting: true, customers: true, pos: true,
      },
    });
    expect(page.message()).toEqual({ key: 'settings.saved', error: false });
    expect(document.documentElement.getAttribute('data-theme')).toBe('ruby');
    expect(TestBed.inject(ThemeService).currentTheme()).toBe('ruby');
    expect(localStorage.getItem('shopper_web_theme')).toBe('ruby');
    expect(TestBed.inject(TenantSettingsStore).settings()?.theme_id).toBe('ruby');
    expect(page.saving()).toBeFalse();
  });

  it('lets only the admin choose whether sales are shown after returns', () => {
    api.update.and.returnValue(of(settings({ sales_after_returns: true })));
    const role = spyOn(TestBed.inject(AuthService), 'role').and.returnValue('manager');
    const toggle = 'input[name="sales_after_returns"]';
    const manager = TestBed.createComponent(SettingsPageComponent);
    manager.detectChanges();
    expect(manager.nativeElement.querySelector(toggle)).toBeNull();

    role.and.returnValue('admin');
    const admin = TestBed.createComponent(SettingsPageComponent);
    admin.detectChanges();
    expect(admin.nativeElement.querySelector(toggle)).not.toBeNull();
    admin.componentInstance.form!.sales_after_returns = true;
    admin.componentInstance.save();
    expect(api.update).toHaveBeenCalledWith({ sales_after_returns: true });
  });

  it('offers the VAT forms, the 6.3 address and the till 6.3 only to a VAT registered shop', async () => {
    spyOn(TestBed.inject(AuthService), 'role').and.returnValue('admin');
    const fields = ['input[name="vat_form_6.1"]', 'select[name="address_on_63"]', 'input[name="till_receipt_63"]'];
    const show = async () => {
      const fixture = TestBed.createComponent(SettingsPageComponent);
      fixture.detectChanges();
      await fixture.whenStable();
      fixture.detectChanges();
      return fixture;
    };
    const off = await show();
    for (const field of fields) expect(off.nativeElement.querySelector(field)).toBeNull();

    api.load.and.returnValue(of(settings({ vat_registered: true })));
    api.update.and.returnValue(of(settings({ vat_registered: true })));
    const on = await show();
    for (const field of fields) expect(on.nativeElement.querySelector(field)).not.toBeNull();
    const tick = (form: string) => on.nativeElement.querySelector(`input[name="vat_form_${form}"]`) as HTMLInputElement;
    expect([tick('6.1').checked, tick('6.2.1').checked, tick('6.5').checked, tick('6.10').checked])
      .toEqual([false, true, false, true]);
    tick('6.1').click();
    tick('6.10').click();
    on.componentInstance.form!.address_on_63 = 'branch';
    on.componentInstance.form!.till_receipt_63 = false;
    on.componentInstance.save();
    expect(api.update).toHaveBeenCalledWith({
      vat_forms: ['6.1', '6.2.1'], address_on_63: 'branch', till_receipt_63: false,
    });
  });

  it('lets only the admin say whether the shop is VAT registered', () => {
    api.update.and.returnValue(of(settings({ vat_registered: true })));
    const role = spyOn(TestBed.inject(AuthService), 'role').and.returnValue('manager');
    const toggle = 'input[name="vat_registered"]';
    const manager = TestBed.createComponent(SettingsPageComponent);
    manager.detectChanges();
    expect(manager.nativeElement.querySelector(toggle)).toBeNull();

    role.and.returnValue('admin');
    const admin = TestBed.createComponent(SettingsPageComponent);
    admin.detectChanges();
    expect(admin.nativeElement.querySelector(toggle)).not.toBeNull();
    admin.componentInstance.form!.vat_registered = true;
    admin.componentInstance.save();
    expect(api.update).toHaveBeenCalledWith({ vat_registered: true });
  });

  it('saves the default profit and refuses one below 0', () => {
    api.update.and.returnValue(of(settings({ default_profit_type: 'percent', default_profit_value: '12.50' })));
    const page = create();
    page.form!.default_profit_type = 'percent';
    page.form!.default_profit_value = -1;
    page.save();
    expect(api.update).not.toHaveBeenCalled();
    expect(page.message()?.key).toBe('settings.profitRange');
    page.form!.default_profit_value = 12.5;
    page.save();
    expect(api.update).toHaveBeenCalledWith({ default_profit_type: 'percent', default_profit_value: 12.5 });
  });

  it('rejects a VAT rate outside 0 to 100', () => {
    const page = create();
    page.form!.default_vat_rate_pct = 101;
    page.save();
    expect(api.update).not.toHaveBeenCalled();
    expect(page.message()?.key).toBe('settings.vatRange');
  });

  it('shows the API reason when the save is refused', () => {
    api.update.and.returnValue(
      throwError(() => new HttpErrorResponse({ status: 422, error: { detail: 'These settings cannot be empty: theme_id' } })),
    );
    const page = create();
    page.form!.default_language = 'bn';
    page.save();
    expect(page.message()?.text).toBe('These settings cannot be empty: theme_id');
    expect(page.saving()).toBeFalse();
  });

  it('counts unsaved changes and discards them', () => {
    const page = create();
    expect(page.dirtyCount()).toBe(0);
    page.form!.bin = '999';
    page.form!.module_access['pos'] = false;
    expect(page.dirtyCount()).toBe(2);

    page.discard();
    expect(page.dirtyCount()).toBe(0);
    expect(page.form!.bin).toBe('123');
    expect(page.form!.module_access['pos']).toBeTrue();
    expect(page.form!.module_access['inventory']).toBeFalse();
  });

  it('reports unsaved changes and blocks closing the tab only then', () => {
    const page = create();
    const clean = new Event('beforeunload', { cancelable: true }) as BeforeUnloadEvent;
    page.onBeforeUnload(clean);
    expect(page.hasUnsavedChanges()).toBeFalse();
    expect(clean.defaultPrevented).toBeFalse();

    page.form!.bin = '999';
    const dirty = new Event('beforeunload', { cancelable: true }) as BeforeUnloadEvent;
    page.onBeforeUnload(dirty);
    expect(page.hasUnsavedChanges()).toBeTrue();
    expect(dirty.defaultPrevented).toBeTrue();
  });

  it('counts a cleared VAT field so save can report it', () => {
    const page = create();
    page.form!.default_vat_rate_pct = null;
    expect(page.dirtyCount()).toBe(1);
    page.save();
    expect(page.message()?.key).toBe('settings.vatRange');
  });

  it('sends a gateway secret only when typed, and removes a saved one on request', () => {
    api.load.and.returnValue(of(settings({ sslcommerz_store_id: 'shop1', sslcommerz_store_password_set: true })));
    const page = create();
    expect(page.form!.sslcommerz_store_id).toBe('shop1');
    expect(page.form!.sslcommerz_store_password).toBe('');
    page.form!.sslcommerz_store_id = ' shop2 ';
    page.form!.bkash_password = '  ';
    expect(page.changes()).toEqual({ sslcommerz_store_id: 'shop2' });
    page.form!.sslcommerz_store_password = ' new-pass ';
    expect(page.changes().sslcommerz_store_password).toBe('new-pass');
    page.form!.sslcommerz_store_password = null;
    expect(page.changes().sslcommerz_store_password).toBeNull();
    page.discard();
    expect(page.dirtyCount()).toBe(0);
  });

  it('shows the gateway accounts to the admin only', () => {
    const role = spyOn(TestBed.inject(AuthService), 'role').and.returnValue('manager');
    const section = () => {
      const fixture = TestBed.createComponent(SettingsPageComponent);
      fixture.detectChanges();
      return fixture.nativeElement.querySelector('[aria-labelledby="settings-gateways"]');
    };
    expect(section()).toBeNull();
    role.and.returnValue('admin');
    expect(section()).not.toBeNull();
  });

  it('keeps "no limit" and a limit of 0 apart', () => {
    const page = create();
    expect(page.form!.default_credit_limit).toBeNull();
    page.form!.default_credit_limit = 0;
    expect(page.changes()).toEqual({ default_credit_limit: 0 });
    page.form!.default_credit_limit = -1;
    page.save();
    expect(page.message()?.key).toBe('settings.creditRange');
    page.form!.default_credit_limit = null;
    expect(page.changes()).toEqual({});
  });

  it("lets a cashier discount 5% until told otherwise, and checks the range", () => {
    const page = create();
    expect(page.form!.cashier_discount_limit_pct).toBe(5);
    page.form!.cashier_discount_limit_pct = 10;
    expect(page.changes()).toEqual({ cashier_discount_limit_pct: 10 });
    page.form!.cashier_discount_limit_pct = 101;
    page.save();
    expect(page.message()?.key).toBe('settings.discountRange');
  });

  it('sets when a till\'s product list counts as old, the note before the warning', () => {
    const page = create();
    expect([page.form!.catalog_note_hours, page.form!.catalog_warn_hours]).toEqual([1, 24]);
    page.form!.catalog_warn_hours = 48;
    expect(page.changes()).toEqual({ catalog_warn_hours: 48 });
    for (const [note, warn] of [[48, 48], [0, 48], [1.5, 48], [null, 48], [1, 721]]) {
      page.form!.catalog_note_hours = note;
      page.form!.catalog_warn_hours = warn;
      page.message.set(null);
      page.save();
      expect(page.message()?.key).toBe('settings.catalogRange');
    }
  });

  it('sets how long a sent sale stays on the phone, for a manager too', () => {
    const page = create();
    expect(page.form!.phone_sale_days).toBe(30);
    expect(page.changes()).toEqual({});
    page.form!.phone_sale_days = 0;
    expect(page.changes()).toEqual({ phone_sale_days: 0 });
    page.form!.phone_sale_days = 365;
    expect(page.changes()).toEqual({ phone_sale_days: 365 });
  });

  it('sets how long a quotation is valid', () => {
    const page = create();
    expect(page.form!.quotation_days).toBe(7);
    page.form!.quotation_days = null;
    expect(page.changes()).toEqual({});
    page.form!.quotation_days = 15;
    expect(page.changes()).toEqual({ quotation_days: 15 });
  });

  it('rounds to 2 decimals until told otherwise, and sends only the changed rounding', () => {
    const page = create();
    expect([page.form!.sale_line_decimals, page.form!.purchase_line_decimals, page.form!.bill_total_decimals]).toEqual([2, 2, 2]);
    page.form!.bill_total_decimals = 0;
    expect(page.changes()).toEqual({ bill_total_decimals: 0 });
    page.form!.bill_total_decimals = 2;
    expect(page.changes()).toEqual({});
  });

  it('picks the receipt name by the same rule as the server', () => {
    const page = create();
    expect(page.receiptTitle()).toBe('Acme Ltd');

    page.form!.default_language = 'bn';
    expect(page.receiptTitle()).toBe('Acme Ltd');
    page.form!.legal_title_bn = ' একমি লিমিটেড ';
    expect(page.receiptTitle()).toBe('একমি লিমিটেড');

    page.form!.default_language = 'en';
    page.form!.legal_title_en = '  ';
    expect(page.receiptTitle()).toBe('');
  });

  it('names known modules and leaves unknown ones as keys', () => {
    const page = create();
    expect(page.moduleLabel('pos')).toBe('settings.moduleNames.pos');
    expect(page.moduleLabel('procurement')).toBe('settings.moduleNames.procurement');
    expect(page.moduleLabel('loyalty')).toBeNull();
  });

  it('shows the load error when settings cannot be read', () => {
    api.load.and.returnValue(throwError(() => new Error('403')));
    const page = create();
    expect(page.message()?.key).toBe('settings.loadFailed');
    expect(page.loaded()).toBeFalse();
  });
});
