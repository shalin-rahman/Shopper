import { signal } from '@angular/core';
import { TestBed } from '@angular/core/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import bn from '../../../assets/i18n/bn.json';
import en from '../../../assets/i18n/en.json';
import { TenantSettingsStore } from '../../core/tenant/tenant-settings.store';
import { DueReminderComponent, mobileNumber } from './due-reminder.component';

describe('DueReminderComponent', () => {
  function links(lang: 'en' | 'bn', phone: string | null, due: string | null): string[] {
    TestBed.configureTestingModule({
      imports: [DueReminderComponent, TranslocoTestingModule.forRoot({
        langs: { en, bn },
        translocoConfig: { availableLangs: ['en', 'bn'], defaultLang: lang },
        preloadLangs: true,
      })],
      providers: [{
        provide: TenantSettingsStore,
        useValue: { settings: signal({ legal_title_en: 'Rahim & Sons', legal_title_bn: 'রহিম স্টোর' }) },
      }],
    });
    const fixture = TestBed.createComponent(DueReminderComponent);
    fixture.componentRef.setInput('phone', phone);
    fixture.componentRef.setInput('name', lang === 'bn' ? 'করিম' : 'Karim');
    fixture.componentRef.setInput('due', due);
    fixture.detectChanges();
    return [...fixture.nativeElement.querySelectorAll('a')].map((a: HTMLAnchorElement) => a.getAttribute('href')!);
  }

  it('reads the ways a mobile number is written, and nothing else', () => {
    for (const phone of ['01711000000', '+8801711000000', '8801711000000', '01711-000 000', '০১৭১১০০০০০০']) {
      expect(mobileNumber(phone)).withContext(phone).toBe('8801711000000');
    }
    for (const phone of [null, undefined, '', '029551234', '01211000000', '0171100000', '017110000001', '+14155550100', '01711000000/01811000000']) {
      expect(mobileNumber(phone)).withContext(String(phone)).toBeNull();
    }
  });

  it('writes the customer, the amount and the shop into both messages', () => {
    const [whatsapp, sms] = links('en', '01711000000', '1250.50');
    expect(whatsapp).toMatch(/^https:\/\/wa\.me\/8801711000000\?text=/);
    expect(sms).toMatch(/^sms:\+8801711000000\?body=/);
    for (const link of [whatsapp, sms]) {
      const text = decodeURIComponent(link.slice(link.indexOf('=') + 1));
      expect(text).toContain('Karim');
      expect(text).toContain('1,250.50');
      expect(text).toContain('\nRahim & Sons');
      expect(link).not.toContain('&');
    }
  });

  it('writes in Bangla on a Bangla screen', () => {
    const text = decodeURIComponent(links('bn', '01711000000', '1250.50')[0]);
    expect(text).toContain('করিম');
    expect(text).toContain('১,২৫০.৫০');
    expect(text).toContain('রহিম স্টোর');
  });

  for (const [what, phone, due] of [
    ['a number', null, '10'], ['a due', '01711000000', '0.00'], ['a due the customer owes', '01711000000', '-5.00'],
  ] as const) {
    it(`shows no link without ${what}`, () => expect(links('en', phone, due)).toEqual([]));
  }
});
