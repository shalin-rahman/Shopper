import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { environment } from '../../../environments/environment';
import { shopToday } from '../../core/shop-date';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { saveBlob } from '../reports/save-blob';
import { DayEnd, DayEndRow } from './shift.model';

interface Line {
  name: string | null;
  key: string;
  row: DayEndRow;
  strong: boolean;
}

@Component({
  selector: 'app-day-end',
  standalone: true,
  imports: [CommonModule, FormsModule, TranslocoModule, ShopperButtonComponent],
  template: `
    <section class="shopper-print space-y-3">
      <div class="flex flex-wrap items-end justify-between gap-3">
        <h3 class="text-sm font-bold uppercase tracking-tighter">{{ 'shifts.dayEnd' | transloco }} <span class="hidden print:inline">{{ day }}</span></h3>
        <div class="flex flex-wrap items-center gap-2 print:hidden">
          <input type="date" [(ngModel)]="day" (ngModelChange)="load()" [max]="today" [attr.aria-label]="'shifts.day' | transloco" class="rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          <app-shopper-button variant="outline" (btnClick)="print()">{{ 'shifts.print' | transloco }}</app-shopper-button>
          <app-shopper-button variant="outline" (btnClick)="excel()">{{ 'shifts.excel' | transloco }}</app-shopper-button>
        </div>
      </div>
      @if (failed()) {
        <p class="text-sm font-semibold text-shopper-danger">{{ 'shifts.failed' | transloco }}</p>
      }
      <div class="overflow-x-auto rounded-3xl border border-shopper-border bg-shopper-surface/50">
        <table class="w-full whitespace-nowrap text-sm">
          <thead>
            <tr class="text-left text-xs uppercase text-shopper-muted">
              <th class="px-3 py-2">{{ 'shifts.cashier' | transloco }}</th>
              <th class="px-3 py-2">{{ 'shifts.salesCount' | transloco }}</th>
              @for (key of amounts; track key) {
                <th class="px-3 py-2">{{ 'shifts.' + key | transloco }}</th>
              }
              @for (method of methods(); track method) {
                <th class="px-3 py-2">{{ methodName(method) }}</th>
              }
              @for (key of cashColumns; track key) {
                <th class="px-3 py-2">{{ 'shifts.' + key | transloco }}</th>
              }
            </tr>
          </thead>
          <tbody>
            @for (line of lines(); track $index) {
              <tr class="border-t border-shopper-border" [class.font-black]="line.strong">
                <td class="px-3 py-2">
                  {{ line.name ?? (line.key | transloco) }}
                  @if (line.row.open_shifts) {
                    <span class="block text-xs text-shopper-muted">{{ 'shifts.stillOpen' | transloco }}</span>
                  }
                </td>
                <td class="px-3 py-2 text-right">{{ line.row.sales_count }}</td>
                @for (key of amounts; track key) {
                  <td class="px-3 py-2 text-right">{{ line.row[key] | number: '1.2-2' }}</td>
                }
                @for (method of methods(); track method) {
                  <td class="px-3 py-2 text-right">{{ line.row.methods[method] || 0 | number: '1.2-2' }}</td>
                }
                @for (key of cashColumns; track key) {
                  <td class="px-3 py-2 text-right">{{ line.row[key] | number: '1.2-2' }}</td>
                }
              </tr>
            } @empty {
              <tr><td class="px-3 py-4 text-shopper-muted" colspan="9">{{ 'shifts.dayEmpty' | transloco }}</td></tr>
            }
          </tbody>
        </table>
      </div>
    </section>
  `,
})
export class DayEndComponent implements OnInit {
  private http = inject(HttpClient);
  private transloco = inject(TranslocoService);
  private url = `${environment.apiBaseUrl}/v1/tenant/shifts/day-end`;

  readonly amounts = ['sales', 'returns', 'discount', 'due'] as const;
  readonly cashColumns = ['expected', 'counted', 'difference'] as const;
  readonly today = shopToday();
  day = this.today;
  readonly report = signal<DayEnd | null>(null);
  readonly failed = signal(false);
  readonly methods = computed(() => Object.keys(this.report()?.total.methods ?? {}).sort());

  /** Each branch's cashiers, then its subtotal, then the shop's total. */
  readonly lines = computed<Line[]>(() => {
    const report = this.report();
    if (!report?.cashiers?.length) return [];
    const lines: Line[] = [];
    for (const branch of report.branches) {
      for (const row of report.cashiers.filter((r) => r.branch_id === branch.branch_id)) {
        lines.push({ name: row.staff_name, key: 'shifts.noCashier', row, strong: false });
      }
      lines.push({ name: branch.branch_name, key: 'shifts.noBranch', row: branch, strong: true });
    }
    lines.push({ name: null, key: 'shifts.total', row: report.total, strong: true });
    return lines;
  });

  ngOnInit(): void {
    this.load();
  }

  methodName(method: string): string {
    const key = `invoices.methods.${method}`;
    const name = this.transloco.translate(key);
    return name === key ? method : name;
  }

  load(): void {
    this.failed.set(false);
    this.report.set(null);
    if (!this.day) return;
    this.http.get<DayEnd>(this.url, { params: { day: this.day } }).subscribe({
      next: (report) => this.report.set(report?.total ? report : null),
      error: () => this.failed.set(true),
    });
  }

  print(): void {
    window.print();
  }

  excel(): void {
    this.http.get(this.url, { params: { day: this.day, format: 'xlsx' }, responseType: 'blob' }).subscribe({
      next: (blob) => saveBlob(blob, `day_end_${this.day}.xlsx`),
      error: () => this.failed.set(true),
    });
  }
}
