import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { provideTransloco } from '@ngneat/transloco';

import { ShopperTranslocoHttpLoader } from '../../core/i18n/transloco-loader';
import { ImportPageComponent, ImportReport } from './import-page.component';

const count = (added: number) => ({ new: added, skipped: 0 });
const report = (errors: ImportReport['errors'] = []): ImportReport => ({
  saved: false,
  products: count(2),
  customers: count(0),
  suppliers: count(0),
  errors,
});
const ERROR = { sheet: 'Products', row: 3, column: 'SKU', message: 'This is needed' };

describe('ImportPageComponent', () => {
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [ImportPageComponent],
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
  });

  function pick() {
    const page = TestBed.createComponent(ImportPageComponent).componentInstance;
    const file = new File(['x'], 'goods.xlsx');
    page.pick({ target: { files: [file], value: '' } } as unknown as Event);
    return page;
  }

  it('checks the file first and saves only when asked', () => {
    const page = pick();
    http.expectOne('/api/v1/tenant/import?dry_run=true').flush(report());
    expect(page.ready()).toBeTrue();
    page.save();
    http.expectOne('/api/v1/tenant/import?dry_run=false').flush({ ...report(), saved: true });
    expect(page.ready()).toBeFalse();
    expect(page.report()?.saved).toBeTrue();
  });

  it('cannot save a file with a wrong row', () => {
    const page = pick();
    http.expectOne('/api/v1/tenant/import?dry_run=true').flush(report([ERROR]));
    expect(page.ready()).toBeFalse();
    expect(page.shown()).toEqual([ERROR]);
  });

  it('shows the report that a refused save answers with', () => {
    const page = pick();
    http.expectOne('/api/v1/tenant/import?dry_run=true').flush(report());
    page.save();
    http
      .expectOne('/api/v1/tenant/import?dry_run=false')
      .flush({ detail: report([ERROR]) }, { status: 422, statusText: 'Unprocessable' });
    expect(page.report()?.errors).toEqual([ERROR]);
    expect(page.error()).toBeNull();
  });
});
