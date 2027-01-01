import { Component, EventEmitter, Input, OnChanges, OnDestroy, Output, SimpleChanges, inject, signal } from '@angular/core';
import { TranslocoModule, TranslocoService } from '@ngneat/transloco';
import { Subscription } from 'rxjs';

import { Pack, ProductService, packLabel } from '../../features/products/product.service';

/**
 * How a line counts a product: by its own unit, or by one of its packs. Shows nothing for a product
 * without packs. Emits null when the product changes, so a pack never stays on another product.
 */
@Component({
  selector: 'app-pack-select',
  standalone: true,
  imports: [TranslocoModule],
  styles: [':host { display: contents; }'],
  template: `
    @if (packs().length) {
      <label class="field">
        <span class="field__label">{{ 'packs.countBy' | transloco }}</span>
        <select class="field__control" (change)="choose($any($event.target).value)">
          <option value="">{{ unit || ('packs.single' | transloco) }}</option>
          @for (p of packs(); track p.id) {
            <option [value]="p.id" [selected]="p.id === selected">{{ label(p) }}</option>
          }
        </select>
      </label>
    }
  `,
})
export class PackSelectComponent implements OnChanges, OnDestroy {
  private readonly api = inject(ProductService);
  private readonly i18n = inject(TranslocoService);
  private loading?: Subscription;

  @Input() productId: string | null | undefined = '';
  @Input() unit = '';
  /** The pack a saved line already has. While set, a change of product does not clear the pack. */
  @Input() selected: string | null = null;
  @Output() packChange = new EventEmitter<Pack | null>();

  readonly packs = signal<Pack[]>([]);

  ngOnChanges(changes: SimpleChanges): void {
    if (!changes['productId']) return;
    this.loading?.unsubscribe();
    this.packs.set([]);
    if (!changes['productId'].firstChange && !this.selected) this.packChange.emit(null);
    if (!this.productId) return;
    this.loading = this.api.packs(this.productId).subscribe({
      next: (rows) => this.packs.set((Array.isArray(rows) ? rows : []).filter((p) => p.is_active)),
      error: () => {},
    });
  }

  ngOnDestroy(): void {
    this.loading?.unsubscribe();
  }

  label(pack: Pack): string {
    return packLabel(pack, this.unit, this.i18n.getActiveLang());
  }

  choose(id: string): void {
    this.packChange.emit(this.packs().find((p) => p.id === id) ?? null);
  }
}
