import { HttpClient } from '@angular/common/http';
import { Component, OnInit, inject, model, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslocoModule } from '@ngneat/transloco';
import { environment } from '../../../environments/environment';
import { BankAccount } from '../bank-accounts';

/** Which bank account a payment uses. Shows only for a shop with more than one; put it inside `@if (isBank(method))`. */
@Component({
  selector: 'app-bank-account-picker',
  standalone: true,
  imports: [FormsModule, TranslocoModule],
  styles: [':host { display: block; } :host:empty { display: none; }'],
  template: `@if (accounts().length > 1) {
    <label class="field">
      <span class="field__label">{{ 'accounting.banks.account' | transloco }}</span>
      <select class="field__control" [ngModel]="accountId() || fallback()" (ngModelChange)="accountId.set($event)">
        @for (a of accounts(); track a.id) {
          <option [value]="a.id">{{ a.name }}</option>
        }
      </select>
    </label>
  }`,
})
export class BankAccountPickerComponent implements OnInit {
  private readonly http = inject(HttpClient);
  /** Null until another account than the default is chosen. */
  readonly accountId = model<string | null>(null);
  readonly accounts = signal<BankAccount[]>([]);
  readonly fallback = signal('');

  ngOnInit(): void {
    // Without the list the money goes to the default account.
    this.http.get<{ items: BankAccount[] }>(`${environment.apiBaseUrl}/v1/tenant/accounts/banks`).subscribe({
      next: (res) => {
        const active = (res?.items ?? []).filter((a) => a.is_active);
        this.accounts.set(active);
        this.fallback.set(active.find((a) => a.is_default)?.id ?? '');
      },
      error: () => undefined,
    });
  }
}
