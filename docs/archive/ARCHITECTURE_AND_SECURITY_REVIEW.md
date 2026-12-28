# Shopper — Architecture, Security & QA Review (Historical; Superseded)

**Review note (2026-10-20):** This document's previous "hardened and verified" statements were unsupported and are withdrawn. Current requirements and evidence are in [ShopperRequirements.md](../ShopperRequirements.md) and [the platform tasks](../../.specify/specs/shopper-platform/tasks.md).

> **2026-11-13:** the tables below are from 2026-10-20 and kept as history. Current status is in [tasks.md](../../.specify/specs/shopper-platform/tasks.md) and open work in the [master plan](../superpowers/plans/2026-11-13-master-plan.md). Security findings from the 2026-11-13 review, all fixed by 2026-11-27 (not yet committed):
> - Foreign key checks bypassed RLS on 35 links, and `po_lines` had no `tenant_id`. Fixed: migration 032 makes every tenant foreign key include `tenant_id` (C1, C2). Integration tests show that one shop cannot point at another shop's rows.
> - Any cashier could transfer between accounts and record supplier payments, and three endpoints took untyped bodies and returned 500 on bad input. Fixed: those bodies are typed now, and transfers and supplier payments need accountant, manager or admin (A3).
> - SSLCommerz IPN and return URLs were built wrong. Fixed (A2). The URLs are listed in [DEPLOY.md](../DEPLOY.md) under "Payment & Webhook Configuration". A live sandbox payment is still to be done (X4).
> - The integration suite now runs against PostgreSQL, the POS end-to-end test included: 28 passed, 0 skipped on 2026-11-27 (A4, D1, D2).
> - **2026-12-09 (E1–G3):** Mobile client aligned with `/v1/tenant/auth/login` and `/v1/tenant/pos/sync` (`E1`–`E3`), OpenAPI path contract added (`E4`), web `/branches` admin management screen added (`F1`), migration `034_invoice_branch.sql` tracks `branch_id` on invoices and POS sales (`F2`), and CI updated for `dev2`, web unit tests, and Flutter (`G1`). Pending external full-suite run (`pytest`, `shopper_verify`, `ng test`, Playwright `e2e`, `flutter test && flutter analyze`, `export_openapi.py`); live gateway contracts (`X1`) and live DNS/sandbox checks (`X4`) remain blocked.

---

## 1. Current Evidence Summary

The worktree contains implementation across these areas, but repository code and tests do not establish production readiness. Current remediation adds safeguards for offline settlement, stock availability, public marketplace exposure, category tenancy, and callback verification.

| Area | Current status |
|------|:---|
| Tenant isolation | Partially implemented; PostgreSQL RLS and migration integration checks remain unverified here. |
| Tenant error handling | Unknown-host requests return an explicit 403 response; route-level tenant resolution still needs database-backed verification. |
| Payments | SSLCommerz IPNs use provider-verified order/transaction/amount/currency. bKash/Nagad initiation and callbacks fail closed pending approved API contracts; Rocket gateway is not implemented. |
| Inventory/POS | Offline sales validate aggregate stock under row locks; schema migration and live rollback behavior remain unverified without PostgreSQL. |
| Marketplace | Product-level opt-in and a constrained database function are implemented; live RLS behavior remains unverified. |
| Reporting | Inventory-turnover COGS uses FIFO stock-movement costs; other report calculations require domain-specific verification. |
| API tests | Latest run: 69 passed, 19 skipped. |

---

## 2. Security Hardening & Isolation

### 2.1 Multi-Tenant Safety
- Tenant context and RLS policies are present in the schema and application paths; complete table coverage and runtime enforcement have not been independently verified.
- The API establishes transaction-scoped tenant context; database-backed isolation tests remain a release gate.
- Dedicated database routing code exists, but production routing behavior is not certified by the current test evidence.

### 2.2 Tamper-Evident Auditing
- Migration `015_audit_chaining.sql` defines hash chaining. Deployment state, complete trigger coverage, and tamper resistance have not been verified against a live database.

### 2.3 Webhook Security
- SSLCommerz callback claims are not trusted alone: server-side validation must return matching order, transaction, amount, and currency before settlement.
- bKash and Nagad callbacks are rejected with an unavailable response until provider-authenticated verification is implemented from approved provider documentation.
- Payment-row locking and database-derived balances remain the idempotency/reconciliation controls; they do not substitute for provider verification.

---

## 3. Financial & Regulatory Compliance

### 3.1 Mushak 6.3 Invoicing
- **Bilingual Layouts**: Native Bengali and English support for legal tax invoices.
- **Line-Level VAT**: Precise VAT calculations per item with automated register population.

### 3.2 Inventory Valuation
- **WAC (Weighted Average Cost)**: Real-time cost updates on every inward stock transaction.
- **FIFO (First-In, First-Out)**: Automatic layer depletion for outward movements, ensuring accurate profit/loss reporting.

---

## 4. Verification & QA

- The API suite reported 69 passed and 19 skipped on 2026-10-20.
- The full Flutter test suite passes and `flutter analyze` reports no issues after fixing barcode mapping and declaring `mocktail` as a direct dev dependency.
- A local PostgreSQL service is running, but the configured application-role credentials fail authentication. Migration, RLS, marketplace, and settlement checks remain unverified until valid test database credentials are configured.

---
**Review Status:** **IN PROGRESS — NOT PRODUCTION CERTIFIED**
