import { Component, EventEmitter, Input, OnInit, Output, computed, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { environment } from '../../../environments/environment';
import { AuthService } from '../../core/auth/auth.service';
import { LocaleService } from '../../core/i18n/locale.service';
import { isManager } from '../../core/nav/nav-items';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { PAY_METHODS, PayMethod } from '../invoices/invoice.service';
import { BankAccountPickerComponent } from '../../shared/components/bank-account-picker.component';
import { bankRef, isBankMethod } from '../../shared/bank-accounts';

export interface ExpenseTemplate {
  id: string;
  category_id: string;
  category_name: string;
  category_name_bn: string;
  amount: string | number;
  payee: string | null;
  method: PayMethod;
  day_of_month: number;
  is_active: boolean;
  due_date?: string;
}

const blank = () => ({
  id: '', category_id: '', amount: null as number | null, payee: '', method: 'cash' as PayMethod,
  day_of_month: 1 as number | null, is_active: true,
});

/** Monthly costs: what is due this month, one press to record it; managers set them up. */
@Component({
  selector: 'app-expense-templates',
  standalone: true,
  imports: [CommonModule, FormsModule, TranslocoModule, ShopperButtonComponent, BankAccountPickerComponent],
  template: `
    @if (due().length || manager()) {
      <section class="p-4 sm:p-6 rounded-3xl bg-shopper-surface border border-shopper-border space-y-4">
        <div class="flex flex-wrap items-center justify-between gap-2">
          <h3 class="text-sm font-bold uppercase text-shopper-text">{{ 'expenses.monthly.title' | transloco }}</h3>
          @if (manager()) {
            <app-shopper-button variant="outline" (btnClick)="toggleManage()">
              {{ 'expenses.monthly.manage' | transloco }}
            </app-shopper-button>
          }
        </div>

        @if (error(); as e) {
          <p class="text-sm font-semibold text-shopper-danger">{{ e }}</p>
        }

        @for (t of due(); track t.id) {
          <div class="due flex flex-wrap items-center gap-2 text-sm">
            <span class="flex-1 basis-40 text-shopper-text">
              <b>{{ name(t) }}</b> {{ t.payee }}
              <span class="block text-xs text-shopper-muted">{{ 'expenses.monthly.dueOn' | transloco }} {{ day(t.due_date) }}</span>
            </span>
            <input type="number" min="0.01" step="0.01" [(ngModel)]="amounts[t.id]" [attr.aria-label]="'expenses.cols.amount' | transloco"
              class="w-32 rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-shopper-text" />
            @if (isBank(t.method)) {
              <app-bank-account-picker [(accountId)]="banks[t.id]" />
            }
            <app-shopper-button variant="primary" [loading]="busy() === t.id" (btnClick)="record(t)">
              {{ 'expenses.monthly.recordOne' | transloco }}
            </app-shopper-button>
          </div>
        } @empty {
          <p class="text-sm text-shopper-muted">{{ 'expenses.monthly.nothingDue' | transloco }}</p>
        }

        @if (managing()) {
          <ul class="divide-y divide-shopper-border text-sm">
            @for (t of all(); track t.id) {
              <li class="flex items-center justify-between gap-2 py-2" [class.opacity-50]="!t.is_active">
                <span class="text-shopper-text">{{ name(t) }} {{ t.payee }} · ৳ {{ money(t.amount) }} · {{ t.day_of_month }}</span>
                <button type="button" class="font-bold text-shopper-primary" (click)="edit(t)">{{ 'expenses.monthly.edit' | transloco }}</button>
              </li>
            }
          </ul>
          <form (ngSubmit)="save()" class="form-grid md:grid-cols-3">
            <label class="text-xs font-bold text-shopper-muted">{{ 'expenses.cols.category' | transloco }}
              <select [(ngModel)]="form.category_id" name="category_id" class="mt-1 w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text">
                <option value="">—</option>
                @for (cat of options(); track cat.id) {
                  <option [value]="cat.id">{{ locale.activeLang() === 'bn' ? cat.name_bn : cat.name_en }}</option>
                }
              </select>
            </label>
            <label class="text-xs font-bold text-shopper-muted">{{ 'expenses.cols.amount' | transloco }}
              <input type="number" min="0.01" step="0.01" [(ngModel)]="form.amount" name="amount" class="mt-1 w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
            </label>
            <label class="text-xs font-bold text-shopper-muted">{{ 'expenses.payee' | transloco }}
              <input type="text" maxlength="120" [(ngModel)]="form.payee" name="payee" class="mt-1 w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
            </label>
            <label class="text-xs font-bold text-shopper-muted">{{ 'expenses.paidFrom' | transloco }}
              <select [(ngModel)]="form.method" name="method" class="mt-1 w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text">
                @for (m of methods; track m) {
                  <option [value]="m">{{ 'invoices.methods.' + m | transloco }}</option>
                }
              </select>
            </label>
            <label class="text-xs font-bold text-shopper-muted">{{ 'expenses.monthly.day' | transloco }}
              <input type="number" min="1" max="31" step="1" [(ngModel)]="form.day_of_month" name="day_of_month" class="mt-1 w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
            </label>
            <label class="flex items-center gap-2 text-sm text-shopper-text">
              <input type="checkbox" [(ngModel)]="form.is_active" name="is_active" />
              {{ 'expenses.monthly.active' | transloco }}
            </label>
            <div class="form-actions">
              @if (form.id) {
                <app-shopper-button variant="outline" (btnClick)="clear()">{{ 'branches.cancel' | transloco }}</app-shopper-button>
              }
              <app-shopper-button type="submit" variant="primary" [loading]="busy() === 'save'">
                {{ (form.id ? 'products.save' : 'expenses.monthly.add') | transloco }}
              </app-shopper-button>
            </div>
          </form>
        }
      </section>
    }
  `,
})
export class ExpenseTemplatesComponent implements OnInit {
  private readonly http = inject(HttpClient);
  private readonly i18n = inject(TranslocoService);
  private readonly auth = inject(AuthService);
  readonly locale = inject(LocaleService);
  private readonly base = `${environment.apiBaseUrl}/v1/tenant/expenses/templates`;

  @Input() categories: any[] = [];
  /** An expense was made from a template. */
  @Output() recorded = new EventEmitter<void>();

  readonly manager = computed(() => isManager(this.auth.role()));
  readonly methods = PAY_METHODS;
  banks: Record<string, string | null> = {};
  readonly isBank = isBankMethod;
  due = signal<ExpenseTemplate[]>([]);
  all = signal<ExpenseTemplate[]>([]);
  managing = signal(false);
  busy = signal('');
  error = signal('');
  amounts: Record<string, number | null> = {};
  form = blank();

  money(value: string | number | null | undefined): string {
    return this.locale.formatDecimal(Number(value ?? 0));
  }

  day(value: string | null | undefined): string {
    return value ? this.locale.formatDate(new Date(value)) : '';
  }

  ngOnInit() {
    this.load();
  }

  load() {
    this.http.get<ExpenseTemplate[]>(`${this.base}/due`).subscribe({
      next: (rows) => {
        const due = Array.isArray(rows) ? rows : [];
        const before = new Map(this.due().map((t) => [t.id, Number(t.amount)]));
        // An amount typed over the template's own stays through a reload.
        this.amounts = Object.fromEntries(due.map((t) => {
          const typed = before.has(t.id) && this.amounts[t.id] !== before.get(t.id);
          return [t.id, typed ? this.amounts[t.id] : Number(t.amount)];
        }));
        this.due.set(due);
      },
      error: () => this.error.set(this.i18n.translate('expenses.loadFailed')),
    });
    if (this.managing()) this.loadAll();
  }

  private loadAll() {
    this.http.get<ExpenseTemplate[]>(this.base).subscribe({
      next: (rows) => this.all.set(Array.isArray(rows) ? rows : []),
      error: () => this.error.set(this.i18n.translate('expenses.loadFailed')),
    });
  }

  options(): any[] {
    // A switched-off category takes no new cost, but the one a cost already has stays shown.
    return this.categories.filter((c) => c.is_active !== false || c.id === this.form.category_id);
  }

  name(t: ExpenseTemplate): string {
    return this.locale.activeLang() === 'bn' ? t.category_name_bn : t.category_name;
  }

  toggleManage() {
    this.managing.set(!this.managing());
    this.clear();
    if (this.managing()) this.loadAll();
  }

  record(t: ExpenseTemplate) {
    const amount = this.amounts[t.id];
    this.error.set('');
    if (!amount || amount <= 0) {
      this.error.set(this.i18n.translate('expenses.validation'));
      return;
    }
    this.busy.set(t.id);
    this.http.post(`${this.base}/${t.id}/record`, { amount, ...bankRef(t.method, this.banks[t.id] ?? null) }).subscribe({
      next: () => {
        this.busy.set('');
        this.load();
        this.recorded.emit();
      },
      error: (err: unknown) => this.fail(err),
    });
  }

  edit(t: ExpenseTemplate) {
    this.form = {
      id: t.id, category_id: t.category_id, amount: Number(t.amount), payee: t.payee ?? '',
      method: t.method, day_of_month: t.day_of_month, is_active: t.is_active,
    };
  }

  clear() {
    this.form = blank();
    this.error.set('');
  }

  save() {
    const { id, ...body } = this.form;
    this.error.set('');
    if (!body.category_id || !body.amount || body.amount <= 0 || !body.day_of_month) {
      this.error.set(this.i18n.translate('expenses.validation'));
      return;
    }
    this.busy.set('save');
    const send = id ? this.http.put(`${this.base}/${id}`, body) : this.http.post(this.base, body);
    send.subscribe({
      next: () => {
        this.busy.set('');
        this.clear();
        this.load();
      },
      error: (err: unknown) => this.fail(err),
    });
  }

  private fail(err: unknown) {
    this.busy.set('');
    const detail = err instanceof HttpErrorResponse ? err.error?.detail : null;
    this.error.set(typeof detail === 'string' ? detail : this.i18n.translate('expenses.saveFailed'));
    // Someone else may have recorded it meanwhile.
    this.load();
  }
}
