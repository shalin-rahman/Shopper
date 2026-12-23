import { Routes } from '@angular/router';

import { HomeComponent } from './features/home/home.component';
import { LoginPageComponent } from './features/login/login-page.component';
import { authGuard } from './core/auth/auth.guard';
import { moduleGuard, roleGuard } from './core/nav/module.guard';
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
  // Must stay above checkout/:id, or "result" is read as an invoice id.
  { path: 'checkout/result', loadComponent: () => import('./features/checkout/checkout-result.component').then((m) => m.CheckoutResultComponent) },
  // Customers open this from a signed pay link; they have no staff login.
  { path: 'checkout/:id', loadComponent: () => import('./features/checkout/checkout-page.component').then((m) => m.CheckoutPageComponent) },
  // Platform admin uses its own API key, not a staff login.
  { path: 'admin/tenants', loadComponent: () => import('./features/admin/admin-tenants.component').then((m) => m.AdminTenantsComponent) },
  {
    path: '',
    canActivateChild: [authGuard],
    children: [
      { path: '', component: HomeComponent },
      { path: 'products', loadComponent: () => import('./features/products/products-page.component').then((m) => m.ProductsPageComponent) },
      { path: 'products/catalog', loadComponent: () => import('./features/products/catalog-page.component').then((m) => m.CatalogPageComponent), canActivate: [roleGuard(['manager', 'admin'])] },
      { path: 'invoices', loadComponent: () => import('./features/invoices/invoices-page.component').then((m) => m.InvoicesPageComponent) },
      { path: 'inventory', loadComponent: () => import('./features/inventory/inventory-page.component').then((m) => m.InventoryPageComponent), canActivate: [moduleGuard('inventory')] },
      { path: 'payments', loadComponent: () => import('./features/payments/payments-page.component').then((m) => m.PaymentsPageComponent), canActivate: [roleGuard(['manager', 'admin'])] },
      { path: 'procurement', loadComponent: () => import('./features/procurement/procurement-page.component').then((m) => m.ProcurementPageComponent), canActivate: [moduleGuard('procurement')] },
      { path: 'suppliers', loadComponent: () => import('./features/suppliers/suppliers-page.component').then((m) => m.SuppliersPageComponent), canActivate: [moduleGuard('procurement')] },
      { path: 'expenses', loadComponent: () => import('./features/expenses/expenses-page.component').then((m) => m.ExpensesPageComponent), canActivate: [moduleGuard('expenses')] },
      { path: 'accounting', loadComponent: () => import('./features/accounting/accounting-page.component').then((m) => m.AccountingPageComponent), canActivate: [moduleGuard('accounting')] },
      {
        path: 'reports',
        loadComponent: () => import('./features/reports/reports-page.component').then((m) => m.ReportsPageComponent),
        canActivate: [roleGuard(['accountant', 'manager', 'admin'])],
      },
      { path: 'customers', loadComponent: () => import('./features/customers/customers-page.component').then((m) => m.CustomersPageComponent), canActivate: [moduleGuard('customers')] },
      { path: 'staff', loadComponent: () => import('./features/staff/staff-page.component').then((m) => m.StaffPageComponent) },
      { path: 'branches', loadComponent: () => import('./features/branches/branches-page.component').then((m) => m.BranchesPageComponent), canActivate: [roleGuard(['admin'])] },
      {
        path: 'settings',
        loadComponent: () => import('./features/settings/settings-page.component').then((m) => m.SettingsPageComponent),
        canActivate: [roleGuard(['manager', 'admin'])],
        canDeactivate: [unsavedChangesGuard],
      },
    ],
  },
];
