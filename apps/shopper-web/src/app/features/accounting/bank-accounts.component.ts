import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, OnInit, inject, output, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { environment } from '../../../environments/environment';
import { AuthService } from '../../core/auth/auth.service';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { BankAccount } from '../../shared/bank-accounts';

const blank = () => ({ id: '', name: '', bank_name: '', account_no: '', is_default: false, is_active: true });

/** The shop's bank accounts. A manager adds, renames and switches them off. */
@Component({
  selector: 'app-bank-accounts',
  standalone: true,
  imports: [FormsModule, TranslocoModule, ShopperButtonComponent],
  styles: [':host { display: block; }'],
  template: `
    <section class="space-y-3 rounded-3xl border border-shopper-border bg-shopper-surface p-4 sm:p-6">
      <div class="flex flex-wrap items-center justify-between gap-3">
        <h3 class="text-lg font-bold text-shopper-text">{{ 'accounting.banks.title' | transloco }}</h3>
        @if (manager()) {
          <app-shopper-button variant="outline" (btnClick)="open()">{{ 'accounting.banks.add' | transloco }}</app-shopper-button>
        }
      </div>

      @if (error(); as e) {
        <p role="alert" class="text-sm font-semibold text-shopper-danger">{{ e }}</p>
      }

      <ul class="divide-y divide-shopper-border text-sm">
        @for (a of accounts(); track a.id) {
          <li class="flex flex-wrap items-center justify-between gap-2 py-2" [class.opacity-50]="!a.is_active">
            <span class="text-shopper-text break-words">
              <b>{{ a.account_code }} · {{ a.name }}</b> {{ a.bank_name }} {{ a.account_no }}
              @if (a.is_default) {
                <span class="text-xs text-shopper-muted">({{ 'accounting.banks.default' | transloco }})</span>
              }
              @if (!a.is_active) {
                <span class="text-xs text-shopper-muted">({{ 'accounting.banks.off' | transloco }})</span>
              }
            </span>
            @if (manager()) {
              <button type="button" class="font-bold text-shopper-primary" (click)="open(a)">{{ 'accounting.banks.edit' | transloco }}</button>
            }
          </li>
        } @empty {
          <li class="py-2 text-shopper-muted">{{ 'accounting.banks.none' | transloco }}</li>
        }
      </ul>

      @if (form(); as f) {
        <form (ngSubmit)="save()" class="form-grid md:grid-cols-3">
          <label class="field">
            <span class="field__label">{{ 'accounting.banks.name' | transloco }}</span>
            <input class="field__control" name="name" maxlength="80" [(ngModel)]="f.name" />
          </label>
          <label class="field">
            <span class="field__label">{{ 'accounting.banks.bankName' | transloco }}</span>
            <input class="field__control" name="bank_name" maxlength="80" [(ngModel)]="f.bank_name" />
          </label>
          <label class="field">
            <span class="field__label">{{ 'accounting.banks.number' | transloco }}</span>
            <input class="field__control" name="account_no" maxlength="40" [(ngModel)]="f.account_no" />
          </label>
          @if (f.id) {
            <label class="flex items-center gap-2 text-sm text-shopper-text">
              <input type="checkbox" name="is_default" [(ngModel)]="f.is_default" />
              {{ 'accounting.banks.default' | transloco }}
            </label>
            <label class="flex items-center gap-2 text-sm text-shopper-text">
              <input type="checkbox" name="is_active" [(ngModel)]="f.is_active" />
              {{ 'accounting.banks.active' | transloco }}
            </label>
          }
          <div class="form-actions">
            <app-shopper-button variant="outline" (btnClick)="form.set(null)">{{ 'branches.cancel' | transloco }}</app-shopper-button>
            <app-shopper-button type="submit" variant="primary" [loading]="saving()">{{ 'products.save' | transloco }}</app-shopper-button>
          </div>
        </form>
      }
    </section>
  `,
})
export class BankAccountsComponent implements OnInit {
  private readonly http = inject(HttpClient);
  private readonly i18n = inject(TranslocoService);
  private readonly auth = inject(AuthService);
  private readonly base = `${environment.apiBaseUrl}/v1/tenant/accounts/banks`;

  /** An account was added or changed, so the chart of accounts is out of date. */
  readonly changed = output<void>();
  readonly accounts = signal<BankAccount[]>([]);
  readonly form = signal<ReturnType<typeof blank> | null>(null);
  readonly saving = signal(false);
  readonly error = signal('');
  readonly manager = () => ['admin', 'manager'].includes(this.auth.role() ?? '');

  ngOnInit(): void {
    this.load();
  }

  open(a?: BankAccount): void {
    this.error.set('');
    this.form.set(a
      ? { id: a.id, name: a.name, bank_name: a.bank_name ?? '', account_no: a.account_no ?? '', is_default: a.is_default, is_active: a.is_active }
      : blank());
  }

  save(): void {
    const f = this.form();
    if (!f || this.saving()) return;
    if (!f.name.trim()) {
      this.error.set(this.i18n.translate('accounting.banks.nameNeeded'));
      return;
    }
    const added = { name: f.name.trim(), bank_name: f.bank_name.trim() || null, account_no: f.account_no.trim() || null };
    this.saving.set(true);
    this.error.set('');
    const send = f.id
      ? this.http.put(`${this.base}/${f.id}`, { ...added, is_default: f.is_default, is_active: f.is_active })
      : this.http.post(this.base, added);
    send.subscribe({
      next: () => {
        this.saving.set(false);
        this.form.set(null);
        this.load();
        this.changed.emit();
      },
      error: (err: unknown) => {
        this.saving.set(false);
        const detail = err instanceof HttpErrorResponse && typeof err.error?.detail === 'string' ? err.error.detail : null;
        this.error.set(detail ?? this.i18n.translate('accounting.banks.saveFailed'));
      },
    });
  }

  private load(): void {
    this.http.get<{ items: BankAccount[] }>(this.base).subscribe({
      next: (res) => this.accounts.set(res?.items ?? []),
      error: () => this.error.set(this.i18n.translate('accounting.banks.loadFailed')),
    });
  }
}
