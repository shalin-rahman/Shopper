import { HttpClient, provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { fakeAsync, TestBed, tick } from '@angular/core/testing';
import { of, Subject } from 'rxjs';

import { getPage, Page, PagedList, PageQuery } from './paged-list';

describe('PagedList', () => {
  it('asks for one page at a time and waits before it searches', fakeAsync(() => {
    const asked: PageQuery[] = [];
    const list = new PagedList<number>((query) => {
      asked.push(query);
      return of({ items: [query.offset], total: 120 });
    }, 50);
    list.load();
    tick();
    list.load(1);
    tick();
    list.search('r');
    tick(100);
    list.search('ri');
    tick(299);
    expect(asked.length).toBe(2);
    tick(1);
    expect(asked).toEqual([
      { q: '', limit: 50, offset: 0 }, { q: '', limit: 50, offset: 50 }, { q: 'ri', limit: 50, offset: 0 },
    ]);
    expect([list.from(), list.to(), list.total()]).toEqual([1, 1, 120]);
    list.destroy();
  }));

  it('drops the earlier request when a new one starts', () => {
    const first = new Subject<Page<string>>();
    const second = new Subject<Page<string>>();
    const answers = [first, second];
    const list = new PagedList<string>(() => answers.shift()!);
    list.load();
    list.load();
    second.next({ items: ['new'], total: 1 });
    first.next({ items: ['old'], total: 1 });
    expect(list.items()).toEqual(['new']);
    list.destroy();
  });

  it('goes back when the page it is on has emptied, and survives a failure', () => {
    let fail = true;
    const list = new PagedList<number>(({ offset }) => {
      if (fail) throw new Error('offline');
      return of(offset ? { items: [], total: 0 } : { items: [1], total: 50 });
    }, 50);
    list.load();
    expect([list.failed(), list.loading()]).toEqual([true, false]);
    fail = false;
    list.load(1);
    expect([list.page(), list.items().length, list.failed()]).toEqual([0, 1, false]);
    list.destroy();
  });

  it('reads the total from the header, for a list or an {items} body', () => {
    TestBed.configureTestingModule({ providers: [provideHttpClient(), provideHttpClientTesting()] });
    const http = TestBed.inject(HttpClient);
    const api = TestBed.inject(HttpTestingController);
    const got: Page<string>[] = [];
    getPage<string>(http, '/a', { q: '', limit: 50, offset: 0 }).subscribe((p) => got.push(p));
    getPage<string>(http, '/b', { q: 'x', ids: ['1', '2'] }).subscribe((p) => got.push(p));
    api.expectOne('/a?limit=50&offset=0').flush(['a'], { headers: { 'X-Total-Count': '7' } });
    api.expectOne('/b?q=x&ids=1&ids=2').flush({ items: ['b'] });
    expect(got).toEqual([{ items: ['a'], total: 7 }, { items: ['b'], total: 1 }]);
  });

  it('keeps a typed space in the box but not in the search', fakeAsync(() => {
    const asked: string[] = [];
    const list = new PagedList<number>((query) => {
      asked.push(query.q);
      return of({ items: [], total: 0 });
    }, 50);
    list.search('karim ');
    tick(300);
    expect(list.q).toBe('karim ');
    expect(asked).toEqual(['karim']);
    list.destroy();
  }));
});
