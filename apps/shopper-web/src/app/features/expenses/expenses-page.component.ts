import { Component, ElementRef, ViewChild, OnDestroy, OnInit, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { FormsModule } from '@angular/forms';
import { Subscription } from 'rxjs';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { environment } from '../../../environments/environment';
import { LocaleService } from '../../core/i18n/locale.service';
import { DateRange, DateRangeComponent, quickRange } from '../../shared/components/date-range.component';
import { ShopperDataGridComponent } from '../../shared/components/shopper-data-grid.component';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { shopToday } from '../../core/shop-date';
import { PAY_METHODS, PayMethod, newRequestId } from '../invoices/invoice.service';
import { ExpenseTemplatesComponent } from './expense-templates.component';
import { receiptPhoto } from './receipt-photo';
import { BankAccountPickerComponent } from '../../shared/components/bank-account-picker.component';
import { bankRef, isBankMethod } from '../../shared/bank-accounts';
import { EntryActionsComponent, EntryField } from '../../shared/components/entry-actions.component';
import { ExpenseCategoriesComponent } from './expense-categories.component';

interface CategoryTotal {
  category_id: string;
  name_en: string;
  name_bn: string;
  total: string;
}

/** Rows on one page of the list. */
export const EXPENSE_PAGE = 50;

@Component({
  selector: 'app-expenses-page',
  standalone: true,
  imports: [CommonModule, FormsModule, TranslocoModule, DateRangeComponent, ShopperDataGridComponent, ShopperButtonComponent, ExpenseTemplatesComponent, BankAccountPickerComponent, EntryActionsComponent, ExpenseCategoriesComponent],
  template: `
    <div class="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-700">
      <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 class="text-3xl font-black tracking-tighter text-shopper-text uppercase">
            {{ 'nav.expenses' | transloco }}
          </h2>
          <p class="text-shopper-muted font-medium">{{ 'expenses.subtitle' | transloco }}</p>
        </div>
        <div class="flex flex-wrap gap-3">
          <app-shopper-button variant="outline" (btnClick)="loadData()">
            {{ 'products.refresh' | transloco }}
          </app-shopper-button>
          <app-shopper-button variant="primary" (btnClick)="toggleForm()">
            {{ 'expenses.record' | transloco }}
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

      @if (showForm()) {
        <form (ngSubmit)="submitExpense()" class="form-card form-grid md:grid-cols-3">
          <div>
            <label for="expenses-categoryId" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'expenses.cols.category' | transloco }}</label>
            <select id="expenses-categoryId" [(ngModel)]="categoryId" name="categoryId" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text">
              <option value="">—</option>
              @for (cat of activeCategories(); track cat.id) {
                <option [value]="cat.id">{{ categoryName(cat) }}</option>
              }
            </select>
          </div>
          <div>
            <label for="expenses-amount" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'expenses.cols.amount' | transloco }}</label>
            <input #firstField id="expenses-amount" [(ngModel)]="amount" name="amount" type="number" min="0.01" step="0.01" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <label for="expenses-description" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'expenses.cols.description' | transloco }}</label>
            <input id="expenses-description" [(ngModel)]="description" name="description" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <label for="expenses-method" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'expenses.paidFrom' | transloco }}</label>
            <select id="expenses-method" [(ngModel)]="method" name="method" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text">
              @for (m of methods; track m) {
                <option [value]="m">{{ 'invoices.methods.' + m | transloco }}</option>
              }
            </select>
          </div>
          @if (isBank(method)) {
          <app-bank-account-picker [(accountId)]="bankAccount" />
          }
          <div>
            <label for="expenses-date" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'expenses.cols.date' | transloco }}</label>
            <input id="expenses-date" [(ngModel)]="spentOn" name="spentOn" type="date" [max]="today()" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <label for="expenses-payee" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'expenses.payee' | transloco }}</label>
            <input id="expenses-payee" [(ngModel)]="payee" name="payee" type="text" maxlength="120" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <label for="expenses-reference" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'expenses.reference' | transloco }}</label>
            <input id="expenses-reference" [(ngModel)]="referenceNo" name="referenceNo" type="text" maxlength="60" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <label for="expenses-receipt" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'expenses.receipt' | transloco }}</label>
            <input id="expenses-receipt" #photo type="file" accept="image/*" (change)="receipt = photo.files?.[0] ?? null" class="w-full text-sm text-shopper-muted" />
          </div>
          <div class="form-actions">
            <app-shopper-button variant="outline" (btnClick)="showForm.set(false)">
              {{ 'branches.cancel' | transloco }}
            </app-shopper-button>
            <app-shopper-button type="submit" variant="primary" [loading]="saving()">
              {{ 'products.save' | transloco }}
            </app-shopper-button>
          </div>
        </form>
      }

      <app-expense-categories class="block" [categories]="categories()" (changed)="loadData()" />

      <app-expense-templates class="block" [categories]="categories()" (recorded)="loadExpenses()" />

      <app-date-range class="block" [range]="range()" (rangeChange)="setRange($event)" />

      <div class="grid grid-cols-1 lg:grid-cols-4 gap-6">
        <div class="lg:col-span-1 space-y-6">
          <div class="p-6 rounded-3xl bg-shopper-surface border border-shopper-border shadow-sm">
            <p class="text-xs font-black uppercase tracking-widest text-shopper-muted mb-1">{{ 'expenses.rangeTotal' | transloco }}</p>
            <h3 class="text-2xl font-black text-shopper-danger">৳ {{ total() | number:'1.2-2' }}</h3>
          </div>

          <div class="p-6 rounded-3xl bg-shopper-bg border border-shopper-border shadow-sm">
            <h4 class="text-sm font-bold mb-4 uppercase tracking-tighter">{{ 'expenses.categories' | transloco }}</h4>
            <div class="space-y-3">
              @for (cat of byCategory(); track cat.category_id) {
                <div class="flex justify-between items-center text-sm">
                  <span class="font-medium text-shopper-muted truncate max-w-[45%]">{{ locale.activeLang() === 'bn' ? cat.name_bn : cat.name_en }}</span>
                  <span class="h-1.5 flex-grow mx-3 rounded-full bg-shopper-surface overflow-hidden">
                    <span class="block h-full bg-shopper-primary" [style.width.%]="categoryShare(cat)"></span>
                  </span>
                  <span class="text-xs font-bold text-shopper-text">{{ categoryShare(cat) }}%</span>
                </div>
              }
            </div>
          </div>
        </div>

        <div class="lg:col-span-3">
          <div class="bg-shopper-surface/50 rounded-[2rem] border border-shopper-border p-4 sm:p-8 backdrop-blur-sm h-full">
            @if (loading()) {
              <div class="py-20 flex justify-center">
                <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-shopper-primary"></div>
              </div>
            } @else {
              <app-shopper-data-grid [data]="expenses()" [columns]="columns">
                <!-- A day's pay in one line has no receipt of its own: has_receipt is null there. -->
                <ng-template #actions let-row="row">
                  @if (row.has_receipt) {
                    <button type="button" class="font-bold text-shopper-primary" (click)="viewReceipt(row.id)">{{ 'expenses.viewReceipt' | transloco }}</button>
                  } @else if (row.has_receipt === false) {
                    <label class="cursor-pointer font-bold text-shopper-muted">
                      {{ 'expenses.addReceipt' | transloco }}
                      <input #pick type="file" accept="image/*" class="sr-only" (change)="addReceipt(row.id, pick)" />
                    </label>
                  }
                  <app-entry-actions [row]="row" [url]="base + '/' + row.id" [fields]="editFields(row)" (changed)="loadExpenses(page())" />
                </ng-template>
              </app-shopper-data-grid>
              @if (page() > 0 || hasNext()) {
                <div class="mt-4 flex justify-end gap-2">
                  <app-shopper-button variant="outline" [disabled]="page() === 0" (btnClick)="loadExpenses(page() - 1)">
                    {{ 'common.previous' | transloco }}
                  </app-shopper-button>
                  <app-shopper-button variant="outline" [disabled]="!hasNext()" (btnClick)="loadExpenses(page() + 1)">
                    {{ 'common.next' | transloco }}
                  </app-shopper-button>
                </div>
              }
            }
          </div>
        </div>
      </div>
    </div>
  `
})
export class ExpensesPageComponent implements OnInit, OnDestroy {
  private readonly http = inject(HttpClient);
  private readonly i18n = inject(TranslocoService);
  readonly locale = inject(LocaleService);
  readonly base = `${environment.apiBaseUrl}/v1/tenant/expenses`;

  expenses = signal<any[]>([]);
  categories = signal<any[]>([]);
  loading = signal(false);
  saving = signal(false);
  showForm = signal(false);
  range = signal<DateRange>(quickRange('thisMonth'));
  page = signal(0);
  hasNext = signal(false);
  /** Both are of the whole range, as the API adds them up. */
  total = signal(0);
  byCategory = signal<CategoryTotal[]>([]);
  private request?: Subscription;
  private language?: Subscription;
  notice = signal<{ text: string; error: boolean } | null>(null);

  categoryId = '';
  amount: number | null = null;
  description = '';
  payee = '';
  referenceNo = '';
  receipt: File | null = null;
  readonly methods = PAY_METHODS;
  bankAccount: string | null = null;
  readonly isBank = isBankMethod;
  readonly today = shopToday;
  method: PayMethod = 'cash';
  spentOn = shopToday();
  /** Made when a form opens and kept on a retry, so the API records it once. */
  private requestId = '';

  columns = [
    { key: 'expense_date', label: 'expenses.cols.date', type: 'date' },
    { key: 'category_label', label: 'expenses.cols.category', pill: true },
    { key: 'details', label: 'expenses.cols.description' },
    { key: 'method_label', label: 'expenses.paidFrom' },
    { key: 'amount', label: 'expenses.cols.amount', type: 'currency', align: 'right' }
  ];

  ngOnInit() {
    // The category and method names in the rows follow the chosen language.
    this.language = this.i18n.selectTranslation().subscribe(() => this.expenses.update((rows) => rows.map((row) => this.label(row))));
    this.loadData();
  }

  ngOnDestroy() {
    this.request?.unsubscribe();
    this.language?.unsubscribe();
  }

  setRange(range: DateRange) {
    this.notice.set(null);
    this.range.set(range);
    this.loadExpenses();
  }

  @ViewChild('firstField') set firstField(input: ElementRef<HTMLInputElement> | undefined) {
    input?.nativeElement.focus();
  }

  toggleForm() {
    this.requestId = newRequestId();
    this.method = 'cash';
    this.bankAccount = null;
    this.spentOn = shopToday();
    this.receipt = null;
    this.showForm.set(!this.showForm());
  }

  loadData() {
    this.http.get<any>(`${this.base}/categories`).subscribe({
      next: (cats) => {
        this.categories.set(Array.isArray(cats) ? cats : (Array.isArray(cats?.items) ? cats.items : []));
        this.expenses.update((rows) => rows.map((row) => this.label(row)));
      },
      error: () => {}
    });

    this.loadExpenses();
  }

  loadExpenses(page = 0) {
    this.page.set(page);
    this.loading.set(true);
    // A late answer for other dates must not replace this one.
    this.request?.unsubscribe();
    const { from, to } = this.range();
    this.request = this.http.get<any>(this.base, {
      // One more row than shown, to know whether there is a next page.
      params: { date_from: from, date_to: to, limit: EXPENSE_PAGE + 1, offset: page * EXPENSE_PAGE },
    }).subscribe({
      next: (res) => this.show(res),
      error: () => {
        this.show(null);
        this.notice.set({ text: this.i18n.translate('expenses.loadFailed'), error: true });
      }
    });
  }

  /** A switched-off category stays on old expenses but takes no new one. */
  activeCategories(): any[] {
    return this.categories().filter((cat) => cat.is_active !== false);
  }

  categoryName(cat: { name_en: string; name_bn?: string }): string {
    return (this.locale.activeLang() === 'bn' && cat.name_bn) || cat.name_en;
  }

  editFields(row?: any): EntryField[] {
    return [
      { key: 'amount', label: 'expenses.cols.amount', type: 'number' },
      { key: 'expense_date', label: 'expenses.cols.date', type: 'date' },
      {
        key: 'category_id', label: 'expenses.cols.category', type: 'select',
        // The template translates each label; a shop's own name is no key, so it stays as it is.
        options: this.categories().filter((cat) => cat.is_active !== false || cat.id === row?.category_id).map((cat) => ({ value: cat.id, label: this.categoryName(cat) })),
      },
      {
        key: 'payment_method', label: 'expenses.paidFrom', type: 'select',
        options: this.methods.map((m) => ({ value: m, label: `invoices.methods.${m}` })),
      },
      { key: 'description', label: 'expenses.cols.description', type: 'text' },
      { key: 'payee', label: 'expenses.payee', type: 'text' },
      { key: 'reference_no', label: 'expenses.reference', type: 'text' },
    ];
  }

  private label(row: any): any {
    const cat = this.categories().find((c) => c.id === row.category_id);
    return {
      ...row,
      category_label: cat ? this.categoryName(cat) : row.category_name,
      method_label: row.payment_method ? this.i18n.translate(`invoices.methods.${row.payment_method}`) : '',
    };
  }

  private show(res: any) {

    const items = Array.isArray(res?.items) ? res.items : [];
    // Only the admin's answer names which staff member was paid.
    this.expenses.set(items.slice(0, EXPENSE_PAGE).map((row: any) => this.label({
      ...row,
      details: [row.description, row.paid_staff_name, row.payee, row.reference_no].filter(Boolean).join(' · '),
    })));
    this.hasNext.set(items.length > EXPENSE_PAGE);
    this.total.set(Number(res?.total ?? 0));
    this.byCategory.set(res?.by_category ?? []);
    this.loading.set(false);
  }

  addReceipt(id: string, input: HTMLInputElement) {
    const file = input.files?.[0];
    input.value = '';
    this.notice.set(null);
    if (file) void this.sendReceipt(id, file);
  }

  /** The expense is already saved, so a failure here says only the photo is missing. */
  private async sendReceipt(id: string, file: File) {
    const failed = (err?: unknown) => {
      this.notice.set({ text: expDetail(err) ?? this.i18n.translate('expenses.receiptFailed'), error: true });
      this.loadData();
    };
    const body = new FormData();
    try {
      body.append('file', await receiptPhoto(file), 'receipt.jpg');
    } catch {
      failed();
      return;
    }
    this.http.put(`${this.base}/${id}/receipt`, body).subscribe({
      next: () => this.loadData(),
      error: failed,
    });
  }

  viewReceipt(id: string) {
    this.http.get(`${this.base}/${id}/receipt`, { responseType: 'blob' }).subscribe({
      next: (blob) => {
        const url = URL.createObjectURL(blob);
        const link = document.createElement('a');
        link.href = url;
        link.target = '_blank';
        link.click();
        setTimeout(() => URL.revokeObjectURL(url), 60_000);
      },
      error: () => this.notice.set({ text: this.i18n.translate('expenses.receiptFailed'), error: true }),
    });
  }

  categoryShare(cat: CategoryTotal): number {
    return this.total() > 0 ? Math.round((Number(cat.total) / this.total()) * 100) : 0;
  }

  submitExpense() {
    this.notice.set(null);
    if (!this.categoryId || !this.amount || this.amount <= 0) {
      this.notice.set({ text: this.i18n.translate('expenses.validation'), error: true });
      return;
    }
    this.saving.set(true);
    this.http.post<{ id?: string }>(this.base, {
      category_id: this.categoryId,
      amount: this.amount,
      description: this.description.trim() || null,
      payment_method: this.method,
      ...bankRef(this.method, this.bankAccount),
      expense_date: this.spentOn || null,
      payee: this.payee.trim() || null,
      reference_no: this.referenceNo.trim() || null,
      request_id: this.requestId,
    }).subscribe({
      next: (saved) => {
        const receipt = this.receipt;
        this.receipt = null;
        this.payee = '';
        this.referenceNo = '';
        this.saving.set(false);
        this.showForm.set(false);
        this.categoryId = '';
        this.amount = null;
        this.description = '';
        this.notice.set({ text: this.i18n.translate('expenses.saved'), error: false });
        if (receipt && saved?.id) void this.sendReceipt(saved.id, receipt);
        else this.loadData();
      },
      error: (err: unknown) => {
        this.saving.set(false);
        this.notice.set({ text: expDetail(err) ?? this.i18n.translate('expenses.saveFailed'), error: true });
      }
    });
  }
}

function expDetail(err: unknown): string | null {
  if (err instanceof HttpErrorResponse && typeof err.error?.detail === 'string') return err.error.detail;
  return null;
}
