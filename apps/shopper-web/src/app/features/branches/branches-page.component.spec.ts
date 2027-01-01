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

  it('edits a branch with its address, phone and manager', () => {
    const fixture = TestBed.createComponent(BranchesPageComponent);
    fixture.detectChanges();
    http.expectOne('/api/v1/tenant/branches').flush([MAIN, { ...OTHER, phone: '017' }]);
    const page = fixture.componentInstance;

    page.startEdit(page.branches()[1]);
    http.expectOne('/api/v1/tenant/staff').flush([
      { id: 's1', username: 'rahim', is_active: true },
      { id: 's2', username: 'gone', is_active: false },
    ]);
    expect(page.staff().map((s) => s.id)).toEqual(['s1']);
    expect(page.edit.phone).toBe('017');

    page.edit.address_en = ' 3 Ghat ';
    page.edit.manager_id = 's1';
    page.saveEdit(page.branches()[1]);

    const patch = http.expectOne('/api/v1/tenant/branches/b-other');
    expect(patch.request.body).toEqual({
      name: 'Mirpur', address_en: '3 Ghat', address_bn: '', phone: '017', manager_id: 's1',
    });
    patch.flush({ ...OTHER, address_en: '3 Ghat' });
    expect(page.editingId()).toBeNull();
  });

  it('keeps the row now being edited open when an earlier save answers', () => {
    const fixture = TestBed.createComponent(BranchesPageComponent);
    fixture.detectChanges();
    http.expectOne('/api/v1/tenant/branches').flush([MAIN, OTHER]);
    http.match(() => true).forEach((r) => r.flush([]));
    const page = fixture.componentInstance;
    page.startEdit(OTHER);
    page.saveEdit(OTHER);
    page.startEdit(MAIN);
    http.expectOne('/api/v1/tenant/branches/b-other').flush(OTHER);
    expect(page.editingId()).toBe(MAIN.id);
    http.match(() => true).forEach((r) => r.flush([]));
  });
});
