import { Component, OnInit, computed, inject, signal, ViewChild } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { environment } from '../../../environments/environment';
import { AuthService } from '../../core/auth/auth.service';
import { shopToday } from '../../core/shop-date';
import { StaffPayComponent } from './staff-pay.component';
import { ShopperDataGridComponent } from '../../shared/components/shopper-data-grid.component';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { isWeakPassword } from '../../core/auth/weak-password';

@Component({
  selector: 'app-staff-page',
  standalone: true,
  imports: [CommonModule, FormsModule, TranslocoModule, ShopperDataGridComponent, ShopperButtonComponent, StaffPayComponent],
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
        <form (ngSubmit)="saveStaff()" class="form-card form-grid md:grid-cols-3">
          @if (!editingId()) {
            <div>
              <label for="staff-username" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'staff.cols.username' | transloco }}</label>
              <input id="staff-username" [(ngModel)]="formUsername" name="username" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
            </div>
            <div>
              <label for="staff-password" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'login.password' | transloco }}</label>
              <input id="staff-password" [(ngModel)]="formPassword" name="password" type="password" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
            </div>
          }
          <div>
            <label for="staff-fullName" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'staff.cols.fullName' | transloco }}</label>
            <input id="staff-fullName" [(ngModel)]="formFullName" name="fullName" type="text" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
          </div>
          <div>
            <label for="staff-role" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'staff.role' | transloco }}</label>
            <select id="staff-role" [(ngModel)]="formRole" name="role" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text">
              <option value="cashier">{{ 'staff.roles.cashier' | transloco }}</option>
              <option value="accountant">{{ 'staff.roles.accountant' | transloco }}</option>
              <option value="manager">{{ 'staff.roles.manager' | transloco }}</option>
              <option value="admin">{{ 'staff.roles.admin' | transloco }}</option>
            </select>
          </div>
          <div>
            <label for="staff-branchId" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'staff.branch' | transloco }}</label>
            <select id="staff-branchId" [(ngModel)]="formBranchId" name="branchId" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text">
              <option value="">{{ 'staff.mainBranch' | transloco }}</option>
              @for (b of branches(); track b.id) {
                <option [value]="b.id">{{ b.name }} ({{ b.code }})</option>
              }
            </select>
          </div>
          <label class="field">
            <span class="field__label">{{ 'staff.details.phone' | transloco }}</span>
            <input [(ngModel)]="formPhone" name="phone" type="tel" maxlength="30" class="field__control" />
          </label>
          <label class="field">
            <span class="field__label">{{ 'staff.details.email' | transloco }}</span>
            <input [(ngModel)]="formEmail" name="email" type="email" maxlength="120" class="field__control" />
          </label>
          <label class="field">
            <span class="field__label">{{ 'staff.details.address' | transloco }}</span>
            <input [(ngModel)]="formAddress" name="address" type="text" maxlength="300" class="field__control" />
          </label>
          <label class="field">
            <span class="field__label">{{ 'staff.details.joinedOn' | transloco }}</span>
            <input [(ngModel)]="formJoinedOn" name="joinedOn" type="date" class="field__control field__control--figures" />
          </label>
          <label class="field">
            <span class="field__label">{{ 'staff.details.emergency' | transloco }}</span>
            <input [(ngModel)]="formEmergency" name="emergency" type="text" maxlength="120" class="field__control" />
          </label>
          <label class="field">
            <span class="field__label">{{ 'staff.details.salary' | transloco }}</span>
            <input [(ngModel)]="formSalary" name="salary" type="number" min="0" step="0.01" class="field__control field__control--figures" />
          </label>
          @if (editingId()) {
            <div>
              <label for="staff-new-password" class="block text-xs font-bold uppercase text-shopper-muted mb-1">{{ 'staff.newPassword' | transloco }}</label>
              <input id="staff-new-password" [(ngModel)]="formPassword" name="newPassword" type="password" autocomplete="new-password" class="w-full rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text" />
              <p class="mt-1 text-xs text-shopper-muted">{{ 'staff.newPasswordHint' | transloco }}</p>
            </div>
            <div class="flex items-center gap-2 pt-5">
              <input id="staff-active" type="checkbox" [(ngModel)]="formActive" name="isActive" class="h-4 w-4 accent-shopper-primary" />
              <label for="staff-active" class="text-sm font-semibold text-shopper-text">{{ 'products.active' | transloco }}</label>
            </div>
          }
          <div class="form-actions">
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
            <ng-template #cell let-row="row" let-col="col">
              @if (col.key === 'role') {
                {{ 'staff.roles.' + row.role | transloco }}
              } @else if (col.key === 'is_active') {
                {{ (row.is_active ? 'products.active' : 'products.inactive') | transloco }}
              } @else {
                <span [class.font-black]="col.bold" [class.text-shopper-primary]="col.bold">{{ row[col.key] }}</span>
              }
            </ng-template>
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

      @if (isAdmin()) {
        <app-staff-pay />
      }
    </div>
  `
})
export class StaffPageComponent implements OnInit {
  @ViewChild(StaffPayComponent) payList?: StaffPayComponent;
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
  formPhone = '';
  formEmail = '';
  formAddress = '';
  formJoinedOn = '';
  formEmergency = '';
  formSalary: number | null = null;

  columns = [
    { key: 'username', label: 'staff.cols.username', bold: true },
    { key: 'full_name', label: 'staff.cols.fullName' },
    { key: 'phone', label: 'staff.details.phone' },
    { key: 'role', label: 'staff.cols.role' },
    { key: 'is_active', label: 'staff.cols.status' }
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
    this.fillDetails({});
    this.showForm.set(!this.showForm());
  }

  openEdit(row: any) {
    this.editingId.set(row.id);
    this.formUsername = row.username ?? '';
    this.formPassword = '';
    this.formFullName = row.full_name ?? '';
    this.formRole = row.role ?? 'cashier';
    this.formBranchId = row.branch_id ?? '';
    this.formActive = row.is_active ?? true;
    this.fillDetails(row);
    this.showForm.set(true);
  }

  private fillDetails(row: any) {
    this.formPhone = row.phone ?? '';
    this.formEmail = row.email ?? '';
    this.formAddress = row.address ?? '';
    this.formJoinedOn = row.joined_on ?? (row.id ? '' : shopToday());
    this.formEmergency = row.emergency_contact ?? '';
    this.formSalary = row.monthly_salary == null ? null : Number(row.monthly_salary);
  }

  private details() {
    return {
      phone: this.formPhone.trim() || null,
      email: this.formEmail.trim() || null,
      address: this.formAddress.trim() || null,
      joined_on: this.formJoinedOn || null,
      emergency_contact: this.formEmergency.trim() || null,
      monthly_salary: this.formSalary,
    };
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

    if (id && this.formPassword && this.formPassword.length < 8) {
      this.notice.set({ text: this.i18n.translate('staff.passwordShort'), error: true });
      return;
    }

    this.saving.set(true);
    const call = id
      ? this.http.patch(`${this.base}/staff/${id}`, {
          // The API keeps the old name for null, so an emptied one falls back as a new member's does.
          full_name: this.formFullName.trim() || this.formUsername.trim() || null,
          role: this.formRole,
          is_active: this.formActive,
          branch_id: this.formBranchId || null,
          ...this.details(),
          ...(this.formPassword ? { password: this.formPassword } : {}),
        })
      : this.http.post(`${this.base}/staff`, {
          username: this.formUsername.trim(),
          password: this.formPassword,
          full_name: this.formFullName.trim() || null,
          role: this.formRole,
          branch_id: this.formBranchId || null,
          ...this.details(),
        });

    call.subscribe({
      next: () => {
        this.saving.set(false);
        this.cancelForm();
        this.notice.set({ text: this.i18n.translate('staff.saved'), error: false });
        this.loadAll();
        this.payList?.load();
      },
      error: (err: unknown) => {
        this.saving.set(false);
        this.notice.set({ text: this.errorText(err, id), error: true });
      }
    });
  }

  private errorText(err: unknown, id: string | null): string {
    if (err instanceof HttpErrorResponse && err.status === 409) {
      return this.i18n.translate(id ? 'staff.lastAdmin' : 'staff.usernameTaken');
    }
    if (isWeakPassword(err)) return this.i18n.translate('password.weak');
    return staffDetail(err) ?? this.i18n.translate('staff.saveFailed');
  }
}

function staffDetail(err: unknown): string | null {
  if (err instanceof HttpErrorResponse && typeof err.error?.detail === 'string') return err.error.detail;
  return null;
}
