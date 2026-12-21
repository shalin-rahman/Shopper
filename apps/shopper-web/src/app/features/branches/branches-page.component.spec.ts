import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { provideTransloco } from '@ngneat/transloco';

import { BranchesPageComponent } from './branches-page.component';
import { BranchDto } from './branch.service';

const MAIN: BranchDto = {
  id: 'b-main',
  name: 'Main branch',
  code: 'MAIN',
  is_main: true,
  is_active: true,
  created_at: '2026-11-01T00:00:00Z',
};

const OTHER: BranchDto = {
  id: 'b-other',
  name: 'Mirpur',
  code: 'MIR',
  is_main: false,
  is_active: true,
  created_at: '2026-11-02T00:00:00Z',
};

describe('BranchesPageComponent', () => {
  let http: HttpTestingController;

  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [BranchesPageComponent],
      providers: [
        provideHttpClient(),
        provideHttpClientTesting(),
        provideTransloco({ config: { availableLangs: ['en', 'bn'], defaultLang: 'en', prodMode: true } }),
      ],
    }).compileComponents();
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('disables the active switch for the main branch and displays 409 detail in the row', () => {
    const fixture = TestBed.createComponent(BranchesPageComponent);
    fixture.detectChanges();

    http.expectOne('/api/v1/tenant/branches').flush([MAIN, OTHER]);
    fixture.detectChanges();

    const switches = fixture.nativeElement.querySelectorAll('input[role="switch"]') as NodeListOf<HTMLInputElement>;
    expect(switches.length).toBe(2);
    expect(switches[0].disabled).toBeTrue();
    expect(switches[1].disabled).toBeFalse();

    // Try deactivating OTHER -> server returns 409 detail
    switches[1].click();
    const patch = http.expectOne('/api/v1/tenant/branches/b-other');
    expect(patch.request.method).toBe('PATCH');
    expect(patch.request.body).toEqual({ is_active: false });
    patch.flush(
      { detail: "Move this branch's stock out before deactivating it" },
      { status: 409, statusText: 'Conflict' },
    );
    fixture.detectChanges();

    expect(switches[1].checked).toBeTrue();
    expect(fixture.nativeElement.textContent).toContain("Move this branch's stock out before deactivating it");
  });

  it('shows 409 detail on duplicate code create', () => {
    const fixture = TestBed.createComponent(BranchesPageComponent);
    fixture.detectChanges();
    http.expectOne('/api/v1/tenant/branches').flush([MAIN]);
    fixture.detectChanges();

    fixture.componentInstance.newName = 'Second';
    fixture.componentInstance.newCode = 'MAIN';
    fixture.componentInstance.create();

    const post = http.expectOne('/api/v1/tenant/branches');
    post.flush(
      { detail: 'A branch with this code already exists' },
      { status: 409, statusText: 'Conflict' },
    );
    fixture.detectChanges();

    expect(fixture.nativeElement.textContent).toContain('A branch with this code already exists');
  });
});
