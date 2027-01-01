import { CommonModule } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, OnInit, computed, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { Subscription } from 'rxjs';

import { environment } from '../../../environments/environment';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';
import { lineTotals } from '../../shared/line-money';
import { RequestKey } from '../invoices/invoice.service';

interface ShopProduct {
  id: string;
  name_en: string;
  name_bn: string;
  unit: string;
  sell_price: string | null;
  vat_rate_pct: string;
}

interface Ordering {
  orders_enabled: boolean;
  delivery_enabled: boolean;
  delivery_fee: string;
  delivery_vat_rate_pct: string;
  prices_include_vat: boolean;
}

interface CartLine {
  product: ShopProduct;
  qty: number | null;
}

/** What the API's refusals mean to a buyer; its own messages are English. */
const REFUSALS: Record<number, string> = {
  403: 'shop.off', 409: 'shop.changed', 422: 'shop.invalid', 429: 'shop.tooMany',
};

@Component({
  selector: 'app-shop-page',
  standalone: true,
  imports: [CommonModule, FormsModule, TranslocoModule, ShopperButtonComponent],
  template: `
    <main class="mx-auto max-w-3xl space-y-6 p-4 text-shopper-text sm:p-6">
      <header class="flex items-center justify-between gap-3">
        <h1 class="text-2xl font-black uppercase tracking-tighter">{{ 'shop.title' | transloco }}</h1>
        <app-shopper-button variant="outline" (btnClick)="switchLanguage()">{{ 'shop.otherLanguage' | transloco }}</app-shopper-button>
      </header>

      @if (error(); as key) {
        <p role="alert" class="rounded-2xl border border-shopper-danger/40 px-4 py-3 text-sm font-semibold text-shopper-danger">{{ key | transloco }}</p>
      }

      @if (placed(); as order) {
        <section class="form-card space-y-2">
          <h2 class="text-lg font-black">{{ 'shop.sent' | transloco }}</h2>
          <p>{{ 'shop.ref' | transloco }} <strong>{{ order.ref }}</strong> · ৳ {{ order.total | number: '1.2-2' }}</p>
          <p class="muted text-sm">{{ 'shop.sentHint' | transloco }}</p>
          <app-shopper-button (btnClick)="placed.set(null)">{{ 'shop.again' | transloco }}</app-shopper-button>
        </section>
      } @else {
        <form (ngSubmit)="search()" class="form-row !flex-nowrap">
          <input name="q" [(ngModel)]="query" maxlength="100" [placeholder]="'common.search' | transloco"
            [attr.aria-label]="'common.search' | transloco" class="field__control min-w-0 flex-1" />
          <app-shopper-button type="submit" variant="secondary">{{ 'common.search' | transloco }}</app-shopper-button>
        </form>

        @if (ordering(); as o) {
          @if (!o.orders_enabled) {
            <p class="muted">{{ 'shop.off' | transloco }}</p>
          }
          <ul class="space-y-2">
            @for (p of products(); track p.id) {
              <li class="flex items-center justify-between gap-3 rounded-2xl border border-shopper-border bg-shopper-surface p-3">
                <div class="min-w-0">
                  <p class="font-bold break-words">{{ name(p) }}</p>
                  <p class="muted text-sm">৳ {{ p.sell_price | number: '1.2-2' }} / {{ p.unit }}</p>
                </div>
                @if (o.orders_enabled) {
                  <app-shopper-button variant="outline" (btnClick)="add(p)">{{ 'shop.add' | transloco }}</app-shopper-button>
                }
              </li>
            } @empty {
              <li class="muted">{{ 'common.noMatch' | transloco }}</li>
            }
          </ul>

          @if (o.orders_enabled && cart().length) {
            <form #f="ngForm" (ngSubmit)="place()" class="form-card form-grid">
              <h2 class="text-lg font-black">{{ 'shop.cart' | transloco }}</h2>
              @for (line of cart(); track line.product.id; let i = $index) {
                <div class="flex flex-wrap items-center gap-2">
                  <span class="min-w-0 flex-1 break-words">{{ name(line.product) }}</span>
                  <input [name]="'qty' + line.product.id" type="number" min="0.001" max="1000" step="any" required
                    [ngModel]="line.qty" (ngModelChange)="setQty(i, $event)"
                    [attr.aria-label]="'shop.qty' | transloco" class="field__control field__control--figures !w-24" />
                  <app-shopper-button variant="ghost" (btnClick)="remove(i)">{{ 'shop.remove' | transloco }}</app-shopper-button>
                </div>
              }

              <label class="field">
                <span class="field__label">{{ 'shop.name' | transloco }}</span>
                <input name="name" [(ngModel)]="buyer" required maxlength="100" autocomplete="name" class="field__control" />
              </label>
              <label class="field">
                <span class="field__label">{{ 'shop.phone' | transloco }}</span>
                <input name="phone" type="tel" [(ngModel)]="phone" required maxlength="20" autocomplete="tel" class="field__control" />
              </label>
              @if (o.delivery_enabled) {
                <label class="field">
                  <span class="field__label">{{ 'shop.fulfilment' | transloco }}</span>
                  <select name="fulfilment" [ngModel]="fulfilment()" (ngModelChange)="setFulfilment($event)" class="field__control">
                    <option value="pickup">{{ 'orders.pickup' | transloco }}</option>
                    <option value="delivery">{{ 'orders.delivery' | transloco }}</option>
                  </select>
                </label>
              }
              @if (fulfilment() === 'delivery') {
                <label class="field">
                  <span class="field__label">{{ 'shop.address' | transloco }}</span>
                  <textarea name="address" [(ngModel)]="address" required maxlength="300" rows="2" class="field__control"></textarea>
                </label>
                <p class="muted text-sm">{{ 'shop.fee' | transloco }}: ৳ {{ o.delivery_fee | number: '1.2-2' }}</p>
              }
              <label class="field">
                <span class="field__label">{{ 'shop.note' | transloco }}</span>
                <input name="note" [(ngModel)]="note" maxlength="300" class="field__control" />
              </label>

              <p class="font-black">{{ 'shop.total' | transloco }}: ৳ {{ total() | number: '1.2-2' }}</p>
              <p class="muted text-sm">{{ 'shop.payHint' | transloco }}</p>
              <app-shopper-button type="submit" [loading]="sending()" [disabled]="!!f.invalid">{{ 'shop.send' | transloco }}</app-shopper-button>
            </form>
          }
        }
      }
    </main>
  `,
})
export class ShopPageComponent implements OnInit {
  private readonly http = inject(HttpClient);
  private readonly transloco = inject(TranslocoService);
  private readonly base = `${environment.apiBaseUrl}/v1/storefront`;

  readonly products = signal<ShopProduct[]>([]);
  readonly ordering = signal<Ordering | null>(null);
  readonly cart = signal<CartLine[]>([]);
  readonly fulfilment = signal<'pickup' | 'delivery'>('pickup');
  readonly error = signal<string | null>(null);
  readonly sending = signal(false);
  readonly placed = signal<{ ref: string; total: string } | null>(null);
  /** An estimate: the shop's rounding is applied by the API, which answers with the real total. */
  readonly total = computed(() => {
    const o = this.ordering();
    if (!o) return 0;
    const inclusive = o.prices_include_vat;
    let sum = this.cart().reduce(
      (all, l) => all + lineTotals(l.qty || 0, l.product.sell_price ?? 0, l.product.vat_rate_pct, 2, 2, inclusive).total, 0);
    if (this.fulfilment() === 'delivery') {
      sum += lineTotals(1, o.delivery_fee, o.delivery_vat_rate_pct, 2, 2, inclusive).total;
    }
    return sum;
  });

  query = '';
  buyer = '';
  phone = '';
  address = '';
  note = '';
  /** The same for every retry of one order, so a lost answer does not order twice. */
  private readonly request = new RequestKey();
  private searching?: Subscription;

  ngOnInit(): void {
    this.search();
  }

  name(p: ShopProduct): string {
    return (this.transloco.getActiveLang() === 'bn' && p.name_bn) || p.name_en || p.name_bn;
  }

  switchLanguage(): void {
    this.transloco.setActiveLang(this.transloco.getActiveLang() === 'bn' ? 'en' : 'bn');
  }

  search(): void {
    const q = this.query.trim();
    const params: Record<string, string> = { limit: '200', ...(q ? { q } : {}) };
    this.searching?.unsubscribe();
    this.searching = this.http.get<{ products: ShopProduct[]; ordering: Ordering }>(`${this.base}/products`, { params }).subscribe({
      next: (r) => {
        this.products.set(r.products.filter((p) => p.sell_price !== null));
        this.ordering.set(r.ordering);
        // A refused order stays on screen; only the failed load is over.
        if (this.error() === 'common.loadFailed') this.error.set(null);
      },
      error: () => this.error.set('common.loadFailed'),
    });
  }

  add(product: ShopProduct): void {
    if (this.cart().some((l) => l.product.id === product.id) || this.cart().length >= 50) return;
    this.change([...this.cart(), { product, qty: 1 }]);
  }

  setQty(index: number, qty: number | null): void {
    this.change(this.cart().map((l, i) => (i === index ? { ...l, qty } : l)));
  }

  remove(index: number): void {
    this.change(this.cart().filter((_, i) => i !== index));
  }

  setFulfilment(value: 'pickup' | 'delivery'): void {
    this.fulfilment.set(value);
  }

  place(): void {
    this.error.set(null);
    this.sending.set(true);
    const values = {
      name: this.buyer,
      phone: this.phone,
      fulfilment: this.fulfilment(),
      address: this.fulfilment() === 'delivery' ? this.address : null,
      note: this.note || null,
      lines: this.cart().map((l) => ({ product_id: l.product.id, qty: l.qty })),
    };
    this.http.post<{ ref: string; total: string }>(`${this.base}/orders`, {
      ...values,
      request_id: this.request.for(values),
    }).subscribe({
      next: (order) => {
        this.sending.set(false);
        this.change([]);
        this.note = '';
        this.placed.set(order);
      },
      error: (e: HttpErrorResponse) => {
        this.sending.set(false);
        this.error.set(REFUSALS[e.status] ?? 'shop.failed');
      },
    });
  }

  private change(cart: CartLine[]): void {
    this.request.reset();
    this.cart.set(cart);
  }
}
