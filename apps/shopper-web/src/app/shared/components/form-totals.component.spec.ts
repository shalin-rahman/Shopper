import { TestBed } from '@angular/core/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { TenantSettingsDto } from '../../core/tenant/tenant-settings.service';
import { TenantSettingsStore } from '../../core/tenant/tenant-settings.store';
import { FormTotalsComponent } from './form-totals.component';

describe('FormTotalsComponent', () => {
  function shown(settings: Partial<TenantSettingsDto> | null, inputs: Record<string, unknown>): string[] {
    TestBed.configureTestingModule({
      imports: [FormTotalsComponent, TranslocoTestingModule.forRoot({ langs: { en: {} }, translocoConfig: { defaultLang: 'en' } })],
      providers: [{ provide: TenantSettingsStore, useValue: { settings: () => settings } }],
    });
    const fixture = TestBed.createComponent(FormTotalsComponent);
    for (const [name, value] of Object.entries(inputs)) fixture.componentRef.setInput(name, value);
    fixture.detectChanges();
    const cells: NodeListOf<HTMLElement> = fixture.nativeElement.querySelectorAll('dd');
    return Array.from(cells, (c) => c.textContent!.trim());
  }

  it('leaves rounding out when there is none', () => {
    expect(shown(null, { qty: 1, price: 34.27 })).toEqual(['34.27', '0.00', '34.27']);
  });

  it('shows the rounding of the shop', () => {
    expect(shown({ sale_line_decimals: 2, bill_total_decimals: 0 }, { qty: 1, price: 34.27 }))
      .toEqual(['34.27', '0.00', '-0.27', '34.00']);
  });

  it('rounds a purchase by its own setting, and never the bill', () => {
    const shop = { sale_line_decimals: 2, bill_total_decimals: 0, purchase_line_decimals: 1 };
    expect(shown(shop, { qty: 1, price: 34.27, purchase: true })).toEqual(['34.30']);
  });

  it('shows nothing until quantity and price are there', () => {
    expect(shown(null, { qty: null, price: 5 })).toEqual([]);
  });
});
