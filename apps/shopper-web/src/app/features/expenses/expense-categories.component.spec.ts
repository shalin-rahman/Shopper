import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { AuthService } from '../../core/auth/auth.service';
import { ExpenseCategoriesComponent } from './expense-categories.component';

const BASE = '/api/v1/tenant/expenses/categories';

describe('ExpenseCategoriesComponent', () => {
  function open() {
    TestBed.configureTestingModule({
      imports: [ExpenseCategoriesComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [
        provideHttpClient(), provideHttpClientTesting(),
        { provide: AuthService, useValue: { role: () => 'admin' } },
      ],
    });
    const page = TestBed.createComponent(ExpenseCategoriesComponent).componentInstance;
    return { page, http: TestBed.inject(HttpTestingController) };
  }

  it('adds a category once when the button is pressed twice', () => {
    const { page, http } = open();
    page.nameEn = 'Rent';
    page.add();
    page.add();
    http.expectOne(BASE).flush({});
  });

  it('replaces a cleared Bangla name with the English one', () => {
    const { page, http } = open();
    page.change('c1', { name_en: 'Rent', name_bn: ' ' });
    expect(http.expectOne(`${BASE}/c1`).request.body).toEqual({ name_en: 'Rent', name_bn: 'Rent' });
  });
});
