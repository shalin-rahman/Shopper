import { DecimalPipe } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import {
  ChangeDetectionStrategy, Component, ElementRef, EventEmitter, Input, OnChanges, OnDestroy, Output, inject, signal,
} from '@angular/core';
import { TranslocoModule } from '@ngneat/transloco';
import { Subscription } from 'rxjs';

import { environment } from '../../../environments/environment';
import { LocaleService } from '../../core/i18n/locale.service';
import { saveBlob } from '../../features/reports/save-blob';
import { PartyKind, PartyRow, owesKey } from '../party';
import { DateRange, DateRangeComponent, quickRange } from './date-range.component';
import { ShopperButtonComponent } from './shopper-button.component';

interface Statement {
  opening: string;
  /** `day` is DD-MM-YYYY, as the API writes dates. */
  lines: {
    day: string; kind: string; reference: string | null; method: string | null; charge: string; credit: string; balance: string;
  }[];
  charged: string;
  credited: string;
  closing: string;
}

/** Everything between the shop and one customer or supplier in a range of days, and who owes whom at the end. */
@Component({
  selector: 'app-party-statement',
  standalone: true,
  imports: [DecimalPipe, TranslocoModule, DateRangeComponent, ShopperButtonComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  styles: [`
    /* The page header stays on top of what is scrolled to. */
    :host { display: block; scroll-margin-top: 8rem; }
    th, td { padding: 0.5rem 0.75rem; }
    td + td + td, th + th + th { text-align: right; white-space: nowrap; }
    .day { white-space: nowrap; }
    .what { min-width: 9rem; overflow-wrap: anywhere; }
    tbody tr { border-top: 1px solid var(--shopper-border); }
    .sum { font-weight: 800; }
    .day-small { display: none; }
    /* On a phone the day and the text go above the three amounts, so the balance is never cut off. */
    @media (max-width: 639px) {
      table, thead, tbody { display: block; }
      tr { display: grid; grid-template-columns: repeat(3, 1fr); padding: 0.5rem 0; }
      th, td { padding: 0.125rem 0.5rem; }
      .day { display: none; }
      .day-small { display: block; }
      .what { grid-column: 1 / -1; }
    }
  `],
  template: `
    <section class="space-y-4 p-4 sm:p-6 rounded-3xl bg-shopper-surface border border-shopper-border">
      <div class="flex flex-wrap items-start justify-between gap-2">
        <h3 class="text-lg font-bold text-shopper-text break-words min-w-0">
          {{ 'party.statement' | transloco }} · {{ party.name_en }} ({{ party.code }})
        </h3>
        <app-shopper-button variant="ghost" size="sm" (btnClick)="closed.emit()">{{ 'party.close' | transloco }}</app-shopper-button>
      </div>
      <app-date-range [range]="range" (rangeChange)="load($event)" />
      @if (error(); as key) {
        <p role="alert" class="notice notice--error">{{ key | transloco }}</p>
      }
      @if (statement(); as s) {
        <p class="text-lg font-black text-shopper-text">
          {{ owes(s.closing) | transloco }}@if (amount(s.closing); as text) {: {{ text }}}
        </p>
        <div class="overflow-x-auto rounded-2xl border border-shopper-border bg-shopper-bg">
          <table class="w-full text-left text-sm text-shopper-text">
            <thead class="text-shopper-muted">
              <tr>
                <th scope="col" class="day">{{ 'invoices.cols.date' | transloco }}</th>
                <th scope="col" class="what">{{ 'party.what' | transloco }}</th>
                <th scope="col">{{ 'party.' + kind + '.charge' | transloco }}</th>
                <th scope="col">{{ 'party.credit' | transloco }}</th>
                <th scope="col">{{ 'party.balance' | transloco }}</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td class="day"></td>
                <td class="what">{{ 'party.before' | transloco }}</td>
                <td></td>
                <td></td>
                <td>{{ s.opening | number: '1.2-2' }}</td>
              </tr>
              @for (line of s.lines; track $index) {
                <tr>
                  <td class="day">{{ line.day }}</td>
                  <td class="what">
                    <span class="day-small text-shopper-muted">{{ line.day }}</span>
                    {{ 'party.kinds.' + line.kind | transloco }}
                    @if (line.method) { ({{ 'party.methods.' + line.method | transloco }}) }
                    @if (line.reference && line.kind !== 'opening_due') {
                      <span class="block text-xs text-shopper-muted">{{ line.reference }}</span>
                    }
                  </td>
                  <td>@if (+line.charge) { {{ line.charge | number: '1.2-2' }} }</td>
                  <td>@if (+line.credit) { {{ line.credit | number: '1.2-2' }} }</td>
                  <td>{{ line.balance | number: '1.2-2' }}</td>
                </tr>
              } @empty {
                <tr><td class="day"></td><td class="what" colspan="4">{{ 'party.noLines' | transloco }}</td></tr>
              }
              <tr class="sum">
                <td class="day"></td>
                <td class="what">{{ 'reports.sales.total' | transloco }}</td>
                <td>{{ s.charged | number: '1.2-2' }}</td>
                <td>{{ s.credited | number: '1.2-2' }}</td>
                <td>{{ s.closing | number: '1.2-2' }}</td>
              </tr>
            </tbody>
          </table>
        </div>
        @if (belowZero(s)) {
          <p class="text-sm text-shopper-muted">{{ 'party.' + kind + '.minus' | transloco }}</p>
        }
        <div class="flex flex-wrap gap-2">
          <app-shopper-button variant="primary" [loading]="downloading() === 'bn'" [disabled]="!!downloading()" (btnClick)="download('bn')">
            {{ 'party.pdfBn' | transloco }}
          </app-shopper-button>
          <app-shopper-button variant="outline" [loading]="downloading() === 'en'" [disabled]="!!downloading()" (btnClick)="download('en')">
            {{ 'party.pdfEn' | transloco }}
          </app-shopper-button>
        </div>
      } @else if (!error()) {
        <div class="py-8 flex justify-center">
          <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-shopper-primary"></div>
        </div>
      }
    </section>
  `,
})
export class PartyStatementComponent implements OnChanges, OnDestroy {
  private readonly http = inject(HttpClient);
  private readonly locale = inject(LocaleService);
  private readonly host = inject<ElementRef<HTMLElement>>(ElementRef);
  private request?: Subscription;

  @Input({ required: true }) kind!: PartyKind;
  @Input({ required: true }) party!: PartyRow;
  @Output() closed = new EventEmitter<void>();

  range: DateRange = quickRange('thisMonth');
  readonly statement = signal<Statement | null>(null);
  readonly downloading = signal<'en' | 'bn' | null>(null);
  /** The key of the text to show. */
  readonly error = signal<string | null>(null);

  ngOnChanges(): void {
    this.load(this.range);
    // It opens above the list, out of sight of a button further down.
    setTimeout(() => this.host.nativeElement.scrollIntoView({ block: 'start' }));
  }

  ngOnDestroy(): void {
    this.request?.unsubscribe();
  }

  load(range: DateRange): void {
    this.range = range;
    // A slow answer for earlier days must not replace this one.
    this.request?.unsubscribe();
    this.statement.set(null);
    this.error.set(null);
    this.request = this.http.get<Statement>(this.url(), { params: this.days() }).subscribe({
      next: (statement) => this.statement.set(statement),
      error: (err: unknown) => {
        const tooLong = err instanceof HttpErrorResponse && err.status === 422;
        this.error.set(tooLong ? 'reports.sales.tooLong' : 'party.loadFailed');
      },
    });
  }

  download(lang: 'en' | 'bn'): void {
    const { from, to } = this.range;
    this.downloading.set(lang);
    this.error.set(null);
    this.http.get(this.url(), { params: { ...this.days(), format: 'pdf', lang }, responseType: 'blob' }).subscribe({
      next: (blob) => {
        this.downloading.set(null);
        saveBlob(blob, `statement_${this.party.code.replace(/[^\w-]+/g, '-')}_${from}_to_${to}.pdf`);
      },
      error: () => {
        this.downloading.set(null);
        this.error.set('party.loadFailed');
      },
    });
  }

  owes(amount: string): string {
    return owesKey(this.kind, amount);
  }

  /** Without its sign: the words before it say who owes. */
  amount(value: string): string {
    const taka = Math.abs(Math.round(Number(value) * 100)) / 100;
    return taka ? this.locale.formatCurrency(taka) : '';
  }

  belowZero(statement: Statement): boolean {
    return [statement.opening, ...statement.lines.map((line) => line.balance)].some((value) => Number(value) < 0);
  }

  private url(): string {
    return `${environment.apiBaseUrl}/v1/tenant/${this.kind}/${this.party.id}/statement`;
  }

  private days() {
    return { date_from: this.range.from, date_to: this.range.to };
  }
}
