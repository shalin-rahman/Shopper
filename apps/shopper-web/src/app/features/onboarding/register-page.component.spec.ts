import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideRouter } from '@angular/router';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { LEGAL_INFO } from '../legal/legal-info';
import { RegisterPageComponent } from './register-page.component';

describe('RegisterPageComponent', () => {
  it('starts with an empty tick box, and registers only once it is ticked', async () => {
    TestBed.configureTestingModule({
      imports: [RegisterPageComponent, TranslocoTestingModule.forRoot({ langs: { en: {} } })],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    });
    const fixture = TestBed.createComponent(RegisterPageComponent);
    const http = TestBed.inject(HttpTestingController);
    const page = fixture.componentInstance;
    Object.assign(page, { subdomain: 'karim', companyNameEn: 'Karim', companyNameBn: 'করিম', adminPassword: 'secret-pass' });
    fixture.detectChanges();
    await fixture.whenStable();
    const box: HTMLInputElement = fixture.nativeElement.querySelector('input[type=checkbox]');
    expect(box.checked).toBeFalse();

    page.submit();
    http.expectNone((r) => r.url.endsWith('/v1/register'));
    expect(page.error()).toContain('register.mustAgree');

    box.click();
    page.submit();
    const sent = http.expectOne((r) => r.url.endsWith('/v1/register')).request;
    expect(sent.body.terms_version).toBe(LEGAL_INFO.version);
    fixture.destroy();
  });
});
