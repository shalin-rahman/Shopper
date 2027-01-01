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

  it('keeps a shop that waits for approval on the page, and translates refusals', () => {
    TestBed.configureTestingModule({
      imports: [RegisterPageComponent, TranslocoTestingModule.forRoot({ langs: { en: {} } })],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    });
    const page = TestBed.createComponent(RegisterPageComponent).componentInstance;
    const http = TestBed.inject(HttpTestingController);
    Object.assign(page, { subdomain: 'karim', companyNameEn: 'Karim', companyNameBn: 'করিম', adminPassword: 'secret-pass', agreed: true });
    const answer = (body: object, status = 201) => {
      page.submit();
      http.expectOne((r) => r.url.endsWith('/v1/register')).flush(body, { status, statusText: 'x' });
    };

    answer({ detail: 'This name is reserved' }, 400);
    expect(page.error()).toContain('register.reservedName');
    answer({ detail: 'Too many new shops from this address. Try again later.' }, 429);
    expect(page.error()).toContain('register.tooMany');
    answer({ status: 'pending', subdomain: 'karim' });
    expect(page.pending()).toBeTrue();
    expect(page.createdSubdomain()).toBe('karim');
  });

  it('does not register again once a shop was made', () => {
    TestBed.configureTestingModule({
      imports: [RegisterPageComponent, TranslocoTestingModule.forRoot({ langs: { en: {} } })],
      providers: [provideHttpClient(), provideHttpClientTesting(), provideRouter([])],
    });
    const fixture = TestBed.createComponent(RegisterPageComponent);
    const page = fixture.componentInstance;
    const http = TestBed.inject(HttpTestingController);
    Object.assign(page, { subdomain: 'karim', companyNameEn: 'Karim', companyNameBn: 'করিম', adminPassword: 'secret-pass', agreed: true });
    page.submit();
    http.expectOne((r) => r.url.endsWith('/v1/register')).flush({ status: 'pending', subdomain: 'karim' });
    fixture.detectChanges();
    page.submit();
    http.expectNone((r) => r.url.endsWith('/v1/register'));
    expect(fixture.nativeElement.querySelector('form')).toBeNull();
  });
});
