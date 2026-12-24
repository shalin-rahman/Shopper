import { TestBed } from '@angular/core/testing';
import { ActivatedRoute, provideRouter } from '@angular/router';
import { TranslocoTestingModule } from '@ngneat/transloco';

import bn from '../../../assets/i18n/bn.json';
import en from '../../../assets/i18n/en.json';
import { LEGAL_DRAFT, LEGAL_INFO, LEGAL_SECTIONS, LegalDoc } from './legal-info';
import { LegalPageComponent } from './legal-page.component';

describe('LegalPageComponent', () => {
  let saved: string | null;
  beforeEach(() => (saved = localStorage.getItem('shopper.lang')));
  afterEach(() => (saved === null ? localStorage.removeItem('shopper.lang') : localStorage.setItem('shopper.lang', saved)));

  function open(doc: LegalDoc) {
    TestBed.configureTestingModule({
      imports: [
        LegalPageComponent,
        TranslocoTestingModule.forRoot({
          langs: { en, bn },
          translocoConfig: { availableLangs: ['en', 'bn'], defaultLang: 'en', reRenderOnLangChange: true },
          preloadLangs: true,
        }),
      ],
      providers: [provideRouter([]), { provide: ActivatedRoute, useValue: { snapshot: { data: { doc } } } }],
    });
    const fixture = TestBed.createComponent(LegalPageComponent);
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

  it('shows the owner, and says it is a draft until approved', () => {
    const el: HTMLElement = open('privacy').nativeElement;
    expect(el.querySelector('address')!.textContent).toContain(LEGAL_INFO.name);
    expect(el.querySelector('a[href^="mailto:"]')!.getAttribute('href')).toBe(`mailto:${LEGAL_INFO.email}`);
    expect(el.querySelector('a[href^="tel:"]')!.getAttribute('href')).toBe(`tel:${LEGAL_INFO.phone}`);
    expect(!!el.querySelector('[role=note]')).toBe(LEGAL_DRAFT);
  });

  it('shows support hours only when they are set', () => {
    const before = LEGAL_INFO.supportHours;
    const label = new RegExp(`${en.legal.supportHours}|${bn.legal.supportHours}`);
    try {
      LEGAL_INFO.supportHours = { en: '', bn: '' };
      const fixture = open('terms');
      const address = fixture.nativeElement.querySelector('address')!;
      expect(address.textContent).not.toMatch(label);
      LEGAL_INFO.supportHours = { en: 'Test hours', bn: 'Test hours' };
      fixture.nativeElement.querySelector('button')!.click();
      fixture.detectChanges();
      expect(address.textContent).toMatch(label);
      expect(address.textContent).toContain('Test hours');
    } finally {
      LEGAL_INFO.supportHours = before;
    }
  });
});
