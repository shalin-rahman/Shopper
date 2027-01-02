import { Routes } from '@angular/router';

import { HomeComponent } from './features/home/home.component';
import { LoginPageComponent } from './features/login/login-page.component';
import { authGuard } from './core/auth/auth.guard';
import { moduleGuard, roleGuard } from './core/nav/module.guard';
import { MANAGER_ROLES, OFFICE_ROLES } from './core/nav/nav-items';
import { unsavedChangesGuard } from './core/nav/unsaved-changes.guard';

export const routes: Routes = [
  { path: 'login', component: LoginPageComponent },
  {
    path: 'register',
    loadComponent: () => import('./features/onboarding/register-page.component').then((m) => m.RegisterPageComponent),
  },
  {
    path: 'marketplace',
    loadComponent: () => import('./features/marketplace/marketplace-page.component').then((m) => m.MarketplacePageComponent),
  },
  {
    path: 'shop',
    loadComponent: () => import('./features/shop/shop-page.component').then((m) => m.ShopPageComponent),
  },
  {
    path: 'privacy',
    data: { doc: 'privacy' },
    loadComponent: () => import('./features/legal/legal-page.component').then((m) => m.LegalPageComponent),
  },
  {
    path: 'terms',
    data: { doc: 'terms' },
    loadComponent: () => import('./features/legal/legal-page.component').then((m) => m.LegalPageComponent),
  },
  // Must stay above checkout/:id, or "result" is read as an invoice id.
  { path: 'checkout/result', loadComponent: () => import('./features/checkout/checkout-result.component').then((m) => m.CheckoutResultComponent) },
  // Customers open this from a signed pay link; they have no staff login.
  { path: 'checkout/:id', loadComponent: () => import('./features/checkout/checkout-page.component').then((m) => m.CheckoutPageComponent) },
  // Platform admin uses its own API key, not a staff login.
  { path: 'admin/tenants', loadComponent: () => import('./features/admin/admin-tenants.component').then((m) => m.AdminTenantsComponent) },
  { path: 'admin/reports', loadComponent: () => import('./features/admin/admin-reports.component').then((m) => m.AdminReportsComponent) },
  {
    path: '',
    canActivateChild: [authGuard],
    children: [
      { path: '', component: HomeComponent },
      { path: 'products', loadComponent: () => import('./features/products/products-page.component').then((m) => m.ProductsPageComponent) },
      { path: 'products/catalog', loadComponent: () => import('./features/products/catalog-page.component').then((m) => m.CatalogPageComponent), canActivate: [roleGuard(MANAGER_ROLES)] },
      { path: 'import', loadComponent: () => import('./features/settings/import-page.component').then((m) => m.ImportPageComponent), canActivate: [roleGuard(MANAGER_ROLES)] },
      { path: 'orders', loadComponent: () => import('./features/orders/orders-page.component').then((m) => m.OrdersPageComponent) },
      { path: 'invoices', loadComponent: () => import('./features/invoices/invoices-page.component').then((m) => m.InvoicesPageComponent) },
      { path: 'quotations', loadComponent: () => import('./features/quotations/quotations-page.component').then((m) => m.QuotationsPageComponent) },
      { path: 'inventory', loadComponent: () => import('./features/inventory/inventory-page.component').then((m) => m.InventoryPageComponent), canActivate: [roleGuard(OFFICE_ROLES), moduleGuard('inventory')] },
      { path: 'serials', loadComponent: () => import('./features/serials/serials-page.component').then((m) => m.SerialsPageComponent), canActivate: [moduleGuard('inventory')] },
      { path: 'inventory/count', loadComponent: () => import('./features/inventory/stock-count-page.component').then((m) => m.StockCountPageComponent), canActivate: [roleGuard(OFFICE_ROLES), moduleGuard('inventory')] },
      { path: 'payments', loadComponent: () => import('./features/payments/payments-page.component').then((m) => m.PaymentsPageComponent), canActivate: [roleGuard(MANAGER_ROLES)] },
      { path: 'procurement', loadComponent: () => import('./features/procurement/procurement-page.component').then((m) => m.ProcurementPageComponent), canActivate: [roleGuard(OFFICE_ROLES), moduleGuard('procurement')] },
      { path: 'suppliers', loadComponent: () => import('./features/suppliers/suppliers-page.component').then((m) => m.SuppliersPageComponent), canActivate: [roleGuard(OFFICE_ROLES), moduleGuard('procurement')] },
      { path: 'vat-deductions', loadComponent: () => import('./features/vat-deductions/vat-deductions-page.component').then((m) => m.VatDeductionsPageComponent), canActivate: [roleGuard(OFFICE_ROLES), moduleGuard('procurement')] },
      { path: 'expenses', loadComponent: () => import('./features/expenses/expenses-page.component').then((m) => m.ExpensesPageComponent), canActivate: [moduleGuard('expenses')] },
      { path: 'shifts', loadComponent: () => import('./features/shifts/shifts-page.component').then((m) => m.ShiftsPageComponent) },
      { path: 'accounting', loadComponent: () => import('./features/accounting/accounting-page.component').then((m) => m.AccountingPageComponent), canActivate: [roleGuard(OFFICE_ROLES), moduleGuard('accounting')] },
      {
        path: 'reports',
        loadComponent: () => import('./features/reports/reports-page.component').then((m) => m.ReportsPageComponent),
        canActivate: [roleGuard(OFFICE_ROLES)],
      },
      { path: 'customers', loadComponent: () => import('./features/customers/customers-page.component').then((m) => m.CustomersPageComponent), canActivate: [moduleGuard('customers')] },
      { path: 'staff', loadComponent: () => import('./features/staff/staff-page.component').then((m) => m.StaffPageComponent), canActivate: [roleGuard(MANAGER_ROLES)] },
      { path: 'branches', loadComponent: () => import('./features/branches/branches-page.component').then((m) => m.BranchesPageComponent), canActivate: [roleGuard(['admin'])] },
      {
        path: 'change-log',
        loadComponent: () => import('./features/settings/change-log.component').then((m) => m.ChangeLogComponent),
        canActivate: [roleGuard(['admin'])],
      },
      {
        path: 'settings',
        loadComponent: () => import('./features/settings/settings-page.component').then((m) => m.SettingsPageComponent),
        canActivate: [roleGuard(MANAGER_ROLES)],
        canDeactivate: [unsavedChangesGuard],
      },
    ],
  },
  { path: '**', redirectTo: '' },
];
