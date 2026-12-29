import { Component, EventEmitter, Input, OnChanges, OnDestroy, Output, signal, SimpleChanges } from '@angular/core';
import { TranslocoModule } from '@ngneat/transloco';
import { map, Observable } from 'rxjs';

import { PagedList } from '../paged-list';

const SHOWN = 20;
let pickers = 0;

/** A search box that offers what the server finds, for lists too long for a select. */
@Component({
  selector: 'app-picker',
  imports: [TranslocoModule],
  template: `
    <label class="field">
      @if (heading) {
        <span class="field__label">{{ heading }}</span>
      }
      <input
        type="search" role="combobox" autocomplete="off" maxlength="128" class="field__control"
        [attr.aria-label]="heading || placeholder || null" [attr.aria-expanded]="open()"
        [attr.aria-controls]="listId" [attr.aria-activedescendant]="open() && list.items().length ? listId + '-' + active() : null"
        [placeholder]="placeholder" [value]="text()" [disabled]="disabled"
        (focus)="start()" (input)="type($any($event.target).value)" (keydown)="key($event)" (blur)="close()" />
    </label>
    @if (open()) {
      <ul role="listbox" [id]="listId">
        @for (item of list.items(); track $index) {
          <li role="option" tabindex="-1" [id]="listId + '-' + $index" [attr.aria-selected]="$index === active()" [class.on]="$index === active()"
              (mousedown)="$event.preventDefault()" (click)="pick(item)" (keydown.enter)="pick(item)">{{ show(item) }}</li>
        } @empty {
          @if (!list.loading()) {
            <li class="muted">{{ (list.failed() ? 'common.loadFailed' : 'common.noMatch') | transloco }}</li>
          }
        }
      </ul>
    }
  `,
  styles: `
    :host { display: block; position: relative; }
    ul { position: absolute; z-index: 30; inset-inline: 0; max-height: 16rem; overflow-y: auto;
      background: var(--shopper-surface); border: 1px solid var(--shopper-border); border-radius: 0.75rem; }
    li { padding: 0.5rem 0.75rem; cursor: pointer; }
    li.on, li[role='option']:hover { background: var(--shopper-border); }
  `,
})
export class PickerComponent<T> implements OnChanges, OnDestroy {
  @Input({ required: true }) find!: (q: string) => Observable<T[]>;
  @Input({ required: true }) show!: (item: T) => string;
  @Input() heading = '';
  @Input() placeholder = '';
  @Input() value: T | null = null;
  @Input() disabled = false;
  @Output() picked = new EventEmitter<T | null>();

  readonly listId = `picker-${++pickers}`;
  readonly text = signal('');
  readonly open = signal(false);
  readonly active = signal(0);
  readonly list = new PagedList<T>(
    ({ q }) => this.find(q).pipe(map((items) => ({ items: items.slice(0, SHOWN), total: items.length }))),
    SHOWN,
  );

  ngOnChanges(changes: SimpleChanges): void {
    if (changes['value']) this.text.set(this.value ? this.show(this.value) : '');
  }

  start(): void {
    this.open.set(true);
    this.active.set(0);
    this.list.q = '';
    this.list.load(0);
  }

  type(text: string): void {
    this.text.set(text);
    this.open.set(true);
    this.active.set(0);
    this.list.search(text);
    if (!text && this.value) this.choose(null);
  }

  key(event: KeyboardEvent): void {
    if (!this.open()) return;
    const items = this.list.items();
    if (event.key === 'ArrowDown') this.active.set(Math.min(this.active() + 1, items.length - 1));
    else if (event.key === 'ArrowUp') this.active.set(Math.max(this.active() - 1, 0));
    else if (event.key === 'Enter' && items[this.active()] !== undefined) this.pick(items[this.active()]);
    else if (event.key === 'Escape') this.close();
    else return;
    event.preventDefault();
  }

  pick(item: T): void {
    this.open.set(false);
    this.text.set(this.show(item));
    this.choose(item);
  }

  /** Half-typed text is thrown away: the box always shows what is chosen. */
  close(): void {
    this.open.set(false);
    this.text.set(this.value ? this.show(this.value) : '');
  }

  ngOnDestroy(): void {
    this.list.destroy();
  }

  private choose(item: T | null): void {
    this.value = item;
    this.picked.emit(item);
  }
}
