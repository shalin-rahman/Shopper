import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { SerialsInputComponent, splitSerials } from './serials-input.component';

describe('SerialsInputComponent', () => {
  function open(inputs: Record<string, unknown>) {
    TestBed.configureTestingModule({
      imports: [SerialsInputComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} }, translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    const fixture = TestBed.createComponent(SerialsInputComponent);
    for (const [name, value] of Object.entries(inputs)) fixture.componentRef.setInput(name, value);
    const sent: string[][] = [];
    fixture.componentInstance.valueChange.subscribe((value) => sent.push(value));
    fixture.detectChanges();
    return { fixture, sent, input: fixture.componentInstance, http: TestBed.inject(HttpTestingController) };
  }

  it('reads one number a line or between commas, as the API keeps them, each once', () => {
    expect(splitSerials('35 1234\n\nab-1, AB-1;x9\r\n')).toEqual(['351234', 'AB-1', 'X9']);
  });

  it('offers the numbers in stock and leaves out what is chosen', () => {
    const { fixture, sent, input, http } = open({ productId: 'p1', qty: 2, fromStock: true });
    const req = http.expectOne((r) => r.url === '/api/v1/tenant/serials');
    expect([req.request.params.get('product_id'), req.request.params.get('in_stock')]).toEqual(['p1', 'true']);
    req.flush({ items: [{ serial_no: 'A1' }, { serial_no: 'A2' }] });
    fixture.detectChanges();
    fixture.nativeElement.querySelector('.serial-choice').click();
    expect(sent).toEqual([['A1']]);
    expect(input.left()).toEqual(['A2']);
  });

  it('asks for nothing when the numbers are new, and takes a given list', () => {
    const { input, http } = open({ productId: 'p1', choices: ['B1', 'B2'], value: ['B1'] });
    http.expectNone((r) => r.url === '/api/v1/tenant/serials');
    expect(input.left()).toEqual(['B2']);
    expect(input.text).toBe('B1');
  });

  it('keeps what is being typed when the list comes back, and empties with the line', () => {
    const { fixture, input } = open({ value: [] });
    input.type('a1\n');
    fixture.componentRef.setInput('value', ['A1']);
    fixture.detectChanges();
    expect(input.text).toBe('a1\n');
    fixture.componentRef.setInput('value', []);
    fixture.detectChanges();
    expect(input.text).toBe('');
  });
});
