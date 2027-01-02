import { DecimalPipe } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { Component, Input, OnChanges, OnDestroy, inject, signal } from '@angular/core';
import { RouterLink } from '@angular/router';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { Subscription } from 'rxjs';

import { environment } from '../../../environments/environment';
import { DueReminderComponent } from '../../shared/components/due-reminder.component';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { ShopperDataGridComponent } from '../../shared/components/shopper-data-grid.component';
import { saveBlob } from './save-blob';

interface DueRow {
  customer_id?: string;
  name?: string;
  name_bn?: string | null;
  phone?: string | null;
  total?: string;
}

/** What customers owe today, by how old the invoices are. */
@Component({
  selector: 'app-due-ages',
  standalone: true,
  imports: [
    DecimalPipe, DueReminderComponent, RouterLink, TranslocoModule, ShopperButtonComponent, ShopperDataGridComponent,
  ],
  template: `
    <div class="mb-4 flex flex-wrap items-end gap-4">
      <app-shopper-button variant="primary" [loading]="exporting()" (btnClick)="exportExcel()">
        {{ 'reports.exportExcel' | transloco }}
      </app-shopper-button>
    </div>
    <p class="mb-4 text-sm text-shopper-muted">{{ 'reports.dues.hint' | transloco }}</p>
    @if (error()) {
      <p role="alert" class="notice notice--error">{{ 'reports.loadFailed' | transloco }}</p>
    } @else if (loading()) {
      <div class="py-16 flex justify-center">
        <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-shopper-primary"></div>
      </div>
    } @else {
      <app-shopper-data-grid [data]="rows()" [columns]="columns">
        <ng-template #cell let-row="row" let-col="col">
          @if (col.key !== 'name') {
            <span class="whitespace-nowrap" [class.font-black]="!row.customer_id">{{ row[col.key] | number: '1.2-2' }}</span>
          } @else if (row.customer_id) {
            <a routerLink="/customers" [queryParams]="{ q: row.phone || row.name }" class="font-bold text-shopper-primary underline">{{ label(row) }}</a>
            <span class="block text-xs text-shopper-muted">{{ row.phone }}</span>
            <app-due-reminder [phone]="row.phone" [name]="label(row)" [due]="row.total" />
          } @else {
            <span class="font-black">{{ 'reports.sales.total' | transloco }}</span>
          }
        </ng-template>
      </app-shopper-data-grid>
    }
  `,
})
export class DueAgesComponent implements OnChanges, OnDestroy {
  /** Only says when to load again: the list is as of today. */
  @Input() refresh?: unknown;

  private readonly http = inject(HttpClient);
  private readonly i18n = inject(TranslocoService);
  private readonly url = `${environment.apiBaseUrl}/v1/tenant/reports/due-ages`;
  private request?: Subscription;

  readonly rows = signal<DueRow[]>([]);
  readonly loading = signal(false);
  readonly exporting = signal(false);
  readonly error = signal(false);

  readonly columns = [
    { key: 'name', label: 'invoices.cols.customer' },
    ...['d0_30', 'd31_60', 'd61_90', 'd90_plus', 'total'].map((key) => ({ key, label: `reports.dues.${key}`, align: 'right' })),
  ];

  /** '' is the whole shop. */
  @Input() branch = '';

  ngOnChanges(): void {
    this.load();
  }

  ngOnDestroy(): void {
    this.request?.unsubscribe();
  }

  label(row: DueRow): string {
    return (this.i18n.getActiveLang() === 'bn' ? row.name_bn || row.name : row.name) ?? '';
  }

  exportExcel(): void {
    this.exporting.set(true);
    this.http.get(this.url, { params: { ...this.params(), format: 'xlsx' }, responseType: 'blob' }).subscribe({
      next: (blob) => {
        this.exporting.set(false);
        saveBlob(blob, 'dues_by_age.xlsx');
      },
      error: () => {
        this.exporting.set(false);
        this.error.set(true);
      },
    });
  }

  private load(): void {
    this.request?.unsubscribe();
    this.loading.set(true);
    this.error.set(false);
    this.request = this.http.get<{ rows: DueRow[]; totals: object }>(this.url, { params: this.params() }).subscribe({
      next: (res) => {
        this.rows.set(res?.rows?.length ? [res.totals as DueRow, ...res.rows] : []);
        this.loading.set(false);
      },
      error: () => {
        this.error.set(true);
        this.loading.set(false);
      },
    });
  }

  private params(): Record<string, string> {
    return this.branch ? { branch_id: this.branch } : {};
  }
}
