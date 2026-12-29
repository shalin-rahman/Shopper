import { Component, Input } from '@angular/core';
import { TranslocoModule } from '@ngneat/transloco';

import { PagedList } from '../paged-list';
import { ShopperButtonComponent } from './shopper-button.component';

/** The search box over a long list. */
@Component({
  selector: 'app-list-search',
  imports: [TranslocoModule],
  template: `
    <label class="field">
      <span class="field__label">{{ label || ('common.search' | transloco) }}</span>
      <input type="search" maxlength="128" class="field__control" data-testid="list-search"
             [value]="list.q" (input)="list.search($any($event.target).value)" />
    </label>
  `,
  host: { style: 'display: block' },
})
export class ListSearchComponent<T> {
  @Input({ required: true }) list!: PagedList<T>;
  @Input() label = '';
}

/** "51–100 of 240" with previous and next, under a long list. */
@Component({
  selector: 'app-list-pager',
  imports: [TranslocoModule, ShopperButtonComponent],
  template: `
    @if (list.failed()) {
      <p class="mt-4 text-sm text-shopper-danger" role="alert">{{ 'common.loadFailed' | transloco }}</p>
    }
    @if (list.total() > list.items().length) {
      <div class="mt-4 flex flex-wrap items-center justify-end gap-2" data-testid="list-pager">
        <span class="muted">{{ 'common.pageOf' | transloco: { from: list.from(), to: list.to(), total: list.total() } }}</span>
        <app-shopper-button variant="outline" [disabled]="list.page() === 0 || list.loading()" (btnClick)="list.load(list.page() - 1)">
          {{ 'common.previous' | transloco }}
        </app-shopper-button>
        <app-shopper-button variant="outline" [disabled]="!list.hasNext() || list.loading()" (btnClick)="list.load(list.page() + 1)">
          {{ 'common.next' | transloco }}
        </app-shopper-button>
      </div>
    }
  `,
  host: { style: 'display: block' },
})
export class ListPagerComponent<T> {
  @Input({ required: true }) list!: PagedList<T>;
}
