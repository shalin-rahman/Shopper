import { Component, OnInit, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { environment } from '../../../environments/environment';
import { ShopperDataGridComponent } from '../../shared/components/shopper-data-grid.component';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { shopToday } from '../../core/shop-date';
import { PAY_METHODS, PayMethod, newRequestId } from '../invoices/invoice.service';

@Component({
  selector: 'app-expenses-page',
  standalone: true,
  imports: [CommonModule, FormsModule, TranslocoModule, ShopperDataGridComponent, ShopperButtonComponent],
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
        <form (ngSubmit)="submitExpense()" class="grid grid-cols-1 md:grid-cols-3 gap-4 p-6 rounded-3xl bg-shopper-surface border border-shopper-border">
          <div>
            <label for="expenses-categoryId" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'expenses.cols.category' | transloco }}</label>
            <select id="expenses-categoryId" [(ngModel)]="categoryId" name="categoryId" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text">
              <option value="">—</option>
              @for (cat of categories(); track cat.id) {
                <option [value]="cat.id">{{ cat.name_en }}</option>
              }
            </select>
          </div>
          <div>
            <label for="expenses-amount" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'expenses.cols.amount' | transloco }}</label>
            <input id="expenses-amount" [(ngModel)]="amount" name="amount" type="number" min="0.01" step="0.01" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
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
          <div>
            <label for="expenses-date" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'expenses.cols.date' | transloco }}</label>
            <input id="expenses-date" [(ngModel)]="spentOn" name="spentOn" type="date" [max]="today()" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div class="md:col-span-3 flex flex-wrap justify-end gap-2">
            <app-shopper-button variant="outline" (btnClick)="showForm.set(false)">
              {{ 'branches.cancel' | transloco }}
            </app-shopper-button>
            <app-shopper-button type="submit" variant="primary" [loading]="saving()">
              {{ 'products.save' | transloco }}
            </app-shopper-button>
          </div>
        </form>
      }

      <div class="grid grid-cols-1 lg:grid-cols-4 gap-6">
        <div class="lg:col-span-1 space-y-6">
          <div class="p-6 rounded-3xl bg-shopper-surface border border-shopper-border shadow-sm">
            <p class="text-xs font-black uppercase tracking-widest text-shopper-muted mb-1">{{ 'expenses.monthlyTotal' | transloco }}</p>
            <h3 class="text-2xl font-black text-shopper-danger">৳ {{ totalExpenses() | number:'1.2-2' }}</h3>
          </div>

          <div class="p-6 rounded-3xl bg-shopper-bg border border-shopper-border shadow-sm">
            <h4 class="text-sm font-bold mb-4 uppercase tracking-tighter">{{ 'expenses.categories' | transloco }}</h4>
            <div class="space-y-3">
              @for (cat of categories(); track cat.id) {
                <div class="flex justify-between items-center text-sm">
                  <span class="font-medium text-shopper-muted truncate max-w-[45%]">{{ cat.name_en }}</span>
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
              <app-shopper-data-grid
                [data]="expenses()"
                [columns]="columns"
              />
            }
          </div>
        </div>
      </div>
    </div>
  `
})
export class ExpensesPageComponent implements OnInit {
  private readonly http = inject(HttpClient);
  private readonly i18n = inject(TranslocoService);
  private readonly base = `${environment.apiBaseUrl}/v1/tenant/expenses`;

  expenses = signal<any[]>([]);
  categories = signal<any[]>([]);
  loading = signal(false);
  saving = signal(false);
  showForm = signal(false);
  totalExpenses = signal(0);
  notice = signal<{ text: string; error: boolean } | null>(null);

  categoryId = '';
  amount: number | null = null;
  description = '';
  readonly methods = PAY_METHODS;
  readonly today = shopToday;
  method: PayMethod = 'cash';
  spentOn = shopToday();
  /** Made when a form opens and kept on a retry, so the API records it once. */
  private requestId = '';

  columns = [
    { key: 'expense_date', label: 'expenses.cols.date', type: 'date' },
    { key: 'category_name', label: 'expenses.cols.category', pill: true },
    { key: 'description', label: 'expenses.cols.description' },
    { key: 'payment_method', label: 'expenses.paidFrom' },
    { key: 'amount', label: 'expenses.cols.amount', type: 'currency', align: 'right' }
  ];

  ngOnInit() {
    this.loadData();
  }

  toggleForm() {
    this.requestId = newRequestId();
    this.method = 'cash';
    this.spentOn = shopToday();
    this.showForm.set(!this.showForm());
  }

  loadData() {
    this.loading.set(true);
    this.http.get<any>(`${this.base}/categories`).subscribe({
      next: (cats) => {
        this.categories.set(Array.isArray(cats) ? cats : (Array.isArray(cats?.items) ? cats.items : []));
      },
      error: () => {}
    });

    this.http.get<any>(this.base).subscribe({
      next: (res) => {
        const items = Array.isArray(res) ? res : (Array.isArray(res?.items) ? res.items : []);
        this.expenses.set(items);
        let total = 0;
        items.forEach((e: any) => total += parseFloat(e.amount) || 0);
        this.totalExpenses.set(total);
        this.loading.set(false);
      },
      error: () => this.loading.set(false)
    });
  }

  categoryShare(cat: any): number {
    const total = this.totalExpenses();
    if (total <= 0) return 0;
    const sum = this.expenses()
      .filter((e) => e.category_id === cat.id || e.category_name === cat.name_en)
      .reduce((acc, e) => acc + (parseFloat(e.amount) || 0), 0);
    return Math.round((sum / total) * 100);
  }

  submitExpense() {
    this.notice.set(null);
    if (!this.categoryId || !this.amount || this.amount <= 0) {
      this.notice.set({ text: this.i18n.translate('expenses.validation'), error: true });
      return;
    }
    this.saving.set(true);
    this.http.post(this.base, {
      category_id: this.categoryId,
      amount: this.amount,
      description: this.description.trim() || null,
      payment_method: this.method,
      expense_date: this.spentOn || null,
      request_id: this.requestId,
    }).subscribe({
      next: () => {
        this.saving.set(false);
        this.showForm.set(false);
        this.categoryId = '';
        this.amount = null;
        this.description = '';
        this.notice.set({ text: this.i18n.translate('expenses.saved'), error: false });
        this.loadData();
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
