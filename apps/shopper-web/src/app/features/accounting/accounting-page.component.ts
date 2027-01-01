import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { LocaleService } from '../../core/i18n/locale.service';
import { AuthService } from '../../core/auth/auth.service';
import { shopToday } from '../../core/shop-date';
import { environment } from '../../../environments/environment';
import { ShopperDataGridComponent } from '../../shared/components/shopper-data-grid.component';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { RequestKey, lostResponse } from '../invoices/invoice.service';
import { EntryActionsComponent, EntryField } from '../../shared/components/entry-actions.component';
import { BankAccountsComponent } from './bank-accounts.component';

@Component({
  selector: 'app-accounting-page',
  standalone: true,
  imports: [CommonModule, FormsModule, TranslocoModule, ShopperDataGridComponent, ShopperButtonComponent, BankAccountsComponent, EntryActionsComponent],
  template: `
    <div class="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-700">
      <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 class="text-3xl font-black tracking-tighter text-shopper-text uppercase">
            {{ 'nav.accounting' | transloco }}
          </h2>
          <p class="text-shopper-muted font-medium">{{ 'accounting.subtitle' | transloco }}</p>
        </div>
        <div class="flex flex-wrap gap-3">
          <app-shopper-button variant="outline" (btnClick)="loadAccounts()">
            {{ 'products.refresh' | transloco }}
          </app-shopper-button>
          <app-shopper-button variant="outline" [loading]="reconciling()" (btnClick)="reconcile()">
            {{ 'accounting.reconcile' | transloco }}
          </app-shopper-button>
          @if (isAdmin()) {
            <app-shopper-button variant="outline" (btnClick)="toggleOpening()">
              {{ 'accounting.opening.title' | transloco }}
            </app-shopper-button>
          }
          <app-shopper-button variant="primary" (btnClick)="toggleTransfer()">
            {{ 'accounting.newJournal' | transloco }}
          </app-shopper-button>
        </div>
      </div>

      @if (notice(); as n) {
        <div
          class="rounded-2xl border px-4 py-3 text-sm font-semibold"
          [ngClass]="n.error ? 'border-shopper-danger/40 text-shopper-danger' : 'border-shopper-success/40 text-shopper-success'"
        >
          {{ n.text }}
        </div>
      }

      @if (askOpening() && !showOpening()) {
        <div class="flex flex-wrap items-center justify-between gap-3 rounded-2xl border border-shopper-primary px-4 py-3">
          <p class="text-sm font-semibold text-shopper-text">{{ 'accounting.opening.ask' | transloco }}</p>
          <app-shopper-button variant="primary" (btnClick)="toggleOpening()">
            {{ 'accounting.opening.enter' | transloco }}
          </app-shopper-button>
        </div>
      }

      @if (showOpening()) {
        <form (ngSubmit)="submitOpening()" class="form-card form-grid md:grid-cols-4">
          <p class="md:col-span-4 text-sm text-shopper-muted">{{ 'accounting.opening.hint' | transloco }}</p>
          @for (field of openingFields; track field) {
            <div>
              <label [for]="'opening-' + field" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'accounting.opening.' + field | transloco }}</label>
              <input [id]="'opening-' + field" [(ngModel)]="opening[field]" [name]="'opening-' + field" type="number" min="0" step="0.01" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
            </div>
          }
          <div>
            <label for="opening-date" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'accounting.opening.asOf' | transloco }}</label>
            <input id="opening-date" [(ngModel)]="openingDate" name="openingDate" type="date" [max]="today()" required class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div class="form-actions">
            <app-shopper-button variant="outline" (btnClick)="showOpening.set(false)">
              {{ 'branches.cancel' | transloco }}
            </app-shopper-button>
            <app-shopper-button type="submit" variant="primary" [loading]="saving()">
              {{ 'products.save' | transloco }}
            </app-shopper-button>
          </div>
        </form>
      }

      @if (showJournal()) {
        <form (ngSubmit)="submitTransfer()" class="form-card form-grid md:grid-cols-4">
          <div>
            <label for="accounting-fromCode" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'accounting.fromAccount' | transloco }}</label>
            <select id="accounting-fromCode" [(ngModel)]="fromCode" name="fromCode" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text">
              <option value="">—</option>
              @for (a of moneyAccounts(); track a.code) {
                <option [value]="a.code">{{ a.code }} · {{ accountName(a) }}</option>
              }
            </select>
          </div>
          <div>
            <label for="accounting-toCode" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'accounting.toAccount' | transloco }}</label>
            <select id="accounting-toCode" [(ngModel)]="toCode" name="toCode" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text">
              <option value="">—</option>
              @for (a of moneyAccounts(); track a.code) {
                <option [value]="a.code">{{ a.code }} · {{ accountName(a) }}</option>
              }
            </select>
          </div>
          <div>
            <label for="accounting-transferAmount" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'accounting.cols.balance' | transloco }}</label>
            <input id="accounting-transferAmount" [(ngModel)]="transferAmount" name="transferAmount" type="number" min="0.01" step="0.01" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <label for="accounting-transferDesc" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'expenses.cols.description' | transloco }}</label>
            <input id="accounting-transferDesc" [(ngModel)]="transferDesc" name="transferDesc" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div class="form-actions">
            <app-shopper-button variant="outline" (btnClick)="showJournal.set(false)">
              {{ 'branches.cancel' | transloco }}
            </app-shopper-button>
            <app-shopper-button type="submit" variant="primary" [loading]="saving()">
              {{ 'products.save' | transloco }}
            </app-shopper-button>
          </div>
        </form>
      }

      @if (transfers().length) {
        <details class="rounded-3xl border border-shopper-border bg-shopper-surface p-5">
          <summary class="cursor-pointer text-sm font-bold text-shopper-text">{{ 'accounting.transfers' | transloco }}</summary>
          <ul class="mt-3 space-y-3 text-sm text-shopper-text">
            @for (t of transfers(); track t.id) {
              <li class="flex flex-wrap items-center justify-between gap-2">
                <span class="break-words" [class.line-through]="t.voided_at">{{ codeName(t.from_account_code) }} → {{ codeName(t.to_account_code) }} · ৳ {{ money(t.amount) }} · {{ day(t.created_at) }} {{ t.description }}</span>
                <app-entry-actions [row]="t" [url]="base + '/accounts/transfers/' + t.id" [fields]="transferFields()" [canVoid]="false" (changed)="loadAccounts()" />
              </li>
            }
          </ul>
        </details>
      }

      <div class="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div class="p-6 rounded-3xl bg-shopper-surface border border-shopper-border shadow-sm">
          <p class="text-xs font-black uppercase tracking-widest text-shopper-muted mb-1">{{ 'accounting.totalAssets' | transloco }}</p>
          <h3 class="text-2xl font-black text-shopper-primary">৳ {{ totalAssets() | number:'1.2-2' }}</h3>
        </div>
        <div class="p-6 rounded-3xl bg-shopper-surface border border-shopper-border shadow-sm">
          <p class="text-xs font-black uppercase tracking-widest text-shopper-muted mb-1">{{ 'accounting.totalLiabilities' | transloco }}</p>
          <h3 class="text-2xl font-black text-shopper-danger">৳ {{ totalLiabilities() | number:'1.2-2' }}</h3>
        </div>
        <div class="p-6 rounded-3xl bg-shopper-surface border border-shopper-border shadow-sm">
          <p class="text-xs font-black uppercase tracking-widest text-shopper-muted mb-1">{{ 'accounting.netEquity' | transloco }}</p>
          <h3 class="text-2xl font-black text-shopper-success">৳ {{ (totalAssets() - totalLiabilities()) | number:'1.2-2' }}</h3>
        </div>
      </div>

      <app-bank-accounts (changed)="loadAccounts()" />

      <div class="bg-shopper-surface/50 rounded-[2rem] border border-shopper-border p-4 sm:p-8 backdrop-blur-sm">
        <h3 class="text-lg font-bold mb-6 flex items-center gap-2">
          <span class="h-2 w-2 rounded-full bg-shopper-primary"></span>
          {{ 'accounting.chartOfAccounts' | transloco }}
        </h3>

        @if (loading()) {
          <div class="py-20 flex justify-center">
            <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-shopper-primary"></div>
          </div>
        } @else {
          <app-shopper-data-grid
            [data]="accounts()"
            [columns]="columns"
          />
        }
      </div>
    </div>
  `
})
export class AccountingPageComponent implements OnInit {
  private readonly http = inject(HttpClient);
  private readonly i18n = inject(TranslocoService);
  private readonly auth = inject(AuthService);
  private readonly locale = inject(LocaleService);
  readonly base = `${environment.apiBaseUrl}/v1/tenant`;

  accounts = signal<any[]>([]);
  /** The API moves money only between these; every other account follows its own records. */
  readonly moneyAccounts = computed(() => this.accounts().filter((a) => /^(100[0-3]|10[1-9]\d|3000)$/.test(a.code)));
  readonly isAdmin = computed(() => this.auth.role() === 'admin');
  /** Until the owner has once entered what the shop had in cash, bank or wallet. */
  readonly askOpening = computed(() =>
    this.isAdmin() && this.accounts().length > 0 && !this.accounts().some((a) => a.opening_as_of));
  loading = signal(false);
  saving = signal(false);
  reconciling = signal(false);
  showJournal = signal(false);
  showOpening = signal(false);
  notice = signal<{ text: string; error: boolean } | null>(null);

  totalAssets = signal(0);
  totalLiabilities = signal(0);

  readonly transfers = signal<any[]>([]);
  accountName(a: { name_en: string; name_bn?: string | null }): string {
    return (this.locale.activeLang() === 'bn' && a.name_bn) || a.name_en;
  }

  codeName(code: string): string {
    const account = this.accounts().find((a) => a.code === code);
    return account ? this.accountName(account) : code;
  }

  money(value: string | number): string {
    return this.locale.formatDecimal(Number(value));
  }

  day(value: string): string {
    return this.locale.formatDate(new Date(value));
  }

  readonly transferFields = computed<EntryField[]>(() => {
    const options = this.moneyAccounts().map((a) => ({ value: a.code, label: `${a.code} · ${this.accountName(a)}` }));
    return [
      { key: 'from_account_code', label: 'accounting.fromAccount', type: 'select', options },
      { key: 'to_account_code', label: 'accounting.toAccount', type: 'select', options },
      { key: 'amount', label: 'entry.amount', type: 'number' },
      { key: 'description', label: 'expenses.cols.description', type: 'text' },
    ];
  });

  fromCode = '';
  toCode = '';
  transferAmount: number | null = null;
  transferDesc = '';

  readonly openingFields = ['cash', 'bank', 'wallet'] as const;
  readonly today = () => shopToday();
  opening: Record<'cash' | 'bank' | 'wallet', number | null> = { cash: null, bank: null, wallet: null };
  openingDate = '';
  /** Made when a form opens and kept on a retry, so the API records it once. */
  private readonly request = new RequestKey();

  columns = [
    { key: 'code', label: 'accounting.cols.code', bold: true },
    { key: 'name_en', label: 'accounting.cols.nameEn' },
    { key: 'name_bn', label: 'accounting.cols.nameBn' },
    { key: 'account_type', label: 'accounting.cols.type', pill: true },
    { key: 'current_balance', label: 'accounting.cols.balance', type: 'currency', align: 'right' }
  ];

  ngOnInit() {
    this.loadAccounts();
  }

  toggleTransfer() {
    this.request.reset();
    this.showOpening.set(false);
    this.showJournal.set(!this.showJournal());
  }

  toggleOpening() {
    this.opening = { cash: null, bank: null, wallet: null };
    this.openingDate = shopToday();
    this.showJournal.set(false);
    this.showOpening.set(!this.showOpening());
  }

  private loadTransfers() {
    this.http.get<any>(`${this.base}/accounts/transfers`).subscribe({
      next: (res) => this.transfers.set(Array.isArray(res?.items) ? res.items : []),
      error: () => this.transfers.set([]),
    });
  }

  loadAccounts() {
    this.loadTransfers();
    this.loading.set(true);
    this.http.get<any>(`${this.base}/accounts`).subscribe({
      next: (res) => {
        const items = Array.isArray(res) ? res : (Array.isArray(res?.items) ? res.items : []);
        this.accounts.set(items);

        let assets = 0;
        let liabilities = 0;
        items.forEach((a: any) => {
          const bal = parseFloat(a.current_balance) || 0;
          if (a.account_type === 'asset') assets += bal;
          // Balances are debit less credit, so what the shop owes is below zero.
          if (a.account_type === 'liability') liabilities -= bal;
        });
        this.totalAssets.set(assets);
        this.totalLiabilities.set(liabilities);

        this.loading.set(false);
      },
      error: () => this.loading.set(false)
    });
  }

  submitTransfer() {
    this.notice.set(null);
    if (!this.fromCode || !this.toCode || this.fromCode === this.toCode || !this.transferAmount || this.transferAmount <= 0) {
      this.notice.set({ text: this.i18n.translate('accounting.transferValidation'), error: true });
      return;
    }
    this.saving.set(true);
    const values = {
      from_account_code: this.fromCode,
      to_account_code: this.toCode,
      amount: this.transferAmount,
      description: this.transferDesc.trim() || null,
    };
    this.http.post(`${this.base}/accounts/transfer`, { ...values, request_id: this.request.for(values) }).subscribe({
      next: () => {
        this.saving.set(false);
        this.showJournal.set(false);
        this.fromCode = '';
        this.toCode = '';
        this.transferAmount = null;
        this.transferDesc = '';
        this.notice.set({ text: this.i18n.translate('accounting.transferSaved'), error: false });
        this.loadAccounts();
      },
      error: (err: unknown) => {
        this.saving.set(false);
        if (lostResponse(err)) this.loadAccounts();
        this.notice.set({ text: detailOf(err) ?? this.i18n.translate('accounting.transferFailed'), error: true });
      }
    });
  }

  submitOpening() {
    this.notice.set(null);
    const amounts = Object.values(this.opening).filter((v) => v != null);
    if (!amounts.length || amounts.some((v) => v! < 0) || !this.openingDate) {
      this.notice.set({ text: this.i18n.translate('accounting.opening.validation'), error: true });
      return;
    }
    this.saving.set(true);
    // The API posts only the difference from the books, so a retry needs no request id.
    this.http.post(`${this.base}/accounts/opening`, { ...this.opening, as_of: this.openingDate }).subscribe({
      next: () => {
        this.saving.set(false);
        this.showOpening.set(false);
        this.notice.set({ text: this.i18n.translate('accounting.opening.saved'), error: false });
        this.loadAccounts();
      },
      error: (err: unknown) => {
        this.saving.set(false);
        this.notice.set({ text: detailOf(err) ?? this.i18n.translate('accounting.opening.failed'), error: true });
      }
    });
  }

  reconcile() {
    this.notice.set(null);
    this.reconciling.set(true);
    this.http.post<any>(`${this.base}/maintenance/ledger-reconcile`, {}).subscribe({
      next: () => {
        this.reconciling.set(false);
        this.notice.set({ text: this.i18n.translate('accounting.reconciled'), error: false });
        this.loadAccounts();
      },
      error: (err: unknown) => {
        this.reconciling.set(false);
        this.notice.set({ text: detailOf(err) ?? this.i18n.translate('accounting.reconcileFailed'), error: true });
      }
    });
  }
}

function detailOf(err: unknown): string | null {
  if (err instanceof HttpErrorResponse && typeof err.error?.detail === 'string') return err.error.detail;
  return null;
}
