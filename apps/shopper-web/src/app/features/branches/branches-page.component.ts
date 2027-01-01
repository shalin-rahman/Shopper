import { CommonModule } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslocoPipe } from '@ngneat/transloco';

import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { BranchDto, BranchService } from './branch.service';

interface StaffName {
  id: string;
  username: string;
  full_name?: string | null;
  is_active: boolean;
}

interface ErrorBanner {
  key: string;
  text?: string;
}

interface RowError extends ErrorBanner {
  id: string;
}

function apiDetail(err: unknown): string | undefined {
  if (err instanceof HttpErrorResponse && typeof err.error?.detail === 'string') {
    return err.error.detail;
  }
  return undefined;
}

@Component({
  selector: 'app-branches-page',
  standalone: true,
  imports: [CommonModule, FormsModule, TranslocoPipe, ShopperButtonComponent],
  templateUrl: './branches-page.component.html',
})
export class BranchesPageComponent implements OnInit {
  private readonly api = inject(BranchService);
  private readonly http = inject(HttpClient);

  readonly branches = signal<BranchDto[]>([]);
  readonly loading = signal(false);
  readonly loadError = signal<ErrorBanner | null>(null);
  readonly creating = signal(false);
  readonly createError = signal<ErrorBanner | null>(null);
  readonly savingId = signal<string | null>(null);
  readonly rowError = signal<RowError | null>(null);

  newName = '';
  newCode = '';
  editingId = signal<string | null>(null);
  edit = { name: '', address_en: '', address_bn: '', phone: '', manager_id: null as string | null };
  /** Active staff, for the manager choice. */
  readonly staff = signal<StaffName[]>([]);

  ngOnInit(): void {
    this.reload();
  }

  reload(): void {
    this.loading.set(true);
    this.loadError.set(null);
    this.api.list().subscribe({
      next: (rows) => {
        this.branches.set(rows);
        this.loading.set(false);
      },
      error: (err: unknown) => {
        this.loadError.set({ key: 'branches.loadFailed', text: apiDetail(err) });
        this.loading.set(false);
      },
    });
  }

  create(): void {
    this.createError.set(null);
    const name = this.newName.trim();
    const code = this.newCode.trim();
    if (!name || !code) {
      this.createError.set({ key: 'branches.formRequired' });
      return;
    }
    this.creating.set(true);
    this.api.create({ name, code }).subscribe({
      next: (created) => {
        this.branches.update((rows) => [...rows, created]);
        this.newName = '';
        this.newCode = '';
        this.creating.set(false);
      },
      error: (err: unknown) => {
        this.createError.set({ key: 'branches.createFailed', text: apiDetail(err) });
        this.creating.set(false);
      },
    });
  }

  startEdit(branch: BranchDto): void {
    this.rowError.set(null);
    this.editingId.set(branch.id);
    this.edit = {
      name: branch.name,
      address_en: branch.address_en ?? '',
      address_bn: branch.address_bn ?? '',
      phone: branch.phone ?? '',
      manager_id: branch.manager_id ?? null,
    };
    this.http.get<StaffName[]>('/api/v1/tenant/staff').subscribe({
      next: (rows) => this.staff.set(rows.filter((s) => s.is_active)),
      error: (err: unknown) => this.rowError.set({ id: branch.id, key: 'branches.staffFailed', text: apiDetail(err) }),
    });
  }

  cancelEdit(): void {
    this.editingId.set(null);
  }

  saveEdit(branch: BranchDto): void {
    const name = this.edit.name.trim();
    if (!name) {
      this.rowError.set({ id: branch.id, key: 'branches.nameRequired' });
      return;
    }
    this.rowError.set(null);
    this.savingId.set(branch.id);
    const body = {
      name,
      address_en: this.edit.address_en.trim(),
      address_bn: this.edit.address_bn.trim(),
      phone: this.edit.phone.trim(),
      manager_id: this.edit.manager_id,
    };
    this.api.update(branch.id, body).subscribe({
      next: (updated) => {
        this.branches.update((rows) => rows.map((r) => (r.id === updated.id ? updated : r)));
        if (this.editingId() === branch.id) this.editingId.set(null);
        if (this.savingId() === branch.id) this.savingId.set(null);
      },
      error: (err: unknown) => {
        this.rowError.set({ id: branch.id, key: 'branches.saveFailed', text: apiDetail(err) });
        this.savingId.set(null);
      },
    });
  }

  toggleActive(branch: BranchDto, event?: Event): void {
    const input = event?.target as HTMLInputElement | null;
    if (branch.is_main || this.savingId() === branch.id) {
      if (input) input.checked = branch.is_active;
      return;
    }
    this.rowError.set(null);
    this.savingId.set(branch.id);
    this.api.update(branch.id, { is_active: !branch.is_active }).subscribe({
      next: (updated) => {
        this.branches.update((rows) => rows.map((r) => (r.id === updated.id ? updated : r)));
        this.savingId.set(null);
      },
      error: (err: unknown) => {
        if (input) input.checked = branch.is_active;
        this.rowError.set({ id: branch.id, key: 'branches.saveFailed', text: apiDetail(err) });
        this.savingId.set(null);
      },
    });
  }
}
