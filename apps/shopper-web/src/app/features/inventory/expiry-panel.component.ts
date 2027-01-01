import { HttpClient } from '@angular/common/http';
import { Component, Input, OnInit, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslocoPipe } from '@ngneat/transloco';

import { environment } from '../../../environments/environment';
import { LocaleService } from '../../core/i18n/locale.service';
import { shopToday } from '../../core/shop-date';
import { ShopperButtonComponent } from '../../shared/components/shopper-button.component';

export interface Batch {
  id: string;
  sku: string;
  name_en: string;
  name_bn: string;
  batch_no: string | null;
  expiry_date: string | null;
  quantity_remaining: string;
  created_at: string;
}

/** Stock that is expiring, and the batch and expiry of one product's deliveries. */
@Component({
  selector: 'app-expiry-panel',
  host: { class: 'block' },
  standalone: true,
  imports: [FormsModule, TranslocoPipe, ShopperButtonComponent],
  templateUrl: './expiry-panel.component.html',
})
export class ExpiryPanelComponent implements OnInit {
  private readonly http = inject(HttpClient);
  readonly locale = inject(LocaleService);
  private readonly base = `${environment.apiBaseUrl}/v1/tenant/inventory`;

  /** Off for an accountant, who sees batches but may not change them. */
  @Input() canEdit = false;

  readonly expiring = signal<Batch[]>([]);
  readonly batches = signal<Batch[] | null>(null);
  readonly message = signal<string | null>(null);
  days = 90;
  sku = '';

  ngOnInit(): void {
    this.loadExpiring();
  }

  loadExpiring(): void {
    this.http.get<Batch[]>(`${this.base}/expiring`, { params: { days: this.days || 0 } }).subscribe({
      next: (rows) => this.expiring.set(Array.isArray(rows) ? rows : []),
      error: () => this.message.set('inventory.expiry.failed'),
    });
  }

  /** After stock changes: what is on screen is read again. */
  reload(): void {
    this.loadExpiring();
    if (this.batches()) this.find();
  }

  find(): void {
    const sku = this.sku.trim();
    if (!sku) return;
    this.message.set(null);
    this.http.get<Batch[]>(`${this.base}/batches`, { params: { sku } }).subscribe({
      next: (rows) => this.batches.set(rows),
      error: () => this.message.set('inventory.expiry.failed'),
    });
  }

  save(batch: Batch): void {
    this.message.set(null);
    const body = { batch_no: batch.batch_no?.trim() || null, expiry_date: batch.expiry_date || null };
    this.http.patch(`${this.base}/batches/${batch.id}`, body).subscribe({
      next: () => {
        this.message.set('inventory.expiry.saved');
        this.loadExpiring();
      },
      error: () => this.message.set('inventory.expiry.failed'),
    });
  }

  expired(batch: Batch): boolean {
    return !!batch.expiry_date && batch.expiry_date < shopToday();
  }
}
