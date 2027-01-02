import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { DueAgesComponent } from './due-ages.component';

describe('DueAgesComponent', () => {
  it('links each customer to the customer list, with reminders where there is a mobile number', () => {
    TestBed.configureTestingModule({
      imports: [DueAgesComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} }, translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [provideRouter([]), provideHttpClient(), provideHttpClientTesting()],
    });
    const fixture = TestBed.createComponent(DueAgesComponent);
    fixture.componentRef.setInput('branch', '');
    fixture.detectChanges();
    TestBed.inject(HttpTestingController).expectOne((r) => r.url.endsWith('/reports/due-ages')).flush({
      totals: { total: '30.00' },
      rows: [
        { customer_id: 'c1', name: 'Karim', phone: '01711000000', total: '10.00' },
        { customer_id: 'c2', name: 'Rahim', phone: null, total: '20.00' },
      ],
    });
    fixture.detectChanges();
    const hrefs = [...new Set([...fixture.nativeElement.querySelectorAll('a')].map((a: HTMLAnchorElement) => a.getAttribute('href')!))];
    expect(hrefs.filter((h) => h.startsWith('/customers'))).toEqual(['/customers?q=01711000000', '/customers?q=Rahim']);
    expect(hrefs.filter((h) => !h.startsWith('/')).map((h) => h.split('?')[0])).toEqual([
      'https://wa.me/8801711000000', 'sms:+8801711000000',
    ]);
  });
});
