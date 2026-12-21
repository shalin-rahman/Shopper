import { ComponentFixture, TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { ApiHealthStatusComponent } from './api-health-status.component';
import en from '../../../assets/i18n/en.json';

describe('ApiHealthStatusComponent', () => {
  let fixture: ComponentFixture<ApiHealthStatusComponent>;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      imports: [
        ApiHealthStatusComponent,
        TranslocoTestingModule.forRoot({
          langs: { en },
          translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
        }),
      ],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    fixture = TestBed.createComponent(ApiHealthStatusComponent);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('displays healthy status and sub-services when /health responds ok', () => {
    fixture.detectChanges();
    http.expectOne('/api/health').flush({
      status: 'ok',
      services: { api: 'up', database: 'up', redis: 'up' },
    });
    fixture.detectChanges();

    const text = fixture.nativeElement.textContent;
    expect(text).toContain('Healthy');
    expect(text).toContain('database');
    expect(text).toContain('redis');
  });

  it('shows offline state when /health fails', () => {
    fixture.detectChanges();
    http.expectOne('/api/health').error(new ProgressEvent('error'));
    fixture.detectChanges();

    expect(fixture.nativeElement.textContent).toContain('Offline');
  });
});
