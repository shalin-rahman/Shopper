import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { AuthService } from '../../core/auth/auth.service';
import { StockCount, StockCountPageComponent } from './stock-count-page.component';

const URL = '/api/v1/tenant/inventory/counts';
const COUNT: StockCount = {
  id: 'c1', status: 'open', note: null, created_at: '2026-12-26T10:00:00Z', closed_at: null,
  lines: [
    { product_id: 'p1', sku: 'MILK', name_en: 'Milk', name_bn: null, unit: 'pcs',
      snapshot_qty: '10.000', counted_qty: null, moved_qty: null, difference: null },
  ],
};

describe('StockCountPageComponent', () => {
  let http: HttpTestingController;

  function make(role: string) {
    TestBed.configureTestingModule({
      imports: [StockCountPageComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [
        provideHttpClient(), provideHttpClientTesting(), provideRouter([]),
        { provide: AuthService, useValue: { role: () => role } },
      ],
    });
    http = TestBed.inject(HttpTestingController);
    const fixture = TestBed.createComponent(StockCountPageComponent);
    fixture.detectChanges();
    http.expectOne(URL).flush([{ ...COUNT, lines: undefined }]);
    http.expectOne(`${URL}/c1`).flush(COUNT);
    fixture.detectChanges();
    return fixture;
  }

  it('opens the running count and saves what was typed before approving', () => {
    const page = make('manager').componentInstance;
    spyOn(window, 'confirm').and.returnValue(true);
    page.enter(COUNT.lines![0], 8);
    page.approve();
    const lines = http.expectOne(`${URL}/c1/lines`);
    expect(lines.request.body).toEqual({ lines: [{ product_id: 'p1', counted_qty: 8 }] });
    lines.flush(COUNT);
    http.expectOne(`${URL}/c1/approve`).flush({ ...COUNT, status: 'approved' });
    expect(page.count()!.status).toBe('approved');
    http.verify();
  });

  it('lets an accountant count but not approve', () => {
    const fixture = make('accountant');
    expect(fixture.componentInstance.canApprove()).toBeFalse();
    expect((fixture.nativeElement as HTMLElement).textContent).not.toContain('stockCount.approve');
  });

  it('keeps a count typed while the save is on its way', () => {
    const page = make('manager').componentInstance;
    page.enter(COUNT.lines![0], 8);
    page.save();
    const first = http.expectOne(`${URL}/c1/lines`);
    page.enter(COUNT.lines![0], 9);
    first.flush(COUNT);
    expect(page.value(COUNT.lines![0])).toBe(9);
    page.save();
    expect(http.expectOne(`${URL}/c1/lines`).request.body.lines).toEqual([{ product_id: 'p1', counted_qty: 9 }]);
  });
});
