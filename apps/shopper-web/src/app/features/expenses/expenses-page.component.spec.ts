import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { shopToday } from '../../core/shop-date';
import { ExpensesPageComponent } from './expenses-page.component';

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/;

describe('ExpensesPageComponent sending again', () => {
  function make() {
    TestBed.configureTestingModule({
      imports: [ExpensesPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const page = TestBed.createComponent(ExpensesPageComponent).componentInstance;
    const http = TestBed.inject(HttpTestingController);
    /** Answer the one request sent to this address, and give back its request id. */
    const answer = (url: string, status: number): string => {
      const req = http.expectOne((r) => r.method === 'POST' && r.url === `/api/v1/tenant/${url}`);
      req.flush({}, { status, statusText: 'x' });
      return req.request.body.request_id;
    };
    return { page, answer };
  }

  it('keeps the request id on a retry of an expense and renews it after success', () => {
    const { page, answer } = make();
    const send = (status: number) => {
      page.categoryId = 'c1';
      page.amount = 10;
      page.submitExpense();
      return answer('expenses', status);
    };
    page.toggleForm();
    const first = send(503);
    expect(first).toMatch(UUID);
    expect(send(201)).toBe(first);

    page.toggleForm();
    expect(send(201)).not.toBe(first);
  });

  it('sends the account and the day, and starts again from cash and today', () => {
    const { page } = make();
    const http = TestBed.inject(HttpTestingController);
    page.toggleForm();
    expect([page.method, page.spentOn]).toEqual(['cash', shopToday()]);
    page.categoryId = 'c1';
    page.amount = 10;
    page.method = 'bkash';
    page.spentOn = '2026-12-01';
    page.submitExpense();
    const { body } = http.expectOne((r) => r.method === 'POST').request;
    expect([body.payment_method, body.expense_date]).toEqual(['bkash', '2026-12-01']);
  });
});
