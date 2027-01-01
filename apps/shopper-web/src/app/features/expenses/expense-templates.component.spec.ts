import { TranslocoService } from '@ngneat/transloco';
import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { ExpenseTemplate, ExpenseTemplatesComponent } from './expense-templates.component';
import { RECEIPT_BYTES, receiptPhoto } from './receipt-photo';

const rent: ExpenseTemplate = {
  id: 't1', category_id: 'c1', category_name: 'Rent', category_name_bn: 'ভাড়া', amount: '500.00',
  payee: 'Karim', method: 'cash', day_of_month: 5, is_active: true, due_date: '2026-12-05',
};
const BASE = '/api/v1/tenant/expenses/templates';

describe('ExpenseTemplatesComponent', () => {
  function open() {
    TestBed.configureTestingModule({
      imports: [ExpenseTemplatesComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const fixture = TestBed.createComponent(ExpenseTemplatesComponent);
    fixture.detectChanges();
    const http = TestBed.inject(HttpTestingController);
    http.expectOne(`${BASE}/due`).flush([rent]);
    return { part: fixture.componentInstance, http };
  }

  it('saves nothing by itself, and records with the amount as changed', () => {
    const { part, http } = open();
    http.verify();
    expect(part.amounts['t1']).toBe(500);

    let told = 0;
    part.recorded.subscribe(() => told++);
    part.amounts['t1'] = 550;
    part.record(rent);
    const req = http.expectOne(`${BASE}/t1/record`);
    expect(req.request.body).toEqual({ amount: 550 });
    req.flush({ id: 'e1' });
    http.expectOne(`${BASE}/due`).flush([]);
    expect([told, part.due().length]).toEqual([1, 0]);
  });

  it('shows what the API says when it was recorded already', () => {
    const { part, http } = open();
    part.record(rent);
    http.expectOne(`${BASE}/t1/record`).flush({ detail: 'Already recorded' }, { status: 409, statusText: 'x' });
    expect(part.error()).toBe('Already recorded');
  });

  it('adds a template, and changes one', () => {
    const { part, http } = open();
    part.form = { ...part.form, category_id: 'c1', amount: 100 };
    part.save();
    const added = http.expectOne((r) => r.method === 'POST' && r.url === BASE);
    expect('id' in added.request.body).toBeFalse();
    added.flush({ id: 't2' });
    part.edit(rent);
    part.save();
    expect(http.expectOne((r) => r.method === 'PUT' && r.url === `${BASE}/t1`).request.body.amount).toBe(500);
  });

  it('keeps a typed amount when another cost is recorded', () => {
    const { part, http } = open();
    const power = { ...rent, id: 't2', amount: '80.00' };
    part.load();
    http.expectOne(`${BASE}/due`).flush([rent, power]);
    part.amounts['t2'] = 95;
    part.record(rent);
    http.expectOne(`${BASE}/t1/record`).flush({ id: 'e1' });
    http.expectOne(`${BASE}/due`).flush([power]);
    expect(part.amounts['t2']).toBe(95);
  });

  it('shows the switched-off category of the cost being edited, and no other', () => {
    const { part } = open();
    part.categories = [
      { id: 'c1', name_en: 'Rent', is_active: false },
      { id: 'c2', name_en: 'Power', is_active: false },
      { id: 'c3', name_en: 'Tea', is_active: true },
    ];
    part.form.category_id = 'c1';
    expect(part.options().map((c) => c.id)).toEqual(['c1', 'c3']);
  });
});

describe('receiptPhoto', () => {
  it('shrinks a large picture to a small JPEG', async () => {
    const canvas = document.createElement('canvas');
    canvas.width = 2400;
    canvas.height = 1800;
    const context = canvas.getContext('2d')!;
    const noise = context.createImageData(canvas.width, canvas.height);
    for (let i = 0; i < noise.data.length; i++) noise.data[i] = Math.random() * 256;
    context.putImageData(noise, 0, 0);
    const big = await new Promise<Blob>((done) => canvas.toBlob((b) => done(b!), 'image/png'));

    const small = await receiptPhoto(big);
    expect(small.type).toBe('image/jpeg');
    expect(small.size).toBeLessThanOrEqual(RECEIPT_BYTES);
  });

  it('writes the due date and amount in the digits of the language', () => {
    TestBed.configureTestingModule({
      imports: [ExpenseTemplatesComponent, TranslocoTestingModule.forRoot({
        langs: { en: {}, bn: {} },
        translocoConfig: { availableLangs: ['en', 'bn'], defaultLang: 'en' },
      })],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    TestBed.inject(TranslocoService).setActiveLang('bn');
    const fixture = TestBed.createComponent(ExpenseTemplatesComponent);
    fixture.detectChanges();
    TestBed.inject(HttpTestingController).expectOne(`${BASE}/due`).flush([rent]);
    fixture.detectChanges();
    const text = fixture.nativeElement.textContent as string;
    expect(text).toContain('২০২৬');
    expect(text).not.toContain('2026');
  });
});
