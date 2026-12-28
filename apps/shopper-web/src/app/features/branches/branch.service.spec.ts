import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';

import { BranchDto, BranchService } from './branch.service';

describe('BranchService', () => {
  let service: BranchService;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    service = TestBed.inject(BranchService);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('lists, creates, and updates branches on /api/v1/tenant/branches', () => {
    let listRes: BranchDto[] = [];
    service.list().subscribe((rows) => (listRes = rows));
    const listReq = http.expectOne('/api/v1/tenant/branches');
    expect(listReq.request.method).toBe('GET');
    listReq.flush([
      {
        id: 'b1',
        name: 'Main branch',
        code: 'MAIN',
        is_main: true,
        is_active: true,
        created_at: '2026-11-01T00:00:00Z',
      },
    ]);
    expect(listRes.length).toBe(1);

    let created: BranchDto | undefined;
    service.create({ name: 'Banani', code: 'BAN' }).subscribe((b) => (created = b));
    const createReq = http.expectOne('/api/v1/tenant/branches');
    expect(createReq.request.method).toBe('POST');
    expect(createReq.request.body).toEqual({ name: 'Banani', code: 'BAN' });
    createReq.flush({
      id: 'b2',
      name: 'Banani',
      code: 'BAN',
      is_main: false,
      is_active: true,
      created_at: '2026-11-02T00:00:00Z',
    });
    expect(created?.code).toBe('BAN');

    service.update('b2', { name: 'Banani Hub', is_active: false }).subscribe();
    const patchReq = http.expectOne('/api/v1/tenant/branches/b2');
    expect(patchReq.request.method).toBe('PATCH');
    expect(patchReq.request.body).toEqual({ name: 'Banani Hub', is_active: false });
    patchReq.flush({
      id: 'b2',
      name: 'Banani Hub',
      code: 'BAN',
      is_main: false,
      is_active: false,
      created_at: '2026-11-02T00:00:00Z',
    });
  });
});
