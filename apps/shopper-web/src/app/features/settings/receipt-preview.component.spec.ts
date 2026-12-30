import { TestBed } from '@angular/core/testing';
import { ReceiptPreviewComponent } from './receipt-preview.component';

function render(title: string, bin: string, lang: 'en' | 'bn', mushak = true): HTMLElement {
  const fixture = TestBed.configureTestingModule({ imports: [ReceiptPreviewComponent] }).createComponent(
    ReceiptPreviewComponent,
  );
  fixture.componentRef.setInput('title', title);
  fixture.componentRef.setInput('bin', bin);
  fixture.componentRef.setInput('lang', lang);
  fixture.componentRef.setInput('mushak', mushak);
  fixture.detectChanges();
  return fixture.nativeElement as HTMLElement;
}

describe('ReceiptPreviewComponent', () => {
  it('shows the shop name as the title', () => {
    const el = render('Acme Ltd', '', 'en');
    expect(el.querySelector('.receipt__title')?.textContent?.trim()).toBe('Acme Ltd');
  });

  it('shows dots when there is no name', () => {
    const el = render('', '', 'en');
    expect(el.querySelector('.receipt__title')?.textContent?.trim()).toBe('········');
  });

  it('shows the BIN line when a BIN is set', () => {
    const el = render('Acme Ltd', ' 123 ', 'en');
    expect(el.textContent).toContain('BIN: 123');
  });

  it('leaves out the BIN line when the BIN is blank', () => {
    const el = render('Acme Ltd', '   ', 'en');
    expect(el.textContent).not.toContain('BIN:');
  });

  it('leaves out the Mushak 6.3 title of a plain receipt', () => {
    expect(render('Acme Ltd', '123', 'en', false).textContent).not.toContain('6.3');
  });

  it('uses Bangla wording and lang for bn', () => {
    const el = render('একমি লিমিটেড', '123', 'bn');
    expect(el.querySelector('.receipt')?.getAttribute('lang')).toBe('bn');
    expect(el.textContent).toContain('বিআইএন: 123');
    expect(el.textContent).toContain('মূসক ৬.৩ - কর চালান');
  });
});
