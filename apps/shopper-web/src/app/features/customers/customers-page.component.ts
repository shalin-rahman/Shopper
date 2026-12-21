import { Component, OnInit, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { environment } from '../../../environments/environment';
import { ShopperDataGridComponent } from '../../shared/components/shopper-data-grid.component';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';

@Component({
  selector: 'app-customers-page',
  standalone: true,
  imports: [CommonModule, FormsModule, TranslocoModule, ShopperDataGridComponent, ShopperButtonComponent],
  template: `
    <div class="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-700">
      <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 class="text-3xl font-black tracking-tighter text-shopper-text uppercase">
            {{ 'nav.customers' | transloco }}
          </h2>
          <p class="text-shopper-muted font-medium">{{ 'customers.subtitle' | transloco }}</p>
        </div>
        <div class="flex flex-wrap gap-3">
          <app-shopper-button variant="outline" (btnClick)="loadAll()">
            {{ 'products.refresh' | transloco }}
          </app-shopper-button>
          <app-shopper-button variant="secondary" (btnClick)="showCollectionForm.set(!showCollectionForm()); showAddForm.set(false)">
            {{ 'customers.recordCollection' | transloco }}
          </app-shopper-button>
          <app-shopper-button variant="primary" (btnClick)="openCreate()">
            {{ 'customers.addTitle' | transloco }}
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

      @if (showAddForm()) {
        <form (ngSubmit)="saveCustomer()" class="grid grid-cols-1 md:grid-cols-3 gap-4 p-6 rounded-3xl bg-shopper-surface border border-shopper-border">
          <div>
            <label class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'customers.code' | transloco }}</label>
            <input [(ngModel)]="formCode" name="code" [disabled]="!!editingId()" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text disabled:opacity-60" />
          </div>
          <div>
            <label class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'customers.cols.nameEn' | transloco }}</label>
            <input [(ngModel)]="formNameEn" name="nameEn" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <label class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'customers.nameBn' | transloco }}</label>
            <input [(ngModel)]="formNameBn" name="nameBn" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <label class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'customers.phone' | transloco }}</label>
            <input [(ngModel)]="formPhone" name="phone" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <label class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'customers.email' | transloco }}</label>
            <input [(ngModel)]="formEmail" name="email" type="email" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <label class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'customers.address' | transloco }}</label>
            <input [(ngModel)]="formAddress" name="address" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div class="md:col-span-3 flex flex-wrap justify-end gap-2">
            <app-shopper-button variant="outline" (btnClick)="cancelCustomerForm()">
              {{ 'branches.cancel' | transloco }}
            </app-shopper-button>
            <app-shopper-button type="submit" variant="primary" [loading]="saving()">
              {{ 'customers.save' | transloco }}
            </app-shopper-button>
          </div>
        </form>
      }

      @if (showCollectionForm()) {
        <form (ngSubmit)="submitCollection()" class="grid grid-cols-1 md:grid-cols-4 gap-4 p-6 rounded-3xl bg-shopper-surface border border-shopper-border">
          <div>
            <label class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'invoices.cols.customer' | transloco }}</label>
            <select [(ngModel)]="colCustomerId" name="colCustomerId" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text">
              <option value="">—</option>
              @for (c of customers(); track c.id) {
                <option [value]="c.id">{{ c.code }} · {{ c.name_en }}</option>
              }
            </select>
          </div>
          <div>
            <label class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'payments.amount' | transloco }}</label>
            <input [(ngModel)]="colAmount" name="colAmount" type="number" min="0.01" step="0.01" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <label class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'procurement.cols.method' | transloco }}</label>
            <select [(ngModel)]="colMethod" name="colMethod" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text">
              <option value="cash">Cash</option>
              <option value="bkash">bKash</option>
              <option value="nagad">Nagad</option>
              <option value="bank">Bank</option>
            </select>
          </div>
          <div>
            <label class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'procurement.cols.reference' | transloco }}</label>
            <input [(ngModel)]="colRef" name="colRef" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div class="md:col-span-4 flex flex-wrap justify-end gap-2">
            <app-shopper-button variant="outline" (btnClick)="showCollectionForm.set(false)">
              {{ 'branches.cancel' | transloco }}
            </app-shopper-button>
            <app-shopper-button type="submit" variant="primary" [loading]="saving()">
              {{ 'customers.save' | transloco }}
            </app-shopper-button>
          </div>
        </form>
      }

      <div class="bg-shopper-surface/50 rounded-[2rem] border border-shopper-border p-4 sm:p-8 backdrop-blur-sm">
        @if (loading()) {
          <div class="py-20 flex justify-center">
            <div class="animate-spin rounded-full h-8 w-8 border-b-2 border-shopper-primary"></div>
          </div>
        } @else {
          <app-shopper-data-grid
            [data]="customers()"
            [columns]="columns"
          >
            <ng-template #actions let-row="row">
              <div class="flex flex-wrap justify-end gap-2">
                <app-shopper-button variant="outline" size="sm" (btnClick)="openEdit(row)">
                  {{ 'staff.edit' | transloco }}
                </app-shopper-button>
              </div>
            </ng-template>
          </app-shopper-data-grid>
        }
      </div>

      <div class="bg-shopper-surface/50 rounded-[2rem] border border-shopper-border p-4 sm:p-8 backdrop-blur-sm">
        <h3 class="text-lg font-bold mb-6 flex items-center gap-2">
          <span class="h-2 w-2 rounded-full bg-shopper-primary"></span>
          {{ 'customers.collectionsHistory' | transloco }}
        </h3>
        <app-shopper-data-grid [data]="collections()" [columns]="collectionColumns" />
      </div>
    </div>
  `
})
export class CustomersPageComponent implements OnInit {
  private readonly http = inject(HttpClient);
  private readonly i18n = inject(TranslocoService);
  private readonly base = `${environment.apiBaseUrl}/v1/tenant/customers`;

  customers = signal<any[]>([]);
  collections = signal<any[]>([]);
  loading = signal(false);
  saving = signal(false);
  showAddForm = signal(false);
  showCollectionForm = signal(false);
  editingId = signal<string | null>(null);
  notice = signal<{ text: string; error: boolean } | null>(null);

  formCode = '';
  formNameEn = '';
  formNameBn = '';
  formPhone = '';
  formEmail = '';
  formAddress = '';

  colCustomerId = '';
  colAmount: number | null = null;
  colMethod: 'cash' | 'bkash' | 'nagad' | 'bank' = 'cash';
  colRef = '';

  columns = [
    { key: 'code', label: 'customers.cols.code', bold: true },
    { key: 'name_en', label: 'customers.cols.nameEn' },
    { key: 'phone', label: 'customers.cols.phone' },
    { key: 'email', label: 'customers.cols.email' },
    { key: 'billing_address_en', label: 'customers.cols.address' }
  ];

  collectionColumns = [
    { key: 'customer_name', label: 'invoices.cols.customer', bold: true },
    { key: 'amount', label: 'payments.amount', type: 'currency', align: 'right' },
    { key: 'payment_method', label: 'procurement.cols.method', pill: true },
    { key: 'reference_no', label: 'procurement.cols.reference' },
    { key: 'created_at', label: 'invoices.cols.date', type: 'date' }
  ];

  ngOnInit() {
    this.loadAll();
  }

  loadAll() {
    this.loading.set(true);
    this.http.get<any[]>(this.base).subscribe({
      next: (res) => {
        const list = Array.isArray(res) ? res : [];
        this.customers.set(list);
        this.loadCollections(list);
        this.loading.set(false);
      },
      error: () => this.loading.set(false)
    });
  }

  private loadCollections(custList: any[]) {
    const byId = new Map(custList.map((c) => [c.id, c.name_en || c.code]));
    this.http.get<any[]>(`${this.base}/collections`).subscribe({
      next: (res) => {
        const rows = Array.isArray(res) ? res : [];
        this.collections.set(rows.map((r) => ({ ...r, customer_name: byId.get(r.customer_id) ?? r.customer_id })));
      },
      error: () => {}
    });
  }

  openCreate() {
    this.editingId.set(null);
    this.formCode = '';
    this.formNameEn = '';
    this.formNameBn = '';
    this.formPhone = '';
    this.formEmail = '';
    this.formAddress = '';
    this.showCollectionForm.set(false);
    this.showAddForm.set(!this.showAddForm());
  }

  openEdit(row: any) {
    this.editingId.set(row.id);
    this.formCode = row.code ?? '';
    this.formNameEn = row.name_en ?? '';
    this.formNameBn = row.name_bn ?? '';
    this.formPhone = row.phone ?? '';
    this.formEmail = row.email ?? '';
    this.formAddress = row.billing_address_en ?? '';
    this.showCollectionForm.set(false);
    this.showAddForm.set(true);
  }

  cancelCustomerForm() {
    this.editingId.set(null);
    this.showAddForm.set(false);
  }

  saveCustomer() {
    this.notice.set(null);
    const nameEn = this.formNameEn.trim();
    const code = this.formCode.trim();
    const id = this.editingId();
    if (!nameEn || (!id && !code)) {
      this.notice.set({ text: this.i18n.translate('customers.formRequired'), error: true });
      return;
    }
    this.saving.set(true);
    const call = id
      ? this.http.patch(`${this.base}/${id}`, {
          name_en: nameEn,
          name_bn: this.formNameBn.trim() || nameEn,
          phone: this.formPhone.trim() || null,
          email: this.formEmail.trim() || null,
          billing_address_en: this.formAddress.trim() || null,
        })
      : this.http.post(this.base, {
          code,
          name_en: nameEn,
          name_bn: this.formNameBn.trim() || nameEn,
          phone: this.formPhone.trim() || null,
          email: this.formEmail.trim() || null,
          billing_address_en: this.formAddress.trim() || null,
        });

    call.subscribe({
      next: () => {
        this.saving.set(false);
        this.cancelCustomerForm();
        this.notice.set({ text: this.i18n.translate('customers.saved'), error: false });
        this.loadAll();
      },
      error: (err: unknown) => {
        this.saving.set(false);
        this.notice.set({ text: custDetail(err) ?? this.i18n.translate('customers.saveFailed'), error: true });
      }
    });
  }

  submitCollection() {
    this.notice.set(null);
    if (!this.colCustomerId || !this.colAmount || this.colAmount <= 0) {
      this.notice.set({ text: this.i18n.translate('customers.collectionValidation'), error: true });
      return;
    }
    this.saving.set(true);
    this.http.post(`${this.base}/collections`, {
      customer_id: this.colCustomerId,
      amount: this.colAmount,
      payment_method: this.colMethod,
      reference_no: this.colRef.trim() || null,
    }).subscribe({
      next: () => {
        this.saving.set(false);
        this.showCollectionForm.set(false);
        this.colAmount = null;
        this.colRef = '';
        this.notice.set({ text: this.i18n.translate('customers.collectionSaved'), error: false });
        this.loadCollections(this.customers());
      },
      error: (err: unknown) => {
        this.saving.set(false);
        this.notice.set({ text: custDetail(err) ?? this.i18n.translate('customers.saveFailed'), error: true });
      }
    });
  }
}

function custDetail(err: unknown): string | null {
  if (err instanceof HttpErrorResponse && typeof err.error?.detail === 'string') return err.error.detail;
  return null;
}
