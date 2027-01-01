import { Component, EventEmitter, Input, Output, inject, signal } from '@angular/core';
import { HttpClient } from '@angular/common/http';
import { FormsModule } from '@angular/forms';
import { Observable } from 'rxjs';
import { finalize } from 'rxjs/operators';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { environment } from '../../../environments/environment';
import { AuthService } from '../../core/auth/auth.service';
import { apiError } from '../invoices/invoice.service';

/** Adds, renames and switches off the expense categories. */
@Component({
  selector: 'app-expense-categories',
  standalone: true,
  imports: [FormsModule, TranslocoModule],
  template: `
    @if (mayManage()) {
      <details class="form-card">
        <summary class="cursor-pointer text-sm font-bold">{{ 'expenses.manageCategories' | transloco }}</summary>
        @if (error()) {
          <p class="mt-3 text-sm font-semibold text-shopper-danger" role="alert">{{ error() }}</p>
        }
        <ul class="mt-3 space-y-2">
          @for (cat of categories; track cat.id) {
            <li class="flex flex-wrap items-center gap-2">
              <input class="field__control !w-44" [value]="cat.name_en" #en [attr.aria-label]="'expenses.nameEn' | transloco" />
              <input class="field__control !w-44" [value]="cat.name_bn" #bn [attr.aria-label]="'expenses.nameBn' | transloco" />
              <button type="button" class="category-save text-xs font-bold text-shopper-primary" (click)="change(cat.id, { name_en: en.value, name_bn: bn.value })">{{ 'products.save' | transloco }}</button>
              <button type="button" class="category-switch text-xs font-bold text-shopper-muted" (click)="change(cat.id, { is_active: cat.is_active === false })">{{ (cat.is_active === false ? 'expenses.switchOn' : 'expenses.switchOff') | transloco }}</button>
            </li>
          }
        </ul>
        <form class="form-row mt-3 !items-center" (ngSubmit)="add()">
          <input class="field__control !w-44" name="nameEn" maxlength="80" [(ngModel)]="nameEn" [placeholder]="'expenses.nameEn' | transloco" [attr.aria-label]="'expenses.nameEn' | transloco" />
          <input class="field__control !w-44" name="nameBn" maxlength="80" [(ngModel)]="nameBn" [placeholder]="'expenses.nameBn' | transloco" [attr.aria-label]="'expenses.nameBn' | transloco" />
          <button type="submit" class="category-add text-xs font-bold text-shopper-primary">{{ 'expenses.addCategory' | transloco }}</button>
        </form>
      </details>
    }
  `,
})
export class ExpenseCategoriesComponent {
  private readonly http = inject(HttpClient);
  private readonly i18n = inject(TranslocoService);
  private readonly auth = inject(AuthService);
  private readonly base = `${environment.apiBaseUrl}/v1/tenant/expenses/categories`;

  @Input() categories: any[] = [];
  @Output() changed = new EventEmitter<void>();

  readonly error = signal('');
  nameEn = '';
  nameBn = '';
  private adding = false;

  mayManage(): boolean {
    return this.auth.role() === 'admin' || this.auth.role() === 'manager';
  }

  add(): void {
    if (!this.nameEn.trim() || this.adding) return;
    this.adding = true;
    this.send(this.http.post(this.base, { name_en: this.nameEn.trim(), name_bn: this.nameBn.trim() }), () => {
      this.nameEn = '';
      this.nameBn = '';
    });
  }

  change(id: string, body: { name_en?: string; name_bn?: string; is_active?: boolean }): void {
    if (body.name_en !== undefined && !body.name_en.trim()) return;
    // A cleared Bangla name falls back to the English one.
    if (body.name_bn !== undefined && !body.name_bn.trim()) body.name_bn = body.name_en;
    this.send(this.http.patch(`${this.base}/${id}`, body));
  }

  private send(call: Observable<unknown>, done?: () => void): void {
    this.error.set('');
    call.pipe(finalize(() => (this.adding = false))).subscribe({
      next: () => {
        done?.();
        this.changed.emit();
      },
      error: (err: unknown) => this.error.set(apiError(err) ?? this.i18n.translate('entry.failed')),
    });
  }
}
