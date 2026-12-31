import { TestBed } from '@angular/core/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';
import { ShopperDataGridComponent } from './shopper-data-grid.component';

describe('ShopperDataGridComponent', () => {
  function grid(loading: boolean): HTMLElement {
    TestBed.configureTestingModule({
      imports: [ShopperDataGridComponent, TranslocoTestingModule.forRoot({
        langs: { en: { common: { loading: 'Loading', noResults: 'Nothing' } } },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
        preloadLangs: true,
      })],
    });
    const fixture = TestBed.createComponent(ShopperDataGridComponent);
    fixture.componentRef.setInput('loading', loading);
    fixture.detectChanges();
    return fixture.nativeElement;
  }

  it('says it is loading, not that it is empty', () => {
    const text = grid(true).textContent;
    expect(text).toContain('Loading');
    expect(text).not.toContain('Nothing');
  });

  it('says an empty answer is empty', () => {
    const text = grid(false).textContent;
    expect(text).toContain('Nothing');
    expect(text).not.toContain('Loading');
  });
});
