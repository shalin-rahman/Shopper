import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { provideHttpClientTesting } from '@angular/common/http/testing';
import { provideTransloco } from '@ngneat/transloco';
import { ActivatedRouteSnapshot, CanActivateFn, Router, RouterStateSnapshot, UrlTree, provideRouter } from '@angular/router';

import { AuthService } from '../auth/auth.service';
import { TenantSettingsDto } from '../tenant/tenant-settings.service';
import { TenantSettingsStore } from '../tenant/tenant-settings.store';
import { moduleGuard, roleGuard } from './module.guard';
import { routes } from '../../app.routes';
import { NAV_ITEMS, visibleNav } from './nav-items';

const allOn = () => true;
const paths = (role: string | null, moduleOn: (k: string) => boolean = allOn) =>
  visibleNav(role, moduleOn).map((i) => i.path);

describe('visibleNav', () => {
  it('hides payments and settings from a cashier', () => {
    const p = paths('cashier');
    expect(p).not.toContain('/payments');
    expect(p).not.toContain('/settings');
    expect(p).toContain('/products');
  });

  it('shows payments and settings to a manager and an admin', () => {
    for (const role of ['manager', 'admin']) {
      expect(paths(role)).toContain('/payments');
      expect(paths(role)).toContain('/settings');
    }
  });

  it('shows each role its own menu', () => {
    const shop = ['/', '/products', '/invoices', '/quotations', '/orders'];
    expect(paths('cashier')).toEqual([...shop, '/serials', '/shifts', '/expenses', '/customers']);
    expect(paths('accountant')).toEqual([
      ...shop, '/inventory', '/serials', '/procurement', '/suppliers', '/vat-deductions', '/shifts', '/expenses', '/accounting', '/reports', '/customers',
    ]);
    expect(paths('manager')).toEqual(NAV_ITEMS.map((i) => i.path).filter((p) => p !== '/branches' && p !== '/change-log'));
    expect(paths('admin')).toEqual(NAV_ITEMS.map((i) => i.path));
  });

  it('hides links whose module is off', () => {
    const p = paths('admin', (k) => k !== 'inventory');
    expect(p).not.toContain('/inventory');
    expect(p).toContain('/procurement');
  });

  it('hides both purchasing links when procurement is off', () => {
    const p = paths('admin', (k) => k !== 'procurement');
    expect(p).not.toContain('/procurement');
    expect(p).not.toContain('/suppliers');
    expect(p).not.toContain('/vat-deductions');
  });

  it('never shows the platform admin link', () => {
    expect(paths('admin').some((p) => p.startsWith('/admin'))).toBeFalse();
  });

  it('shows only links open to every role when the role is unknown', () => {
    const p = paths(null);
    expect(p).toContain('/');
    expect(p).not.toContain('/settings');
    expect(p).not.toContain('/branches');
  });

  it('shows branches only to an admin', () => {
    expect(paths('admin')).toContain('/branches');
    for (const role of ['cashier', 'accountant', 'manager']) {
      expect(paths(role)).not.toContain('/branches');
    }
  });
});

describe('moduleGuard and roleGuard', () => {
  let role: string | null;
  const route = {} as ActivatedRouteSnapshot;
  const state = { url: '/x' } as RouterStateSnapshot;

  beforeEach(() => {
    role = 'cashier';
    TestBed.configureTestingModule({
      providers: [
        provideRouter([]),
        provideHttpClient(),
        provideHttpClientTesting(),
        provideTransloco({ config: { availableLangs: ['en', 'bn'], defaultLang: 'en', prodMode: true } }),
        { provide: AuthService, useValue: { role: () => role } },
      ],
    });
  });

  function setModules(module_access: Record<string, unknown>): void {
    TestBed.inject(TenantSettingsStore).settings.set({ module_access } as TenantSettingsDto);
  }

  const run = (guard: ReturnType<typeof moduleGuard>) =>
    TestBed.runInInjectionContext(() => guard(route, state));
  const home = () => TestBed.inject(Router).serializeUrl(TestBed.inject(Router).createUrlTree(['/']));

  it('redirects home when the module is off', () => {
    setModules({ inventory: false });
    const result = run(moduleGuard('inventory'));
    expect(result instanceof UrlTree).toBeTrue();
    expect(TestBed.inject(Router).serializeUrl(result as UrlTree)).toBe(home());
  });

  it('allows the route when the key is missing or settings are not loaded', () => {
    setModules({});
    expect(run(moduleGuard('inventory'))).toBeTrue();
    TestBed.inject(TenantSettingsStore).clear();
    expect(run(moduleGuard('inventory'))).toBeTrue();
  });

  it('opens a page exactly for the roles that see it in the menu', () => {
    const pages = routes.find((r) => r.path === '')!.children!;
    for (role of ['cashier', 'accountant', 'manager', 'admin']) {
      for (const item of NAV_ITEMS) {
        const page = pages.find((r) => `/${r.path}` === item.path)!;
        const opens = ((page.canActivate ?? []) as CanActivateFn[]).every((guard) => run(guard) === true);
        expect(opens).withContext(`${role} ${item.path}`).toBe(paths(role).includes(item.path));
      }
    }
  });

  it('redirects a cashier away from a manager page and lets a manager in', () => {
    expect(run(roleGuard(['manager', 'admin'])) instanceof UrlTree).toBeTrue();
    role = 'manager';
    expect(run(roleGuard(['manager', 'admin']))).toBeTrue();
  });
});
