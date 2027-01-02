# Shopper Platform — Authoritative Business and Functional Specification

- Status: repository-aware draft specification
- Last reviewed: 2026-10-20

Sections 1 to 11 are the current specification. Appendices A to C keep the original brief, the original technical specification and the research report as background; where they differ (for example one database per shop), sections 1 to 11 apply.

This document is the primary source of truth for intended business behavior in this repository. It is intentionally aligned to repository evidence and separates intended behavior from current implementation status.

## 1. Mission and scope

The Shopper platform is a multi-tenant ERP and POS system for Bangladeshi businesses. The product supports product, sales, purchase, inventory, customer and supplier management, financial reconciliation, billing, reporting, and public storefront capabilities. It is designed for a SaaS provider hosting multiple business profiles under one platform while preserving tenant separation and localized compliance.

The platform is intended to support English and Bengali interfaces, Bangladesh-specific VAT and reporting requirements, and integration with local payment methods and marketplaces.

## 2. Repository evidence and decision log

This specification resolves contradictions between multiple planning documents and the current codebase.

**Evidence reviewed:**

- apps/api/main.py: defines global platform-level and tenant-scoped routes, health checks, and request-level tenant context.
- apps/api/core/tenant_context.py: resolves tenant subdomain and injects TenantCtxDep for per-tenant access.
- apps/api/routers/pos.py: implements POS sync and offline order punch processing.
- docs/archive/AI_PROJECT_STATUS.md: states the project is “in progress” and names remaining work.
- docs/archive/TODO.md: lists high-priority gaps and document contradictions.
- README.md: previously claimed production-ready status, which is not supported by the current repository evidence.

**Business decision taken:**

- The authoritative architecture is hybrid multi-tenancy: a platform layer plus tenant subdomains, optional dedicated database routing, and shared RLS-based protection. This matches the implemented code more closely than the older single-silo wording of some docs.
- The project remains a work in progress and should not be treated as production-ready based on the current repository evidence.

## 3. Business context

### 3.1 Actors

- Platform service provider / super admin: manages tenant provisioning, platform settings, and billing.
- Tenant admin / business owner: manages profile configuration, users, settings, and core operations.
- Staff / cashier: handles sales, payments, dues, returns and daily operations. Changing stock, products or prices needs a manager.
- Accountant / financial user: reconciles payments, VAT, and ledger activity.
- Customer / supplier: external parties appearing in sales, purchases, and payment events.

### 3.2 Business model

- The platform hosts multiple independent business profiles.
- Business profiles are monetized by subscription, transaction fees, or both.
- Each tenant can operate under its own subdomain, branding, payment configuration, and reporting settings.

### 3.3 Key domain concepts

- Tenant: a business profile or client organization within the SaaS platform.
- Product: sellable item with SKU, pricing, localization metadata, and stock information.
- Customer and supplier: financial counterparties for transactions.
- Invoice: issued document for sale or purchase activity.
- Stock movement: stock-in and stock-out events affecting valuation and inventory health.
- Payment: local or gateway payment event attached to an invoice or purchase.
- Audit record: tamper-evident system event supporting traceability.

## 4. Functional requirements

### REQ-BR-001: Tenant model and routing

- The platform shall support multiple business profiles, each associated with a tenant identity and a tenant-specific subdomain.
- Tenant resolution shall be based on the request host or an explicit tenant header when present.
- Unknown or inactive tenants must be rejected with an explicit error response.
- Platform-level endpoints shall remain accessible without tenant context when explicitly allowed.

**Acceptance criteria:**

- A request with a valid tenant subdomain resolves to a tenant record and scope is applied for the request.
- A request for an unknown tenant is rejected with 400/403/404 semantics and no silent cross-tenant access.
- The platform allows non-tenant global endpoints without leaking tenant data.

**Repository evidence:**

- apps/api/main.py tenant_context middleware
- apps/api/core/tenant_context.py resolve_tenant_ctx

**Implementation status:** IMPLEMENTED_UNVERIFIED

### REQ-BR-002: Tenant isolation and access control

- Tenant data shall be isolated so that one tenant cannot access another tenant’s records.
- Access control shall enforce tenant-specific scoping through transaction-local settings or equivalent isolation controls.
- Dedicated database routing and shared-RLS strategies are both acceptable implementation paths as long as the observable behavior enforces isolation.

**Acceptance criteria:**

- Records from Tenant A are not returned in queries for Tenant B.
- Tenant-scoped transaction context is set before data access.
- Invalidation or routing errors fail closed.

**Repository evidence:**

- apps/api/core/tenant_context.py uses transaction-local set_config('app.tenant_id', ...) and dedicated database configuration; missing pool state fails closed.
- apps/api/core/dependencies.py now checks the JWT tenant claim against the resolved request tenant and restricts the no-token development bypass to testing mode.
- database/init/01_schema_rls.sql explicitly prevents shopper_app from being superuser or bypassing RLS; tenant-owned tables have tenant policies.
- apps/api/tests/integration/test_rls_isolation.py covers product isolation and invoice-settlement visibility under shopper_app.

**Implementation status:** IMPLEMENTED_VERIFIED (RLS and tenant-key tests on PostgreSQL)

### REQ-BR-003: Product catalog management

- The system shall allow a tenant to create, read, update, deactivate, and search products.
- Each product shall have a unique or tenant-scoped product code/SKU, pricing fields, and stock state.
- Product metadata shall support bilingual names and descriptions where required.
- Product stock quantity must exist in the deployed schema, remain non-negative, and not be changed by a sale beyond available quantity.
- Product category references must belong to the same tenant.

**Acceptance criteria:**

- A tenant can create a product with a valid SKU and stock quantity.
- Product search returns only tenant-owned records.
- Deactivated products are excluded from active sales flows.
- Checked-in initialization and migrations support every product field used by API routes.
- Cross-tenant category references are rejected by database constraints.

**Repository evidence:**

- apps/api/routers/products.py and product schemas enforce non-negative pricing/stock values and record initial/manual stock movements.
- apps/api/routers/pos.py returns active products for POS sync.

**Implementation status:** IMPLEMENTED_VERIFIED

### REQ-BR-004: Sales and invoice lifecycle

- The system shall create invoices, attach line items, compute subtotal, discount, VAT, and total values, and maintain invoice status.
- Sales workflows shall support customer information, payment tracking, balance due, and settlement.
- The system shall allow multiple installment or partial payments against a single invoice where applicable.
- A finalized offline sale may be unpaid, partially paid, or fully paid; only the amount actually collected is a settlement.

**Acceptance criteria:**

- Invoice totals reconcile to line-item sums and taxes.
- A partially paid invoice shows remaining balance due.
- An unpaid finalized sale is distinguishable from a draft invoice and retains its full balance due.
- An omitted offline `amount_paid` is treated as zero; an explicit amount is recorded exactly and cannot exceed the invoice total.
- VAT and payment calculations are auditable.

**Repository evidence:**

- apps/api/routers/invoices.py and apps/api/services/invoice_lines.py calculate line totals, VAT, discounts, and balance due; invoice lines and inline customer creation are persisted atomically.
- Draft invoice creation does not change stock; finalized offline POS sales release stock and create VAT register entries.
- Sales returns use original invoice-line pricing, persist returned quantities, and cap returns at the remaining sold quantity.
- VAT is worked out after the bill discount: the discount is shared over the lines by value before VAT, and each line keeps its share (`invoice_lines.discount_share`). Saved invoices and their returns keep the VAT they charged.
- VAT register reporting and Mushak export include invoice discounts.

**Implementation status:** IMPLEMENTED_VERIFIED

### REQ-BR-005: Inventory control and stock movement

- The system shall manage stock receipts, stock releases, and inventory adjustments.
- Stock movements shall update ledger or stock records and support valuation methods such as WAC/FIFO where implemented.
- Outbound sales should reduce stock and preserve audit evidence.

**Acceptance criteria:**

- A stock-in event increases inventory quantity and traces to source records.
- A stock-out event decreases inventory quantity and updates relevant valuation tables.
- POS sync rejects a sale when aggregate demand for any product exceeds its available stock at sync time.
- Rejections or failed transaction steps are rolled back.

**Repository evidence:**

- apps/api/routers/pos.py writes invoice lines and stock movements, updates product quantities, and records VAT sales rows in one per-order transaction.
- apps/api/routers/invoice_returns.py records sales-return stock-in movements and credit-note line details.
- apps/api/routers/inventory.py records tenant-scoped receipts, adjustments, and transfers while updating on-hand quantities.
- database/migrations/013_inventory_valuation.sql applies WAC/FIFO valuation when stock movements are inserted.

**Implementation status:** IMPLEMENTED_VERIFIED

**Known limitation:**

- Product stock is currently tenant-wide. A branch transfer records an outbound movement and reduces that quantity, but destination-location balances are not modeled yet.

### REQ-BR-006: Offline POS sync and offline punch

- The system shall support mobile or offline sales capture and later synchronization to the tenant data store.
- Offline-punched orders shall be validated before insertion and shall include customer, item, quantity, pricing, and VAT data.
- Offline tender values must match the server contract: cash, bKash, Nagad, Rocket, card/bank as applicable, or credit.
- Credit orders must have zero collected amount; no settlement row is created for a zero collection.
- Failed synchronizations must be reportable with per-order error information rather than silent success.

**Acceptance criteria:**

- A valid offline order is saved as a sale and stock movement.
- The invoice balance and settlement ledger reflect the actual collected amount; omitted amount means unpaid.
- Each selectable mobile tender value is accepted by the API, or is not offered by the client.
- Invalid item or pricing payloads are rejected with a clear error.
- The API returns accurate counts of successful versus failed local ids.

**Repository evidence:**

- apps/api/routers/pos.py defines `/v1/tenant/pos/sync` and `/v1/tenant/pos/offline-punch`.
- Offline order and line payloads are validated with Pydantic models; invalid entries receive per-order errors.
- Successfully synced local order IDs are persisted as idempotency keys; each order uses a savepoint so a failed order rolls back without blocking later orders.

**Implementation status:** PARTIALLY_IMPLEMENTED (replay and sync are tested on PostgreSQL; the check on a real phone, X7, has not run)

**Verification note:**

- Unit tests cover payload validation, replay handling, stock-write rollback, and invoice arithmetic. Run the database-backed integration suite before treating this requirement as complete.

### REQ-BR-007: Payments and gateways

- The platform shall support local payment methods and third-party gateways relevant to Bangladesh, including bKash, Nagad, Rocket, and SSLCommerz.
- Payment callbacks must be verified and idempotent to prevent duplicate processing.
- Payment status must reconcile with invoice balance and inventory release.
- A gateway callback must be verified against provider-authenticated transaction details for the matching order, amount, currency, and terminal status.
- When approved provider verification details are unavailable, the gateway callback must fail closed and must not settle the invoice.

**Acceptance criteria:**

- A valid payment callback is accepted once only.
- Unverified or mismatched callbacks cannot mark a payment complete.
- Duplicate callbacks are rejected or ignored without double-charging or double-posting.
- Invoice state and ledger state remain consistent.

**Repository evidence:**

- apps/api/routers/payments.py and apps/api/routers/storefront.py reserve against pending and completed installments before creating gateway sessions.
- apps/api/services/payment_settlement.py centralizes invoice balance reservation; migration 025 derives invoice status and balances from completed gateway and POS settlement records.
- apps/api/routers/pos.py writes finalized offline sales to the settlement ledger; legacy payloads without paymentMethod are treated as cash.
- Successful callbacks validate their amount, lock the payment row, and rely on database status for idempotency and the balance trigger for invoice reconciliation.
- bKash/Nagad verification must fail closed until approved provider contracts and credentials are configured; callback claims alone are not proof of payment.
- Rocket is declared in the payment enum but has no gateway implementation and currently returns HTTP 501.

**Implementation status:** PARTIALLY_IMPLEMENTED (provider contracts for Rocket, X1, and a live gateway payment, X4, are pending)

### REQ-BR-008: Reporting and compliance

- The platform shall generate tenant-specific financial and operational reports, including inventory valuation, stock age, sales, and purchase analytics.
- Bangladesh-specific reporting such as Mushak forms shall be supported for taxable transactions.
- Reporting output shall support digital export and branding appropriate to the tenant.

**Acceptance criteria:**

- Reports reflect tenant-owned records only.
- Tax and invoice data match underlying transaction records.
- Inventory turnover COGS is calculated from recorded inventory cost, not invoice selling price.
- Output formats support PDF and spreadsheet export where implemented.

**Repository evidence:**

- database/migrations include VAT and invoice-related schemas.
- apps/api/routers/reports.py exists.

**Implementation status:** PARTIALLY_IMPLEMENTED (reports are tested; the VAT consultant review, V3, is pending)

### REQ-BR-009: Public storefront and marketplace

- The system shall support a public storefront or marketplace showing products from participating businesses.
- Each tenant may have a public-facing storefront with a tenant-specific path or domain.
- Public storefront behavior shall preserve tenant branding and theme selection.
- Marketplace products are public only when a tenant explicitly opts each product into marketplace listing.

**Acceptance criteria:**

- Public marketplace search returns only approved public items.
- Marketplace search executes through an explicitly authorized, constrained public-data path that does not grant general tenant-data access to the application role.
- Storefronts are scoped to a tenant and cannot mix another tenant’s products.

**Repository evidence:**

- apps/api/routers/storefront.py and marketplace.py exist.
- Requirements docs call for themes and global aggregation.

**Implementation status:** IMPLEMENTED_VERIFIED

### REQ-BR-010: Admin and platform controls

- A super admin shall manage tenant lifecycle, platform configuration, billing, and platform-wide settings.
- Tenant lifecycle states shall include at least active, suspended, and inactive.
- The platform shall support onboarding, admin review, and rollback or suspension actions.

**Acceptance criteria:**

- Only platform-level users can manage global tenant records.
- Suspended tenants cannot process new live transactions.
- Audit evidence exists for all admin state changes.

**Repository evidence:**

- apps/api/routers/admin.py and registration flow exist.
- apps/api/main.py allows /v1/admin and platform routes.

**Implementation status:** IMPLEMENTED_VERIFIED

## 5. Security, privacy, and compliance requirements

### REQ-NFR-001: Security by default

- The platform shall fail closed when tenant identification fails.
- Authorization checks shall be enforced before access to tenant-scoped operations.
- Secrets and payment credentials shall be protected from exposure in normal API responses.

**Repository evidence:**

- docs/archive/TODO.md flags redaction of payment credentials and config hardening as required.
- README and planning docs mention secret extraction and security hardening.

**Implementation status:** PARTIALLY_IMPLEMENTED (live host checks, X4, are pending)

### REQ-NFR-002: Auditability

- Sensitive business changes shall generate audit evidence and preserve traceability.
- Audit records shall be immutable or tamper-evident where implemented.

**Repository evidence:**

- database/migrations and architecture docs mention SHA-256 chaining for audit logs.

**Implementation status:** IMPLEMENTED_VERIFIED

### REQ-NFR-003: Localization and data quality

- The system shall support English and Bengali for user interfaces, data labels, and reports when required.
- Numeric and date formatting shall be locale-aware.

**Implementation status:** PARTIALLY_IMPLEMENTED (web, till, receipts and reports have English and Bangla text, and tests compare the web key lists; a check of both languages on a real phone, X7, is pending)

### REQ-NFR-004: Operational quality

- The platform shall provide structured logging, health endpoints, and clear error semantics.
- The API shall support safe retries, partial failure handling, and explicit status reporting.

**Repository evidence:**

- apps/api/main.py defines /health and structured logging filter.
- Repeated requests are tested on PostgreSQL (V45, `test_invoice_money.py`).

**Implementation status:** PARTIALLY_IMPLEMENTED (live host checks, X4, are pending)

## 6. Required cross-cutting architecture

The intended architecture is:

- API and domain logic: FastAPI application with modular routers and services.
- Tenant routing: request host plus tenant-context dependency injection.
- Data persistence: PostgreSQL with tenant-scoped access and optional dedicated database operations.
- Background and async concerns: Redis-backed idempotency, queue-like patterns, or callback handling.
- Web and mobile clients: Angular web dashboard and Flutter mobile POS/client apps.

The current repository structure reflects this architecture but not all layers are fully aligned. The architecture is acceptable as a target, but not all requirements are complete or validated.

## 7. Verification matrix

This section aligns business requirements with verification methods and current evidence.

- REQ-BR-001: backend route testing, request-level tenant verification, integration tests.
- REQ-BR-002: tenant isolation tests, DB-level security assertions, negative authorization tests.
- REQ-BR-003: product CRUD tests and access-scope tests.
- REQ-BR-004: invoice math and partial payment tests.
- REQ-BR-005: stock movement and rollback tests.
- REQ-BR-006: offline POS validation tests using valid and invalid payloads.
- REQ-BR-007: payment callback idempotency tests and duplicate IPN checks.
- REQ-BR-008: reporting and VAT tests against generated totals.
- REQ-BR-009: public storefront tenant scoping checks.
- REQ-BR-010: admin authorization and tenant lifecycle tests.

**Minimum test set required before release:**

- product tenant isolation tests
- invoice VAT and payment reconciliation tests
- offline-punch validation tests
- payment callback replay protection tests
- admin authorization tests
- data retention and audit tests

## 8. Known conflicts and unresolved items

The conflicts first listed here are settled. What is open waits for someone outside the repository, and is tracked in the plan (`docs/superpowers/plans/2026-11-13-master-plan.md`):

- Rocket's provider contract (X1) and live gateway payments (X4).
- A VAT consultant's review of the VAT figures and the Mushak forms (V3).
- Checks on a real phone (X7), then the pilot shop (V6).

## 9. Implementation status summary

Current repository status by major capability:

- Tenant routing and request-scoped context: IMPLEMENTED_UNVERIFIED
- Product and stock management: IMPLEMENTED_VERIFIED
- Sales and invoice processing: IMPLEMENTED_VERIFIED
- Offline POS sync: PARTIALLY_IMPLEMENTED (device checks, X7)
- Payment gateway processing: PARTIALLY_IMPLEMENTED (X1, X4)
- Public storefront and marketplace: IMPLEMENTED_VERIFIED
- Admin controls: IMPLEMENTED_VERIFIED
- Reporting and compliance: PARTIALLY_IMPLEMENTED (VAT consultant, V3)
- Security and audit hardening: PARTIALLY_IMPLEMENTED (live host checks, X4)
- Web and mobile client alignment: PARTIALLY_IMPLEMENTED (device checks, X7)

This document intentionally avoids labeling the platform as production-ready until the checks named above are complete.

## 10. Release decision

The current evidence supports using this repository as a development codebase with defined target business behavior, not as a verified production release. The platform may proceed toward release only after the implementation status gaps are resolved and the required verification matrix is executed.
en language.

## 11. Approved implementation decisions (2026-10-20)

- Offline POS settlement: `amount_paid` is the amount actually collected and must not exceed the invoice total. The till takes the money received, shows the change, and sends only the part that pays the sale. If it is omitted, treat the sale as unpaid. A zero collection creates no settlement ledger row. The selected POS tender is retained on the invoice; credit tender is valid only with a zero collection. A finalized unpaid sale is an issued invoice, not a draft.
- Web counter sale: an invoice takes many lines, added by search or scanner, by unit or pack, with one discount in taka or percent. A new customer can be added there by name and phone without losing the lines; a customer code left out is given by the server as the next `C` number. It is saved as a draft or issued and paid at once; if issuing fails, the draft stays. A blank invoice number is given by the server as `INV-<yyMMdd>-<running number>` for each shop.
- Invoice payments at the counter: staff may take full or part payment on an issued invoice by cash, bKash, Nagad, Rocket, bank or card. A payment never exceeds the balance; draft and cancelled invoices take none. A cashier or accountant lists, opens and takes payments only for invoices of their own branch.
- Customer dues: staff always choose the invoice when collecting a due; there is no automatic oldest-first. A till sale without a customer is linked to the customer who pays. An older collection made without an invoice may be applied to one by an accountant, manager or admin, up to what is left of it.
- Refunds after a return: an invoice shows what the shop owes back (`refund_due`). It may be refunded with the return or later, never above that amount. Cashiers may take returns and refund them at their own branch.
- Repeated money requests: every counter payment, collection and refund carries a request id. Sending it again returns the first result and records nothing new.
- Shifts and day-end: each staff member has at most one open shift. Expected cash is the opening cash plus cash taken, less cash refunds, cash expenses, goods bought with cash, cash paid to suppliers and money sent to the bank. Closing posts any difference. A cashier without an open shift can still sell. A sale that arrives after closing is kept and the shift is marked as changed, with the closing figures beside the new ones.
- Implementation status of these four rules (2026-12-23): built in the API (migration 043, tested on PostgreSQL) and on the web invoices and customers pages. The buyer's name and phone on a till sale are shown to staff only, never on the public payment link.
- Roles (2026-12-23): changing products, prices or stock, importing the shared catalog, listing staff and cancelling an issued invoice need a manager. Stock history, suppliers, purchase orders and accounts need an accountant or a manager. The buying price is hidden from cashiers. The API, the web and the mobile app all follow this; the API refuses anything else with 403.
- Sales totals (2026-12-23): sales are counted before returns, and returns are shown beside them. Drafts and cancelled invoices are left out. A late till sale and its payment count on the day of the sale; an old collection counts on the day it was taken. "Still due" is what is owed now on the sales of the chosen days. Stock value is what the stock held now cost.
- Till discount, customer and price limits (2026-12-26): the till takes one discount per bill, in taka or percent. A customer is picked or added by name and phone; any sale with a due needs one. Above the shop's cashier discount limit (default 5%) a manager signs in, which needs a connection. The server keeps every till sale and marks one with a price below the list or a discount above the limit for a manager to review.
- Shop day check (2026-12-24): one automated run on PostgreSQL covers stock in, damage, a branch transfer, cash and credit till sales, a late sale with a repeated number, a due collected in parts, returns with refunds, a cancelled invoice and a disabled cashier. Afterwards every balance, the stock of each branch, the VAT register and the sales totals must equal amounts worked out by hand. Selling offline on a real phone has not been checked yet.
- Repeated stock changes and returns (2026-12-24): receiving, adjusting and transferring stock, and returns, may carry a request id. Sending it again returns the first result and records nothing new; using it for something else is refused. The web and mobile apps send one. Stock changes already waiting on a phone from an older version are sent without it, so they can still count twice.
- Repeated new invoices (2027-01-01, V45, migration 084): a new invoice may carry a request id. Sending it again returns the first draft and makes no second one; using it for a different sale is refused. The web app sends one.
- Edited stock changes (2027-01-01, V49, migration 085): editing only the note of a write-off leaves the stock's cost layers, batches and expiry dates as they were. A changed paid stock-in is paid from the same account as before, even one since switched off, and an unchanged cost keeps the money paid, to the paisa.
- Movement dates and batches (2027-01-02, migration 086): stock movements from a sale carry the sale's time (till sync, drafts, corrections; rows saved earlier keep their old time), and a changed write-off quantity goes back to the batches it came from (write-offs saved before 086 still come back without one). The sales report says that Sold leaves out cancelled invoices while net sales and profit follow the books.
- Warranty on a sale (2027-01-02, V55, migration 087): a sale line keeps the product's warranty months of that day, and the invoice, receipt and till show the length and the last day. A later change of the product does not change sold lines; lines sold before have none.
- Held sales on the till (2027-01-02, V56): a cashier may set a cart aside with its customer, discount and a note, and bring it back. Kept on the phone only, per shop, branch and user; takes no stock; prices are read again on return and a change is told. Logging out deletes them.
- Repeated money entries (2026-12-24): an expense, a supplier payment, a return to a supplier and an account transfer may carry a request id too, with the same rule. A changed payment number or reference makes it another payment; a changed description or reason does not. The web sends one.
- Ledger for sales (2026-12-24): each sales event is one balanced entry. Income is the total less VAT. Cash goes to `1000`, bank to `1001`, bKash, Nagad and Rocket to `1002`, cards and SSLCommerz to `1003`. Money taken at another branch stays in that branch's drawer, the due is cleared at the invoice's branch, and `1900` records what one branch owes the other. An online payment without an invoice, or on a cancelled one, is a customer advance (`2300`). Online payments are in BDT only. Built in the API (migration 049); released only together with purchases and opening balances (migrations 050, 051).
- Ledger for purchases, stock and expenses (2026-12-24, migration 050): each is one balanced entry too. An expense says what it was paid from, and its date. Stock received without a purchase order says who paid: the owner, the shop's cash, bank or mobile wallet, or a supplier on credit; credit adds to what the shop owes that supplier. Damage, expiry and gifts go to stock losses (`5002`); opening stock is the owner's capital (`3000`). A supplier payment above what is owed is refused unless marked as an advance. Transfers move money only between cash, bank, wallet, card and capital.
- Opening balances (D9, 2026-12-24, migration 051): a shop from before the ledger gets one opening entry for its stock, customer dues, supplier dues and customer advances, against the owner's capital. The owner enters cash, bank and mobile wallet for the whole shop, as they were at the end of a chosen day; only the difference from the books is posted, so entering them again corrects them.
- Tax numbers (2026-12-24): customers and suppliers may have a BIN (13 digits), NID (10, 13 or 17) and TIN (12); Bangla digits are accepted. An issued invoice keeps the buyer's name, address and number as they were at issue. An invoice of 200,000 or more is not issued without a number. A till sale of that size is accepted, listed as "buyer number missing", and filled in on the web by an accountant or above. A number already stored can be corrected only by a manager; the VAT register and the credit notes of the sale follow, and the old number is not kept until the change log exists (U12). The numbers are never shown on the public payment link.
- Android app for shops (D12, 2026-12-24): one APK signed with the owner's own key. A release build stops without that key. The application id and the key never change, because a phone would otherwise have to uninstall the app and lose unsynced sales. The build is ready; the owner made the key on 2026-12-30 (V7).
- Sales on the phone (decided 2026-12-24, D26; built 2026-12-29, V14, migration 074; phone check not run): each shop sets how long the phone keeps sales that reached the server: 30 days (the default), 90 days, 1 year, or never remove; unsent sales are never removed, and the server keeps every sale. Older sales are looked up, reprinted and returned on the web.
- Sales by day (D22, 2026-12-24): for any range of up to 366 days, one row per Bangladesh day with sales, returns, net, VAT, money received and refunded, and what is still due, with totals equal to the home page's summary, and as an Excel file. Quick ranges: today, yesterday, this week (from Saturday), this month, last month. For accountants and above.
- Sales reports (2026-12-26): sales by day, product, category, brand, cashier, branch and payment method, with quantity (not by method), sales without VAT, VAT, cost, profit and returns, for any range and one branch or all, and as Excel files. Sales equal the sales income in the books; a cancelled sale counts back on the day it was cancelled. A list of dues by age (0–30, 31–60, 61–90, over 90 days) as of today. For accountants and above.
- Account reports (2026-12-24): profit and loss, balance sheet, trial balance and cash book for a range of Bangladesh days, for the whole shop or one branch, also as Excel files. All are read from the ledger, so a late till sale counts on its own day. Sales are without VAT and less returns; expenses are shown by category. For accountants and above.
- Books check (2026-12-24): the platform's operator can check at any time, without stopping the shops, that every shop's books balance and match its sales, customer and supplier dues, stock, customer advances and VAT register. The check changes nothing and shows no names or phone numbers.
- Statements (2026-12-24): for any range of up to 366 days, everything between the shop and one customer or supplier with the running balance: opening due, sales or purchases, returns, payments and refunds. On the web and as a PDF in English or Bangla. The last line says who owes whom. The lists show what is owed now and the oldest unpaid date. All staff may open a customer's; a supplier's is for accountants and above.
- Credit limit (D29, D30, 2026-12-24, migration 052): a customer uses the shop's default limit, has an own limit, has no limit, or may not buy on credit. The shop's default starts as "no limit". An invoice may be issued on the web with a payment in the same step, and only the unpaid part counts. Above the limit it is refused unless a manager or admin allows it. A till sale is never refused; it is marked, and the home page counts these sales.
- Opening dues (D31, 2026-12-24): what a customer owed the shop, or the shop owed a supplier, before the shop used Shopper is entered by a manager or admin, who can also correct it. It is no sale or purchase and has no VAT or stock. It is paid like any other due.
- Expenses by date (2026-12-24): the list, its total and the total per category are for a chosen range of Bangladesh days, this month at first; the totals cover the whole range, not one page. When collecting a due, staff can search the unpaid invoices by number, name or phone.
- Quantities by unit (D10, 2026-12-24): goods sold by weight, volume or length (such as kg, g, ltr, ml, metre, ft, yard, goj, or in Bangla কেজি, গ্রাম, লিটার, মিলি, মিটার, ফুট, গজ) take up to 3 decimals; all others take whole numbers. The API checks this on sales, returns, purchases and stock changes. A sale line is rounded half up to 2 decimals; each shop can choose 0, 1 or 2 decimals for sale lines, purchase lines and the bill total, with 2 as the default (D33, see Rounding below). The mobile app (U3) asks for a quantity, or for the money to spend with VAT, and works out the quantity.
- Packs (D10, D32, 2026-12-25, migration 053): a product can have packs such as a box of 24, each with its own price and barcode. A purchase, a stock receipt or an invoice line can be given in packs; stock and returns are always counted in the product's own unit, and papers print both, such as "2 box (24 pcs)". The name and size of a pack that was used cannot change; a manager switches it off and makes a new one. A purchase line is rounded half up to 2 decimals like a sale line. The till sells by pack too (U3): the pack is chosen in the cart or on the scan card, and the barcode of a box selects the box.
- Rounding (D33, 2026-12-25, migrations 054 and 055): each shop sets the decimals (0, 1 or 2, always half up) of a sale line, a purchase line and the bill total. All start at 2. A change counts for new papers only. VAT is taken on the rounded line and always keeps 2 decimals. The difference on the bill total is kept on the invoice, printed as "Rounding" when it is not 0, and is part of sales income (`4000`) in the books, with no line of its own. A partial return gives back its lines in 2 decimals; the return that empties the invoice also takes back the rounding. The API, the web and the till (U19) do this; a sale made offline is sent with the rounding it was made with.
- Customer and supplier details (2026-12-26, migration 056): a customer is retail or wholesale, which changes no price, and may have a delivery address. A supplier may have a trade licence number, bank account and bKash, Nagad or Rocket number; the payment form shows the one that fits the method. Both may have up to 20 custom fields.
- Till receipts (2026-12-26, U7): the till prints the shop's name, address, BIN, payment details and footer, also offline, on 58 or 80 mm paper, chosen on each phone. The receipt is in the app's language; Bangla is printed as an image. Lines show amounts without VAT. A reprint says "Copy" and shows what was paid and due at the time of the sale; payments taken later on the web are not on it.
- Excel import (D11, 2026-12-26): a manager downloads a template with a sheet each for products, customers and suppliers, headed in English and Bangla. A file of at most 1 MB and 2000 rows a sheet is first checked, with each mistake shown by sheet, row and column, and saved only when it has none. Products may carry opening stock (with a buying price) at a branch, customers and suppliers an opening due. A SKU or code the shop already has is left unchanged.
- Low stock and stock count (2026-12-26, migration 059): goods at or below their reorder level are listed per branch with a suggested quantity. A stock count records what is on the shelf; a manager approves the differences, which post like other stock changes. Stock received without a cost is valued at the average cost, then the buying price; a cost of zero only when typed.
- Change log (D13, 2026-12-26, migration 060): the shop's admin sees who changed what, with old and new values of the changed fields, filtered by person, kind, text and date. Changes to staff, customers, suppliers, branches, settings, expenses, collections, supplier payments, purchase orders, transfers, categories, cancelled invoices and corrected buyer numbers are now logged too. Passwords and gateway secrets are never stored in the log. Ordinary sales and book entries are shown only on request.
- Branch papers (R4, 2026-12-27, migration 061): a branch has its own optional address (English and Bangla), phone and manager. Its sales' 80 mm and till receipts show its address and phone, else the shop's; BIN, TIN and trade licence are always the shop's. The address on the Mushak 6.3 is a shop setting (D46, V31): the registered address with the branch on its own line (default), the registered address alone, or the branch's address.
- Staff pay (R3, 2026-12-27, migration 062): a staff member has optional phone, email, address, joining date, emergency contact and monthly salary. The shop's admin records salary and advance payments against a month, sees paid and left, and confirms a payment above what is left. Each payment is an expense in the books. Only the admin sees salaries and who was paid.
- Expense details (R7, 2026-12-27, migration 063, D18): an expense may name a payee and a reference number and carry one receipt photo of up to 300 kB. A monthly expense is set up by a manager, listed when due, and recorded by one press with the amount open to change, once a month; day 29 to 31 falls on the last day of a short month.
- Bank accounts and variants (R8, 2026-12-27, migration 064): a shop may have several bank accounts, added and edited by managers; each has its own ledger account and shows in the trial balance, balance sheet and transfers. A payment by bank, check or card may name one, else it goes to the default. An account with entries can be switched off, not deleted. The till's scan card shows size and colour and lets the cashier pick another linked variant, also offline.
- Delivery challan (R5, 2026-12-27, migration 065): an invoice records a delivery address (filled from the customer, can be changed), who delivered, a salesperson of the shop and terms (default from a shop setting, printed on the A4 invoice). An issued invoice has a delivery challan PDF in English or Bangla with quantities and no prices; it is not a VAT form and moves no stock. The sales report groups by salesperson.
- Corrections (U13, 2026-12-27, migration 066): a wrong entry is never overwritten. A manager or admin cancels an expense, collection, counter payment or supplier payment with a reason (a salary payment: admin only); the row stays, struck through, and its journal is posted reversed on that day. The admin edits these, account transfers and hand stock changes: the old row is cancelled and a new one replaces it. Editing an issued invoice issues a new one and cancels the old. The reversal of an edited entry (an invoice too) is dated as the old entry, so a past period's figures stay right, and the change log keeps who, when, the old and new values and the reason (D54); a plain cancellation stays dated on the day it is made. Draft purchase orders are changed, and unpaid draft or sent ones cancelled. Expense categories are added, renamed and switched off; an unused product category is deleted. Staff change their own password. Online payments are corrected by refund only.
- Error reports (V8, 2026-12-28, migration 068): unhandled API errors and time-limit failures, and errors from the web and the phone (`POST /v1/tenant/errors`, limited at the gateway), are grouped in `platform.error_reports` without request bodies, headers, tokens, query strings, names, phone numbers or amounts; the platform admin lists them and marks them done. The outside check is set up by the owner (`docs/DEPLOY.md`).
- Platform billing and closed shops (U15, V17, 2026-12-28, migration 069): the platform admin sets a shop's plan, monthly fee and trial end and records payments by hand; a payment counts once, is cancelled with a reason rather than deleted, and outlives the shop. Cancelling the last payment gives back the status that payment changed, unless the status was changed again since (migration 083). A dry run shows which shops dunning would change before it runs. `TRIAL_DAYS` is empty by default, so a trial has no end. The shop's admin sees plan, paid until and days left on the settings page, with a notice from 7 days before the end. The admin page reminds the owner to delete the data of a shop closed (canceled or deleted) for 90 days; nothing is deleted automatically.
- Purchases with the supplier's invoice and input VAT (V2, 2026-12-28, migration 070): when goods arrive, staff enter the supplier's invoice number and date, input VAT per line, other cost (transport, labour), batch and expiry. Other cost is shared over the lines by value into the unit cost. A shop that is VAT registered posts input VAT to `1300`; for any other shop the VAT paid is part of the goods' cost. An order can arrive in parts, and the rest of it can be closed. Mushak 6.1 and part A of 6.10 list received goods only, by the supplier's invoice date; an old purchase shows "VAT not entered", never a guess. A default profit (percent or amount) suggests a sale price when goods are received; it is saved only when the user confirms.
- Security headers and a sign-in limit per account (V9, 2026-12-28, migration 071): the gateways send HSTS and a content security policy, so the browser runs only the shop's own scripts, and hide the API's own documentation. After 5 wrong passwords for one account from one address within 15 minutes, that address waits 15 minutes for that account; after 50 from all addresses within an hour, the account waits 15 minutes everywhere. The answer (429) is the same for a user name that does not exist, and the web and the phone say how many minutes to wait. An admin's password reset clears the account's count. The platform sign-in follows the same rules.
- Smaller audit findings (V27, 2026-12-30): a new or changed password is refused when it is a common one or equals the user name or shop address (old passwords keep working). Wrong platform admin keys are limited per address, and the web keeps the key in memory only. Tokens carry and are checked for an issuer and audience. With a backup passphrase set, the local dumps are encrypted too.
- Consent and the platform's sales total (V12, 2026-12-28, migration 072): registering a shop needs a tick for the privacy and terms pages; the version and the time are stored on the shop. Shops that existed before are not blocked: their admin sees a notice and can agree on the settings page. The platform's activity report shows a shop's net sales per Bangladesh month only when the shop agreed. Any other shop shows "not agreed"; its total is not read and is in no sum. The pages carry a draft mark until the owner approves the sentences added on 2026-12-28.
- Operator's details (V16, 2026-12-29, D27): who runs the server is set with the `OPERATOR_*` settings and shown on the privacy and terms pages; without a name and an e-mail the pages say that the details are not given. The buyer-number limit is one constant in the API; the web and the phone read it from there (phone check not run).
- Reports and corrections (planned 2026-12-24; built 2026-12-28: corrections, U13, reports, U14, platform billing, U15, and platform admin reports, U16). Agreed with the owner: a wrong money entry is never overwritten; a manager cancels it with a reason, and the shop's admin may edit every entry, which keeps the old one and logs who, when, old and new values. An edited issued invoice becomes a new invoice and the old one is cancelled. Subscription fees are recorded by hand; platform reports show a shop's activity, and its monthly sales total only when the shop agreed (V12), never other money.
- Pilot (D37, 2026-12-28): it starts with one shop that is not registered for VAT, on the onrender.com address. The VAT consultant's review (V3) comes before any VAT-registered shop, the live deploy checks (X4) before a second shop. Decided 2026-12-29 (D44 to D48): VAT is worked out after the bill discount (built, V30); the VAT forms, the address on 6.3 and whether a till receipt is the 6.3 are shop settings (built, V31); not built yet: VAT is due on an advance for named goods. Since V29 only a VAT-registered shop's A4 invoice is titled Mushak 6.3; the 80 mm receipt is a plain receipt for every shop.
- Prices with VAT inside (2026-12-31, migration 080): each shop says whether its sale prices include VAT (off by default, set by an admin). When on, VAT is taken out of the price (price × rate ÷ (100 + rate)) instead of being added; each invoice keeps the rule it was made with; Mushak 6.3 still states unit prices and values before VAT. Purchases are not affected. The API, web and till do this. A VAT consultant has to confirm the method (V3).
- Modules turned off (2026-12-31): the API, not only the web menus, refuses changes to a module the shop has turned off. Its records can still be read. With the till off, phones get no product updates; sales already made are still accepted.
- Storefront orders (built 2026-12-31): a customer orders from the shop's public `/shop` page by name and phone, pickup or delivery, and pays nothing then. Any staff member accepts or rejects; accepting makes the invoice and takes the stock. The delivery fee is its own invoice line with its own VAT rate (unconfirmed, V3). Off by default. [Design](superpowers/specs/2026-12-31-vat-inclusive-and-storefront-orders.md), part B.
- Advances (V32, built 2026-12-31, D53, migration 082): a VAT-registered shop may take money on a draft sale. VAT inside it (by the share of the sale's VAT) is owed at once and a Mushak 6.3 is given; issuing the sale takes it off, so VAT is charged once. A draft holding an advance cannot be cancelled until a manager gives the money back, which reverses the VAT (6.7). Money with no sale named gets no VAT; the consultant still has to confirm this (V3).
- VAT forms and 6.3 on the receipt (V31, 2026-12-30, migration 078): a registered shop ticks the forms it uses (6.3 and 6.7 always; 6.2.1 and 6.10 by default); an unticked form is hidden in the menus and its data is kept. The 6.2.1 purchase and sale book (Excel and PDF) values closing stock at cost. With "Mushak 6.3 on the till receipt" on (default), the 80 mm and till receipts are titled Mushak 6.3 and carry the particulars of s. 51; if one is missing the paper is a plain receipt. The till has no buyer address or BIN, so over Tk 25,000 it prints a plain receipt. A VAT consultant has to confirm the value of column 25 and whether the till's order number (date, time, random part) is enough as the 6.3 number.
- Shop settings and price changes (2026-12-28, D38 to D43, all built; VAT registration and default profit are built, V2; the sales-before-or-after-returns setting and the old and new invoice link are built, U14; the two ages and the price change at the till, V10, 2026-12-29, migration 073): each shop says whether it is VAT registered (off for new shops, on for shops with a BIN; off puts input VAT into the goods' cost, on posts it to `1300`); may set a default profit, percent or amount, that suggests the sale price when goods are purchased or received; chooses whether sales reports show sales before returns (the default) or after; and sets the two ages (1 and 24 hours) at which the till calls prices old. Staff may change a line's price while selling, to any price (on the web counter sale and at the till); the bill discount limit stays. An edited invoice keeps getting a new number, and the old and new one link to each other.
- Public pages (D35, built 2026-12-29, migration 075): sign-up is limited per address, reserved names are refused, and a server setting (off by default) makes a new shop wait for the platform owner's approval. Certificates are given only for shops that exist and are not refused. The public checkout shows no staff or cost data.
- Mobile MFS tender contract: offer bKash, Nagad, and Rocket as separate choices rather than a generic `mfs` value. Rocket gateway initiation remains unavailable until implemented; selecting a local tender does not imply a verified online gateway transaction.
- Marketplace visibility: products are excluded by default and are returned globally only after explicit product-level opt-in and while the product and tenant are active.
- Provider APIs: provider verification documentation was not available during this implementation. bKash and Nagad callbacks must fail closed until their approved server-to-server verification contracts are implemented. This does not count as completing gateway integration.
- Gateway secrets (D36, built 2026-12-29, V21): a shop's gateway passwords and keys are saved encrypted with the server's `SECRETS_KEY`, set by the shop's admin only and never sent back. Without the right key that shop's online payment is switched off. The admin saves them on the web Settings page, where the account IDs are shown to the admin only; bKash and Nagad take no payments yet.
- Bangla QR (D56, built 2027-01-02, V57, migration 088): the shop's admin saves the text inside its own Bangla QR; the API checks its checksum, currency and country. The till and the payment box on the website show it with the amount. Staff confirm that the money arrived: nothing is read from the bank. Not yet tried with a real bank app (X4).
- Quotations (D55, built 2027-01-02, V58, migration 089): a quotation is kept apart from invoices, with its own `QT-` number, and takes no stock, posts nothing to the books and is in no sales or VAT figure. The shop sets how many days it stays valid (default 7). It becomes one draft invoice, once, at the quoted prices; an expired one asks first.
- VAT deducted at source (D55, built 2027-01-02, V59, migration 090): a VAT-registered shop records the VAT it deducted from a supplier's invoices, which lowers what it owes the supplier and raises its VAT payable, and issues a Mushak 6.6 certificate with its own number for each July to June year. The register covers any period. The form waits for a VAT consultant (V3).
- IMEI and serial numbers (D55, built 2027-01-02, V60, migration 091): a product counted in pieces can be marked as having serial numbers. Numbers are entered when stock comes in, chosen at the sale, freed by a return or cancel, and found with their history. A number is in stock once per shop. A till sale without numbers is accepted and listed until the number is written.
- Operating limits (V15, V20, V26, 2026-12-30, migration 079): staff sign-in length (default 12 hours, 1 to 24), database pool size, query time limit, payment hold and gateway rate limits are settings; HTTPS only on a real domain, 2 MB request bodies, no checkout or payment notice signature in any log; a former platform owner's staff account is switched off when the new owner signs in to that shop; load target p95 under 1 s at 10 users.
- Stock availability: POS sync checks aggregate product demand while holding product row locks, and the database enforces non-negative stock.
- Tenant category ownership: product-category references are tenant-qualified at the database boundary.
- ITR: COGS uses the recorded cost basis for sold quantities, not retail selling prices.

---

## Appendix A. Original brief

### 1. Core Business Context

- Target Market: Bangladesh-based businesses (Retail, Warehouse, E-commerce).

- Business Model: A SaaS platform provided by a "Platform Service Provider" that hosts multiple independent business profiles.

- Platform Monetization: The provider charges business profiles using either a transaction-based fee (per sale) or a subscription-based fee (monthly/yearly).

- Administrative Roles: A Super Admin role for the service provider to manage all profiles, settings, and billing.

### 2. Functional Requirements for Business Profiles

- Core Modules: Management of Products, Sales, Purchases, Stock In (Receive), Stock Out (Delivery), and Inventory.

- Account Management: Full general accounts management, including tracking customer and supplier payments.

- Payment Flexibility: Support for multiple installment payments for a single sales or purchase transaction.

- Frictionless Entry: "Smart" saving of customer and supplier details before or during a purchase/sale transaction.

- Autonomous Tools: Profiles must be able to:

  - Generate unique Product Codes (SKUs).

  - Manage Buy and Sell prices (including cost tracking).

  - Generate and print scannable Barcodes (1D) and QR codes (2D) for items.

- Localized Compliance: Automatic generation of Bangladesh VAT forms (Mushak 6.3, 6.1, 6.2, etc.) and MRP compliance.

### 3. Public Portal & Online Storefronts

- Global Aggregator: A public site (publicportal.org) that shows products from all participating businesses.

- Individual Storefronts: Path-based URLs for specific businesses (e.g., publicportal.org/profile1).

- Professional Themes: Business owners must select from at least 10 high-quality professional online sales themes during initial setup.

- Localized Checkout: Integration of Bangladeshi payment methods (bKash, Nagad, Rocket, SSLCommerz) where each profile sets up its own specific gateway credentials.

### 4. Technical Architecture & Data Security

- Deployment Model: A Single-Tenant Silo model where each business profile has its own dedicated database/schema to ensure data is "hidden and strongly secured" from others.

- Routing Logic: Business management consoles must work under unique subdomains (e.g., business1.platform.org).

- Mobile Ecosystem: A native-feel mobile application (Flutter) for profile owners to manage all features, optimized for high-speed Barcode and QR code scanning at checkout.

- Bi-lingual Support: The entire system—UI, database, and reports—must support both English and Bengali (Bangla).

### 5. Technology Stack & Infrastructure Feedback

- Backend:.NET 8 (Web API) or Python (FastAPI/Django).

- Database: PostgreSQL (utilizing Row-Level Security as a safety net).

- Frontend: Angular 17+ combined with Tailwind CSS.

- Mobile App: Flutter (for native hardware access to the camera/scanner).

- Infrastructure Strategy: A low-cost approach using Dockerized services deployed on a high-performance VPS (like Hetzner or DigitalOcean) with an Nginx/OpenResty reverse proxy to handle wildcard subdomains and automated SSL.

### 6. Reporting and Output

- White-Labeling: All generated invoices and reports must include the specific business's own logo, title, and address.

- Date-Wise Analytics: Detailed reports for buy/sell patterns and inventory aging.

- Export Formats: One-click export functionality for both Excel (.xlsx) and PDF formats.

---

## Appendix B. Technical and Functional Specifications for a Localized Single-Tenant Silo Platform with Aggregated Commerce

This specification outlines a high-security, low-cost "Single-Tenant feel" architecture where each business profile is physically isolated on its own subdomain. It is designed specifically for the Bangladeshi market, providing integrated ERP, POS, and digital commerce features with **full Bi-lingual support (English & Bengali)** to accommodate diverse users from corporate managers to local retail staff.

### 1. Architectural Strategy: Subdomain Silo with i18n

The platform uses a **Silo (Database-per-Tenant)** model on a high-performance VPS using Docker Compose to minimize infrastructure costs while maintaining rigorous security.

#### Physical Data Isolation & Routing

- **Logical vs. Physical:** While sharing a codebase, each business is provisioned with a dedicated schema/database. Data from "Business A" is unreachable by "Business B".

- **OpenResty Routing:** OpenResty (Nginx + Lua) manages wildcard subdomains (\*.platform.org). It handles automated SSL generation via Let's Encrypt for each new business profile.

- **Bi-lingual Metadata:** The database is designed to store localized attributes (e.g., product_name_en and product_name_bn) using PostgreSQL JSONB or specific translation tables.

### 2. Bi-lingual (Bangla & English) Implementation

The platform provides a seamless toggle between English and Bengali for all system touchpoints.

- **UI Framework:** The Angular frontend uses the @angular/localize or Transloco library to manage static text strings. All menus, buttons, and system messages are translated.

- **Locale-Aware Formatting:** The system automatically adapts number formatting (Lakh/Crore vs. Million/Billion), date formats, and the Bangladeshi Taka symbol (৳).

- **Database Localization:** Every tenant-scoped table for master data (Products, Suppliers, Customers) includes fields for both languages to ensure the public portal and invoices can be rendered in the user's preferred language.

### 3. ERP & Operations: Smart Bi-lingual Workflows

#### Master Data & Inventory

- **Inline Creation:** Business owners can save Suppliers and Customers "on-the-fly" during a purchase or sale using bi-lingual modals.

- **Product ID & Codes:** Configurable engine for unique SKU/Product code generation. The system generates 1D Barcodes for labels and 2D Product QR codes that link to the profile's storefront.

- **Stock In/Out:** Full lifecycle management from PO-driven receiving to sales-driven delivery with automated stock reservation to prevent overselling.

#### Bangladesh VAT & Accounting (Mushak Compliance)

The accounting module is localized for NBR (National Board of Revenue) requirements, automating mandatory Mushak forms :

- **Mushak 6.3 (Tax Invoice):** Generated in bi-lingual format as per NBR standards.

- **Automated Registers:** Real-time generation of Mushak 6.1 (Purchase), 6.2 (Sales), and 6.6 (VDS) in either English or Bangla.

- **Installment Tracking:** Ledger handles multiple partial payments per invoice, maintaining a live "Amount Due" calculated as $Total - \sum Payments$.

### 4. Mobile POS & QR Scanning Workflow

The Flutter mobile app is optimized for high-speed retail environments with native hardware access.

1.  **Fast Scan:** Cashier scans 1D/2D codes using the smartphone camera with \<0.05s latency.

2.  **Bi-lingual Interface:** Sales staff can operate the POS in Bangla, while reports for management remain in English or both.

3.  **Dynamic QR Payment:** POS generates a **Dynamic Bangla QR** code containing the exact bill amount and Merchant ID.

4.  **Instant Notification:** Upon customer payment via bKash, Nagad, or Rocket, the system receives an IPN (Instant Payment Notification) and deducts inventory immediately.

### 5. Localized Payment & Theme Engine

#### Merchant-Specific Credentials

Each business profile manages its own payment settings in their private silo :

- **SSLCommerz & MFS:** Profiles input their own Store ID and API keys. The system supports direct API integration for bKash Tokenized Checkout and Nagad, which includes specific fields for Bangla field labels (additionalFieldNameBN).

- **Theme Selection:** During setup, businesses choose from 10 niche themes (e.g., Fashion, Grocery, Electronics). Themes apply to the individual storefront at publicportal.org/business1.

### 6. Super Admin & SaaS Billing

The Platform Super Admin manages the global ecosystem and monetization :

- **Tenant Management:** Approve, suspend, or delete business profiles.

- **Monetization:** Flexible engine for **Subscription billing** (fixed fees) or **Transaction billing** (percentage/flat fee per sale).

- **Branded Output:** All PDF/Excel reports and invoices are white-labeled, injecting the business's own logo, title, and address in the chosen language.

### 7. Technical Metrics & Logic

#### 1. Outstanding Balance ($B_o$):

$$B_o = I_{total} - \sum_{i=1}^{n} P_i$$

*Where $I_{total}$ is the full invoice amount and $P_i$ is each individual partial payment.*

#### 2. Inventory Turnover Ratio ($ITR$):

$$ITR = \frac{Cost\ of\ Goods\ Sold}{Average\ Inventory\ Value}$$

#### 3. Economic Order Quantity ($EOQ$):

$$EOQ = \sqrt{\frac{2 \times D \times S}{H}}$$

*Where $D$ is annual demand, $S$ is ordering cost, and $H$ is holding cost.*

### Conclusion

This bi-lingual, multi-tenant silo platform provides a robust foundation for digital transformation in Bangladesh. By combining high-isolation data security with localized accounting and payment standards, it offers a professional-grade toolset for businesses of all sizes. The use of low-cost VPS infrastructure and automated SSL management ensures the platform remains commercially viable for the Service Provider while scaling to thousands of independent business profiles.

---

## Appendix C. Strategic Architecture for Digital Compliance and Automated Financial Operations in Multi-Tenant SaaS Ecosystems

The global shift toward digitized fiscal monitoring has fundamentally altered the architectural requirements for Enterprise Resource Planning (ERP) and Software-as-a-Service (SaaS) platforms. In emerging markets such as Bangladesh, the transition to the Value Added Tax and Supplementary Duty Act of 2012 has introduced a sophisticated, transaction-based regime that necessitates real-time statutory documentation and rigorous data integrity. Concurrently, the operational demands of the subscription economy require seamless integration with mobile financial services (MFS) and the implementation of robust data isolation strategies to protect sensitive financial records in multi-tenant environments. This report provides an exhaustive analysis of the technical and regulatory frameworks necessary to implement automated compliance workflows, secure payment reconciliation, and scalable multi-tenant architectures, culminating in a strategic directive for system implementation.

### The Regulatory Framework of Indirect Taxation in Bangladesh

The Value Added Tax and Supplementary Duty Act of 2012 (Act No. 47 of 2012) represents a transformative effort by the National Board of Revenue (NBR) to modernize the tax collection infrastructure and expand the national revenue base. Central to this legislation is the broad definition of "economic activity," which encompasses any business, profession, or vocation carried on regularly for the making of taxable supplies, regardless of profit motive. For businesses navigating this landscape, compliance is synonymous with the digital management of "Mushak" forms, a comprehensive suite of documents that trace the lifecycle of goods and services from import to final consumption.

#### Statutory Definitions and Identification Protocols

The 2012 Act clarifies the status of residents and non-residents, a critical distinction for the application of reverse-charge VAT on imported services. A resident is defined by their presence in Bangladesh for more than 182 days in a calendar year or through cumulative residency requirements over four preceding years. Companies are considered residents if they are incorporated under the prevalent laws of Bangladesh or if their center of control and management is situated within the country.

A cornerstone of this digital regime is the Business Identification Number (BIN), a 13-digit identifier that serves as the taxpayer's digital fingerprint. Registration is mandatory when the turnover of economic activities exceeds Taka 30 million (BDT 3 Crore) in a 12-month period, while enlistment for Turnover Tax—currently set at 4%—is required for entities with turnovers between Taka 5 million and Taka 30 million.

| **Identification Component** | **Regulatory Standard** | **Legal Reference** |
|----|----|----|
| Business Identification Number (BIN) | 13-digit digital identifier | Section 2(24) |
| Registration Threshold | Annual turnover \> BDT 30,000,000 | Section 15 |
| Enlistment Threshold | Annual turnover BDT 5,000,000 - 30,000,000 | Section 63 |
| Standard VAT Rate | 15% on taxable supplies and imports | Section 15(3) |
| Zero-Rated Supplies | 0% on exports and deemed exports | Section 21 |

#### Internal Inventory Movements and Mushak 6.5

For centrally registered organizations, the movement of goods between different branches, units, or warehouses does not constitute a "supply" in the taxable sense. Consequently, these internal transfers do not trigger output VAT liability or input tax credit entitlements at the moment of transit. However, to maintain transparency and prevent unauthorized stock diversion, the NBR mandates the issuance of Mushak 6.5, the "Invoice for transfer of Goods for entity with Central Registration".

The issuance of Mushak 6.5 is a prerequisite for maintaining centralized accounting. According to Rule 40(1)(e) and (f), this form must accompany all goods in transit between locations of the same legal entity. In an automated ERP system, this workflow should be triggered by the "Stock Transfer" module, ensuring that the Store Ledger and Location-wise Stock Reports are updated simultaneously with the document's generation.

| **Field Category** | **Mandatory Data Point** | **Regulatory Context** |
|----|----|----|
| Header Information | Registered Person Name and 13-digit BIN |  |
| Dispatch Details | Sending Unit Name, Address, and Warehouse ID | Rule 40(1)(e) |
| Arrival Details | Receiving Unit Name, Address, and Recipient BIN | Rule 40(1)(f) |
| Temporal Metadata | Date of Issue and Precise Time of Issue |  |
| Line Item Table | SL No, Brand Name, Specific Goods Description |  |
| Value Metrics | Quantity and Unit Value Excluding Tax |  |
| Tax Transparency | Amount of Applicable Tax (Calculated for Record) |  |
| Authorization | Signature and Official Seal of Authorized Officer |  |

The broader implication of Mushak 6.5 is the requirement for "uniform or homogeneous goods" across branches to qualify for central registration. If an entity provides different types of goods from different locations, branch-wise registration may be required, significantly increasing the administrative complexity of VAT filing.

### Transactional Adjustments and Corrective Documentation

Financial operations are rarely linear, often requiring retroactive adjustments to reflect returns, pricing errors, or post-sale discounts. In the Bangladesh VAT regime, these adjustments are handled through increasing and decreasing adjustments supported by Credit and Debit Notes.

#### Mushak 6.7: Decreasing Adjustments and Sales Returns

Mushak 6.7 is the official VAT Credit Note form, used by the supplier to reduce the value of a previously issued invoice. This instrument is primarily utilized in cases of sales returns, post-sale price reductions, or corrections of overcharging errors. By issuing Mushak 6.7, the registered person becomes entitled to a "decreasing adjustment" in their VAT Current Account, effectively reclaiming the output VAT previously paid to the government on the reduced amount.

The integrity of Mushak 6.7 depends on its direct linkage to the original Tax Invoice (Mushak 6.3). The system must preserve a strict one-to-many or one-to-one mapping to prevent fraudulent adjustments.

| **Mushak 6.7 Structural Fields** | **Table Column Specifications** | **Regulatory Compliance Role** |
|----|----|----|
| Original Invoice Reference | Original Invoice Number and Date of Issue |  |
| Note Identification | Unique Credit Note Number and Timestamp |  |
| Entity Identification | BIN of both Supplier and Recipient |  |
| Goods Breakdown | Details of supplies returned and Unit of Supply |  |
| Quantitative Data | Quantity returned and Unit Price (Inc. VAT/SD) |  |
| Calculation Logic | Total Value, Deduction for Refund, VAT Amount |  |
| Justification | Explicit Reason for the Return/Adjustment |  |

A second-order effect of issuing a Credit Note is its impact on the final VAT return (Mushak 9.1). These adjustments are summarized in the periodic filing, where the decreasing adjustment reduces the net tax payable for the period.

#### Mushak 6.8: Increasing Adjustments and Purchase Amendments

Conversely, Mushak 6.8, the Debit Note, is used for increasing adjustments. It is issued when the value of a supply is increased due to undercharging, subsequent price revisions, or the provision of additional goods related to a prior invoice. For the supplier, this note documents an increased output VAT liability that must be deposited into the treasury. For the purchaser, a valid Mushak 6.8 is required to claim additional input tax credit (ITC) on the increased value.

| **Mushak 6.8 Field Name** | **Description and Instruction** | **Reference** |
|----|----|----|
| Debit Note No | Unique serial number for the note |  |
| Recipient of Supplies | Information regarding the party receiving the note |  |
| Unit Price of Production | Value inclusive of VAT/SD before adjustment |  |
| Subtraction of Deduction | Amount of any reduction if relevant |  |
| Total Tax | Summation of additional VAT and SD payable |  |

In an Oracle ERP Cloud or SAP environment, these notes are integrated into the Procure-to-Pay (P2P) and Order-to-Cash (O2C) cycles. The defaulting rules must be configured to automatically map the appropriate VAT rates based on the original transaction classification, ensuring that the increasing adjustment is correctly accounted for as a payable liability.

#### High-Value Transaction Monitoring: Mushak 6.10

Transactions exceeding a valuation of Taka 200,000 (2 Lac) are subject to heightened scrutiny by the VAT authorities. Mushak 6.10 is the prescribed form used to record and report these high-value transactions on a monthly basis. This reporting requirement serves as a powerful audit tool, allowing the NBR to cross-verify the sales of one entity against the purchases of another through the Integrated VAT Administration System (iVAS).

Online submission of Mushak 6.10 has become mandatory for most registered businesses, requiring digital integration between corporate financial systems and the government's portal. The form is divided into two primary parts: Part A for Purchase Information and Part B for Sales Information.

| **Data Field for 6.10** | **Part A (Purchases)** | **Part B (Sales)** |
|----|----|----|
| Transaction ID | Challan/Invoice Number | Challan/Invoice Number |
| Counterparty Name | Name of Seller | Name of Buyer |
| Identification | BIN of Seller (or NID if unregistered) | BIN of Buyer (or NID if unregistered) |
| Financial Metric | Total Value (Including Taxes) | Total Value (Including Taxes) |
| Temporal Data | Date of Transaction Issue | Date of Transaction Issue |

The implication of Mushak 6.10 is that entities must maintain accurate National ID (NID) records for all unregistered buyers or sellers when transaction values reach the threshold. Failure to capture this data results in a compliance gap that can prevent the automated submission of the VAT return.

### Fintech Integration and Secure Payment Architecture

The operational success of modern SaaS platforms relies heavily on the automation of payment collection and reconciliation. Integration with mobile financial services such as bKash and Nagad, or aggregators like SSLCommerz, requires a sophisticated architectural approach to handle the nuances of tokenized agreement-based payments and asynchronous status notifications.

#### bKash Tokenized Checkout and Token Management

The bKash Tokenized Checkout API is designed for recurring billing and secure, PIN-based user interactions. The process is governed by a strict token management lifecycle to prevent account lock issues and ensure secure communication.

The lifecycle begins with a "Grant Token" request, where the merchant provides their credentials (app_key, app_secret, username, password) to receive an id_token and a refresh_token. The id_token is valid for 1 hour and must be reused for all subsequent API calls within that window.

1.  **Initiation**: The system calls the createPayment API with parameters including amount, currency (BDT only), intent (sale), and a unique merchantInvoiceNumber.

2.  **Customer Handshake**: The API returns a bkashURL. The application redirects the user to this URL, where bKash handles MSISDN entry, 6-digit OTP verification, and PIN entry.

3.  **Execution**: Upon successful PIN entry, the user is redirected back to the merchant's successCallbackURL. The merchant must then immediately call the executePayment API using the paymentID to finalize the transfer of funds.

4.  **Reconciliation**: If the execution response is lost due to network failure, the merchant must use the queryPayment or searchTransaction APIs to verify the status before fulfilling the order.

| **bKash API Operation** | **Response State** | **Internal System Task** |
|----|----|----|
| createPayment | Successful | Store paymentID and redirect to bkashURL |
| executePayment | Completed | Update Order Status to "Paid" and log trxID |
| queryPayment | Initiated | Retry executePayment or notify user of failure |
| searchTransaction | Successful | Use for manual reconciliation against bank statements |

#### Nagad Integration and Cryptographic Rigor

Nagad’s merchant API places a high premium on data confidentiality and non-repudiation. Unlike simpler REST integrations, Nagad requires merchants to perform RSA-based encryption and digital signatures for all sensitive data preparation.

The Request Data Preparation involves:

- **RSA Encryption**: Plain sensitive data (including merchantId, orderId, and datetime) must be encrypted using the Nagad Gateway Public Key with the PKCS1Padding algorithm.

- **Digital Signature**: A signature is generated using the plain data and the Merchant’s Private Key with the SHA1withRSA algorithm.

- **Encoding**: Both the encrypted data and the signature are encoded using Base64 format before being sent to the Nagad External Gateway.

Post-transaction verification is mandatory. After the user completes the payment on Nagad's page and is redirected to the merchant site, the backend must call the verifyPayment method using the paymentRefId. This ensures that the transaction details—such as amount, status, and mobile number—match the internal order records.

| **Parameter** | **Data Type** | **Required** | **Description** |
|----|----|----|----|
| amount | Double | Yes | Payment amount to be processed |
| orderId | String | Yes | Unique reference (e.g., millisecond timestamp) |
| merchantID | String | Yes | Unique identifier provided by Nagad |
| paymentRefId | String | Yes | Reference received from success callback |
| clientMobileNo | String | Yes | Customer's Nagad wallet number (Returned in Verify) |

#### SSLCommerz IPN and Order Validation

SSLCommerz serves as a comprehensive payment aggregator, facilitating transactions through cards, internet banking, and digital wallets. A mission-critical feature of this integration is the HTTP Instant Payment Notification (IPN) Listener. The IPN enables server-to-server communication, ensuring the order status is updated even if the customer's browser session is terminated or the internet connection fails during the redirect.

Upon receiving an IPN message, the merchant site must call the Order Validation API to verify the authenticity of the transaction.

| **SSLCommerz Status** | **Definition** | **Merchant Requirement** |
|----|----|----|
| **VALID** | A successful, unverified transaction | Update internal database to "Paid" |
| **VALIDATED** | A successful transaction already checked | Ignore duplicate IPN; ensure idempotency |
| **PENDING** | Transaction awaiting completion | Do not fulfill; wait for next IPN or manual query |
| **FAILED** | Session or invoice has expired | Mark order as "Expired" or "Failed" |
| **Risk Level 1** | High-risk fraud detection | Hold transaction; conduct manual customer verification |

### Webhook Best Practices and Idempotency in Distributed Systems

In high-volume SaaS and Fintech environments, relying on simple HTTP requests is insufficient. Systems must account for network failure, server downtime, and the inevitability of duplicate notifications.

#### The "ACK-First" Design Pattern

A robust webhook receiver should follow a "Verify -\> Enqueue -\> ACK" architecture.

- **Validate Authenticity**: Immediately verify the message signature (e.g., HMAC using a shared secret) using a constant-time comparison to prevent timing attacks.

- **Enqueue for Processing**: Persist the raw event into a durable message queue (e.g., Amazon SQS, RabbitMQ) along with metadata such as the provider ID and timestamp.

- **Fast Acknowledgment**: Return a 2xx status code to the provider immediately after persistence. Many providers expect acknowledgments within tight windows (e.g., 10-30 seconds) to avoid marking the attempt as a failure.

- **Asynchronous Workers**: Dedicated workers transform, enrich, and process events from the queue at a controlled rate, protecting the primary application database from sudden traffic bursts.

#### Idempotency and Deduplication

Idempotency is the property where performing an operation multiple times has the same effect as performing it once. This is essential in payment systems where a timeout during confirmation might lead a client to retry the request, potentially resulting in a double charge.

Implementation strategies include:

- **Idempotency Keys**: Clients generate a unique key (typically a UUID v4) for each transaction and include it in the Idempotency-Key header. The server stores this key and the associated response for a defined period (e.g., 24 hours to 7 days).

- **Atomic Database Transactions**: The server must use atomic transactions to check for the key's existence and store the result in a single step to prevent race conditions from concurrent requests.

- **Database Constraints**: Utilizing unique indexes on the idempotency_key column in the database provides a hard stop against duplicate insertions at the persistence layer.

| **Reconciliation Metric** | **Service Level Objective (SLO)** | **Corrective Action** |
|----|----|----|
| Processing Success % | $\ge 99.0\%$ over rolling 28 days | Alert if \< 98.5% for 30 minutes |
| End-to-End Latency | $p95 < 60s$ (Receipt to Available) | Critical if \> 90s for 15 minutes |
| Queue Drain Rate | Time-to-drain \< 5 minutes | Scale workers if depth increases steadily |
| Error Class Concentration | No single class \> 1% of events | Investigate schema drift or provider downtime |

### Multi-Tenant Data Isolation and Security Models

SaaS providers must ensure that one tenant can never access another tenant's data, even if application logic fails. While authentication and authorization provide the first layer of defense, database-level isolation is critical for regulatory compliance and enterprise trust.

#### Comparison of Tenancy Models in PostgreSQL

PostgreSQL offers several ways to organize tenant data, each with distinct trade-offs in terms of performance, isolation, and management complexity.

| **Tenancy Model** | **Description** | **Primary Advantage** | **Primary Drawback** |
|----|----|----|----|
| **Pooled (Shared Tables)** | All tenants share the same tables; rows differentiated by tenant_id | Lowest infrastructure cost and easiest analytics | High risk of data leakage if WHERE clause is missed |
| **Bridge (Separate Schemas)** | Each tenant has its own namespace (schema) within a shared database | Namespace-level isolation; individual backup/restore | Migration complexity; connection pooling challenges |
| **Silo (Separate Databases)** | Each tenant has its own physical database instance | Strongest security and performance isolation | Highest management overhead and hardware cost |

For most modern SaaS applications, the Pooled Model combined with Row-Level Security (RLS) provides the optimal balance of scale and security.

#### Implementing Row-Level Security (RLS)

RLS, introduced in PostgreSQL 9.5, allows developers to attach security policies directly to tables. These policies are enforced for every query—whether through an ORM, raw SQL, or a database shell—ensuring that if no tenant context is set, zero rows are returned by default.

The implementation involves three core steps:

1.  **Enforcement**: ALTER TABLE orders ENABLE ROW LEVEL SECURITY; This instructs the database to apply policies to all queries.

2.  **Policy Definition**:

```sql
CREATE POLICY tenant_isolation_policy ON orders
FOR ALL
TO crm_tenant
USING (tenant_id = current_setting('app.current_tenant')::UUID)
WITH CHECK (tenant_id = current_setting('app.current_tenant')::UUID);
```

The USING clause controls which rows are visible for SELECT, while WITH CHECK ensures that users can only INSERT or UPDATE rows belonging to their own tenant.

3.  **Context Management**: At the start of each database transaction, the application middleware must set the local context: SET LOCAL app.current_tenant = '...';. The use of SET LOCAL is critical because it ensures the setting is automatically cleared when the transaction finishes, preventing "context contamination" in connection-pooled environments.

#### Schema Migration and Management in Multi-Tenant Environments

Managing schema changes across multiple tenants requires robust versioning tools like Flyway or Liquibase. In a separate-schema model, the tool must execute migrations across all namespaces either sequentially or in parallel.

A high-availability strategy utilizes "Canary Migrations" :

- **Staging**: Deploy the new schema version to a "Green" server cluster.

- **Subset Migration**: Select a small group of tenants (e.g., test accounts) to migrate to the new schema.

- **Verification**: Monitor performance and error logs for the migrated subset.

- **Global Rollout**: Migrate the remaining tenants and redirect all traffic to the Green cluster once stability is confirmed.

### SaaS Subscription Lifecycle and Dunning Management

Automated renewal and account suspension workflows are essential for maintaining Monthly Recurring Revenue (MRR) and reducing involuntary churn.

#### The Subscription State Machine

A deterministic state machine must govern the user's access level based on their billing history.

- **Trialing**: The user has full access for a limited period (typically 7 to 14 days) to reach an "Aha moment" where the product's value becomes concrete.

- **Active**: Successful payment has been processed. Access is maintained until the next billing date.

- **Past Due**: A renewal payment failed. The system enters the "Dunning" phase but maintains service access to facilitate recovery.

- **Suspended**: Access is blocked after the dunning period or grace period (e.g., 30 days) expires. Data is retained, but the customer is locked out.

- **Reinstated**: The user provides a valid payment method, the past-due balance is cleared, and the account returns to the "Active" state.

- **Canceled/Terminated**: The user explicitly cancels, or the account remains suspended indefinitely. Data may be scheduled for purge after a legal hold period.

#### Dunning Workflow and Intelligent Retries

Dunning is the methodical process of communicating with customers about failed payments and attempting to recover funds without manual intervention. Effective dunning can stabilize MRR and reduce hidden revenue leakage by up to 12% per quarter.

| **Day of Failure** | **Action Item** | **Context and Communication Strategy** |
|----|----|----|
| Day 0 | Immediate Retry | Catch temporary bank declines; send in-app notification |
| Day 1 | Personalized Email | Explain *exactly* what happened (e.g., card expired); include direct update link |
| Day 3 | Value Summary | Show the user concrete metrics of what they've accomplished during their tenure |
| Day 7 | Final Warning | Use SMS and high-urgency email; warn of potential service disruption |
| Day 14 | Suspension | Revoke access; move account to "Suspended" state in the database |

Retry timing should reflect real-world conditions. Spacing retries to coincide with common paydays or varying the time of day for attempts can significantly improve success rates, as many failures are tied to cash flow timing rather than a lack of intent to pay.

#### Secure Offboarding and Data Export

When a tenant is terminated, whether voluntarily or due to non-payment, the offboarding process must be auditable and secure.

1.  **Data Portability**: Before purging data, the system should allow the tenant to perform a data export (e.g., to CSV or SQL) to ensure portability and compliance with data rights. Built: the shop's admin downloads it from Settings (`GET /v1/tenant/settings/data-export`).

2.  **Asset Reassignment**: For organizational accounts, the workflow must automatically reassign business files, repositories, and communications to a manager to ensure business continuity.

3.  **Credential Revocation**: Immediate revocation of OAuth tokens and decommissioning of identity provider (IdP) access.

4.  **Secure Purge**: Large-scale data deletion should be performed in batches to avoid long-running locks and database bloat. Progress should be tracked in a control table to allow for restartability if a crash occurs.

### Enterprise Governance: Role-Based Access Control (RBAC)

In a retail warehouse or financial ERP, the principle of least privilege is mandatory. Users must be assigned roles that restrict their visibility and actions to their specific job functions.

| **ERP Role** | **Functional Permissions** | **Mandatory Compliance Task** |
|----|----|----|
| **Billing Operator** | Create bills, apply schemes, handle returns | Issue Mushak 6.3 at point of sale; generate Mushak 6.7 for returns |
| **Inventory Manager** | Physical stock entry, damage disposal, stock transfers | Issue Mushak 6.5 for all inter-branch movements |
| **Purchase Manager** | Create POs, vendor rate comparison, batch inputs | Verify Mushak 6.3 from vendors; record in Mushak 6.1 |
| **Accountant** | Reconcile ledgers, run P&L, file VAT returns | Summarize periodic data for Mushak 9.1 return |
| **Administrator** | Manage user accounts, system configuration, audit logs | Monitor for cross-tenant access violations and RLS health |

Modern ERP softwares support advanced controls, including field-level access (e.g., hiding purchase rates from sales staff) and workflow-based access (e.g., permissions that change as an invoice moves from "Draft" to "Approved").

### Strategic Directive: A Framework for Implementation

To operationalize the findings of this report, architects and project managers are encouraged to adopt the following comprehensive implementation directive. This framework is designed to bridge the gap between regulatory theory and technical deployment.

#### Phase 1: Compliance Foundation and Data Modeling

- **BIN Integrity**: Implement 13-digit BIN validation as a non-negotiable field for all business counterparties.

- **Mushak Mapping**: Direct the data access layer to automatically map transaction events to statutory forms. A "Stock Transfer" event must generate a Mushak 6.5 PDF with precise timestamps.

- **High-Value Trigger**: Configure an automated alert and data capture workflow for any invoice $\ge BDT 200,000$, ensuring Counterparty BIN/NID collection for Mushak 6.10.

#### Phase 2: Fintech Resilience and Webhook Orchestration

- **Token Lifecycle**: Implement a background service to refresh bKash id_tokens every 55 minutes, logging refresh events for auditability.

- **RSA/AES Pipeline**: Establish a hardened cryptographic service to handle Nagad’s RSA-SHA1 signatures and AES/CBC/PKCS5Padding encryption requirements.

- **IPN Redundancy**: Deploy an SSLCommerz IPN listener that utilizes a Redis-backed queue for "ACK-now, process-later" handling.

- **Idempotency Store**: Create a dedicated table or cache for idempotency_keys with a 7-day Time-To-Live (TTL).

#### Phase 3: Tenant Isolation and Sharding

- **Fail-Closed Security**: Enable Row-Level Security on all tables containing PII or financial records. Use FORCE ROW LEVEL SECURITY to ensure table owners are not exempt from policies.

- **Transaction Scoping**: Update all database connection pool configurations to execute SET LOCAL app.current_tenant at the start of every session.

- **Elastic Sharding**: If forecasting millions of tenants, plan for a Citus distribution with tenant_id as the shard key for colocated joins.

#### Phase 4: Subscription Automation and Offboarding

- **Dunning State Machine**: Model the transition from "Active" to "Past Due" based on automated retry results, ensuring that user access is only suspended after the final dunning reminder on Day 14.

- **Automated Deprovisioning**: Link the "Canceled" state to a deprovisioning worker that revokes OAuth tokens and archives document history (e.g., Mushak 6.3 invoices) for the statutory 5-year retention period.

### Synthesis and Future Outlook

The convergence of transaction-based taxation and the SaaS subscription model has made architectural decisions inseparable from legal compliance. In the context of Bangladesh, the ability to automate the generation of Mushak 6.5, 6.7, and 6.10 while maintaining absolute data isolation across thousands of tenants is a primary indicator of system maturity.

The evidence indicates that the Pooled Database model with Row-Level Security represents the most resilient and cost-effective approach for the majority of SaaS providers, providing a "defense-in-depth" that withstands application-level logic errors. Furthermore, the move toward agreement-based, tokenized payments through MFS providers allows for the implementation of smart dunning logic that can recover a significant portion of revenue previously lost to involuntary churn.

Looking toward the 2026 horizon, several emerging trends will likely dominate the space:

1.  **Direct-to-Regulator APIs**: The eventual transition from periodic file uploads (Mushak 6.10) to real-time, API-driven transaction reporting directly to the NBR's central servers.

2.  **Predictive Payment Recovery**: Leveraging AI to optimize retry windows based on a user's geographical and behavioral payment history.

3.  **Privacy-Preserving Multi-Tenancy**: The use of Always Encrypted or Trusted Execution Environments (TEEs) to ensure that not even the database administrator can view sensitive tenant data.

In conclusion, for professionals tasked with building and maintaining these systems, the priority must be the creation of an integrated stack where compliance, security, and financial operations are treated as a unified engineering challenge. By building platforms that are compliant by design, organizations can navigate the complexities of the modern digital economy with the agility required for sustained global growth.
