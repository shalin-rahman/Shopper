import { HttpClient } from '@angular/common/http';
import {
  ChangeDetectionStrategy, Component, ElementRef, EventEmitter, Input, OnChanges, Output, inject, signal,
} from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';

import { environment } from '../../../environments/environment';
import { shopToday } from '../../core/shop-date';
import { apiError, newRequestId } from '../../features/invoices/invoice.service';
import { PartyKind, PartyRow } from '../party';
import { ShopperButtonComponent } from './shopper-button.component';

/** Enters or corrects what was owed before the shop used Shopper. For managers. */
@Component({
  selector: 'app-opening-due',
  standalone: true,
  imports: [FormsModule, TranslocoModule, ShopperButtonComponent],
  changeDetection: ChangeDetectionStrategy.OnPush,
  styles: [':host { display: block; }'],
  template: `
    <form (ngSubmit)="submit()" class="grid grid-cols-1 md:grid-cols-2 gap-4 p-6 rounded-3xl bg-shopper-surface border border-shopper-border">
      <div class="md:col-span-2">
        <h3 class="text-lg font-bold text-shopper-text break-words">{{ 'party.setOpening' | transloco }} · {{ party.name_en }}</h3>
        <p class="text-sm text-shopper-muted">{{ 'party.' + kind + '.openingHint' | transloco }}</p>
      </div>
      <label class="field">
        <span class="field__label">{{ 'invoices.moneyAmount' | transloco }}</span>
        <input [(ngModel)]="amount" name="amount" type="number" min="0" step="0.01" class="field__control field__control--figures" />
      </label>
      <label class="field">
        <span class="field__label">{{ 'party.asOf' | transloco }}</span>
        <input [(ngModel)]="asOf" name="asOf" type="date" [max]="today" class="field__control field__control--figures" />
      </label>
      @if (error(); as text) {
        <p class="field__error md:col-span-2" role="alert">{{ text }}</p>
      }
      <div class="md:col-span-2 flex flex-wrap justify-end gap-2">
        <app-shopper-button variant="outline" [disabled]="saving()" (btnClick)="closed.emit()">
          {{ 'branches.cancel' | transloco }}
        </app-shopper-button>
        <app-shopper-button type="submit" variant="primary" [loading]="saving()">{{ 'customers.save' | transloco }}</app-shopper-button>
      </div>
    </form>
  `,
})
export class OpeningDueComponent implements OnChanges {
  private readonly http = inject(HttpClient);
  private readonly i18n = inject(TranslocoService);
  private readonly host = inject<ElementRef<HTMLElement>>(ElementRef);

  @Input({ required: true }) kind!: PartyKind;
  @Input({ required: true }) party!: PartyRow;
  @Output() saved = new EventEmitter<void>();
  @Output() closed = new EventEmitter<void>();

  readonly today = shopToday();
  readonly saving = signal(false);
  readonly error = signal<string | null>(null);
  amount: number | null = null;
  asOf = '';
  private requestId = '';

  ngOnChanges(): void {
    this.amount = Number(this.party.opening_due ?? 0) || null;
    this.asOf = this.party.opening_as_of ?? this.today;
    this.requestId = newRequestId();
    this.error.set(null);
    setTimeout(() => this.host.nativeElement.scrollIntoView({ block: 'center' }));
  }

  submit(): void {
    if (this.saving()) return;
    if (this.amount === null || !(this.amount >= 0) || !this.asOf || this.asOf > this.today) {
      this.error.set(this.i18n.translate('party.openingInvalid'));
      return;
    }
    this.error.set(null);
    this.saving.set(true);
    this.http.post(`${environment.apiBaseUrl}/v1/tenant/${this.kind}/${this.party.id}/opening-due`, {
      amount: this.amount.toFixed(2),
      as_of: this.asOf,
      // The API refuses when someone else changed it meanwhile.
      previous: Number(this.party.opening_due ?? 0).toFixed(2),
      request_id: this.requestId,
    }).subscribe({
      next: () => {
        this.saving.set(false);
        this.saved.emit();
      },
      error: (err: unknown) => {
        this.saving.set(false);
        this.error.set(apiError(err) ?? this.i18n.translate('invoices.requestFailed'));
      },
    });
  }
}
