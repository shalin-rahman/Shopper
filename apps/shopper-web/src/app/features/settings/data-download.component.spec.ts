import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideTransloco } from '@ngneat/transloco';

import { ShopperTranslocoHttpLoader } from '../../core/i18n/transloco-loader';
import { DataDownloadComponent } from './data-download.component';

describe('DataDownloadComponent', () => {
  function create() {
    TestBed.configureTestingModule({
      imports: [DataDownloadComponent],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideTransloco({
          config: { availableLangs: ['en', 'bn'], defaultLang: 'en', prodMode: true },
          loader: ShopperTranslocoHttpLoader,
        }),
      ],
    });
    const fixture = TestBed.createComponent(DataDownloadComponent);
    fixture.detectChanges();
    const http = TestBed.inject(HttpTestingController);
    const click = () => {
      fixture.nativeElement.querySelector('button').click();
      fixture.detectChanges();
      return http.expectOne((r) => r.url.endsWith('/v1/tenant/settings/data-export'));
    };
    return { fixture, click };
  }

  it('saves the file under the name the server gave', () => {
    const { click } = create();
    spyOn(URL, 'createObjectURL').and.returnValue('blob:x');
    const names: string[] = [];
    spyOn(HTMLAnchorElement.prototype, 'click').and.callFake(function (this: HTMLAnchorElement) {
      names.push(this.download);
    });
    click().flush(new Blob(['zip']), { headers: { 'Content-Disposition': 'attachment; filename="shop-data-2027-01-02.zip"' } });
    expect(names).toEqual(['shop-data-2027-01-02.zip']);
  });

  it('says when another download is being made, and lets the admin try again', () => {
    const { fixture, click } = create();
    click().flush(new Blob(), { status: 409, statusText: 'Conflict' });
    fixture.detectChanges();
    expect(fixture.nativeElement.querySelector('[role="alert"]')).not.toBeNull();
    click();
    expect(fixture.nativeElement.querySelector('[role="alert"]')).toBeNull();
  });
});
