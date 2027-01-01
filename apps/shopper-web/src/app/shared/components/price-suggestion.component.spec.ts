import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { AuthService } from '../../core/auth/auth.service';
import { TenantSettingsStore } from '../../core/tenant/tenant-settings.store';
import { PriceSuggestionComponent } from './price-suggestion.component';

describe('PriceSuggestionComponent', () => {
  function make(settings: object, role = 'manager') {
    TestBed.configureTestingModule({
      imports: [PriceSuggestionComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [
        { provide: TenantSettingsStore, useValue: { settings: signal(settings) } },
        { provide: AuthService, useValue: { role: signal(role) } },
      ],
    });
    const fixture = TestBed.createComponent(PriceSuggestionComponent);
    const sent: (number | null)[] = [];
    fixture.componentInstance.priceChange.subscribe((p) => sent.push(p));
    const cost = (value: number | null) => {
      fixture.componentRef.setInput('cost', value);
      fixture.detectChanges();
    };
    cost(80);
    return { page: fixture.componentInstance, el: fixture.nativeElement as HTMLElement, sent, cost };
  }
  const PERCENT = { default_profit_type: 'percent', default_profit_value: '12.50' };

  it('adds a percent of the cost, or an amount, and sends nothing until the box is ticked', () => {
    const { page, sent, el, cost } = make(PERCENT);
    expect(page.price()).toBe(90);
    expect(el.querySelector('input[type=checkbox]')).not.toBeNull();
    cost(100);
    page.edit(120);
    expect(sent).toEqual([]);
    page.agree(true);
    page.edit(125);
    page.agree(false);
    expect(sent).toEqual([120, 125, null]);
    TestBed.resetTestingModule();

    expect(make({ default_profit_type: 'amount', default_profit_value: '7.25' }).page.price()).toBe(87.25);
  });

  it('follows the cost while the suggestion is kept', () => {
    const { page, sent, cost } = make(PERCENT);
    page.agree(true);
    cost(100);
    cost(null);
    expect(sent).toEqual([90, 112.5, null]);
  });

  it('shows nothing without a default profit or to someone who may not change prices', () => {
    expect(make({ default_profit_type: 'none', default_profit_value: '0' }).el.querySelector('input')).toBeNull();
    TestBed.resetTestingModule();
    expect(make(PERCENT, 'accountant').el.querySelector('input')).toBeNull();
  });

  it('drops the typed price when the cost or the product changes', () => {
    const { page, sent, cost } = make(PERCENT);
    page.agree(true);
    page.edit(95);
    cost(100);
    expect(page.price()).toBe(112.5);
  });

  it('forgets the agreement when another product is shown', () => {
    const { page, sent, cost } = make(PERCENT);
    const fixtureInput = (value: string) => {
      fixture.componentRef.setInput('current', value);
      fixture.detectChanges();
    };
    const fixture = TestBed.createComponent(PriceSuggestionComponent);
    const own = fixture.componentInstance;
    const out: (number | null)[] = [];
    own.priceChange.subscribe((p) => out.push(p));
    fixture.componentRef.setInput('cost', 80);
    fixtureInput('90.00');
    own.agree(true);
    own.edit(95);
    fixtureInput('95.00');
    expect([own.agreed(), own.price(), out.at(-1)]).toEqual([false, 90, null]);
  });
});
