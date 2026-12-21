import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { environment } from '../../../environments/environment';
import { AuthService } from '../../core/auth/auth.service';
import { ShopperDataGridComponent } from '../../shared/components/shopper-data-grid.component';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';

@Component({
  selector: 'app-staff-page',
  standalone: true,
  imports: [CommonModule, FormsModule, TranslocoModule, ShopperDataGridComponent, ShopperButtonComponent],
  template: `
    <div class="space-y-8 animate-in fade-in slide-in-from-bottom-4 duration-700">
      <div class="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h2 class="text-3xl font-black tracking-tighter text-shopper-text uppercase">
            {{ 'nav.staff' | transloco }}
          </h2>
          <p class="text-shopper-muted font-medium">{{ 'staff.subtitle' | transloco }}</p>
        </div>
        @if (isAdmin()) {
          <div class="flex flex-wrap gap-3">
            <app-shopper-button variant="outline" (btnClick)="loadAll()">
              {{ 'products.refresh' | transloco }}
            </app-shopper-button>
            <app-shopper-button variant="primary" (btnClick)="openCreate()">
              {{ 'staff.addTitle' | transloco }}
            </app-shopper-button>
          </div>
        }
      </div>

      @if (notice(); as n) {
        <div
          class="rounded-2xl border px-4 py-3 text-sm font-semibold"
          [ngClass]="n.error ? 'border-shopper-danger/40 text-shopper-danger' : 'border-shopper-success/40 text-shopper-success'"
        >
          {{ n.text }}
        </div>
      }

      @if (showForm() && isAdmin()) {
        <form (ngSubmit)="saveStaff()" class="grid grid-cols-1 md:grid-cols-3 gap-4 p-6 rounded-3xl bg-shopper-surface border border-shopper-border">
          @if (!editingId()) {
            <div>
              <label class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'staff.cols.username' | transloco }}</label>
              <input [(ngModel)]="formUsername" name="username" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
            </div>
            <div>
              <label class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'login.password' | transloco }}</label>
              <input [(ngModel)]="formPassword" name="password" type="password" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
            </div>
          }
          <div>
            <label class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'staff.cols.fullName' | transloco }}</label>
            <input [(ngModel)]="formFullName" name="fullName" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <label class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'staff.role' | transloco }}</label>
            <select [(ngModel)]="formRole" name="role" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text">
              <option value="cashier">cashier</option>
              <option value="accountant">accountant</option>
              <option value="manager">manager</option>
              <option value="admin">admin</option>
            </select>
          </div>
          <div>
            <label class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'staff.branch' | transloco }}</label>
            <select [(ngModel)]="formBranchId" name="branchId" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text">
              <option value="">Main</option>
              @for (b of branches(); track b.id) {
                <option [value]="b.id">{{ b.name }} ({{ b.code }})</option>
              }
            </select>
          </div>
          @if (editingId()) {
            <div class="flex items-center gap-2 pt-5">
              <input id="staff-active" type="checkbox" [(ngModel)]="formActive" name="isActive" class="h-4 w-4 accent-shopper-primary" />
              <label for="staff-active" class="text-sm font-semibold text-shopper-text">{{ 'staff.status' | transloco }}</label>
            </div>
          }
          <div class="md:col-span-3 flex flex-wrap justify-end gap-2">
            <app-shopper-button variant="outline" (btnClick)="cancelForm()">
              {{ 'branches.cancel' | transloco }}
            </app-shopper-button>
            <app-shopper-button type="submit" variant="primary" [loading]="saving()">
              {{ 'products.save' | transloco }}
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
          <app-shopper-data-grid [data]="staff()" [columns]="columns">
            <ng-template #actions let-row="row">
              @if (isAdmin()) {
                <div class="flex gap-2 justify-end">
                  <app-shopper-button variant="outline" size="sm" (btnClick)="openEdit(row)">
                    {{ 'staff.edit' | transloco }}
                  </app-shopper-button>
                </div>
              }
            </ng-template>
          </app-shopper-data-grid>
        }
      </div>
    </div>
  `
})
export class StaffPageComponent implements OnInit {
  private readonly http = inject(HttpClient);
  private readonly i18n = inject(TranslocoService);
  private readonly auth = inject(AuthService);
  private readonly base = `${environment.apiBaseUrl}/v1/tenant`;

  readonly isAdmin = computed(() => this.auth.role() === 'admin');
  staff = signal<any[]>([]);
  branches = signal<any[]>([]);
  loading = signal(false);
  saving = signal(false);
  showForm = signal(false);
  editingId = signal<string | null>(null);
  notice = signal<{ text: string; error: boolean } | null>(null);

  formUsername = '';
  formPassword = '';
  formFullName = '';
  formRole: 'cashier' | 'accountant' | 'manager' | 'admin' = 'cashier';
  formBranchId = '';
  formActive = true;

  columns = [
    { key: 'username', label: 'staff.cols.username', bold: true },
    { key: 'full_name', label: 'staff.cols.fullName' },
    { key: 'role', label: 'staff.cols.role', pill: true },
    { key: 'is_active', label: 'staff.cols.status', pill: true }
  ];

  ngOnInit() {
    this.loadAll();
  }

  loadAll() {
    this.loading.set(true);
    this.http.get<any>(`${this.base}/staff`).subscribe({
      next: (res) => {
        this.staff.set(Array.isArray(res) ? res : (Array.isArray(res?.items) ? res.items : []));
        this.loading.set(false);
      },
      error: () => this.loading.set(false)
    });
    this.http.get<any[]>(`${this.base}/branches`).subscribe({
      next: (rows) => this.branches.set(Array.isArray(rows) ? rows : []),
      error: () => {}
    });
  }

  openCreate() {
    this.editingId.set(null);
    this.formUsername = '';
    this.formPassword = '';
    this.formFullName = '';
    this.formRole = 'cashier';
    this.formBranchId = '';
    this.formActive = true;
    this.showForm.set(!this.showForm());
  }

  openEdit(row: any) {
    this.editingId.set(row.id);
    this.formUsername = row.username ?? '';
    this.formFullName = row.full_name ?? '';
    this.formRole = row.role ?? 'cashier';
    this.formBranchId = row.branch_id ?? '';
    this.formActive = row.is_active ?? true;
    this.showForm.set(true);
  }

  cancelForm() {
    this.editingId.set(null);
    this.showForm.set(false);
  }

  saveStaff() {
    this.notice.set(null);
    const id = this.editingId();
    if (!id && (this.formUsername.trim().length < 3 || this.formPassword.length < 8)) {
      this.notice.set({ text: this.i18n.translate('staff.validation'), error: true });
      return;
    }

    this.saving.set(true);
    const call = id
      ? this.http.patch(`${this.base}/staff/${id}`, {
          full_name: this.formFullName.trim() || null,
          role: this.formRole,
          is_active: this.formActive,
          branch_id: this.formBranchId || null,
        })
      : this.http.post(`${this.base}/staff`, {
          username: this.formUsername.trim(),
          password: this.formPassword,
          full_name: this.formFullName.trim() || null,
          role: this.formRole,
          branch_id: this.formBranchId || null,
        });

    call.subscribe({
      next: () => {
        this.saving.set(false);
        this.cancelForm();
        this.notice.set({ text: this.i18n.translate('staff.saved'), error: false });
        this.loadAll();
      },
      error: (err: unknown) => {
        this.saving.set(false);
        this.notice.set({ text: staffDetail(err) ?? this.i18n.translate('staff.saveFailed'), error: true });
      }
    });
  }
}

function staffDetail(err: unknown): string | null {
  if (err instanceof HttpErrorResponse && typeof err.error?.detail === 'string') return err.error.detail;
  return null;
}
