import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';
import { StaffPayComponent } from './staff-pay.component';

describe('StaffPayComponent', () => {
  const line = { staff_id: 's1', full_name: 'Rahim', monthly_salary: '10000', paid: '8000', left: '2000' };

  function setup() {
    TestBed.configureTestingModule({
      imports: [StaffPayComponent, TranslocoTestingModule.forRoot({ langs: { en: {} }, translocoConfig: { availableLangs: ['en'], defaultLang: 'en' } })],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const fixture = TestBed.createComponent(StaffPayComponent);
    const http = TestBed.inject(HttpTestingController);
    fixture.detectChanges();
    http.expectOne((r) => r.url === '/api/v1/tenant/staff/pay').flush({ items: [line] });
    return { component: fixture.componentInstance, http };
  }

  it('asks before paying more than is left, and pays when confirmed', () => {
    const { component, http } = setup();
    const confirm = spyOn(window, 'confirm').and.returnValue(false);
    component.open(line);
    expect(component.amount).toBe(2000);
    component.amount = 2500;
    component.pay();
    http.expectNone('/api/v1/tenant/staff/s1/payments');

    confirm.and.returnValue(true);
    component.pay();
    const sent = http.expectOne('/api/v1/tenant/staff/s1/payments').request.body;
    expect(sent.amount).toBe(2500);
    expect(sent.pay_month).toBe(`${component.month()}-01`);
    expect(sent.request_id).toBeTruthy();
  });

  it('pays what is left without a question', () => {
    const { component, http } = setup();
    const confirm = spyOn(window, 'confirm');
    component.open(line);
    component.pay();
    http.expectOne('/api/v1/tenant/staff/s1/payments');
    expect(confirm).not.toHaveBeenCalled();
  });

  it('takes a new id when the amount changes, and reloads after a lost answer', () => {
    const { component, http } = setup();
    component.open(line);
    const send = (amount: number) => {
      component.amount = amount;
      component.pay();
      const req = http.expectOne('/api/v1/tenant/staff/s1/payments');
      req.flush({}, { status: 503, statusText: 'x' });
      http.expectOne((r) => r.url === '/api/v1/tenant/staff/pay').flush({ items: [line] });
      return req.request.body.request_id;
    };
    const first = send(100);
    expect(send(100)).toBe(first);
    expect(send(200)).not.toBe(first);
  });

  it('shows no rows of the old month while the new one loads', () => {
    const { component, http } = setup();
    component.setMonth('2026-11');
    expect(component.lines()).toEqual([]);
    http.expectOne((r) => r.url === '/api/v1/tenant/staff/pay');
  });
});
