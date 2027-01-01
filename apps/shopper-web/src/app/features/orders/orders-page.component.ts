import { CommonModule } from '@angular/common';
import { HttpClient, HttpErrorResponse } from '@angular/common/http';
import { Component, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { RouterLink } from '@angular/router';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { Subscription } from 'rxjs';

import { LocaleService } from '../../core/i18n/locale.service';
import { environment } from '../../../environments/environment';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';

export interface Order {
  id: string;
  ref: string;
  customer_name: string;
  phone: string;
  fulfilment: 'pickup' | 'delivery';
  address: string | null;
  note: string | null;
  lines: { description: string; qty: string; unit_price: string }[];
  total: string;
  status: 'new' | 'accepted' | 'rejected';
  progress: 'preparing' | 'ready' | 'on_the_way' | 'done' | null;
  invoice_no: string | null;
  balance_due: string | null;
  created_at: string;
}

@Component({
  selector: 'app-orders-page',
  standalone: true,
  imports: [CommonModule, FormsModule, RouterLink, TranslocoModule, ShopperButtonComponent],
  template: `
    <div class="space-y-6">
      <div>
        <h2 class="text-3xl font-black tracking-tighter text-shopper-text uppercase">{{ 'nav.orders' | transloco }}</h2>
        <p class="text-shopper-muted font-medium">{{ 'orders.subtitle' | transloco }}</p>
      </div>

      <div class="flex flex-wrap items-end gap-3">
        <label class="field">
          <span class="field__label">{{ 'orders.show' | transloco }}</span>
          <select name="filter" [(ngModel)]="filter" (ngModelChange)="load()" class="field__control">
            <option value="new">{{ 'orders.status.new' | transloco }}</option>
            <option value="accepted">{{ 'orders.status.accepted' | transloco }}</option>
            <option value="rejected">{{ 'orders.status.rejected' | transloco }}</option>
          </select>
        </label>
        <app-shopper-button variant="outline" (btnClick)="load()">{{ 'products.refresh' | transloco }}</app-shopper-button>
      </div>

      @if (error(); as message) {
        <p role="alert" class="rounded-2xl border border-shopper-danger/40 px-4 py-3 text-sm font-semibold text-shopper-danger">{{ message }}</p>
      }

      <ul class="space-y-3">
        @for (o of orders(); track o.id) {
          <li class="space-y-3 rounded-3xl border border-shopper-border bg-shopper-surface p-4 sm:p-5 text-sm">
            <div class="flex flex-wrap justify-between gap-2">
              <p class="font-black text-base break-words">{{ o.customer_name }} · <a [href]="'tel:' + o.phone" class="underline">{{ o.phone }}</a></p>
              <p class="muted">{{ o.ref }} · {{ day(o.created_at) }}</p>
            </div>
            <p>
              <strong>{{ 'orders.' + o.fulfilment | transloco }}</strong>
              @if (o.address) { <span class="break-words"> · {{ o.address }}</span> }
            </p>
            @if (o.note) { <p class="muted break-words">{{ o.note }}</p> }
            <ul>
              @for (line of o.lines; track $index) {
                <li class="flex justify-between gap-3">
                  <span class="min-w-0 break-words">{{ line.description }}</span>
                  <span class="whitespace-nowrap">{{ +line.qty }} × ৳ {{ money(line.unit_price) }}</span>
                </li>
              }
            </ul>
            <p class="font-black">{{ 'shop.total' | transloco }}: ৳ {{ money(o.total) }}</p>
            @if (o.invoice_no) {
              <p>
                <a routerLink="/invoices" class="underline">{{ o.invoice_no }}</a> ·
                {{ 'orders.due' | transloco }} ৳ {{ money(o.balance_due) }}
              </p>
            }
            <div class="flex flex-wrap items-center gap-2">
              @if (o.status === 'new') {
                <app-shopper-button [loading]="busy().has(o.id)" (btnClick)="act(o, 'accept')">{{ 'orders.accept' | transloco }}</app-shopper-button>
                <app-shopper-button variant="outline" [disabled]="busy().has(o.id)" (btnClick)="reject(o)">{{ 'orders.reject' | transloco }}</app-shopper-button>
              }
              @if (o.status === 'accepted') {
                <label class="flex items-center gap-2">
                  {{ 'orders.progressLabel' | transloco }}
                  <select [name]="'progress' + o.id" [ngModel]="o.progress" (ngModelChange)="act(o, 'progress', $event)" class="field__control !w-auto">
                    @for (step of steps(o); track step) {
                      <option [value]="step">{{ 'orders.progress.' + step | transloco }}</option>
                    }
                  </select>
                </label>
              }
            </div>
          </li>
        } @empty {
          @if (loaded()) { <li class="muted">{{ 'common.noResults' | transloco }}</li> }
        }
      </ul>
    </div>
  `,
})
export class OrdersPageComponent implements OnInit {
  private readonly http = inject(HttpClient);
  private readonly transloco = inject(TranslocoService);
  private readonly locale = inject(LocaleService);
  private readonly base = `${environment.apiBaseUrl}/v1/tenant/orders`;

  readonly orders = signal<Order[]>([]);
  readonly loaded = signal(false);
  readonly error = signal<string | null>(null);
  readonly busy = signal<ReadonlySet<string>>(new Set());
  private reading?: Subscription;
  filter: Order['status'] = 'new';

  money(value: string | number | null | undefined): string {
    return this.locale.formatDecimal(Number(value ?? 0));
  }

  day(value: string | null | undefined): string {
    return value ? this.locale.formatDate(new Date(value)) : '';
  }

  ngOnInit(): void {
    this.load();
  }

  steps(o: Order): string[] {
    return o.fulfilment === 'delivery' ? ['preparing', 'ready', 'on_the_way', 'done'] : ['preparing', 'ready', 'done'];
  }

  load(): void {
    this.error.set(null);
    this.fetch();
  }

  reject(o: Order): void {
    if (confirm(this.transloco.translate('orders.confirmReject'))) this.act(o, 'reject');
  }

  act(o: Order, action: 'accept' | 'reject' | 'progress', progress?: string): void {
    this.error.set(null);
    this.busy.update((ids) => new Set(ids).add(o.id));
    this.http.post<Order>(`${this.base}/${o.id}/${action}`, progress ? { progress } : {}).subscribe({
      next: () => {
        this.done(o.id);
        this.fetch();
      },
      // The API says which product is short; the list is read again so it shows what is true now.
      error: (e: HttpErrorResponse) => {
        this.done(o.id);
        const detail = e.error?.detail;
        this.error.set(typeof detail === 'string' ? detail : this.transloco.translate('orders.failed'));
        this.fetch();
      },
    });
  }

  private done(id: string): void {
    this.busy.update((ids) => new Set([...ids].filter((other) => other !== id)));
  }

  private fetch(): void {
    this.reading?.unsubscribe();
    this.reading = this.http.get<Order[]>(this.base, { params: { status: this.filter } }).subscribe({
      next: (rows) => {
        this.orders.set(rows);
        this.loaded.set(true);
      },
      error: () => this.error.set(this.transloco.translate('common.loadFailed')),
    });
  }
}
