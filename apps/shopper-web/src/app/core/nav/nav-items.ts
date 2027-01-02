export type StaffRole = 'cashier' | 'accountant' | 'manager' | 'admin';

/** May change products, prices and stock, and cancel an issued invoice. */
export const MANAGER_ROLES: StaffRole[] = ['manager', 'admin'];
/** May see stock history, suppliers, purchase orders and the accounts. */
export const OFFICE_ROLES: StaffRole[] = ['accountant', ...MANAGER_ROLES];

export function isManager(role: string | null): boolean {
  return (MANAGER_ROLES as (string | null)[]).includes(role);
}

/** Modules a shop can switch off. `pos` has no web page; it is the mobile app. */
export const MODULE_KEYS = ['inventory', 'procurement', 'expenses', 'accounting', 'customers', 'pos'] as const;
export type ModuleKey = (typeof MODULE_KEYS)[number];

export function isModuleKey(key: string): key is ModuleKey {
  return (MODULE_KEYS as readonly string[]).includes(key);
}

export interface NavItem {
  path: string;
  label: string;
  /** Left out means every role. */
  roles?: StaffRole[];
  module?: ModuleKey;
  exact?: boolean;
}

// Roles follow the table in session S7 of the master plan. app.routes.ts guards the same pages.
export const NAV_ITEMS: NavItem[] = [
  { path: '/', label: 'nav.home', exact: true },
  { path: '/products', label: 'nav.products' },
  { path: '/invoices', label: 'nav.invoices' },
  { path: '/quotations', label: 'nav.quotations' },
  { path: '/orders', label: 'nav.orders' },
  { path: '/inventory', label: 'nav.inventory', roles: OFFICE_ROLES, module: 'inventory' },
  { path: '/serials', label: 'nav.serials', module: 'inventory' },
  { path: '/procurement', label: 'nav.procurement', roles: OFFICE_ROLES, module: 'procurement' },
  { path: '/suppliers', label: 'nav.suppliers', roles: OFFICE_ROLES, module: 'procurement' },
  { path: '/vat-deductions', label: 'nav.vatDeductions', roles: OFFICE_ROLES, module: 'procurement' },
  { path: '/shifts', label: 'nav.shifts' },
  { path: '/expenses', label: 'nav.expenses', module: 'expenses' },
  { path: '/payments', label: 'nav.payments', roles: MANAGER_ROLES },
  { path: '/accounting', label: 'nav.accounting', roles: OFFICE_ROLES, module: 'accounting' },
  { path: '/reports', label: 'nav.reports', roles: OFFICE_ROLES },
  { path: '/customers', label: 'nav.customers', module: 'customers' },
  { path: '/staff', label: 'nav.staff', roles: MANAGER_ROLES },
  { path: '/branches', label: 'nav.branches', roles: ['admin'] },
  { path: '/change-log', label: 'nav.changeLog', roles: ['admin'] },
  { path: '/import', label: 'nav.import', roles: MANAGER_ROLES },
  { path: '/settings', label: 'nav.settings', roles: MANAGER_ROLES },
];

export function visibleNav(role: string | null, moduleOn: (key: string) => boolean): NavItem[] {
  return NAV_ITEMS.filter(
    (item) =>
      (!item.roles || (role !== null && (item.roles as string[]).includes(role))) &&
      (!item.module || moduleOn(item.module)),
  );
}
