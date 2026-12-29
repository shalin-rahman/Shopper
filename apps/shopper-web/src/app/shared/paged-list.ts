import { HttpClient, HttpParams } from '@angular/common/http';
import { computed, signal } from '@angular/core';
import { catchError, debounce, defer, map, Observable, of, Subject, switchMap, timer } from 'rxjs';

export const PAGE_SIZE = 50;
export const SEARCH_WAIT_MS = 300;

export interface Page<T> {
  items: T[];
  total: number;
}

export interface PageQuery {
  q: string;
  limit: number;
  offset: number;
}

export type Params = Record<string, string | number | boolean | readonly string[]>;

/** GET one page. Empty strings are left out; the total comes from X-Total-Count. */
export function getPage<T>(http: HttpClient, url: string, params: object): Observable<Page<T>> {
  let query = new HttpParams();
  for (const [key, value] of Object.entries(params as Params)) {
    for (const one of Array.isArray(value) ? value : [value]) {
      if (one !== '') query = query.append(key, one);
    }
  }
  return http.get<T[] | { items: T[] }>(url, { params: query, observe: 'response' }).pipe(
    map((response) => {
      const body = response.body;
      const items = Array.isArray(body) ? body : body?.items ?? [];
      return { items, total: Number(response.headers.get('X-Total-Count') ?? items.length) };
    }),
  );
}

/** One page of a server list: paging, search that waits, and only the latest answer. */
export class PagedList<T> {
  readonly items = signal<T[]>([]);
  readonly total = signal(0);
  readonly page = signal(0);
  readonly loading = signal(false);
  readonly failed = signal(false);
  readonly from = computed(() => (this.items().length ? this.page() * this.size + 1 : 0));
  readonly to = computed(() => this.page() * this.size + this.items().length);
  readonly hasNext = computed(() => this.to() < this.total());
  q = '';

  private readonly asks = new Subject<{ page: number; wait: boolean }>();
  private readonly listening;

  constructor(private readonly fetch: (query: PageQuery) => Observable<Page<T>>, private readonly size = PAGE_SIZE) {
    this.listening = this.asks.pipe(
      debounce((ask) => (ask.wait ? timer(SEARCH_WAIT_MS) : of(0))),
      switchMap(({ page }) => {
        this.loading.set(true);
        return defer(() => this.fetch({ q: this.q, limit: this.size, offset: page * this.size })).pipe(
          map((result) => ({ page, result })),
          catchError(() => of({ page, result: null })),
        );
      }),
    ).subscribe(({ page, result }) => {
      this.loading.set(false);
      this.failed.set(!result);
      if (!result) return;
      // The last row of a later page is gone: show the page before it.
      if (page > 0 && !result.items.length) return this.load(page - 1);
      this.page.set(page);
      this.items.set(result.items);
      this.total.set(result.total);
    });
  }

  load(page = this.page()): void {
    this.asks.next({ page, wait: false });
  }

  search(q: string): void {
    this.q = q.trim();
    this.asks.next({ page: 0, wait: true });
  }

  destroy(): void {
    this.listening.unsubscribe();
  }
}
