import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { ActivatedRoute, provideRouter } from '@angular/router';
import { TranslocoTestingModule } from '@ngneat/transloco';

import bn from '../../../assets/i18n/bn.json';
import en from '../../../assets/i18n/en.json';
import { LEGAL_DRAFT, LEGAL_SECTIONS, LegalDoc, PlatformInfo } from './legal-info';
import { LegalPageComponent } from './legal-page.component';

const details: PlatformInfo = {
  brand: 'Test Shops', name: 'Test Owner', address: 'Test Road, Dhaka', email: 'owner@example.com', phone: '01700000000',
  support_hours_en: 'Sat-Thu', support_hours_bn: 'শনি-বৃহস্পতি',
};
const none: PlatformInfo = { brand: '', name: '', address: '', email: '', phone: '', support_hours_en: '', support_hours_bn: '' };

describe('LegalPageComponent', () => {
  let saved: string | null;
  beforeEach(() => (saved = localStorage.getItem('shopper.lang')));
  afterEach(() => (saved === null ? localStorage.removeItem('shopper.lang') : localStorage.setItem('shopper.lang', saved)));

  /** Null: the API does not answer. */
  function open(doc: LegalDoc, info: PlatformInfo | null = details) {
    TestBed.configureTestingModule({
      imports: [
        LegalPageComponent,
        TranslocoTestingModule.forRoot({
          langs: { en, bn },
          translocoConfig: { availableLangs: ['en', 'bn'], defaultLang: 'en', reRenderOnLangChange: true },
          preloadLangs: true,
        }),
      ],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting(), { provide: ActivatedRoute, useValue: { snapshot: { data: { doc } } } }],
    });
    const fixture = TestBed.createComponent(LegalPageComponent);
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).not.toContain(en.legal.notGiven);
    const request = TestBed.inject(HttpTestingController).expectOne('/api/v1/platform-info');
    if (info) request.flush(info);
    else request.error(new ProgressEvent('error'));
    fixture.detectChanges();
    return fixture;
  }

  for (const doc of ['privacy', 'terms'] as const) {
    it(`${doc} shows every section in both languages, with no text missing`, () => {
      const fixture = open(doc);
      const el: HTMLElement = fixture.nativeElement;
      for (const texts of [en, bn]) {
        const page = texts.legal[doc] as unknown as Record<string, { title: string; body: string }>;
        expect(el.querySelector('h1')!.textContent).toContain(texts.legal[doc].title);
        for (const id of LEGAL_SECTIONS[doc]) expect(el.textContent).toContain(page[id].title);
        expect(Object.keys(page).length).toBe(LEGAL_SECTIONS[doc].length + 1);
        expect(el.textContent).not.toMatch(/legal\.|\{\{/);
        el.querySelector('button')!.click();
        fixture.detectChanges();
      }
    });
  }

  it('shows every detail given, with the hours in the language of the page', () => {
    const fixture = open('privacy');
    const el: HTMLElement = fixture.nativeElement;
    const address = el.querySelector('address')!;
    for (const text of ['Test Shops', 'Test Owner', 'Test Road, Dhaka', 'Sat-Thu']) expect(address.textContent).toContain(text);
    expect(el.querySelector('a[href^="mailto:"]')!.getAttribute('href')).toBe('mailto:owner@example.com');
    expect(el.querySelector('a[href^="tel:"]')!.getAttribute('href')).toBe('tel:01700000000');
    expect(el.querySelector('section p')!.textContent).toContain('Test Shops is shop software run by Test Owner,');
    expect(!!el.querySelector('[role=note]')).toBe(LEGAL_DRAFT);
    el.querySelector('button')!.click();
    fixture.detectChanges();
    expect(el.querySelector('address')!.textContent).toContain('শনি-বৃহস্পতি');
  });

  it('leaves out a phone and support hours that are not given', () => {
    const el: HTMLElement = open('terms', { ...details, phone: '', support_hours_en: '' }).nativeElement;
    expect(el.querySelector('a[href^="tel:"]')).toBeNull();
    expect(el.querySelector('address')!.textContent).not.toContain(en.legal.supportHours);
    expect(el.querySelectorAll('address div').length).toBe(4);
    expect(el.textContent).not.toContain(en.legal.notGiven);
  });

  it('says that the operator gave no details, in both languages', () => {
    const fixture = open('privacy', none);
    const el: HTMLElement = fixture.nativeElement;
    expect(el.querySelectorAll('address div').length).toBe(0);
    for (const texts of [en, bn]) {
      expect(el.textContent).toContain(texts.legal.notGiven);
      expect(el.querySelector('section p')!.textContent).toContain(texts.legal.thisService);
      expect(el.querySelector('section p')!.textContent).toContain(texts.legal.itsOperator);
      el.querySelector('button')!.click();
      fixture.detectChanges();
    }
  });

  it('does not say so when the details could not be loaded', () => {
    const el: HTMLElement = open('privacy', null).nativeElement;
    expect(el.querySelector('[role=alert]')!.textContent).toContain(en.legal.loadFailed);
    expect(el.textContent).not.toContain(en.legal.notGiven);
  });
});
