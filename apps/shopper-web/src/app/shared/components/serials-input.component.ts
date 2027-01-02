import { HttpClient } from '@angular/common/http';
import { Component, EventEmitter, Input, OnChanges, OnDestroy, Output, SimpleChanges, inject, signal } from '@angular/core';
import { FormsModule } from '@angular/forms';
import { TranslocoModule } from '@ngneat/transloco';
import { Subscription } from 'rxjs';

import { environment } from '../../../environments/environment';

let nextId = 0;

/** The numbers in a typed or scanned text: one a line, or with commas between. As the API keeps them: upper case, no spaces. */
export function splitSerials(text: string): string[] {
  return [...new Set(text.split(/[\n\r,;]+/).map((n) => n.replace(/\s+/g, '').toUpperCase()).filter(Boolean))];
}

/**
 * The serial numbers (IMEI) of the pieces of one line. A scanner ends each number with Enter, so the
 * box takes one a line. `fromStock` also offers the numbers in stock; `choices` offers a given list.
 */
@Component({
  selector: 'app-serials-input',
  standalone: true,
  imports: [FormsModule, TranslocoModule],
  styles: [':host { display: block; }'],
  template: `
    <label class="field__label" [attr.for]="id">{{ 'serials.numbers' | transloco }}
      <span class="tabular-nums" [class.text-shopper-danger]="qty !== null && value.length > qty">
        ({{ qty === null ? value.length : ('serials.count' | transloco: { n: value.length, of: qty }) }})
      </span>
    </label>
    <textarea [id]="id" [name]="id" class="field__control serials-input font-mono" rows="2" autocapitalize="off" autocomplete="off" spellcheck="false"
      [ngModel]="text" [ngModelOptions]="{ standalone: true }" (ngModelChange)="type($event)" [attr.aria-describedby]="id + '-hint'"></textarea>
    <p [id]="id + '-hint'" class="mt-1 text-xs text-shopper-muted">{{ 'serials.hint' | transloco }}</p>
    @if (left().length) {
      <div class="mt-2 flex max-h-32 flex-wrap gap-2 overflow-y-auto" role="group" [attr.aria-label]="'serials.pick' | transloco">
        @for (number of left(); track number) {
          <button type="button" class="serial-choice rounded-lg border border-shopper-border px-2 py-1 font-mono text-xs break-all" (click)="add(number)">+ {{ number }}</button>
        }
      </div>
    }
  `,
})
export class SerialsInputComponent implements OnChanges, OnDestroy {
  private readonly http = inject(HttpClient);
  private loading?: Subscription;
  private readonly offered = signal<string[]>([]);
  readonly left = signal<string[]>([]);
  readonly id = `serials-${nextId++}`;
  text = '';

  @Input() productId: string | null | undefined = '';
  /** How many pieces the line has, when that is known. */
  @Input() qty: number | null = null;
  @Input() value: string[] = [];
  @Input() fromStock = false;
  @Input() choices: string[] = [];
  @Output() valueChange = new EventEmitter<string[]>();

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['value'] && (this.value ?? []).join('\n') !== splitSerials(this.text).join('\n')) {
      this.value = this.value ?? [];
      this.text = this.value.join('\n');
    }
    if (changes['productId'] || changes['fromStock']) this.load();
    this.refresh();
  }

  ngOnDestroy(): void {
    this.loading?.unsubscribe();
  }

  type(text: string): void {
    this.text = text;
    this.value = splitSerials(text);
    this.refresh();
    this.valueChange.emit(this.value);
  }

  add(number: string): void {
    this.type([...this.value, number].join('\n'));
  }

  private load(): void {
    this.loading?.unsubscribe();
    this.offered.set([]);
    if (!this.fromStock || !this.productId) return;
    this.loading = this.http
      .get<{ items: { serial_no: string }[] }>(`${environment.apiBaseUrl}/v1/tenant/serials`, { params: { product_id: this.productId, in_stock: true } })
      .subscribe({
        next: (page) => {
          this.offered.set((page?.items ?? []).map((row) => row.serial_no));
          this.refresh();
        },
        // The numbers can still be typed or scanned.
        error: () => undefined,
      });
  }

  private refresh(): void {
    const taken = new Set((this.value ?? []).map((n) => n.toUpperCase()));
    this.left.set([...(this.choices ?? []), ...this.offered()].filter((n) => !taken.has(n.toUpperCase())));
  }
}
