import { Component, EventEmitter, Input, Output } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslocoModule } from '@ngneat/transloco';

import { shopToday } from '../../core/shop-date';
import { ShopperButtonComponent } from './shopper-button.component';

/** Two days as YYYY-MM-DD, both included. */
export interface DateRange {
  from: string;
  to: string;
}

export const QUICK_RANGES = ['today', 'yesterday', 'thisWeek', 'thisMonth', 'lastMonth'] as const;
export type QuickRange = (typeof QUICK_RANGES)[number];

/** A week starts on Saturday. Ranges that are still running end today. */
export function quickRange(kind: QuickRange, today = shopToday()): DateRange {
  const [year, month, day] = today.split('-').map(Number);
  // Whole days in UTC, so the computer's time zone does not matter.
  const iso = (m: number, d: number) => new Date(Date.UTC(year, m - 1, d)).toISOString().slice(0, 10);
  switch (kind) {
    case 'today':
      return { from: today, to: today };
    case 'yesterday':
      return { from: iso(month, day - 1), to: iso(month, day - 1) };
    case 'thisWeek': {
      const sinceSaturday = (new Date(Date.UTC(year, month - 1, day)).getUTCDay() + 1) % 7;
      return { from: iso(month, day - sinceSaturday), to: today };
    }
    case 'thisMonth':
      return { from: iso(month, 1), to: today };
    case 'lastMonth':
      return { from: iso(month - 1, 1), to: iso(month, 0) };
  }
}

@Component({
  selector: 'app-date-range',
  host: { class: 'block' },
  standalone: true,
  imports: [FormsModule, TranslocoModule, ShopperButtonComponent],
  template: `
    <div class="space-y-4 rounded-2xl border border-shopper-border bg-shopper-surface p-4">
      <div class="flex flex-wrap gap-2">
        @for (kind of kinds; track kind) {
          <button
            type="button"
            (click)="pick(kind)"
            class="rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm font-semibold text-shopper-text"
          >
            {{ 'dateRange.' + kind | transloco }}
          </button>
        }
      </div>
      <form (ngSubmit)="apply()" class="flex flex-wrap items-end gap-4">
        <label class="field">
          <span class="field__label">{{ 'reports.startDate' | transloco }}</span>
          <input type="date" name="from" [(ngModel)]="from" class="field__control field__control--figures" />
        </label>
        <label class="field">
          <span class="field__label">{{ 'reports.endDate' | transloco }}</span>
          <input type="date" name="to" [(ngModel)]="to" class="field__control field__control--figures" />
        </label>
        <app-shopper-button type="submit" variant="secondary" [disabled]="!valid">
          {{ 'reports.apply' | transloco }}
        </app-shopper-button>
      </form>
    </div>
  `,
})
export class DateRangeComponent {
  @Input({ required: true }) set range(value: DateRange) {
    this.from = value.from;
    this.to = value.to;
  }
  @Output() rangeChange = new EventEmitter<DateRange>();

  readonly kinds = QUICK_RANGES;
  from = '';
  to = '';

  get valid(): boolean {
    return !!this.from && !!this.to && this.from <= this.to;
  }

  pick(kind: QuickRange): void {
    const range = quickRange(kind);
    this.range = range;
    this.rangeChange.emit(range);
  }

  apply(): void {
    if (this.valid) this.rangeChange.emit({ from: this.from, to: this.to });
  }
}
