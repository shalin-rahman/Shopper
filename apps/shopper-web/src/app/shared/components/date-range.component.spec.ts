import { TestBed } from '@angular/core/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { DateRange, DateRangeComponent, QuickRange, quickRange } from './date-range.component';

describe('quickRange', () => {
  const cases: [string, Record<QuickRange, [string, string]>][] = [
    // A Friday, the last day of a week.
    ['2027-01-01', {
      today: ['2027-01-01', '2027-01-01'], yesterday: ['2026-12-31', '2026-12-31'],
      thisWeek: ['2026-12-26', '2027-01-01'], thisMonth: ['2027-01-01', '2027-01-01'],
      lastMonth: ['2026-12-01', '2026-12-31'],
    }],
    // A Saturday, the first day of a week.
    ['2026-03-07', {
      today: ['2026-03-07', '2026-03-07'], yesterday: ['2026-03-06', '2026-03-06'],
      thisWeek: ['2026-03-07', '2026-03-07'], thisMonth: ['2026-03-01', '2026-03-07'],
      lastMonth: ['2026-02-01', '2026-02-28'],
    }],
  ];
  for (const [today, ranges] of cases) {
    for (const [kind, [from, to]] of Object.entries(ranges)) {
      it(`${kind} on ${today}`, () => expect(quickRange(kind as QuickRange, today)).toEqual({ from, to }));
    }
  }
});

describe('DateRangeComponent', () => {
  it('sends a quick range at once, and typed dates only when they are in order', () => {
    TestBed.configureTestingModule({
      imports: [DateRangeComponent, TranslocoTestingModule.forRoot({ langs: { en: {} } })],
    });
    const control = TestBed.createComponent(DateRangeComponent).componentInstance;
    control.range = { from: '2026-12-01', to: '2026-12-24' };
    const sent: DateRange[] = [];
    control.rangeChange.subscribe((r) => sent.push(r));

    control.from = '2026-12-25';
    control.apply();
    control.from = '';
    control.apply();
    expect(sent).toEqual([]);
    control.from = '2026-12-24';
    control.apply();
    control.pick('lastMonth');
    expect(sent).toEqual([{ from: '2026-12-24', to: '2026-12-24' }, quickRange('lastMonth')]);
    expect(control.from).toBe(quickRange('lastMonth').from);
  });
});
