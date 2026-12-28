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
});
