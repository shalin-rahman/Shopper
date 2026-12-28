import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideTransloco } from '@ngneat/transloco';

import { ShopperTranslocoHttpLoader } from '../../core/i18n/transloco-loader';
import { StaffPageComponent } from './staff-page.component';

const ROW = { id: 's1', username: 'rina', full_name: 'Rina', role: 'cashier', is_active: true, branch_id: null };

describe('StaffPageComponent', () => {
  let http: HttpTestingController;
  let page: StaffPageComponent;

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [StaffPageComponent],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideTransloco({
          config: { availableLangs: ['en', 'bn'], defaultLang: 'en', prodMode: true },
          loader: ShopperTranslocoHttpLoader,
        }),
      ],
    });
    http = TestBed.inject(HttpTestingController);
    page = TestBed.createComponent(StaffPageComponent).componentInstance;
    page.openEdit(ROW);
  });

  const patch = () => http.expectOne('/api/v1/tenant/staff/s1');

  it('sends a password only when one is typed', () => {
    page.saveStaff();
    expect('password' in patch().request.body).toBeFalse();

    page.formPassword = 'password-second';
    page.saveStaff();
    expect(patch().request.body.password).toBe('password-second');
  });

  it('refuses a short new password without calling the API', () => {
    page.formPassword = 'short';
    page.saveStaff();
    http.expectNone('/api/v1/tenant/staff/s1');
    expect(page.notice()?.error).toBeTrue();
  });

  it('explains that the last admin must stay', () => {
    page.saveStaff();
    patch().flush({ detail: 'x' }, { status: 409, statusText: 'Conflict' });
    expect(page.notice()?.text).toBe('staff.lastAdmin');
  });

  it('forgets a typed password when another person is opened', () => {
    page.formPassword = 'password-second';
    page.openEdit({ ...ROW, id: 's2' });
    expect(page.formPassword).toBe('');
  });
});
