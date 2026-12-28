import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { DayEndComponent } from './day-end.component';
import { ShiftsPageComponent } from './shifts-page.component';
import { DayEndRow } from './shift.model';

describe('Shifts', () => {
  function setup() {
    TestBed.configureTestingModule({
      imports: [ShiftsPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    return TestBed.inject(HttpTestingController);
  }

  it('does not close before the cash is counted, then sends the count', () => {
    const http = setup();
    const page = TestBed.createComponent(ShiftsPageComponent).componentInstance;
    const shift = { id: 's1' } as never;

    page.close(shift);
    http.expectNone('/api/v1/tenant/shifts/s1/close');
    expect(page.error()).not.toBeNull();

    page.counted = 0;
    page.note = ' short ';
    page.close(shift);
    const req = http.expectOne('/api/v1/tenant/shifts/s1/close');
    expect(req.request.body).toEqual({ counted_cash: 0, note: 'short' });
  });

  it('lists each branch cashiers, then the branch, then the total', () => {
    setup();
    const report = TestBed.createComponent(DayEndComponent).componentInstance;
    const row = (branch_id: string | null, staff_name: string | null, branch_name: string | null) =>
      ({ branch_id, staff_name, branch_name, methods: {} }) as DayEndRow;
    report.report.set({
      day: '2026-12-26',
      cashiers: [row('a', 'Rina', 'Main'), row('b', 'Karim', 'Bazar')],
      branches: [row('b', null, 'Bazar'), row('a', null, 'Main')],
      total: row(null, null, null),
    });

    expect(report.lines().map((l) => l.name ?? l.key)).toEqual(['Karim', 'Bazar', 'Rina', 'Main', 'shifts.total']);
  });
});
