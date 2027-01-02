import { Component, EventEmitter, Input, Output, computed, inject, signal } from '@angular/core';
import { CommonModule } from '@angular/common';
import { HttpClient } from '@angular/common/http';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { AuthService } from '../../core/auth/auth.service';
import { apiError, RequestKey } from '../../features/invoices/invoice.service';
import { splitSerials } from './serials-input.component';

/** One field an admin can change. `key` is the API's name for it. */
export interface EntryField {
  key: string;
  label: string;
  /** `serials`: a list of numbers, sent only when typed; left empty, the old ones stay. */
  type: 'number' | 'date' | 'text' | 'select' | 'serials';
  options?: { value: string; label: string }[];
  /** Where the old value is in the row, when not under `key`. */
  from?: string;
}

/** A list with the replaced rows moved under the row that replaced them, as `earlier`. */
export function foldEdited<T extends { id: string; replaces_id?: string | null }>(rows: T[]): (T & { earlier: T[] })[] {
  const byId = new Map(rows.map((row) => [row.id, row]));
  const replaced = new Set(rows.map((row) => row.replaces_id).filter(Boolean));
  return rows
    .filter((row) => !replaced.has(row.id))
    .map((row) => {
      const earlier: T[] = [];
      for (let id = row.replaces_id; id && byId.has(id); id = byId.get(id)!.replaces_id) earlier.push(byId.get(id)!);
      return { ...row, earlier };
    });
}

/** Cancel and edit of one saved entry: the buttons, the form, and what happened to it before. */
@Component({
  selector: 'app-entry-actions',
  standalone: true,
  imports: [CommonModule, FormsModule, TranslocoModule],
  template: `
    <div class="flex flex-wrap items-center justify-end gap-3 text-xs">
      @if (row.replaces_id) {
        <button type="button" class="entry-edited rounded-full bg-shopper-primary/10 px-2 py-0.5 font-bold text-shopper-primary" [attr.aria-expanded]="history()" (click)="history.set(!history())">{{ 'entry.edited' | transloco }}</button>
      }
      @if (row.voided_at) {
        <span class="text-shopper-danger">{{ 'entry.cancelledBy' | transloco: { name: row.voided_by_name || '—', reason: row.void_reason } }} · {{ row.voided_at | date:'mediumDate' }}</span>
      } @else {
        @if (mayEdit()) {
          <button type="button" class="entry-edit font-bold text-shopper-primary" (click)="open('edit')">{{ 'entry.edit' | transloco }}</button>
        }
        @if (mayVoid()) {
          <button type="button" class="entry-void font-bold text-shopper-danger" (click)="open('void')">{{ 'entry.void' | transloco }}</button>
        }
      }
    </div>
    @if (history()) {
      <ul class="mt-2 space-y-1 text-xs text-shopper-muted">
        @for (old of row.earlier; track old.id) {
          <li><span class="line-through">{{ old.amount != null ? '৳ ' : '' }}{{ old.amount ?? old.quantity | number:'1.0-3' }}</span> · {{ old.voided_by_name }} · {{ old.voided_at | date:'medium' }} · {{ old.void_reason }}</li>
        } @empty {
          <li>{{ 'entry.earlierElsewhere' | transloco }}</li>
        }
      </ul>
    }
    @if (mode(); as m) {
      <div class="fixed inset-0 z-50 flex items-center justify-center bg-black/50 p-4 text-left">
        <form class="entry-form max-h-full w-full max-w-md overflow-y-auto form-card form-grid !bg-shopper-bg" (ngSubmit)="submit()">
          <h3 class="text-lg font-black">{{ (m === 'void' ? 'entry.voidTitle' : 'entry.editTitle') | transloco }}</h3>
          @if (m === 'edit') {
            @for (field of fields; track field.key) {
              <label class="block text-xs font-bold text-shopper-muted" [htmlFor]="'entry-' + field.key">{{ field.label | transloco }}
                @if (field.type === 'select') {
                  <select [id]="'entry-' + field.key" class="field__control mt-1" [name]="field.key" [(ngModel)]="values[field.key]">
                    @for (option of field.options; track option.value) {
                      <option [value]="option.value">{{ option.label | transloco }}</option>
                    }
                  </select>
                } @else if (field.type === 'serials') {
                  <textarea [id]="'entry-' + field.key" class="field__control mt-1 font-mono" rows="2" [name]="field.key" [(ngModel)]="values[field.key]"></textarea>
                } @else {
                  <input [id]="'entry-' + field.key" class="field__control mt-1" [type]="field.type" step="any" [name]="field.key" [(ngModel)]="values[field.key]" />
                }
              </label>
            }
          }
          <label class="block text-xs font-bold text-shopper-muted">{{ 'entry.reason' | transloco }}
            <input class="field__control mt-1" name="reason" maxlength="200" [(ngModel)]="reason" />
          </label>
          @if (error()) {
            <p class="text-sm font-semibold text-shopper-danger" role="alert">{{ error() }}</p>
          }
          <div class="form-actions !gap-4 text-sm font-bold">
            <button type="button" (click)="mode.set(null)">{{ 'entry.back' | transloco }}</button>
            <button type="submit" class="text-shopper-primary" [disabled]="saving()">{{ 'entry.confirm' | transloco }}</button>
          </div>
        </form>
      </div>
    }
  `,
})
export class EntryActionsComponent {
  private readonly http = inject(HttpClient);
  private readonly i18n = inject(TranslocoService);
  private readonly auth = inject(AuthService);

  @Input({ required: true }) row: any;
  /** The entry's own address; a void posts to `<url>/void`, an edit patches it. */
  @Input({ required: true }) url = '';
  @Input() fields: EntryField[] = [];
  /** False where the entry can only be edited, or neither. */
  @Input() canVoid = true;
  @Input() canEdit = true;
  @Output() changed = new EventEmitter<void>();

  readonly mode = signal<'void' | 'edit' | null>(null);
  readonly history = signal(false);
  readonly saving = signal(false);
  readonly error = signal('');
  private readonly role = computed(() => this.auth.role());
  values: Record<string, any> = {};
  private start: Record<string, any> = {};
  reason = '';
  private readonly request = new RequestKey();

  mayVoid(): boolean {
    return this.canVoid && (this.role() === 'admin' || this.role() === 'manager');
  }

  mayEdit(): boolean {
    return this.canEdit && this.role() === 'admin';
  }

  open(mode: 'void' | 'edit'): void {
    this.values = {};
    for (const field of this.fields) {
      const old = field.type === 'serials' ? null : this.row[field.from ?? field.key];
      this.values[field.key] = old == null ? '' : field.type === 'number' ? Number(old) : String(old);
    }
    this.start = { ...this.values };
    this.reason = '';
    this.error.set('');
    this.request.reset();
    this.mode.set(mode);
  }

  private isSerials(key: string): boolean {
    return this.fields.some((field) => field.key === key && field.type === 'serials');
  }

  submit(): void {
    if (this.saving()) return;
    if (this.reason.trim().length < 3) {
      this.error.set(this.i18n.translate('entry.reasonShort'));
      return;
    }
    const body: Record<string, any> = { reason: this.reason.trim() };
    const edit = this.mode() === 'edit';
    if (edit) {
      // An emptied number box reads as null; leaving it out would look saved while the old number stays.
      if (Object.entries(this.values).some(([key, value]) => value === null && this.start[key] !== '')) {
        this.error.set(this.i18n.translate('procurement.validation'));
        return;
      }
      for (const [key, value] of Object.entries(this.values)) {
        if (value !== this.start[key] && value !== null) body[key] = this.isSerials(key) ? splitSerials(value) : value;
      }
    }
    body['request_id'] = this.request.for({ edit, ...body });
    this.saving.set(true);
    (edit ? this.http.patch(this.url, body) : this.http.post(`${this.url}/void`, body)).subscribe({
      next: () => {
        this.saving.set(false);
        this.mode.set(null);
        this.changed.emit();
      },
      error: (err) => {
        this.saving.set(false);
        this.error.set(apiError(err) ?? this.i18n.translate('entry.failed'));
      },
    });
  }
}
