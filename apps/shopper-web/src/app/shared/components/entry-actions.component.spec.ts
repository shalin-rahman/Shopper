import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TranslocoTestingModule } from '@ngneat/transloco';

import { AuthService } from '../../core/auth/auth.service';
import { EntryActionsComponent, foldEdited } from './entry-actions.component';

describe('EntryActionsComponent', () => {
  function open(role: string) {
    TestBed.configureTestingModule({
      imports: [EntryActionsComponent, TranslocoTestingModule.forRoot({
        langs: { en: {} },
        translocoConfig: { availableLangs: ['en'], defaultLang: 'en' },
      })],
      providers: [provideHttpClient(), provideHttpClientTesting(), { provide: AuthService, useValue: { role: () => role } }],
    });
    const fixture = TestBed.createComponent(EntryActionsComponent);
    const part = fixture.componentInstance;
    part.row = { id: 'e1', amount: '500.00', payee: 'Karim' };
    part.url = '/x/e1';
    part.fields = [{ key: 'amount', label: 'a', type: 'number' }, { key: 'payee', label: 'p', type: 'text' }];
    fixture.detectChanges();
    return { part, http: TestBed.inject(HttpTestingController) };
  }

  it('lets a manager cancel but not edit, with a reason', () => {
    const { part, http } = open('manager');
    expect(part.mayVoid()).toBeTrue();
    expect(part.mayEdit()).toBeFalse();
    part.open('void');
    part.submit();
    http.expectNone('/x/e1/void');
    part.reason = 'typed twice';
    part.submit();
    const req = http.expectOne('/x/e1/void');
    expect(req.request.body.reason).toBe('typed twice');
    expect(req.request.body.request_id).toBeTruthy();
  });

  it('says so when a number is emptied, and sends nothing', () => {
    const { part, http } = open('admin');
    part.open('edit');
    part.values['amount'] = null;
    part.values['payee'] = 'Rahim';
    part.reason = 'wrong sum';
    part.submit();
    http.expectNone('/x/e1');
    expect(part.error()).toBeTruthy();
  });

  it('sends only what an admin changed', () => {
    const { part, http } = open('admin');
    part.open('edit');
    part.values['amount'] = 550;
    part.reason = 'wrong sum';
    part.submit();
    const req = http.expectOne('/x/e1');
    expect(req.request.method).toBe('PATCH');
    expect(req.request.body.amount).toBe(550);
    expect('payee' in req.request.body).toBeFalse();
  });

  it('sends typed serial numbers as a list, and nothing when they are left alone', () => {
    const { part, http } = open('admin');
    part.fields = [...part.fields, { key: 'serials', label: 's', type: 'serials' }];
    part.open('edit');
    part.reason = 'wrong number';
    part.values['payee'] = 'Rahim';
    part.submit();
    const first = http.expectOne('/x/e1');
    expect('serials' in first.request.body).toBeFalse();
    first.flush({}, { status: 503, statusText: 'x' });
    part.values['serials'] = 'a1\na2';
    part.submit();
    expect(http.expectOne('/x/e1').request.body.serials).toEqual(['A1', 'A2']);
  });

  it('keeps replaced entries under the one that replaced them', () => {
    const rows = [{ id: 'c', replaces_id: 'b' }, { id: 'b', replaces_id: 'a' }, { id: 'a', replaces_id: null }];
    const folded = foldEdited(rows);
    expect(folded.map((r) => r.id)).toEqual(['c']);
    expect(folded[0].earlier.map((r) => r.id)).toEqual(['b', 'a']);
  });

  it('takes a new id when the values change after a failure', () => {
    const { part, http } = open('admin');
    part.open('edit');
    part.reason = 'wrong sum';
    const send = (amount: number) => {
      part.values['amount'] = amount;
      part.submit();
      const req = http.expectOne('/x/e1');
      req.flush({}, { status: 503, statusText: 'x' });
      return req.request.body.request_id;
    };
    const first = send(550);
    expect(send(550)).toBe(first);
    expect(send(600)).not.toBe(first);
  });
});
