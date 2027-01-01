# Shopper Platform Specification

## Summary
The Shopper platform is a multi-tenant ERP and POS system for Bangladeshi businesses. It supports product, sales, purchase, inventory, customer and supplier management, financial reconciliation, billing, reporting, and public storefront capabilities across tenant boundaries.

## Scope
### In scope
- Multi-tenant tenant routing and access boundaries
- Product catalog and stock management
- Sales, invoice, and payment workflows
- Inventory movement and valuation
- VAT and reporting requirements
- Public storefront and marketplace flows
- Admin lifecycle and platform control

### Out of scope
- Unverified production-scale deployment assumptions
- Full public release claims without test evidence
- Process changes that contradict approved business constraints

## Actors
- Platform service provider / super admin
- Tenant admin / business owner
- Staff / cashier
- Accountant / financial user
- Customer / supplier

## Requirements
### REQ-BR-001: Tenant model and routing
- The platform shall support multiple business profiles, each associated with a tenant identity and a tenant-specific subdomain.
- Tenant resolution shall be based on request host or tenant header metadata.
- Unknown or inactive tenants must be rejected with explicit error responses.

Acceptance criteria:
- Valid tenant subdomains resolve to a tenant context.
- Invalid tenant context fails closed.
- Platform-level endpoints remain accessible when explicitly allowed.

### REQ-BR-002: Tenant isolation and access control
- Tenant data shall be isolated so one tenant cannot access another tenant’s records.
- Transaction-scoped tenant context must be established before data access.

Acceptance criteria:
- Tenant A data is not returned in queries for Tenant B.
- Missing or invalid tenant context fails closed.

Tested on PostgreSQL as the app role (2026-11-27): `tests/integration/test_rls_isolation.py`, `test_isolation.py`, and `test_tenant_fks.py`, which shows a row cannot point at another tenant's rows (migration 032).

### REQ-BR-003: Product catalog management
- The system shall allow a tenant to create, read, update, deactivate, and search products.
- Product metadata shall support bilingual names and stock state.

Acceptance criteria:
- A product is created with valid tenant-scoped identity, stock quantity, and SKU.
- Search results are scoped to the correct tenant.
- The initialized/migrated product schema contains stock quantity, enforces non-negative stock, and tenant-qualifies category references.
- A shop can import all, some or whole categories of a shared product catalog. Importing again does not duplicate or overwrite products.
- The shared catalog holds generic items and branded items. A branded item carries its brand and manufacturer. A shop picks a brand from the shared list or types its own; a known brand fills in the manufacturer. The till sync sends both, and the mobile app shows and searches them, also offline.
- A product can carry brand, size, colour, model, material, supplier, HS code, shelf location, warranty, reorder level, factory barcode and custom fields. A barcode belongs to one product per shop.
- Size and colour variants are separate products linked in one group.
- The till shows size and colour on the scan card and switches between linked variants offline (R8).
- A shop may have several bank accounts, each with its own ledger account; a bank, check or card payment may name one, else the default (R8, migration 064, `test_bank_accounts.py`).
- An invoice keeps delivery address, delivered by, salesperson and terms; an issued invoice has a delivery challan PDF without prices; sales can be grouped by salesperson (R5, migration 065, `test_invoice_delivery.py`, `test_challan.py`).
- Price tags with a readable barcode can be printed.

Tested on PostgreSQL (2026-12-23): `test_catalog_import.py`.

Tested on PostgreSQL (2026-11-27): `test_commerce_flows.py::test_product_create_records_opening_stock`, `test_rls_isolation.py` (product fetch and category checks).

### REQ-BR-004: Sales and invoice lifecycle
- Invoice creation, line items, VAT, and balance tracking shall be supported.
- Partial or installment settlement shall remain auditable.

Acceptance criteria:
- Invoice totals reconcile to underlying line items and taxes.
- A partially paid invoice retains correct balance due.
- Unpaid finalized offline sales retain the full balance due and are not represented as drafts.
- Offline POS settlement equals the collected amount; omitted `amount_paid` means unpaid and overpayment is rejected.
- A sale line takes up to 3 decimals for goods sold by weight, volume or length, and whole numbers for all others; at the till a wrong quantity rejects only that order. Its price is rounded half up to paisa, the same way on invoices and on sales sent by the till (U1, `test_units.py`, `line_money.json`, `test_pos_e2e.py`, tested on PostgreSQL 2026-12-25).
- Amounts on new invoices are in whole paisa, line by line. Returns, in one or several parts, give back exactly what was sold.
- Counter payments and collections never exceed the balance, also when two arrive at once. A collection always names its invoice.
- After a return the invoice shows what is owed back, and refunds never exceed it.
- A repeated payment, collection, refund or return request is recorded once. So is a repeated expense, supplier payment, supplier return or account transfer (S12, migration 048, `test_repeated_requests.py`, tested on PostgreSQL 2026-12-24).
- Every sale, payment, collection, refund, return and cancellation posts one balanced ledger journal, once, and Accounts Receivable equals what customers owe (T1, migration 049, `test_ledger_sales.py`, tested on PostgreSQL 2026-12-24). Purchases, supplier payments and returns, stock changes, expenses and transfers do the same, and Accounts Payable equals what the shop owes suppliers (T2, migration 050, `test_ledger_purchases.py`, tested on PostgreSQL 2026-12-24). A shop from before the ledger gets one opening entry, and its owner enters cash, bank and wallet (T3, migration 051, `test_opening_balances.py`, tested on PostgreSQL 2026-12-24). The three are released together.
- An invoice whose unpaid part takes a customer above the credit limit is not issued unless a manager allows it; a till sale is accepted and marked (T5).
- A cashier's bill discount above the shop's limit needs a manager's sign-in at the till. A till sale priced below the list or discounted above the limit offline is accepted and marked for the office to check; a new customer typed at the till is created once (U5, migration 057, `test_till_limits.py`, tested on PostgreSQL 2026-12-26).
- The till says how old its prices are: a quiet line after 1 hour and a warning with Refresh after 24 hours or when never downloaded; both ages are shop settings, and a sale is never blocked. Staff may change a line's price at the till, for a piece or a pack; the sale keeps its `price_below_list` mark (D42, D43, V10, migration 073, `test_till_limits.py`, `catalog_age_notice_test.dart`, `cart_screen_test.dart`, 2026-12-29; phone check not run).
- Sales the server has are removed from the phone after 30 days, 90 days or 1 year, or never, as the shop sets it. Unsent and refused sales, sales without a server id and sales of an open or unsent shift are never removed. The phone's reports say how many days they cover and point to the web for older sales (D26, V14, migration 074, `sale_cleanup_test.dart`, `phone_sales_text_test.dart`, `test_till_limits.py`, 2026-12-29; phone check not run).
- The operator's details on the legal pages come from the server's settings, and the web and the phone take the buyer-number limit from the API; the phone keeps it for offline use (D27, V16, `test_platform_info.py`, `legal-page.component.spec.ts`, `checkout_change_test.dart`, `test_till_limits.py`, 2026-12-29; phone check not run).
- Staff see the buyer's name and phone on a till sale; the public payment link does not show them.
- An issued invoice keeps the buyer's name, address and BIN, NID or TIN; a sale of 200,000 or more without a number is refused on the web and listed for completion from the till (V1, migration 047, `test_party_tax.py`, tested on PostgreSQL 2026-12-24).
- Each new sale records the staff member who made it (for a till sale, the one signed in on the phone when it was made, also when another one syncs it; U3).
- Printed invoices and receipts show the shop's own details: address, contacts, tax numbers, payment details and, on A4 papers, the logo. The till prints them too, also offline, on 58 or 80 mm paper, in English or Bangla; a reprint says "Copy" (U7).

Tested on PostgreSQL (2026-12-18): `test_commerce_flows.py` (issue and cancel with VAT, partial return with credit note, refund that raises the balance and is capped at the amount paid, an invoice keeps the branch it was created in when issued from another) and `test_pos_e2e.py`. Tested on PostgreSQL (2026-12-23): `test_sale_integrity.py` (full and part returns, paying off an old total with 4 decimals, the seller, two tills syncing at once) and `test_invoice_money.py` (payments, collections, refunds, retries; API only, the web screens are S4).

### REQ-BR-005: Inventory control and stock movement
- Stock-in and stock-out events shall update inventory and preserve audit evidence.

Acceptance criteria:
- Stock-out reduces product quantity and reconciles with invoice or sale data.
- A repeated receive, adjustment or transfer request is recorded once (migration 046, `test_repeated_requests.py`, tested on PostgreSQL 2026-12-24).
- A new invoice may carry a request id: sending it again returns the first draft, and using it for another sale is refused (V45, migration 084, `test_invoice_money.py`, tested on PostgreSQL 2027-01-01).
- Editing only a write-off's note leaves its cost layers alone; a changed paid stock-in keeps its account and, at an unchanged cost, its money (V49, migration 085, `test_stock_edits.py`, tested on PostgreSQL 2027-01-01).
- A movement made from a sale carries the sale's time (till sync, drafts, corrections; `test_movement_dates.py`), and a changed write-off quantity goes back to the batches it came from (migration 086, `test_stock_edits.py`), both tested on PostgreSQL 2027-01-02.
- Failed steps cause transaction rollback rather than partial state.
- Purchases, stock receipts, adjustments, transfers and returns follow the same quantity rule by unit. A return may always bring back all that is left of a line, and a product's unit cannot change to pieces while its stock is not whole (U1).
- Stock is counted in the product's own unit only; a purchase or sale line may be given in packs, such as 2 boxes of 24 (U2, migration 053, `test_product_packs.py`, tested on PostgreSQL 2026-12-25).
- Rounding is a setting of each shop: 0, 1 or 2 decimals for sale lines, purchase lines and the bill total; the difference on a bill is part of sales income (U18, migrations 054 and 055, `test_rounding.py`, tested on PostgreSQL 2026-12-25). The till rounds the same way, and a sale keeps the rounding it was made with, also when it is sent later (U19, `money_test.dart`, `order_sync_test.dart`).
- A shop may sell at prices with VAT inside (off by default): VAT is taken out of the price, each invoice keeps its rule, and Mushak 6.3 states values before VAT (migration 080, `test_vat_inclusive.py`, `money_test.dart`, `receipt_test.dart`).
- A module a shop has turned off (`module_access`) refuses changes through the API; reads stay open. With the till off there is no product download, but sales already made are accepted (`test_module_access.py`).
- A customer is retail or wholesale (a label and filter, no price change) and may have a delivery address; a supplier may have a trade licence number, bank account and mobile wallet, shown on the payment form; both may have up to 20 custom fields (R1, R2, migration 056, `test_party_details.py`, tested on PostgreSQL 2026-12-26).
- Data on the phone (V22): no Android backup or device transfer; a release build accepts only `https`; till customers are in the local database, emptied at sign-out, while unsent sales stay.
- A shop with many products (V25): the phone has no product limit, searches its own database, and downloads only what changed since the last sync.
- POS sync rejects aggregate demand greater than locked, available stock.
- Stock-in can record a batch number and expiry date; dated stock is used first-expiry-first, and stock near expiry can be listed.

Tested on PostgreSQL (2026-11-27): `test_commerce_flows.py` (an issue above stock is refused and changes nothing; stock without cost layers sells at the backfilled cost, migration 033) and `test_pos_e2e.py`.

### REQ-BR-006: Offline POS sync and offline punch
- The system shall support offline mobile sales capture and later synchronization.
- Offline orders shall be validated before insertion.

Acceptance criteria:
- The mobile app calls only routes the API serves, with the tenant and branch the API expects (checked against docs/openapi.json, master plan E4).
- Valid orders sync successfully.
- Invalid payloads are rejected with clear error semantics.
- Mobile tender values are API-compatible, with explicit bKash/Nagad/Rocket choices and zero-settlement credit sales.
- Scanning or typing a product code in the app shows the product and adds it to the sale.
- A scan adds the product at once unless a size or a quantity must be chosen. Checkout shows payment first and keeps "Place order" in view; customer and notes are folded until opened or needed (V37).
- Web: a loading list does not say it is empty (V36). The counter sale adds a new customer by name and phone, the customer code is optional, and forms focus their first field (V38).
- The app shows how many sales wait to be sent and when a send cannot reach the server; the main tabs keep their state (V35).

### REQ-BR-007: Payments and gateways
- The platform shall support Bangladesh payment methods and verify callbacks safely.
- Duplicate callbacks must not create multiple journal or inventory effects.

Acceptance criteria:
- Callback replay is rejected or safely deduplicated.
- Payment state remains consistent with invoice balances.
- Provider callbacks cannot complete payments without provider-authenticated evidence matching transaction, order, amount, currency, and terminal status.
- Gateway callbacks fail closed while provider verification integration is unavailable.

### REQ-BR-008: Reporting and compliance
- The system shall generate tenant-scoped reports and VAT-related outputs.

Acceptance criteria:
- Reports contain only tenant-owned records.
- VAT output matches transaction evidence.
- Inventory-turnover COGS uses recorded inventory cost, not selling price.

Shifts and day-end (U6, migration 058, `test_shifts.py`, tested on PostgreSQL 2026-12-26): one open shift per staff member; closing posts the cash difference; a late sale marks the closed shift and keeps the closing figures; day-end report per branch and cashier with print and Excel; the till opens and closes offline.

Excel import (U11, D11, `test_excel_import.py`, tested on PostgreSQL 2026-12-26): a manager imports products with opening stock, customers and suppliers with opening dues from one `.xlsx` template. The file is checked first; it is saved whole or not at all, and a SKU or code that the shop already has is skipped.

Low stock and stock count (U8, `test_stock_counts.py`, tested on PostgreSQL 2026-12-26): a branch lists its goods at or below the reorder level with a suggested quantity. A stock count is started, entered and reviewed, and a manager approves it; the differences become stock movements and one journal, and sales made after a line was entered are kept. Goods received without a cost take the average cost, then the buying price, and are refused if the product has neither.

Purchases with the supplier's invoice and input VAT (R6) (V2, 2026-12-28, migration 070): when goods arrive, staff enter the supplier's invoice number and date, input VAT per line, other cost (transport, labour), batch and expiry. Other cost is shared over the lines by value into the unit cost. A shop that is VAT registered posts input VAT to `1300`; for any other shop the VAT paid is part of the goods' cost. An order can arrive in parts, and the rest of it can be closed. Mushak 6.1 and part A of 6.10 list received goods only, by the supplier's invoice date; an old purchase shows "VAT not entered", never a guess. A default profit (percent or amount) suggests a sale price when goods are received; it is saved only when the user confirms. Tests: `test_purchase_vat.py`, `test_purchase_receipts.py`.

Security headers and a sign-in limit per account (V9, 2026-12-28, migration 071): the gateways send HSTS and a content security policy, so the browser runs only the shop's own scripts, and hide the API's own documentation. After 5 wrong passwords for one account from one address within 15 minutes, that address waits 15 minutes for that account; after 50 from all addresses within an hour, the account waits 15 minutes everywhere. The answer (429) is the same for a user name that does not exist, and the web and the phone say how many minutes to wait. An admin's password reset clears the account's count. The platform sign-in follows the same rules.

Smaller audit findings (V27, 2026-12-30): a new or changed password is refused when it is a common one or equals the user name or shop address (old passwords keep working); wrong platform admin keys are limited per address and the web keeps the key in memory only; tokens carry a checked issuer and audience (unmarked ones are accepted for one session length after the API starts, so no one is signed out); with `BACKUP_PASSPHRASE` set the local dumps are encrypted too.

Consent and the platform's sales total (V12, 2026-12-28, migration 072): registering a shop needs a tick for the privacy and terms pages; the version and the time are stored on the shop. Shops that existed before are not blocked: their admin sees a notice and can agree on the settings page. The platform's activity report shows a shop's net sales per Bangladesh month only when the shop agreed. Any other shop shows "not agreed"; its total is not read and is in no sum. The pages carry a draft mark until the owner approves the sentences added on 2026-12-28.

Purchase, expense, stock movement, loss and collection reports are built, and every report downloads as Excel and PDF (U14, 2026-12-28).

Sales reports (U9, `test_sales_reports.py`, tested on PostgreSQL 2026-12-26): sales by day, product, category, brand, cashier, branch and payment method, with cost and profit, for any range and branch, and dues by age. Each report's net sales equals account `4000` for the same dates.

Branch papers (R4, migration 061, `test_branch_papers.py`, tested on PostgreSQL 2026-12-27): a sale's 80 mm and till receipts carry the selling branch's address and phone when filled, else the shop's; an old invoice without a branch prints as before. The address on the Mushak 6.3 follows the shop's "Address on 6.3" setting (D46, V31): registered address with a branch line (default), registered alone, or the branch's.

Staff pay (R3, migration 062, `test_staff_pay.py`, tested on PostgreSQL 2026-12-27): staff have contact details, a joining date and a monthly salary. The admin records salary and advances by month; each is an expense paid from the chosen account. Other staff see only a daily "Salary" total in expenses, with no name.

Expense details (R7, migration 063, `test_expense_details.py`, tested on PostgreSQL 2026-12-27): an expense can name a payee and a reference number and carry one receipt photo. A monthly expense is listed when due and recorded by one press, once a month; managers set them up.

Tested (2026-12-24): on PostgreSQL, `test_reports_and_admin.py` checks sales by day against amounts worked out by hand and against the summary (S13, D22): late till sales, returns and refunds on their own days, drafts and cancelled invoices left out, at most 366 days, and the Excel file. It also checks that expense totals cover the whole date range and not one page, and that expiry follows the Bangladesh day at 01:00 (S14). `test_books.py` checks that the trial balance and the balance sheet balance after sales, purchases, stock changes and money at two branches, for several date ranges and per branch, and compares a profit and loss, a balance sheet and a cash book with amounts worked out by hand (T4). `test_party_credit.py` checks customer and supplier statements against what is owed, the credit limit (part paid, manager's override, two invoices issued at once, the shop's default), and that opening dues are owed but are in no sales, purchase, VAT or Mushak report (T5, migration 052).

### REQ-BR-009: Public storefront and marketplace
- Public or storefront flows shall remain scoped to the appropriate tenant.

Acceptance criteria:
- Market listings do not mix different tenant product sets.
- Product listings require explicit product-level public opt-in and use a constrained RLS-safe public query path.

Tested on PostgreSQL (2026-11-27): `test_public_and_lifecycle.py` (marketplace search returns only opted-in products, and a storefront lists only its own) and `test_rls_isolation.py`. Active, trialing and past_due shops are listed (migration 035).

Storefront orders (2026-12-31): when a shop turns them on, a customer orders by name and phone without an account; only opted-in products can be ordered; stock moves only when staff accept. Open orders are capped per phone and per shop. Tested in `test_storefront_orders.py`.

### REQ-BR-010: Admin and platform controls
- Super admin functions shall provide tenant lifecycle management and platform controls.

Acceptance criteria:
- Money-moving tenant endpoints (account transfers, supplier payments) require accountant, manager or admin; staff creation requires admin.
- Only authorized global users can manage platform state.
- Suspended or inactive tenants cannot process new transactions.

Platform billing and closed shops (U15, V17, 2026-12-28, migration 069): the platform admin sets a shop's plan, monthly fee and trial end and records payments by hand; a payment counts once, is cancelled with a reason rather than deleted, and outlives the shop. Cancelling the shop's last payment gives back the status that payment changed (migration 083), and a longer trial takes a never-paid `past_due` shop back to `trialing`. A dry run shows which shops dunning would change before it runs. `TRIAL_DAYS` is empty by default, so a trial has no end. The shop's admin sees plan, paid until and days left on the settings page, with a notice from 7 days before the end. The admin page reminds the owner to delete the data of a shop closed (canceled or deleted) for 90 days; nothing is deleted automatically. Tested on PostgreSQL (`test_platform_billing.py`, `test_closed_shops.py`).

Platform reports (U16, 2026-12-28): the platform admin reads shops, billing, activity and status changes at `/admin/reports` (`GET /v1/admin/reports/*`, also as Excel). No answer holds a shop's customers, prices, costs or stock; its monthly net sales appear only when the shop agreed to the terms (V12). A shop with its own database is read there; one that does not answer is shown as not available.

Tested (2026-11-27): on PostgreSQL, `test_public_and_lifecycle.py` shows suspended, canceled, pending and deleted shops cannot log in or appear in listings, while trialing and past_due shops can. Tested (2026-12-23): `test_reports_and_admin.py` covers, on PostgreSQL, platform admin key checks, suspend and reactivate with their audit row, and the role checks on transfers, supplier payments and staff create.

## Risks and assumptions
- The repo contains both completed and incomplete areas; the spec must not claim production readiness without verification.
- Some documents use different architecture descriptions; the issue is resolved by treating the code and requirement docs as evidence, not as an automatic proof of completion.
- Test coverage is not yet fully implemented across all domains.
- Approved bKash/Nagad verification API contracts are not currently available. Those callbacks must fail closed; verified provider integration remains a release gate.

## Approved decisions (2026-10-20)
- Offline `amount_paid` is the actual collection; omitted means unpaid; overpayment is rejected; zero collection creates no settlement. The selected POS tender is retained on the invoice. Credit requires zero collection. Unpaid finalized sales use an issued invoice status distinct from draft.
- Mobile MFS is represented by separate bKash, Nagad, and Rocket values. Gateway initiation support is a separate capability.
- Marketplace visibility defaults off per product and requires an explicit opt-in.
- POS stock checks aggregate repeated product lines while holding row locks.
- Product stock is present and non-negative in both fresh schema initialization and the forward migration; product categories are tenant-qualified.
- COGS for inventory turnover is based on stock-movement cost evidence.

## Approved decisions (2026-12-23)
- Variants are linked products, each with its own SKU, barcode, price and stock.
- A product without a selling price is not sent to the till.
- Stock with an expiry date is used first-expiry-first, shop-wide.
- Every staff request checks the staff row: a disabled account or a changed role applies at once, and a password reset ends open sessions. Staff tokens last 12 hours by default (`STAFF_SESSION_HOURS`). Built and tested on PostgreSQL (`test_staff_access.py`).
- Corrections (U13, 2026-12-27, migration 066): a wrong entry is never overwritten. A manager or admin cancels an expense, collection, counter payment or supplier payment with a reason (a salary payment: admin only); the row stays, struck through, and its journal is posted reversed on that day. The admin edits these, account transfers and hand stock changes: the old row is cancelled and a new one replaces it. Editing an issued invoice issues a new one and cancels the old. The reversal of an edited entry (an invoice too) is dated as the old entry, so a past period's figures stay right, and the change log keeps who, when, the old and new values and the reason (D54); a plain cancellation stays dated on the day it is made. Draft purchase orders are changed, and unpaid draft or sent ones cancelled. Expense categories are added, renamed and switched off; an unused product category is deleted. Staff change their own password. Online payments are corrected by refund only.
- Error reports (V8, 2026-12-28, migration 068): unhandled API errors and time-limit failures, and errors from the web and the phone (`POST /v1/tenant/errors`, limited at the gateway), are grouped in `platform.error_reports` without request bodies, headers, tokens, query strings, names, phone numbers or amounts; the platform admin lists them and marks them done. The outside check is set up by the owner (`docs/DEPLOY.md`).
- A cashier sells, collects dues and takes returns; prices, stock, deletes and cancelling an issued invoice need a manager (D7). The API lets cashiers take payments, collect dues and refund returns (S3); the web and the mobile app hide what a role may not do (S6); the API enforces the same limits (S7), checked for every role on the real routes in `tests/integration/test_role_matrix.py`. The buying price reads as null for a cashier.
- Staff always picks the invoice when collecting a due (D8): the API requires it (S3) and the web form offers the customer's unpaid invoices and unpaid till sales (S4). Old records enter the accounts as one opening entry (D9). Weighed goods sell in decimals, and boxes can be sold by the piece (D10). D9 is built (T3). Of D10 the API takes decimal quantities (U1) and boxes on purchases, stock receipts and invoices (U2, migration 053) and the mobile app both (U3).
- Excel import before the pilot (D11), an APK signed with the owner's own key (D12), an owner's screen for the change log (D13, built 2026-12-26), and asking how goods without a purchase order were paid (D14). The APK is signed with the owner's key (V7, 2026-12-30); asking about goods without a purchase order is not built yet; the staff member's name is already recorded in the log (S5).
- 2026-12-24: the pilot waits for all sessions, the leftover record details (R1 to R8) and the VAT consultant (D15). Staff salary and its payments are recorded, staff NID is not (D16). One BIN per shop, with an address and phone per branch (D17). An expense can carry one small receipt photo (D18). Staff pay, branch papers and expense details are built.
- 2026-12-28 (D37, changes the line above): the pilot starts with one shop not registered for VAT, on the onrender.com address, without waiting for V3; V3 comes before any VAT shop and X4 before a second shop. D38 to D43 (shop settings for VAT registration, default profit, sales before or after returns and old-price ages; staff may change a price while selling; old and new invoice link) are planned in U14, V2 and V10.
- 2026-12-29 (D44 to D48; a VAT consultant still has to confirm them, V3): VAT is worked out after the bill discount (built, V30: the discount is shared over the lines before VAT; saved invoices do not change; a till that is not updated is accepted at the total it charged). Built (V31, migration 078, `test_mushak_621.py`, `test_mushak_63.py`, `test_branch_papers.py`): the VAT forms (D45, with the 6.2.1 book), the address on Mushak 6.3 (D46) and whether a till receipt is the 6.3 (D47) are settings of a VAT-registered shop. Built (V32, 2026-12-31, D53, migration 082, `test_advances.py`): a VAT-registered shop takes an advance on a draft sale, VAT on it is charged then with its own Mushak 6.3, and the sale charges the rest; money with no sale named gets no VAT until the consultant says otherwise. Papers of a shop not registered for VAT do not name Mushak (built, V29).
- 2026-12-29 (D35, built, V19): public sign-up is limited per address with reserved names and optional owner approval; certificates only for existing shops; the payment gateway is called outside any transaction.
- 2026-12-29 (D36, built, V21): shops' gateway secrets are saved encrypted under `SECRETS_KEY`, only the admin sets them and no answer returns them (web form on Settings, 2026-12-30; the account IDs are returned to the admin only); the images install one hashed lock file without test packages.
- 2026-12-30 (V15, V20, V26, migration 079): how long a staff sign-in lasts (default 12 hours), the database pool size, the query time limit, the online payment hold and the gateway rate limits are settings; shops with their own database share a bounded number of pools. The gateways serve HTTPS only on a real domain, hide their version, limit bodies to 2 MB and keep checkout and payment notice signatures out of their logs; the API writes no access log. A former platform owner's staff account in a shop is switched off when the new owner signs in there. The API can run several worker processes, and a load check (`apps/api/scripts/load_check.py`) times the main operations against a p95 under 1 s at 10 users.
- The rules above are checked together by one shop day, end to end through the API (`tests/integration/test_shop_day.py`, S9, 2026-12-24). Since T6 the day has a purchase, a supplier payment and an expense too, and ends with a check of the books; `test_check_books.py` does the same after 200 random events. Two more days there (U10, 2026-12-30) are a grocery (kg, a box of packs, expiry batches, a credit sale and its collection) and a cloth shop (variants, cloth by the goj, discounts, a return and an exchange), each closing its drawer with no difference and passing the check of the books; `apps/shopper-web/e2e/shop-day.spec.ts` takes both kinds of shop through the web screens on a stubbed API. Selling offline on a real phone is not checked yet (X7).

## Traceability
- Source requirement file: [docs/ShopperRequirements.md](../../../docs/ShopperRequirements.md)
- Implementation evidence: [apps/api](../../../apps/api)
- Status tracking: [tasks.md](tasks.md); open work: [master plan](../../../docs/superpowers/plans/2026-11-13-master-plan.md)
- Verification status: automated evidence in apps/api/tests (unit and integration) and the web and mobile suites; see tasks.md and the [task history](../../../docs/archive/2026-12-24-tasks-history.md)
