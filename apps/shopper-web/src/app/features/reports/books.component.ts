import { DecimalPipe } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, Input, OnChanges, OnDestroy, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { Subscription } from 'rxjs';

import { environment } from '../../../environments/environment';
import { LocaleService } from '../../core/i18n/locale.service';
import { DateRange } from '../../shared/components/date-range.component';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { ShopperDataGridComponent } from '../../shared/components/shopper-data-grid.component';
import { saveBlob } from './save-blob';
import { BankAccount } from '../../shared/bank-accounts';

/** The names of the API routes. */
export const BOOKS = ['profit-loss', 'balance-sheet', 'ledger', 'trial-balance'] as const;
export type Book = (typeof BOOKS)[number];
/** Cash, bank, mobile wallet, card. */
export const MONEY_ACCOUNTS = ['1000', '1001', '1002', '1003'] as const;
/** What can move money. Any other type is shown as the API sends it. */
export const MOVE_TYPES = [
  'payment', 'collection', 'refund', 'gateway_payment', 'gateway_refund', 'advance', 'advance_vat', 'advance_used', 'advance_return', 'advance_return_vat', 'supplier_payment', 'stock_in', 'expense',
  'transfer', 'opening', 'legacy',
] as const;
/** Only these descriptions say more than the type does. */
const TOLD = ['supplier_payment', 'stock_in', 'expense', 'transfer'];
export const LEDGER_PAGE = 100;

interface Named {
  name_en: string | null;
  name_bn: string | null;
}
type Row = Named & { code: string; amount: string };

interface ProfitLoss {
  sales: string;
  cost_of_goods: string;
  gross_profit: string;
  expenses: Row[];
  stock_loss: string;
  net_profit: string;
}

interface BalanceSheet {
  assets: Row[];
  liabilities: Row[];
  equity: Row[];
  earlier_profit: string;
  period_profit: string;
  total_assets: string;
  total_liabilities: string;
  total_equity: string;
}

interface Ledger {
  opening: string;
  debit: string;
  credit: string;
  closing: string;
  line_count: number;
  lines: {
    entry_date: string;
    reference_type: string | null;
    description: string | null;
    document_no: string | null;
    party: string | null;
  }[];
}

/** One line of a statement: a text of ours or a name of the shop's, and an amount. */
interface Line {
  key?: string;
  named?: Named;
  amount: number;
  total?: boolean;
}

const line = (key: string, amount: number | string, total = false): Line => ({ key, amount: Number(amount) || 0, total }); // no -0
const rows = (list: Row[], sign = 1): Line[] =>
  list.map((row) => ({ ...(row.name_en ? { named: row } : { key: 'otherExpenses' }), amount: sign * Number(row.amount) }));

@Component({
  selector: 'app-books',
  standalone: true,
  imports: [DecimalPipe, FormsModule, TranslocoModule, ShopperButtonComponent, ShopperDataGridComponent],
  template: `
    <div class="mb-6 flex flex-wrap gap-2">
      @for (item of books; track item) {
        <button
          type="button"
          (click)="open(item)"
          [attr.aria-pressed]="book() === item"
          class="rounded-xl border bg-shopper-bg px-3 py-2 text-sm font-semibold"
          [class.border-shopper-primary]="book() === item"
          [class.text-shopper-primary]="book() === item"
          [class.border-shopper-border]="book() !== item"
          [class.text-shopper-text]="book() !== item"
        >
          {{ 'reports.books.views.' + item | transloco }}
        </button>
      }
    </div>

    <div class="mb-4 flex flex-wrap items-end gap-4">
      @if (book() === 'ledger') {
        <label class="field">
          <span class="field__label">{{ 'reports.books.account' | transloco }}</span>
          <select class="field__control" [ngModel]="account()" (ngModelChange)="chooseAccount($event)">
            @for (code of moneyAccounts; track code) {
              <option [value]="code">{{ 'reports.books.money.' + code | transloco }}</option>
            }
            @for (b of banks(); track b.id) {
              <option [value]="b.account_code">{{ b.name }}</option>
            }
          </select>
        </label>
      }
      <app-shopper-button variant="primary" [loading]="exporting()" (btnClick)="download('xlsx')">
        {{ 'reports.exportExcel' | transloco }}
      </app-shopper-button>
      <app-shopper-button variant="secondary" [loading]="exporting()" (btnClick)="download('pdf')">
        {{ 'reports.exportPdf' | transloco }}
      </app-shopper-button>
    </div>

    @if (error(); as key) {
      <p role="alert" class="notice notice--error">{{ key | transloco }}</p>
    } @else if (loading()) {
      <div class="py-16 flex justify-center">
        <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-shopper-primary"></div>
      </div>
    } @else {
      <p class="mb-4 text-sm text-shopper-muted">{{ 'reports.books.hints.' + book() | transloco }}</p>

      @if (statement(); as lines) {
        <dl class="max-w-2xl rounded-2xl border border-shopper-border bg-shopper-bg px-4 py-2">
          @for (item of lines; track $index) {
            <div
              class="flex items-baseline justify-between gap-4 py-2 text-sm"
              [class.font-black]="item.total"
              [class.border-t]="item.total"
              [class.border-shopper-border]="item.total"
            >
              <dt class="min-w-0 break-words">{{ item.named ? name(item.named) : ('reports.books.' + item.key | transloco) }}</dt>
              <dd class="whitespace-nowrap" [class.text-shopper-danger]="item.total && item.amount < 0">
                {{ item.amount | number: '1.2-2' }}
              </dd>
            </div>
          }
        </dl>
      } @else {
        @if (cashBook(); as cash) {
          <dl class="mb-4 max-w-2xl rounded-2xl border border-shopper-border bg-shopper-bg px-4 py-2">
            @for (key of cashTotals; track key) {
              <div class="flex items-baseline justify-between gap-4 py-2 text-sm" [class.font-black]="key === 'closing'">
                <dt>{{ 'reports.books.cash.' + key | transloco }}</dt>
                <dd class="whitespace-nowrap">{{ cash[key] | number: '1.2-2' }}</dd>
              </div>
            }
          </dl>
          <app-shopper-data-grid [data]="cash.lines" [columns]="cashColumns">
            <ng-template #cell let-row="row" let-col="col">
              @if (col.key === 'reference_type') {
                <span class="font-bold">
                  {{ isKnown(row.reference_type) ? ('reports.books.types.' + row.reference_type | transloco) : row.reference_type }}
                </span>
                @if (row.document_no || row.party) {
                  <span class="block text-xs">{{ row.document_no }} {{ row.party }}</span>
                }
                @if (row.description && isTold(row.reference_type)) {
                  <span class="block text-xs text-shopper-muted">{{ told(row.description) }}</span>
                }
              } @else if (col.key === 'entry_date') {
                <span class="whitespace-nowrap">{{ row.entry_date }}</span>
              } @else {
                <span class="whitespace-nowrap">{{ row[col.key] | number: '1.2-2' }}</span>
              }
            </ng-template>
          </app-shopper-data-grid>
          @if (page() > 0 || hasNext()) {
            <div class="mt-4 flex justify-end gap-2">
              <app-shopper-button variant="outline" [disabled]="page() === 0" (btnClick)="loadPage(page() - 1)">
                {{ 'common.previous' | transloco }}
              </app-shopper-button>
              <app-shopper-button variant="outline" [disabled]="!hasNext()" (btnClick)="loadPage(page() + 1)">
                {{ 'common.next' | transloco }}
              </app-shopper-button>
            </div>
          }
        } @else {
          <app-shopper-data-grid [data]="trial()" [columns]="trialColumns">
            <ng-template #cell let-row="row" let-col="col">
              @if (col.key === 'code') {
                @if (row.code) {
                  <span class="font-bold">{{ row.code }} · {{ name(row) }}</span>
                } @else {
                  <span class="font-black">{{ 'reports.books.total' | transloco }}</span>
                }
              } @else {
                <span class="whitespace-nowrap" [class.font-black]="!row.code">{{ row[col.key] | number: '1.2-2' }}</span>
              }
            </ng-template>
          </app-shopper-data-grid>
        }
      }
    }
  `,
})
export class BooksComponent implements OnChanges, OnDestroy {
  /** A new object loads again, also with the same days. */
  @Input({ required: true }) range!: DateRange;
  /** '' is the whole shop. */
  @Input() branch = '';

  private readonly http = inject(HttpClient);
  private readonly i18n = inject(TranslocoService);
  private readonly locale = inject(LocaleService);
  private readonly base = `${environment.apiBaseUrl}/v1/tenant/books`;
  private request?: Subscription;

  readonly books = BOOKS;
  readonly moneyAccounts = MONEY_ACCOUNTS;
  /** The bank accounts added after the first, which is `1001`. */
  readonly banks = signal<BankAccount[]>([]);
  readonly cashTotals = ['opening', 'debit', 'credit', 'closing'] as const;

  readonly book = signal<Book>('profit-loss');
  readonly account = signal<string>('1000');
  readonly page = signal(0);
  readonly loading = signal(false);
  readonly exporting = signal(false);
  /** The key of the text to show. */
  readonly error = signal<string | null>(null);

  readonly statement = signal<Line[] | null>(null);
  readonly cashBook = signal<Ledger | null>(null);
  /** The totals first, so a phone shows them without scrolling past every account. */
  readonly trial = signal<object[]>([]);
  readonly hasNext = computed(() => (this.cashBook()?.line_count ?? 0) > (this.page() + 1) * LEDGER_PAGE);

  readonly trialColumns = [
    { key: 'code', label: 'reports.books.account' },
    ...['closing_debit', 'closing_credit', 'opening', 'debit', 'credit']
      .map((key) => ({ key, label: `reports.books.trial.${key}`, align: 'right' })),
  ];

  readonly cashColumns = [
    { key: 'entry_date', label: 'invoices.cols.date' },
    { key: 'reference_type', label: 'expenses.cols.description' },
    ...['debit', 'credit', 'balance'].map((key) => ({ key, label: `reports.books.cash.${key}`, align: 'right' })),
  ];

  readonly isKnown = (type: string | null) => (MOVE_TYPES as readonly (string | null)[]).includes(type);
  readonly isTold = (type: string | null) => !this.isKnown(type) || TOLD.includes(type!);

  ngOnChanges(): void {
    this.loadPage(0);
  }

  ngOnDestroy(): void {
    this.request?.unsubscribe();
  }

  name(row: Named): string | null {
    return this.locale.activeLang() === 'bn' ? row.name_bn : row.name_en;
  }

  /** A description the API wrote itself, in the language shown. Anything else stays as written. */
  told(text: string): string {
    if (text === 'Business Expense') return this.i18n.translate('reports.books.told.expense');
    const moved = /^Transfer from (\S+) to (\S+)$/.exec(text);
    if (moved) return this.i18n.translate('reports.books.told.transfer', { from: this.accountLabel(moved[1]), to: this.accountLabel(moved[2]) });
    const received = /^(.+): received \((cash|bank|wallet|supplier_credit|owner)\)$/.exec(text);
    if (!received) return text;
    const by = this.i18n.translate(`reports.books.told.by.${received[2]}`);
    return this.i18n.translate('reports.books.told.received', { item: received[1], by });
  }

  /** The name of a money account; its code while the name is not known. */
  private accountLabel(code: string): string {
    if ((MONEY_ACCOUNTS as readonly string[]).includes(code)) return this.i18n.translate(`reports.books.money.${code}`);
    return this.banks().find((b) => b.account_code === code)?.name ?? code;
  }

  open(book: Book): void {
    if (book === 'ledger') this.loadBanks();
    this.book.set(book);
    this.loadPage(0);
  }

  chooseAccount(code: string): void {
    this.account.set(code);
    this.loadPage(0);
  }

  loadPage(page: number): void {
    // A slow answer for another report or other dates must not replace this one.
    this.request?.unsubscribe();
    this.page.set(page);
    this.loading.set(true);
    this.error.set(null);
    const book = this.book();
    this.request = this.http.get<unknown>(`${this.base}/${book}`, { params: this.params() }).subscribe({
      next: (res) => {
        this.show(book, res);
        this.loading.set(false);
      },
      error: (err: unknown) => {
        const tooLong = err instanceof HttpErrorResponse && err.status === 422;
        this.error.set(tooLong ? 'reports.sales.tooLong' : 'reports.loadFailed');
        this.loading.set(false);
      },
    });
  }

  download(format: 'xlsx' | 'pdf'): void {
    const { from, to } = this.range;
    const name = `${this.book().replace('-', '_')}_${from}_to_${to}.${format}`;
    const lang = this.i18n.getActiveLang();
    this.exporting.set(true);
    this.http.get(`${this.base}/${this.book()}`, { params: { ...this.params(), format, lang }, responseType: 'blob' }).subscribe({
      next: (blob) => {
        this.exporting.set(false);
        saveBlob(blob, name);
      },
      error: () => {
        this.exporting.set(false);
        this.error.set('reports.loadFailed');
      },
    });
  }

  private show(book: Book, res: unknown): void {
    this.statement.set(null);
    this.cashBook.set(null);
    if (book === 'profit-loss') {
      const r = res as ProfitLoss;
      this.statement.set([
        line('sales', r.sales),
        line('costOfGoods', -r.cost_of_goods),
        line('grossProfit', r.gross_profit, true),
        ...rows(r.expenses, -1),
        line('stockLoss', -r.stock_loss),
        line('netProfit', r.net_profit, true),
      ]);
    } else if (book === 'balance-sheet') {
      const r = res as BalanceSheet;
      this.statement.set([
        ...rows(r.assets),
        line('totalAssets', r.total_assets, true),
        ...rows(r.liabilities),
        line('totalLiabilities', r.total_liabilities, true),
        ...rows(r.equity),
        line('earlierProfit', r.earlier_profit),
        line('periodProfit', r.period_profit),
        line('totalEquity', r.total_equity, true),
        line('liabilitiesAndEquity', Number(r.total_liabilities) + Number(r.total_equity), true),
      ]);
    } else if (book === 'ledger') {
      const ledger = res as Ledger;
      this.cashBook.set(ledger);
      if (ledger.lines?.some((l) => l.description?.startsWith('Transfer from'))) this.loadBanks();
    } else {
      const r = res as { accounts: object[]; totals: object };
      this.trial.set([r.totals, ...r.accounts]);
    }
  }

  private params(): Record<string, string | number> {
    return {
      date_from: this.range.from,
      date_to: this.range.to,
      ...(this.branch ? { branch_id: this.branch } : {}),
      ...(this.book() === 'ledger'
        ? { account: this.account(), limit: LEDGER_PAGE, offset: this.page() * LEDGER_PAGE }
        : {}),
    };
  }

  private banksLoaded = false;

  private loadBanks(): void {
    if (this.banksLoaded) return;
    this.banksLoaded = true;
    this.http.get<{ items: BankAccount[] }>(`${environment.apiBaseUrl}/v1/tenant/accounts/banks`).subscribe({
      next: (res) => this.banks.set((res?.items ?? []).filter((b) => !(MONEY_ACCOUNTS as readonly string[]).includes(b.account_code))),
      error: () => { this.banksLoaded = false; },
    });
  }
}
