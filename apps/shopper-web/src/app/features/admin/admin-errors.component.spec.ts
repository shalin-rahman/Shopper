import { TestBed } from '@angular/core/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';
import { of, throwError } from 'rxjs';

import { AdminErrorsComponent } from './admin-errors.component';
import { AdminPlatformService } from './admin-platform.service';

describe('AdminErrorsComponent', () => {
  it('does not call a failed finish a failed load', () => {
    TestBed.configureTestingModule({
      imports: [AdminErrorsComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [{ provide: AdminPlatformService, useValue: {
        listErrors: () => of({ items: [], open: 0 }),
        finishError: () => throwError(() => new Error('x')),
      } }],
    });
    const fixture = TestBed.createComponent(AdminErrorsComponent);
    fixture.detectChanges();
    fixture.componentInstance.finish({ id: 'e1' } as never);
    fixture.detectChanges();
    expect(fixture.nativeElement.textContent).not.toContain('admin.errors.failed');
    expect(fixture.nativeElement.textContent).toContain('admin.errors.finishFailed');
  });
});
