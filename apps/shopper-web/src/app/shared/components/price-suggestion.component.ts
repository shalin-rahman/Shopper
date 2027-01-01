import { DecimalPipe } from '@angular/common';
import { Component, EventEmitter, Input, OnChanges, SimpleChanges, Output, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslocoPipe } from '@ngneat/transloco';

import { AuthService } from '../../core/auth/auth.service';
import { isManager } from '../../core/nav/nav-items';
import { TenantSettingsStore } from '../../core/tenant/tenant-settings.store';
import { suggestedPrice } from '../line-money';

/**
 * A sale price for goods that arrive: cost plus the shop's default profit. Emits the price only while the box is
 * ticked, else null, so nothing changes unless the user agrees. Shows nothing when the shop has no default profit
 * or the user may not change prices.
 */
@Component({
  selector: 'app-price-suggestion',
  standalone: true,
  imports: [DecimalPipe, FormsModule, TranslocoPipe],
  template: `
    @if (suggested() !== null) {
      <div class="price-suggestion flex flex-wrap items-center gap-x-3 gap-y-2 text-sm text-shopper-text">
        <label class="flex items-center gap-2">
          <input type="checkbox" [ngModel]="agreed()" (ngModelChange)="agree($event)" [ngModelOptions]="{ standalone: true }" />
          {{ 'priceSuggestion.set' | transloco }}
        </label>
        <input
          type="number" min="0.01" step="0.01"
          class="w-28 rounded-xl border border-shopper-border bg-shopper-bg px-3 py-2 text-sm text-shopper-text"
          [attr.aria-label]="'priceSuggestion.price' | transloco"
          [ngModel]="price()" (ngModelChange)="edit($event)" [ngModelOptions]="{ standalone: true }"
        />
        @if (current !== null && current !== undefined) {
          <span class="text-shopper-muted">{{ 'priceSuggestion.now' | transloco: { price: (+current | number: '1.2-2') } }}</span>
        }
      </div>
    }
  `,
})
export class PriceSuggestionComponent implements OnChanges {
  private readonly shop = inject(TenantSettingsStore);
  private readonly auth = inject(AuthService);

  /** What one unit costs the shop, in the product's own unit. */
  @Input({ required: true }) cost!: number | null;
  @Input() current: number | string | null | undefined = null;
  @Output() priceChange = new EventEmitter<number | null>();

  private readonly costNow = signal<number | null>(null);
  readonly suggested = computed(() => {
    const s = this.shop.settings();
    return isManager(this.auth.role()) ? suggestedPrice(this.costNow(), s?.default_profit_type, s?.default_profit_value) : null;
  });
  readonly agreed = signal(false);
  /** The user's own price. Undefined: they left the suggestion. */
  private readonly typed = signal<number | null | undefined>(undefined);
  readonly price = computed(() => {
    const typed = this.typed();
    return typed === undefined ? this.suggested() : typed;
  });

  ngOnChanges(changes: SimpleChanges): void {
    // Another product, or its price was saved: nothing typed or agreed carries over.
    if (changes['current'] && !changes['current'].firstChange) {
      this.typed.set(undefined);
      this.agreed.set(false);
      this.priceChange.emit(null);
    }
    if (this.cost === this.costNow()) return;
    this.costNow.set(this.cost);
    this.typed.set(undefined);
    if (this.agreed()) this.send();
  }

  agree(yes: boolean): void {
    this.agreed.set(yes);
    this.send();
  }

  edit(price: number | null): void {
    this.typed.set(price);
    if (this.agreed()) this.send();
  }

  private send(): void {
    const price = this.price();
    const ok = this.agreed() && this.suggested() !== null && price !== null && price > 0;
    this.priceChange.emit(ok ? price : null);
  }
}
