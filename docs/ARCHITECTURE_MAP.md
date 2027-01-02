# Shopper Platform — Architecture Map

> **Last Updated:** 2026-12-19
> **Rule:** Always update this map as the last step of any structural change.

---

## Table of Contents

1. [High-Level Architecture](#1-high-level-architecture)
2. [API Service (Python / FastAPI)](#2-api-service)
3. [Web Frontend (Angular 21)](#3-web-frontend)
    - [3.1 App Layout & Routing](#31-app-layout--routing)
    - [3.2 Core Services & Interceptors](#32-core-services--interceptors)
    - [3.3 Feature Components (UI Layer)](#33-feature-components-ui-layer)
    - [3.4 Mobile POS UI (Flutter)](#34-mobile-pos-ui-flutter)
    - [3.5 HTTP Interceptors](#35-http-interceptors)
    - [3.6 Feature Components](#36-feature-components)
4. [Mobile App (Flutter / Dart)](#4-mobile-app)
    - [4.1 Domain Entities](#41-domain-entities)
    - [4.2 Domain Repositories](#42-domain-repositories-contracts)
    - [4.3 Domain Use Cases](#43-domain-use-cases)
    - [4.4 Core Layer](#44-core-layer)
    - [4.5 BLoC Layer (State Management)](#45-bloc-layer-state-management)
    - [4.6 Data Layer (Sources & Repositories)](#46-data-layer-sources--repositories)
    - [4.8 Global UI Widgets](#48-global-ui-widgets-theming--base)
    - [4.9 Data Display & List Widgets](#49-data-display--list-widgets)
    - [4.10 Layout & Spacer Widgets](#410-layout--spacer-widgets)
5. [Database Schema (PostgreSQL)](#5-database-schema)
6. [Test Suites](#6-test-suites)
7. [Dependency Injection Maps](#7-dependency-injection-maps)
8. [Cross-Service Dependency Matrix](#8-cross-service-dependency-matrix)
9. [Form Controls Inventory](#9-form-controls-inventory)
10. [UI Layer File Inventory](#10-ui-layer-file-inventory)

---

## 1. High-Level Architecture

```mermaid
graph TB
    subgraph "Client Layer"
        WEB["Angular Web (shopper-web)"]
        MOB["Flutter Mobile (shopper-mobile)"]
    end
    subgraph "API Layer"
        API["FastAPI (apps/api)"]
        REDIS["Redis (optional, health check only)"]
    end
    subgraph "Data Layer"
        PG["PostgreSQL"]
        PG_PLATFORM["platform schema"]
        PG_TENANT["tenant_data schema"]
    end
    WEB -->|HTTP + X-Shopper-Tenant| API
    MOB -->|HTTP + Bearer Token| API
    API --> PG
    API --> REDIS
    PG --- PG_PLATFORM
    PG --- PG_TENANT
```

### Tech Stack Summary

| API | Python 3.11+, FastAPI, asyncpg, Pydantic v2 | `apps/api/` |
| Web FE | Angular 21, TypeScript, Transloco i18n | `apps/shopper-web/` |
| Mobile | Flutter/Dart, BLoC, Drift (SQLite), GetIt DI | `shopper-mobile/` |
| Database | PostgreSQL 15+, RLS, uuid-ossp, citext | `database/` |
| Cache | Redis (async, optional) | via `redis_client.py` |
| Infra | Docker Compose, OpenResty, nightly backups (`infra/backup`); or Render and Neon in one container | `infra/`, `docker-compose.yml`, `render.yaml` |

---

## 2. API Service

**Root:** `apps/api/`

### 2.1 Configuration

#### `config.py` — class `Settings(BaseSettings)`
| Property | Type | Default | Description |
|----------|------|---------|-------------|
| `testing` | `bool` | `False` | Test mode flag |
| `integration_test` | `bool` | `False` | Integration test flag |
| `database_url` | `str` | `postgresql://...` | App DB connection |
| `migrate_database_url` | `str \| None` | `None` | Migrate-role DB connection |
| `platform_root_domain` | `str \| None` | `None` | Multi-tenant domain root |
| `storefront_public_base_url` | `str \| None` | `None` | Root of the shops' links; follows `platform_root_domain` when empty |
| `superuser_username`, `superuser_password_hash` | `str` | `""` | Platform owner's login; required outside tests |
| `staff_session_hours` | `int` | `12` | How long a staff sign-in lasts (1 to 24) |
| `db_pool_size` | `int` | `10` | Connections of each database pool (2 to 50) |
| `web_concurrency` | `int` | `1` | API worker processes (1 to 16) |
| `db_own_pool_limit` | `int` | `10` | Shops' own database pools open at once per worker (1 to 100) |
| `db_query_timeout_seconds` | `int` | `30` | Longest one query may take (5 to 90) |
| `payment_hold_minutes` | `int` | `30` | How long an online payment holds its invoice (15 to 120) |
| `cors_allow_origins` | `str` | `""` | CORS origins CSV; empty is none with a real root domain, `*` without one |
| `shopper_admin_api_key` | `str \| None` | `None` | Platform admin API key |
| `redis_url` | `str \| None` | `None` | Redis connection (health check only) |
| `sslcommerz_store_id` | `str \| None` | `None` | SSLCommerz store ID |
| `sslcommerz_store_password` | `str \| None` | `None` | SSLCommerz password |
| `secrets_key` | `str \| None` | `None` | Fernet key for shops' own gateway secrets |

**Methods:**
- `empty_str_to_none(v)` — field validator
- `cors_origins_list() -> list[str]` — parse CORS origins
- `normalize_dsn(dsn) -> str` — strip `+asyncpg` suffix

**Functions:**
- `get_settings() -> Settings` — cached singleton
- `clear_settings_cache() -> None` — bust cache (tests)

---

### 2.2 Pydantic Schemas (`schemas/`)

| Schema | Extends | Key Fields | Used By |
|--------|---------|------------|---------|
| `ProductBase` | `BaseModel` | `sku`, `name_en`, `name_bn`, `unit`, `buy_price`, `sell_price`, `mrp`, `vat_rate_pct`, `category_id` | Create |
| `ProductCreate` | `ProductBase` | *(inherits all)* | `POST /products` |
| `ProductUpdate` | `BaseModel` | all optional: `name_en/bn`, `unit`, prices, `is_active` | `PATCH /products/{id}` |
| `ProductOut` | `BaseModel` | `id`, `tenant_id` + all product fields + `barcode`, `qr_payload`, timestamps | Response |
| `CustomerBase` | `BaseModel` | `code`, `name_en/bn`, `phone`, `email`, `billing_address_en/bn`, `bin`, `nid`, `tin` | Create |
| `CustomerCreate` | `CustomerBase` | *(inherits all)*; `code` optional (next `C` number) | `POST /customers` |
| `CustomerUpdate` | `BaseModel` | all optional customer fields | Update |
| `CustomerOut` | `BaseModel` | `id`, `tenant_id` + customer fields + `created_at` | Response |
| `TenantSettingsOut` | `BaseModel` | `tenant_id`, `theme_id`, `default_language`, `logo_url`, `legal_title_en/bn`, `bin`, `default_vat_rate_pct`, `module_access`, timestamps | Response |
| `PaymentCreate` | `BaseModel` | `gateway` (enum), `amount`, `currency`, `description`, `order_id` | `POST /payments` |
| `PaymentOut` | `BaseModel` | `id`, `gateway`, `amount`, `currency`, `status`, `gateway_transaction_id`, timestamps | Response |
| `InvoiceOut` | `BaseModel` | `id`, `tenant_id`, `branch_id`, `invoice_no`, `buyer_name_en`, `phone`, `buyer_address_en`, `buyer_bin`, `buyer_nid`, `buyer_tin`, `buyer_number_missing`, `grand_total`, `balance_due`, `refund_due`, `status` | Response; the public checkout route leaves out `phone` and every `buyer_` field |
| `InvoiceLineOut` | `BaseModel` | `id`, `description`, `qty`, `unit_price`, `vat_rate_pct`, `line_vat` | Response |
| `BranchCreate` / `BranchUpdate` / `BranchOut` | `BaseModel` | `id`, `name`, `code`, `is_main`, `is_active`, `created_at`, `address_en`, `address_bn`, `phone`, `manager_id` | `/v1/tenant/branches` |
| `StockValuationOut` | `BaseModel` | `sku`, `name_en`, `qty`, `wac_cost`, `total_valuation` | Report |
| `VATRegisterOut` | `BaseModel` | `mushak_form`, `invoice_no`, `taxable_value`, `vat_amount` | Report |
| `BusinessAnalyticsOut` | `BaseModel` | `itr`, `eoq_recommendations[]` | Report |
| `StorefrontProductOut` | `BaseModel` | `id`, `sku`, `name_en/bn`, prices (no `buy_price`), `barcode`, `qr_payload` | Public catalog |
| `StorefrontProductListResponse` | `BaseModel` | `tenant`, `products[]`, `total` | Response |
| `InventoryAgingItem` | `BaseModel` | `sku`, `name_en/bn`, `unit`, `sell_price`, `reference_date`, `days_idle`, `bucket` | Report |
| `InventoryAgingReportOut` | `BaseModel` | `as_of`, `items[]`, `summary{}` | Response |

**Enums:**
- `PaymentGateway` — `sslcommerz`, `bkash`, `nagad`, `rocket`
- `InventoryAgingBucket` — `"0_30"`, `"31_60"`, `"61_90"`, `"90_plus"` (Literal)

---

### 2.3 Routers (API Endpoints)

#### `products.py` — prefix `/v1/tenant/products`
| Method | Path | Function | Deps |
|--------|------|----------|------|
| `GET` | `` | `list_products` | `tenant`, `schemas` |
| `GET` | `/{product_id}` | `get_product` | `tenant`, `schemas` |
| `POST` | `` | `create_product` | `tenant`, `schemas`, `codes`, `deps` |
| `PATCH` | `/{product_id}` | `update_product` | `tenant`, `schemas` |
| `DELETE` | `/{product_id}` | `delete_product` | `tenant` |
| `POST` | `/labels` | price tag PDF (`services/price_tags.py`) | roll or A4 |
| `POST` | `/{product_id}/variants` | create linked size and colour variants | |
| `GET`, `POST` | `/{product_id}/packs` | list and add packs (box, carton) | managers add |
| `PATCH` | `/{product_id}/packs/{pack_id}` | change or switch off a pack | managers |
| `GET`, `POST` | `/categories` | list and add product categories | |
| `GET` | `/brands` | shared brands (`services/brand_data.py`) and the shop's own, with manufacturer | `StaffDep` |

#### `catalog.py` — prefix `/v1/tenant/catalog`
| Method | Path | Purpose | Auth |
|--------|------|---------|------|
| `GET` | `` | shared catalog (`services/catalog_data.py`; branded items in `services/brand_data.py`) | `ManagerDep` |
| `POST` | `/import` | import all, categories or SKUs, and expense categories | `ManagerDep` |

**Helper:** `_row_to_out(row) -> ProductOut`

#### `audit.py` — prefix `/v1/tenant/audit`
| Method | Path | Who | What |
|---|---|---|---|
| GET | `` | admin | Change log, 25 a page; filters staff, kind, text, dates, sales |

#### `imports.py` — prefix `/v1/tenant/import`
| Method | Path | Purpose | Auth |
|--------|------|---------|------|
| `GET` | `/template` | the Excel template (`services/excel_import.py`) | `ManagerDep` |
| `POST` | `` | check an `.xlsx` of at most 1 MB (`dry_run`, the default), or save it all or nothing | `ManagerDep` |

#### `customers.py` — prefix `/v1/tenant/customers`
| Method | Path | Function |
|--------|------|----------|
| `GET` | `` | `list_customers`; `?customer_type=retail` or `wholesale` |
| `POST` | `` | `create_customer` |
| `PATCH` | `/{customer_id}` | `update_customer` (credit terms: `ManagerDep` rule inside, 403) |
| `POST` | `/{customer_id}/opening-due` | set or correct what was owed before Shopper (`ManagerDep`, `request_id`) |
| `GET` | `/{customer_id}/statement` | `customer_statement` (`date_from`, `date_to`, at most 366 days; `format=pdf`, `lang=en` or `bn`; `StaffDep`) |
| `GET` | `/collections` | `list_collections` (with `unapplied_amount`) |
| `POST` | `/collections` | `create_collection` on one chosen invoice (`invoice_id`, `request_id` required); lowers its due and links a till sale without a customer. Posts the money account against AR `1100` |
| `POST` | `/collections/{collection_id}/apply` | `apply_collection`: tie an old collection to an invoice (`AccountantDep`) |

#### `payments.py` — prefix `/v1/tenant/payments`
| Method | Path | Function | Notes |
|--------|------|----------|-------|
| `POST` | `` | `create_payment` | initiate gateway + insert pending |
| `POST` | `/ipn/{gateway}` | `handle_ipn` | IPN webhook (form + JSON) |
| `GET` | `/review` | `list_payment_reviews` | `ManagerDep` review queue |
| `POST` | `/{payment_id}/resolve-review` | `resolve_payment_review` | `ManagerDep` resolve mismatch |
| `POST` | `/{payment_id}/refunds` | `create_refund` | `ManagerDep` record refund |
| `GET` | `/{payment_id}/refunds` | `list_refunds` | `StaffDep` list payment refunds |

**Classes:**
- `PaymentGatewayInterface(ABC)` — methods: `initiate_payment()`, `verify_ipn()`, `ipn_payment_status()`
- `SSLCommerzGateway(PaymentGatewayInterface)` — props: `store_id`, `store_password`

**Helpers:** `_get_gateway()`, `_decimal_or_none()`, `_ipn_payload_dict()`, `_ipn_refs()`

#### `settings.py` — prefix `/v1/tenant/settings`
| Method | Path | Function | Auth |
|--------|------|----------|------|
| `GET` | `` | `get_tenant_settings` | `StaffDep` |
| `PATCH` | `` | `update_tenant_settings` | `ManagerDep` |
| `POST` | `/terms` | agree to the privacy and terms pages for the shop | `AdminDep` |
| `GET` | `/data-export` | `export_shop_data`: ZIP of everything the shop owns (`services/shop_export.py`) | `AdminDep` |

#### `auth.py`, `pos.py`, `marketplace.py`
| Router | Endpoint | Function | Notes |
|--------|----------|----------|-------|
| `/v1/tenant/auth` | `POST /login` | `login` | `{username, password}` → JWT |
| `/v1/tenant/pos` | `GET /sync` | `pos_sync_data` | `branch_id`, `default_vat_rate_pct`, `cashier_discount_limit_pct`, `catalog_note_hours`, `catalog_warn_hours`, `phone_sale_days`, `buyer_number_from`, `customers`, categories, products (with brand, manufacturer, unit, `allow_decimal` and `packs`) |
| `/v1/tenant/pos` | `POST /offline-punch` | `pos_offline_punch` | Stores `branch_id` on invoice; takes `customerId` or `newCustomer`; records `review_flags`; answers `server_ids` (phone id to invoice id) and `server_time` |
| `/v1/marketplace` | `GET /search` | `search_marketplace` | Lists active, trialing, past_due |

#### `storefront.py` — prefix `/v1/storefront`
| Method | Path | Function | Query Params |
|--------|------|----------|------|
| `GET` | `/products` | `storefront_products` | `q`, `limit`, `offset`; also returns the shop's ordering settings |
| `POST` | `/orders` | `place_order` (`orders.py`) | public; name and phone, no account |
| `GET` | `/checkout/{invoice_id}` | `get_checkout_invoice` | `t`, `e` |
| `POST` | `/checkout/{invoice_id}/pay` | `initiate_checkout_payment` | — |
| `POST` | `/checkout/return/{status}` | `checkout_gateway_return` | redirects to `/checkout/result` |

#### `orders.py` — prefix `/v1/tenant/orders`
| Method | Path | Auth |
|--------|------|------|
| `GET` | `` | any staff; `status` filter |
| `POST` | `/{id}/accept` | any staff; makes and issues the invoice, takes stock |
| `POST` | `/{id}/reject` | any staff |
| `POST` | `/{id}/progress` | any staff |

#### `branches.py` — prefix `/v1/tenant/branches`
| Method | Path | Function | Auth |
|--------|------|----------|------|
| `GET` | `` | `list_branches` | `StaffDep` |
| `POST` | `` | `create_branch` | `AdminDep` |
| `PATCH` | `/{branch_id}` | `update_branch` | `AdminDep` |

#### `reports.py` — prefix `/v1/tenant/reports`
| Method | Path | Function |
|--------|------|----------|
| `GET` | `/inventory-aging` | `inventory_aging_report` |
| `GET` | `/stock-valuation` | `stock_valuation_report` |
| `GET` | `/vat-register` | `vat_register_report` |
| `GET` | `/vat-register/export/excel` | `vat_register_excel_export` |
| `GET` | `/business-analytics` | `business_analytics_report` |
| `GET` | `/summary` | `sales_summary` (`date_from`, `date_to`: sales, returns, due, money by method, stock value, `review_count`: till sales to check) |
| `GET` | `/sales-by-day` | `sales_by_day` (`date_from`, `date_to`, at most 366 days; `format=xlsx` for Excel; same totals as `/summary`; `branch_id`, net sales, cost and profit) |
| `GET` | `/sales` | `sales_report` (`by` = product, category, brand, cashier, branch or method; `date_from`, `date_to`, `branch_id`, `format=xlsx`; `services/sales_report.py`) |
| `GET` | `/due-ages` | `due_ages_report` (`branch_id`, `format=xlsx`) |
| `GET` | `/mushak-6-10` | `mushak_6_10_report` |
| `GET` | `/mushak-6-1` | `mushak_6_1_report` |
| `GET` | `/mushak-6-2-1` | purchase and sale book per product (`services/purchase_sale_book.py`) |

#### `books.py` — prefix `/v1/tenant/books`
All `AccountantDep`, read from `ledger_entries` by `entry_date`; `date_from`, `date_to`, optional `branch_id`, `format=xlsx` for Excel.
| Method | Path | Function |
|--------|------|----------|
| `GET` | `/trial-balance` | `trial_balance` (per account: before, debits, credits, closing debit or credit) |
| `GET` | `/profit-loss` | `profit_loss` (`4000` less `5000`, expenses by category, `5002`) |
| `GET` | `/balance-sheet` | `balance_sheet` (at the end of `date_to`; profit before and in the dates under equity) |
| `GET` | `/ledger` | `ledger_view` (`account`, default `1000`: the cash book; `limit`, `offset`; at most 366 days) |

#### `inventory.py` — prefix `/v1/tenant/inventory`
| Method | Path | Function | Description |
|--------|------|----------|-------------|
| `POST` | `/receive` | `stock_receive` | Increase stock (gift/purchase) |
| `POST` | `/adjust` | `stock_adjust` | Decrease stock (damage/return) |
| `POST` | `/transfer` | `create_stock_transfer` | recorded in `stock_transactions`. All three stock routes take an optional `request_id`: a repeat returns the first answer, another use of the id is 409 |
| `GET` | `/batches` | batches of one SKU | `?sku` |
| `GET` | `/low-stock` | goods at or below the reorder level | per branch, with a suggested quantity |
| `POST` `GET` | `/counts` | start and list stock counts | |
| `GET` | `/counts/{id}` | one count with differences | |
| `PUT` | `/counts/{id}/lines` | enter counted quantities | |
| `POST` | `/counts/{id}/approve`, `/cancel` | approve or cancel | manager |
| `GET` | `/expiring` | stock expiring soon | `?days`, counted from the Bangladesh day |
| `PATCH` | `/batches/{id}` | edit batch number or expiry date | |
| `GET` | `/history` | `get_inventory_history` | Audit trail of all movements |
| `GET` | `/transfer/{tx_id}/mushak-6-5` | `get_mushak_6_5_pdf` | Mushak 6.5 Stock Transfer PDF |

#### `procurement.py` — prefix `/v1/tenant/procurement`
| Method | Path | Function | Description |
|--------|------|----------|-------------|
| `POST` | `/po` | `create_purchase_order` | Draft PO |
| `POST` | `/po/{id}/receive` | `receive_po` | Receive all or part of an order, with the supplier's invoice, input VAT and other cost (`services/purchase_receipts.py`) |
| `POST` | `/po/{id}/close` | `close_purchase_order` | Close the rest of a partly received order |
| `POST` | `/payments` | `record_supplier_payment` | AP Tracking; optional `request_id`, compared with every field including `payment_no` and `ref_no` |
| `POST` | `/returns` | `create_purchase_return` | Mushak 6.8 (Debit Note); optional `request_id`, compared with order, items and branch |

#### `admin.py` — prefix `/v1/admin`
| Method | Path | Function | Auth |
|--------|------|----------|------|
| `GET` | `/tenants` | `list_tenants` | `X-Shopper-Admin-Key` |
| `PATCH` | `/tenants/{id}/status` | `set_tenant_status` | `X-Shopper-Admin-Key` |
| `POST` | `/tenants/provision-db` | `provision_dedicated_db` | `X-Shopper-Admin-Key` |
| `POST` | `/tenants/migrate` | `migrate_tenant` | `X-Shopper-Admin-Key` |
| `GET` | `/tenants/{id}/export` | `export_tenant_data` | `X-Shopper-Admin-Key` |
| `GET` | `/tenants/{id}/billing` | `shop_billing` (`routers/platform_billing.py`) | `X-Shopper-Admin-Key` |
| `PATCH` | `/tenants/{id}/billing` | plan, monthly fee, trial end | `X-Shopper-Admin-Key` |
| `POST` | `/tenants/{id}/payments` | record a payment (`request_id`); `/{payment_id}/cancel` cancels it | `X-Shopper-Admin-Key` |
| `GET` | `/reports/shops`, `/billing`, `/activity`, `/changes` | platform reports, `format=json\|xlsx` (`routers/platform_reports.py`) | `X-Shopper-Admin-Key` |

#### `registration.py` — prefix `/v1/register`
| Method | Path | Function | Description |
|--------|------|----------|-------------|
| `POST` | `` | `register_tenant` | Self-service onboarding: limited per address, reserved names refused, `pending` when `REGISTRATION_APPROVAL` |
| `GET` | `/certificate-allowed?domain=` | `certificate_allowed` | OpenResty asks before it gets a certificate |

#### `suppliers.py` — prefix `/v1/tenant/suppliers`
| Method | Path | Function |
|--------|------|----------|
| `GET`  | `` | `list_suppliers` |
| `POST` | `` | `create_supplier` (typed `SupplierCreate`; blank `name_bn` takes `name_en`) |
| `PATCH` | `/{supplier_id}` | `update_supplier` |
| `POST` | `/{supplier_id}/opening-due` | set or correct what was owed before Shopper (`ManagerDep`, `request_id`) |
| `GET` | `/{supplier_id}/statement` | `supplier_statement` (as the customer's; `AccountantDep`) |

#### `staff.py` — prefix `/v1/tenant/staff`
| Method | Path | Function |
|--------|------|----------|
| `GET`  | `` | `list_staff` |
| `POST` | `` | `create_staff` |
| `PATCH` | `/{staff_id}` | `update_staff` (admin only: name, role, active, branch) |
| `GET` | `/pay` | `staff_pay` (admin only: salary, paid and left for a `month`) |
| `POST` | `/{staff_id}/payments` | `pay_staff` (admin only: salary or advance, posted as an expense; `request_id`) |

#### `expenses.py` — prefix `/v1/tenant/expenses`
| Method | Path | Function |
|--------|------|----------|
| `GET`  | `/categories` | `list_categories` |
| `GET` | `` | `list_expenses` (`date_from`, `date_to`, `limit`, `offset`; `total` and `by_category` are of the whole range) |
| `POST` | `` | `create_expense` (debit Operating Expenses `5001`, credit the account it was paid from; optional `request_id`) |
| `PUT`, `GET` | `/{expense_id}/receipt` | one photo per expense (JPEG, PNG or WebP by content, up to 300 kB; all staff add, managers replace) |
| `GET` | `/templates`, `/templates/due` | monthly expenses, and those not yet recorded this month |
| `POST`, `PUT` | `/templates`, `/templates/{template_id}` | create or change one (`ManagerDep`) |
| `POST` | `/templates/{template_id}/record` | record this month's, amount open to change; once a month |

#### `accounts.py` — prefix `/v1/tenant/accounts`
| Method | Path | Function | Description |
|--------|------|----------|-------------|
| `GET`  | `` | `list_accounts` | COA View |
| `POST` | `/transfer` | `transfer_funds` | Double-entry journal; optional `request_id`, so a repeat returns the first transfer |
| `POST` | `/opening` | `set_opening_money` | Admin only: cash, bank and wallet at the end of a day; posts the difference to `3000` |

#### `maintenance.py` — prefix `/v1/tenant/maintenance`
| Method | Path | Function | Description |
|--------|------|----------|-------------|
| `POST` | `/ledger-reconcile` | `reconcile_ledger_balances` | Self-healing account balances |
| `GET`  | `/health` | `health_check` | Deep connectivity verify |

### 🕒 Mobile Synchronization Architecture
The mobile app operates on an **Offline-First** principle with an **ACK-First** sync pattern.
- **Local DB**: Drift (SQLite) with schema version 14 (6 adds the product's manufacturer; 7 decimal quantities, packs and the seller of a sale; 8 the order's rounding; 9 its customer; 13 till customers; 14 catalog categories and indexes on product name, barcode and SKU). Product search, barcode and paging are local queries (`AppDatabase.queryProducts`). The catalog sync asks only for changes since the last one; a full download happens on first use, for another shop or branch, and on "refresh all".
- **Sync Model**:
  - **Orders**: Atomic local stock deduction followed by `offline-punch` API call.
  - **Stock Adjustments**: Unsynced changes in `stock_adjustments` table are batch-processed via `SyncAdjustmentsUseCase`.
- **Conflict Resolution**: Last-write-wins with server timestamp override.

### 📦 Component Mapping

#### `invoices.py` — prefix `/v1/tenant/invoices`
| Method | Path | Function | Notes |
|--------|------|----------|-------|
| `GET` | `` | `list_invoices` | Includes `branch_id` |
| `GET` | `/{id}` | `get_invoice` | Includes `branch_id` and lines |
| `POST` | `` | `create_invoice` | `BranchDep` stored in `branch_id`; an optional `request_id` sent again returns the first draft |
| `POST` | `/{id}/issue` | `issue_invoice` | Deducts stock from `invoice.branch_id`; stores the buyer; from 200,000 the customer needs a BIN, NID or TIN |
| `POST` | `/{id}/buyer` | `set_missing_buyer` | Fills in the buyer of a sale without a number (accountant or above); a manager may also correct a stored number. Follows into the 6.3 and 6.7 register lines |
| `POST` | `/{id}/cancel` | `cancel_invoice` | Restocks to `invoice.branch_id`; an issued invoice needs a manager |

#### `advances.py` — prefix `/v1/tenant/invoices`
| Method | Path | Handler |
|---|---|---|
| `GET` | `/{id}/advances` | `list_advances` |
| `POST` | `/{id}/advances` | `take_advance` (draft of a VAT registered shop; `request_id`) |
| `POST` | `/{id}/advances/{advance_id}/return` | `return_advance` (manager; reverses the VAT) |
| `GET` | `/{id}/advances/{advance_id}/mushak` | `get_advance_mushak_pdf` |

#### `invoice_returns.py` — prefix `/v1/tenant/invoices`
| Method | Path | Function | Notes |
|--------|------|----------|-------|
| `POST` | `/returns` | `create_sales_return` | Mushak 6.7 + restock to `invoice.branch_id`; optional `request_id`, so a repeat returns the first credit note |

#### `invoice_payments.py` — prefix `/v1/tenant/invoices`
| Method | Path | Function | Notes |
|--------|------|----------|-------|
| `POST` | `/{id}/checkout-link` | `create_checkout_link` | Signed pay link |
| `GET` | `/{id}/qr` | `get_invoice_qr` | Signed storefront QR PNG |
| `GET` | `/{id}/bangla-qr` | `get_invoice_bangla_qr` | The shop's Bangla QR with what is due, PNG; 204 when none |
| `GET` | `/{id}/mushak` | `get_invoice_mushak_pdf` | Mushak 6.3 PDF |
| `POST` | `/{id}/payments` | `take_payment` | counter payment, never above the balance |
| `POST` | `/{id}/refunds` | `refund_invoice` | at most `refund_due` |

`list_invoices` filters: `customer_id`, `no_customer`, `unpaid`, `q` (number, buyer or customer name, phone), `status`, `review` (till sales marked for checking), `date_from`, `date_to` (Bangladesh days); newest first, then by id. `POST /returns` takes an optional `refund` that gives back the whole `refund_due` in the same transaction. Money requests carry a `request_id`; a repeat returns the first result.

#### `quotations.py` — prefix `/v1/tenant/quotations`
| Method | Path | Function | Notes |
|--------|------|----------|-------|
| `GET` | `` | `list_quotations` | `status`: open, expired or invoiced |
| `POST` | `` | `create_quotation` | `request_id`; no stock, no ledger entry |
| `GET` | `/{id}` | `get_quotation` | |
| `GET` | `/{id}/pdf` | `get_quotation_pdf` | `services/quotation_pdf.py`; not a VAT invoice |
| `POST` | `/{id}/invoice` | `make_invoice` | One draft invoice at the quoted prices; 409 when expired unless `accept_expired` |

#### `serials.py` — prefix `/v1/tenant/serials`
| Method | Path | Function | Notes |
|--------|------|----------|-------|
| `GET` | `` | search_serials | Search by number |
| `GET` | `/missing` | list_missing | Sale lines without all their numbers |
| `GET` | `/unnumbered` | list_unnumbered | Stock without numbers |
| `GET` | `/{serial_id}` | serial_history | Supplier, bills, customer, warranty end |
| `POST` | `/register` | register_serials | Numbers for pieces already in stock; manager |
| `POST` | `/lines/{line_id}` | fill_missing | Numbers for a sale that came without; manager |
| `PATCH` | `/{serial_id}` | rename_serial | Manager |
| `POST` | `/{serial_id}/take-off` | take_off | Manager; stock does not change |

#### `vat_deductions.py` — prefix `/v1/tenant/vat-deductions`
| Method | Path | Function | Notes |
|--------|------|----------|-------|
| `GET` | `` | list | Register for a period, 50 per page, oldest first; `format`: Excel or PDF |
| `POST` | `` | create | `request_id`; also a supplier payment by `vat_deducted` (no cash moves); voided through procurement payments |
| `GET` | `/candidates` | candidates | Supplier invoices received with VAT, and what is already deducted |
| `POST` | `/{id}/certificate` | issue | Gives the `VDS-` number once |
| `GET` | `/{id}/pdf` | pdf | `services/mushak66_pdf.py` |

#### `receipts.py` — prefix `/v1/tenant/receipts`
| Method | Path | Function | Notes |
|--------|------|----------|-------|
| `GET` | `/{id}` | `get_thermal_receipt` | Text receipt: shop header, cashier, lines, discount, VAT, total, received, due |
| `GET` | `/{id}/pdf` | `get_pdf_receipt` | The same as a PDF, in English or Bangla (`?lang=bn`) |

**Request Bodies:**
- `TenantStatusBody` — `status: Literal["pending","active","suspended","deleted","trialing","past_due","canceled"]`
- `ProvisionDedicatedDBBody` — `tenant_id: UUID`, `database_name: str`

---

### 2.4 Core Modules

#### `tenant_context.py`
| Function | Signature | Description |
|----------|-----------|-------------|
| `subdomain_from_request` | `(Request) -> str \| None` | Reads `X-Shopper-Tenant` header or host |
| `resolve_tenant_id` | `(Pool, str) -> dict` | SQL lookup `platform.tenants` |
| `tenant_transaction` | `(Pool, UUID) -> AsyncContextManager[Connection]` | Sets `app.tenant_id` GUC |

#### `host_tenant.py`
| Function | Signature |
|----------|-----------|
| `subdomain_from_host` | `(host, platform_root_domain) -> str \| None` |

#### `utils/codes.py`
| Function | Signature | Description |
|----------|-----------|-------------|
| `barcode_for_sku` | `(sku) -> str` | Code128-friendly barcode |
| `qr_payload_for_product` | `(base, subdomain, sku) -> str` | Storefront URL |

#### `dependencies.py`
| Type | Name |
|------|------|
| `SettingsDep` | `Annotated[Settings, Depends(configure_settings)]` |

#### `redis_client.py` (in `apps/api/`)
| Function | Description |
|----------|-------------|
| `build_ipn_idempotency_key` | Generates `shopper:ipn:v1:{sub}:{gw}:{ref}` |
| `connect_redis` | Async connect with ping |
| `close_redis` | Graceful close |
| `ipn_already_processed` | Check replay suppression key |
| `ipn_record_processed` | Set replay suppression key with TTL |

#### Corrections (U13), all under `/v1/tenant`
| Method | Path | Does |
|---|---|---|
| `POST` | `/{expenses, customers/collections, invoices/payments, procurement/payments}/{id}/void` | cancel a money entry (manager or admin; salary payment admin) |
| `PATCH` | the same paths without `/void` | admin edit: the old entry is cancelled and a new one replaces it. The expense, collection, supplier payment and transfer lists and the stock history return only the new one, with the old ones in `earlier` |
| `GET`, `PATCH` | `/accounts/transfers`, `/accounts/transfers/{id}` | list and edit transfers |
| `PATCH` | `/inventory/changes/{tx_id}` | admin edit of a hand stock change |
| `POST` | `/invoices/{id}/replace` | admin correction of an issued invoice |
| `PATCH`, `POST` | `/procurement/po/{id}`, `/procurement/po/{id}/cancel` | change a draft; cancel an unpaid order |
| `POST`, `PATCH` | `/expenses/categories` | add, rename, switch off |
| `PATCH`, `DELETE` | `/products/categories/{id}` | rename; delete an unused one |
| `POST` | `/auth/password` | staff change their own password; returns a new token |

#### `core/dependencies.py`, `core/db.py`, & `services/*`
| Module | Symbols | Description |
|--------|---------|-------------|
| `core/dependencies.py` | `StaffDep`, `AccountantDep`, `ManagerDep`, `AdminDep`, `BranchDep` | Role & branch enforcement (`X-Shopper-Branch`) |
| `core/db.py` | `init_pools`, `close_pools`, `OwnPool` | App/migrate pools reset to `None` on shutdown; shops' own database pools are capped per worker (`db_own_pool_limit`, idle ones closed) |
| `services/stock.py` | `lock_products`, `lock_levels`, `main_branch_id`, `record_movement` | Per-branch stock updates & lock ordering |
| `services/invoice_lines.py` | `_calculate_invoice_totals`, `share_discount`, `line_discounts`, `_split_discount`, `_write_sales_vat_lines`, `_restock_at_sale_cost`, `_insert_refund`, `_read_invoice`, `_row_to_out` | Invoice line sums, VAT lines, restock, refunds and answers shared by the three invoice routers |
| `services/buyer.py` | `require_number`, `buyer_on_paper`, `store_buyer`, `store_late_buyer`, `link_customer` | Buyer details on invoices and the 200,000 rule (number checks in `core/tax_numbers.py`) |
| `routers/platform_billing.py` | platform billing | `/v1/admin/tenants/{id}/billing` and `/payments` (admin key), `GET /v1/tenant/billing` (`AdminDep`) |
| `routers/platform_reports.py` | platform reports | `GET /v1/admin/reports/shops`, `billing`, `activity`, `changes` (admin key, read only) |
| `services/login_limit.py` | sign-in limit | Counts wrong sign-ins per account and address outside the request's transaction; used by shop and platform sign-in, cleared by a password reset; also limits wrong admin keys per address |
| `services/password_rules.py` | password rules | Refuses a new or changed password that is common (`common_passwords.txt`) or equals the user name or shop address |
| `services/error_reports.py`, `routers/error_reports.py` | error cleaning and storing | `POST /v1/tenant/errors` (`StaffDep`), `GET /v1/admin/errors`, `POST /v1/admin/errors/{id}/done` |
| `routers/platform_info.py`, `schemas/platform_info.py` | `platform_info` | `GET /v1/platform-info`, without signing in: the seven `OPERATOR_*` settings and nothing else. The web's legal pages show them |
| `services/party.py` | `CUSTOMER`, `SUPPLIER`, `parties_with_dues`, `lock_customers`, `credit_exceeded`, `set_opening_due`, `read_statement` | What a customer or supplier owes or is owed, credit limit, opening dues, statement |
| `services/voids.py` | the `/void` and edit routes use it | Cancel or replace a saved money entry: reversed journal (dated today for a cancel, as the old entry for an edit), `replaces_id`, one request counted once |
| `services/sales_report.py` | `shares`, `sales_by`, `daily_income`, `due_ages` | Sales in groups from the ledger's amounts, and customer dues by age |
| `services/purchase_sale_book.py` | the `/mushak-6-2-1` report | Opening stock, purchases, sales and closing stock per product (Mushak 6.2.1) |
| `services/report_files.py` | `send` and the report translations | Every report as an Excel or PDF file with the shop's name, in English or Bangla |
| `services/units.py` | `allows_decimal`, `check_qty`, `require_qty`, `line_money`, `format_qty` | Quantities by unit (3 decimals for weighed goods, named in English or Bangla, else whole), the price of a sale line in whole paisa, quantities on papers |
| `services/packs.py` | `check_line`, `find_pack`, `require_active`, `piece_price`, `paper_qty`, `paper_price` | Lines given in packs (box, carton), turned into the product's own unit |
| `services/serials.py` | `add`, `take`, `sell`, `give_back`, `release_invoice`, `undo_movement`, `check_left` | Every change to a serial number: in, sold, returned, moved, written off; called by each route that moves stock |
| `services/shop_export.py` | `write_shop_export`, `is_secret`, `safe_cell` | The shop's own data as a ZIP of CSV files, without secrets |
| `services/statement_pdf.py` | `StatementDep`, `answer_statement`, `statement_pdf` | Statement as JSON or PDF; one font per word, Bangla letters joined with `uharfbuzz` |
| `services/ledger.py` | `post`, `post_sale`, `post_money`, `post_pair`, `post_stock`, `post_purchase_return`, `money_account`, `LedgerError` | One balanced journal per event, posted last in the transaction. When money is taken at another branch than the invoice's, `1900` balances each branch |
| `services/payment_settlement.py` | `PENDING_PAYMENT_HOLD`, `reserve_invoice_payment`, `lock_invoice`, `drawer_branch`, `settle_invoice`, `once_per_request`, `refund_due` | Payment reservations, counter settlements, refund limit; `once_per_request` reruns a write whose equal request got in at the same moment |
| `services/checkout_link.py` | `new_checkout_link` | Signed pay-link tokens |

#### `core/modules.py`
| Symbol | Description |
|--------|-------------|
| `require_module(key)`, `require_pos_module` | Refuse changes (403) to a module the shop turned off; reads stay open. The `pos` one guards only the till's product download |

#### `core/storefront_url.py` & `scripts/`
| Symbol | Description |
|--------|-------------|
| `tenant_storefront_url` | Builds host-style tenant storefront/gateway return URLs |
| `export_openapi.py` | Exports FastAPI OpenAPI schema to `docs/openapi.json` |
| `load_check.py` | Load check at 1, 10 and 50 users (median, p95, errors), local server on `shopper_verify` only; how to run in DEPLOY "Load check" |
| `check_books.py` | `check_shop` compares a shop's ledger with its records; run as a script it checks every shop, read only (exit 0, 1 or 2); `--line-rounding` sets the rounding allowed on `1200` |

#### `core/superuser.py`
| Function | Signature | Description |
|----------|-----------|-------------|
| `is_superuser_login` | `(username, password, settings) -> bool` | Checks the super user's name and password hash from the settings; the hash check always runs |
| `is_reserved_username` | `(username, settings) -> bool` | The super user's name in any letter case; shop sign-in never checks its stored staff row |
| `reject_reserved_username` | `(username, settings) -> None` | 400 when a normal user would take the super user's name |
| `ensure_superuser_staff` | `async (conn, tenant_id, settings) -> UUID` | Creates or repairs the super user's admin staff row in a shop; switches off a former owner's row |

#### `services/shop_print.py`, `core/clock.py`
Shop header, footer, payment lines and logo for printed papers (receipts and Mushak 6.3); Bangladesh dates and sale time.

#### `main.py`
| Symbol | Description |
|--------|-------------|
| `RequestContextFilter` | Logging filter: `tenant_id`, `trace_id` context vars |
| `lifespan()` | App startup/shutdown: pools + Redis |
| `tenant_context()` | HTTP middleware: resolve subdomain, set context vars |
| `app` | FastAPI instance with all routers (including `branches`) |

---

## 3. Web Frontend

**Root:** `apps/shopper-web/src/app/`

### 3.1 App Layout & Routing

| File | Component / Class | Description |
|------|---------|-------------|
| `app.component.ts` | `AppComponent` | Root shell with language selector (`setLang`) |
| `app.component.html` | Template | Main layout, `<router-outlet>`, navigation links |
| `app.component.scss` | Styles | Global root styles |
| `app.config.ts` | Config | Providers: `provideRouter`, `provideHttpClient`, `provideTransloco` |
| `app.routes.ts` | `routes` | `/login` and `/` load eagerly; every other page is a lazy `loadComponent` chunk. Public: `/register`, `/marketplace`, `/shop`, `/checkout/*`, `/admin/tenants`, `/admin/reports`. Staff: products, orders, invoices, inventory, payments, procurement, suppliers, expenses, accounting, reports, customers, staff, branches, settings |

### 3.2 Core Services & Interceptors

#### Internationalization (`core/i18n/`)
| File | Class | Purpose |
|------|-------|---------|
| `core/shop-date.ts` | `shopToday` | Today in Bangladesh, for date filters and expiry |
| `locale.service.ts` | `LocaleService` | BDT formatting, language hydration, text direction |

#### Multi-Tenancy (`core/tenant/`)
| File | Class / Fn | Purpose |
|------|-------|---------|
| `tenant-settings.service.ts` | `TenantSettingsService` | Fetch/update tenant theme, logo, VAT, and `module_access` |
| `tenant-settings.store.ts` | `TenantSettingsStore` | Signal store for logged-in tenant settings |
| `theme.service.ts` | `ThemeService` | Manage 12 dynamic themes via CSS variables |
| `tenant-bootstrap.ts` | `tenantBootstrap` | App init: set `data-theme` and default language |

#### Auth, Navigation & Guards (`core/auth/`, `core/nav/`)
| File | Symbol | Purpose |
|------|--------|---------|
| `auth/auth.service.ts` | `AuthService` | Session JWT storage (`shopper.token`) & `role()` signal |
| `auth/auth.guard.ts` | `authGuard` | Redirects unauthenticated staff routes to `/login` |
| `nav/nav-items.ts` | `NAV_ITEMS`, `visibleNav`, `MANAGER_ROLES`, `OFFICE_ROLES`, `isManager` | Role- and module-filtered nav links; `app.routes.ts` guards the same pages with the same role lists |
| `nav/module.guard.ts` | `moduleGuard`, `roleGuard` | Route guards for modules and roles |
| `nav/unsaved-changes.guard.ts` | `unsavedChangesGuard` | Confirms leaving `/settings` with unsaved changes |

#### Networking (`core/http/`)
| File | Function | Header Injection |
|------|----------|-----------------|
| `shopper-admin.interceptor.ts` | `shopperAdminInterceptor` | `X-Shopper-Admin-Key` (session) |
| `shopper-tenant.interceptor.ts` | `shopperTenantInterceptor` | `X-Shopper-Tenant` (env/host) |

#### Shared Components (`shared/components/`)
| File | Component | Purpose |
|------|-----------|---------|
| `shopper-button.component.ts` | `ShopperButtonComponent` | Reusable button with variants |
| `shopper-data-grid.component.ts`| `ShopperDataGridComponent` | Reusable data table with sorting/pagination |
| `date-range.component.ts` | `DateRangeComponent` | Two dates and quick ranges (week from Saturday), in Bangladesh days |
| `due-reminder.component.ts` | `DueReminderComponent`, `mobileNumber` | WhatsApp and SMS links with a due reminder written in; nothing is sent by Shopper |
| `party-statement.component.ts` | `PartyStatementComponent` | Statement of a customer or supplier, with PDF in both languages |
| `custom-fields.component.ts` | `CustomFieldsComponent` | Up to 20 own name and value fields, on the customer and supplier forms |
| `opening-due.component.ts` | `OpeningDueComponent` | Enter or correct an opening due (managers) |
| `api-health-status.component.ts` | `ApiHealthStatusComponent` | Header badge from `GET /health` (ok, degraded, down) |

### 3.3 Feature Components (UI Layer)

#### Products Feature (`features/products/`)
| File | Component / Service | Purpose |
|------|---|---|
| `products-page.component.ts` | `ProductsPageComponent` | Manage product list state and creation form |
| `products-page.component.html` | Template | Grid form (SKU, Name, Price, VAT) + Product Table |
| `product.service.ts` | `ProductService` | CRUD API wrapper for products |
| `product-edit.component.ts` | `ProductEditComponent` | Full product edit: details, category, supplier, custom fields |
| `catalog-page.component.ts`, `catalog.service.ts` | `CatalogPageComponent` | `/products/catalog`: import from the shared catalog |
| `settings/import-page.component.ts` | `ImportPageComponent` | `/import`: Excel import of products, customers and suppliers |

#### Admin Feature (`features/admin/`)
| File | Component / Service | Purpose |
|------|---|---|
| `admin-tenants.component.ts` | `AdminTenantsComponent` | Platform-level tenant status management |
| `admin-tenants.component.html` | Template | Admin key input field + Tenant list with status dropdowns |
| `admin-platform.service.ts` | `AdminPlatformService` | Admin-only platform API wrapper |
| `admin-billing.component.ts` | `AdminBillingComponent` | One shop's plan, trial end and payments |
| `admin-closed-shops.component.ts` | `AdminClosedShopsComponent` | Reminder to delete closed shops' data |
| `admin-reports.component.ts` | `AdminReportsComponent` | `/admin/reports`: the four platform reports with Excel downloads |
| `shop-billing.component.ts` | `ShopBillingComponent` | The shop admin's own plan, on the settings page |
| `data-download.component.ts` | `DataDownloadComponent` | The admin downloads the shop's data, on the settings page |

#### Home Feature (`features/home/`)
| File | Component | Purpose |
|------|---|---|
| `home.component.ts` | `HomeComponent` | Welcome panel, this month's totals and a notice of till sales to check, for the office roles |
| `home.component.html` | Template | Public landing content |

#### Invoices Feature (`features/invoices/`)
| File | Component | Purpose |
|------|-----------|---------|
| `invoices-page.component.ts` | `InvoicesPageComponent` | Sales ledger, returns with refund and Mushak 6.3 preview |
| `features/quotations/quotations-page.component.ts` | `QuotationsPageComponent` | Quotations by status, PDF, make the draft invoice |
| `features/vat-deductions/vat-deductions-page.component.ts` | `VatDeductionsPageComponent` | VAT deducted from suppliers, the Mushak 6.6 certificate, register |
| `features/serials/serials-page.component.ts` | `SerialsPageComponent` | Find a serial number, its history, correct it, fill in missing numbers |
| `invoice-form.component.ts` | `InvoiceFormComponent` | Counter sale: many lines by search or scanner, packs, one discount, save as draft or sell and take payment |
| `invoice-money.component.ts` | `InvoiceMoneyComponent` | Issue a draft with an optional payment, take a payment or give a refund on one invoice |

#### Reports Feature (`features/reports/`)
| File | Component | Purpose |
|------|-----------|---------|
| `reports-page.component.ts` | `ReportsPageComponent` | Tabs: sales, sales by group, dues, activity, accounts, stock value, aging, VAT registers, analytics |
| `sales-by-day.component.ts` | `SalesByDayComponent` | Sales, returns, VAT, money and dues per day; a day opens its invoices |
| `sales-breakdown.component.ts`, `due-ages.component.ts` | `SalesBreakdownComponent`, `DueAgesComponent` | Sales by product, category, brand, cashier, branch or method; dues by age |
| `report-branch.component.ts` | `ReportBranchComponent` | Branch choice of the sales reports |
| `activity-reports.component.ts` | `ActivityReportsComponent` | Purchases, expenses, stock movements, stock losses and collections; Excel and PDF |
| `books.component.ts` | `BooksComponent` | Profit and loss, balance sheet, cash book, trial balance; branch choice, Excel and PDF |

#### Accounting Feature (`features/accounting/`)
| File | Component | Purpose |
|------|-----------|---------|
| `accounting-page.component.ts` | `AccountingPageComponent` | Chart of accounts, transfers, opening balances (admin) |

#### Procurement Feature (`features/procurement/`)
| File | Component | Purpose |
|------|-----------|---------|
| `procurement-page.component.ts` | `ProcurementPageComponent` | PO Lifecycle and Debit Notes |
| `receive-form.component.ts` | `ReceiveFormComponent` | Goods arriving: supplier invoice, VAT, other cost, batch, expiry |

#### Inventory Feature (`features/inventory/`)
| File | Component | Purpose |
|------|-----------|---------|
| `inventory-page.component.ts` | `InventoryPageComponent` | Non-monetary stock audit log |
| `expiry-panel.component.ts` | `ExpiryPanelComponent` | Stock expiring soon |

### 3.4 Mobile POS UI (Flutter)
| Path | Component / Screen | Purpose |
|------|-----------|---------|
| `screens/home_screen.dart` | `HomeScreen` | Activity dashboard & quick actions; stock adjustment only for a manager or admin; `RefusedAdjustmentsNotice` |
| `screens/products_screen.dart`| `ProductsScreen`| Product catalog with the manufacturer on each tile, searchable by name, code, brand or manufacturer, with a scan button |
| `screens/scan_screen.dart` | `ScanScreen` | `/scan`: camera or typed code, product details with brand and manufacturer, choice of pack; adds at once when there is nothing to choose, with a button to the cart |
| `widgets/quantity_pad.dart` | `askQuantity`, `askPrice` | Quantity of weighed goods, or the money to spend; another price for one cart line |
| `widgets/catalog_age_notice.dart` | `CatalogAgeNotice` | How old the prices are, on products, scan and checkout; Refresh when they are too old |
| `widgets/phone_sales_note.dart` | `PhoneSalesNote`, `phoneSales`, `phoneSalesText` | How many days of sales are on this phone, and that older ones are on the web (`core/phone_sales.dart`) |
| `core/money.dart` | `lineMoney`, `vatOf`, `roundBill`, `qtyForMoney`, `SaleLine` | Exact line money and bill rounding, by the value table shared with the API |
| `core/receipt.dart` | `buildReceipt`, `receiptText`, `receiptImages` | The till's receipt for 58 and 80 mm paper, used by checkout and the sales register ("Copy") |
| `screens/cart_screen.dart` | `CartScreen` | Subtotal & adjustment view |
| `screens/checkout_screen.dart`| `CheckoutScreen`| Multi-payment and Credit completion; bill discount (manager sign-in above the cashier limit) and customer by phone |
| `screens/inventory_screen.dart`| `InventoryScreen`| Manual stock adjustments (Damaged, Gift), manager or admin only |
| `screens/daily_sales_register_screen.dart`| `DailySalesRegisterScreen`| Offline-to-Online transaction audit |
| `screens/reports_screen.dart` | `ReportsScreen` | Reports hub: links to the four report screens below |
| `screens/inventory_summary_screen.dart` | `InventorySummaryScreen` | Stock value from the local catalog |
| `screens/vat_report_screen.dart` | `VatReportScreen` | Mushak 6.3 totals from local orders |
| `screens/business_analytics_screen.dart` | `BusinessAnalyticsScreen` | Sales and reorder figures from local orders and products |
| `screens/settings_screen.dart`| `SettingsScreen`| Theme, language, Bluetooth printer, logout (asks before dropping unsynced sales) |

### 3.5 HTTP Interceptors

| File | Name | Trigger | Header |
|------|------|---------|--------|
| `shopper-admin.interceptor.ts` | `shopperAdminInterceptor` | URL contains `/v1/admin` | `X-Shopper-Admin-Key` from memory (`setAdminKey`); gone after a reload |
| `shopper-tenant.interceptor.ts` | `shopperTenantInterceptor` | All requests | `X-Shopper-Tenant` from env `devTenantSubdomain` |

**Functions:** `adminKey()`, `setAdminKey(value)`

### 3.6 Feature Components

#### `features/products/product.service.ts` — `ProductService`
| Method | Return | Endpoint |
|--------|--------|----------|
| `list()` | `Observable<Product[]>` | `GET /v1/tenant/products` |
| `create(body)` | `Observable<Product>` | `POST /v1/tenant/products` |
| `deactivate(id)` | `Observable<void>` | `DELETE /v1/tenant/products/{id}` |

**Interfaces:**
- `Product` — `id`, `tenant_id`, `category_id`, `sku`, `name_en/bn`, `description_en/bn`, `unit`, `buy_price`, `sell_price`, `mrp`, `vat_rate_pct`, `barcode`, `qr_payload`, `is_active`, timestamps
- `ProductCreateBody` — `sku`, `name_en`, `name_bn`, optional: `unit`, `sell_price`, `vat_rate_pct`

#### `features/products/products-page.component.ts` — `ProductsPageComponent`
| Signal / Property | Type | Description |
|---|---|---|
| `items` | `Signal<Product[]>` | Product list |
| `loadError` | `Signal<string \| null>` | Error key |
| `saving` | `Signal<boolean>` | Submit in-progress |
| `formError` | `Signal<string \| null>` | Form error key |
| `sku`, `nameEn`, `nameBn` | `string` | Form inputs |
| `sellPrice` | `number \| null` | Form input |
| `vatRate` | `number` | Form input (default 0) |

| Method | Description |
|--------|-------------|
| `reload()` | Fetch products |
| `labelName(p)` | Bilingual name |
| `submit()` | Validate + create product |
| `deactivate(p)` | Confirm + soft-delete |

#### `features/admin/admin-platform.service.ts` — `AdminPlatformService`
| Method | Return | Endpoint |
|--------|--------|----------|
| `listTenants()` | `Observable<PlatformTenantRow[]>` | `GET /v1/admin/tenants` |
| `setTenantStatus(id, status)` | `Observable<PlatformTenantRow>` | `PATCH /v1/admin/tenants/{id}/status` |

**Interfaces/Types:**
- `PlatformTenantRow` — `id`, `subdomain`, `display_name_en/bn`, `status`, `dedicated_database_name`, timestamps
- `TenantLifecycleStatus` — `'pending' | 'active' | 'suspended' | 'deleted'`

#### `features/admin/admin-tenants.component.ts` — `AdminTenantsComponent`
| Signal / Property | Type |
|---|---|
| `items` | `Signal<PlatformTenantRow[]>` |
| `loadError` | `Signal<string \| null>` |
| `keySaved` | `Signal<boolean>` |
| `savingId` | `Signal<string \| null>` |
| `adminKeyInput` | `string` |

| Method | Description |
|--------|-------------|
| `saveKey()` | Keep the admin key in memory |
| `clearKey()` | Remove admin key |
| `reload()` | Fetch tenants |
| `statuses()` | Return all lifecycle statuses |
| `onStatusChange(row, status)` | Update tenant status via API |

#### `features/home/home.component.ts` — `HomeComponent`
- Simple landing page component

---

## 4. Mobile App

**Root:** `shopper-mobile/lib/`

### 4.1 Domain Entities

#### `domain/entities/product.dart`

**class `Product` extends `Equatable`**
| Property | Type | Description |
|----------|------|-------------|
| `id` | `String` | Product ID |
| `name` | `String` | Product name |
| `description` | `String?` | |
| `barcode` | `String?` | |
| `sku` | `String?` | |
| `price` | `double` | Base selling price |
| `costPrice` | `double?` | Purchase cost |
| `sellPrice` | `double?` | Promotional price |
| `category` | `String?` | |
| `brand` | `String?` | |
| `manufacturer` | `String?` | |
| `imageUrl` | `String?` | Main image |
| `stockQuantity` | `int` | |
| `minStockLevel` | `int?` | |
| `isActive` | `bool` | |
| `isTaxable` | `bool` | |
| `taxRate` | `double?` | |
| `unit` | `String?` | |
| `color` | `String?` | |
| `size` | `String?` | |
| `attributes` | `Map<String, dynamic>?` | Flexible key-value |
| `specifications` | `Map<String, dynamic>?` | Technical specs |
| `images` | `List<String>?` | Additional images |
| `variants` | `List<ProductVariant>?` | |
| `createdAt` | `DateTime` | |
| `updatedAt` | `DateTime` | |

| Getter / Method | Return |
|---|---|
| `effectivePrice` | `double` — sellPrice ?? price |
| `discountAmount` | `double?` |
| `discountPercentage` | `double?` |
| `allImages` | `List<String>` |
| `formattedAttributes` | `String` |
| `hasAttribute(key)` | `bool` |
| `getAttribute(key)` | `dynamic` |
| `hasVariants` | `bool` |
| `getVariantsByAttribute(key, value)` | `List<ProductVariant>` |
| `isLowStock` | `bool` |
| `isOutOfStock` | `bool` |
| `validate()` | `ValidationResult` |

**Factory constructors:** `Product.clothing(...)`, `Product.electronics(...)`, `Product.food(...)`

---

**class `ProductCategory` extends `Equatable`**
| Property | Type |
|----------|------|
| `id`, `name` | `String` |
| `description`, `imageUrl` | `String?` |
| `isActive` | `bool` |
| `createdAt` | `DateTime` |

Methods: `validate()`

---

**class `ProductVariant` extends `Equatable`**
| Property | Type |
|----------|------|
| `id`, `productId` | `String` |
| `sku`, `barcode`, `imageUrl` | `String?` |
| `attributes` | `Map<String, String>` |
| `priceModifier` | `double?` |
| `stockQuantity` | `int` |
| `isActive` | `bool` |
| `createdAt`, `updatedAt` | `DateTime` |

Methods: `displayName` (getter), `getEffectivePrice(basePrice)`, `validate()`

---

#### `domain/entities/user.dart`

**class `User` extends `Equatable`**
| Property | Type |
|----------|------|
| `id`, `email`, `name`, `role` | `String` |
| `phone` | `String?` |
| `isActive` | `bool` |
| `createdAt`, `updatedAt` | `DateTime` |

Methods: `validate()`  
Allowed roles: `admin`, `manager`, `cashier`, `staff`

**class `AuthToken` extends `Equatable`**
| Property | Type |
|----------|------|
| `accessToken`, `tokenType` | `String` |
| `refreshToken` | `String?` |
| `expiresAt` | `DateTime?` |

Getters: `isExpired`

---

#### `domain/entities/cart.dart`

**class `CartItem` extends `Equatable`**
| Property | Type |
|----------|------|
| `id` | `String` |
| `product` | `Product` |
| `quantity` | `double` |
| `unitPrice` | `double` |
| `discount` | `double?` |
| `notes` | `String?` |
| `addedAt` | `DateTime` |

Getters: `subtotal`, `totalDiscount`  
Methods: `copyWith(...)`, `validate()`

**class `Cart` extends `Equatable`**
| Property | Type |
|----------|------|
| `id` | `String` |
| `items` | `List<CartItem>` |
| `createdAt`, `updatedAt` | `DateTime` |

Getters: `subtotal`, `totalDiscount`, `total`, `totalItems`, `isEmpty`  
Methods: `copyWith(...)`, `validate()`

---

#### `domain/entities/order.dart`

**enum `OrderStatus`** — `pending`, `confirmed`, `preparing`, `ready`, `completed`, `cancelled`, `refunded`  
**enum `PaymentStatus`** — `pending`, `paid`, `failed`, `refunded`

**class `OrderItem` extends `Equatable`**
| Property | Type |
|----------|------|
| `id`, `productId`, `productName` | `String` |
| `quantity` | `double` |
| `unitPrice` | `double` |
| `discount`, `taxAmount` | `double?` |
| `notes` | `String?` |

Getters: `subtotal`, `totalDiscount`, `total`

**class `Order` extends `Equatable`**
| Property | Type |
|----------|------|
| `id`, `orderNumber` | `String` |
| `items` | `List<OrderItem>` |
| `subtotal`, `total` | `double` |
| `discount`, `taxAmount` | `double?` |
| `status` | `OrderStatus` |
| `paymentStatus` | `PaymentStatus` |
| `customerName`, `customerPhone`, `notes` | `String?` |
| `createdAt`, `updatedAt` | `DateTime` |

Getters: `totalItems`, `isCompleted`, `isPaid`

**class `OrderSummary` extends `Equatable`**
| Property | Type |
|----------|------|
| `totalOrders`, `pendingOrders`, `completedOrders` | `int` |
| `totalRevenue` | `double` |
| `date` | `DateTime` |

Methods: `validate()`

---

#### `domain/entities/settings.dart`

**enum `ThemeMode`** — `system`, `light`, `dark`  
**enum `Language`** — `english` (`en`), `bengali` (`bn`)

**class `AppSettings` extends `Equatable`**
| Property | Type | Default |
|----------|------|---------|
| `themeMode` | `ThemeMode` | `system` |
| `language` | `Language` | `english` |
| `enableBiometric` | `bool` | `false` |
| `enableNotifications` | `bool` | `true` |
| `enableSound` | `bool` | `true` |
| `enableVibration` | `bool` | `true` |
| `autoSync` | `bool` | `true` |
| `syncIntervalMinutes` | `int` | `15` |
| `printerAddress` | `String?` | `null` |
| `receiptPrinterType` | `String?` | `null` |
| `paperWidthMm` | `int` | `58` |
| `enableAutoBackup` | `bool` | `true` |
| `backupIntervalDays` | `int` | `7` |
| `currencySymbol` | `String` | `'৳'` |
| `decimalPlaces` | `int` | `2` |

---

#### `core/services/printer_service.dart`

**class `PrinterService`**
- `connect(address)` — Bluetooth/IP connection
- `disconnect()`
- `printReceipt(rows, paperMm)` — prints the rows of `core/receipt.dart` as text, or as images when they hold Bangla letters
- `isConnected` (getter)

Methods: `copyWith(...)`, `validate()`

---

### 4.2 Domain Repositories (Contracts)

| Repository | Methods |
|------------|---------|
| `AuthRepository` | `login({tenant, username, password})`, `logout()`, `getCurrentUser()`, `refreshToken(token)`, `isLoggedIn()`, `authStateChanges` (Stream) |
| `ProductRepository` | `getProducts(..., refreshAll)`, `getProductById(id)`, `searchProducts(query)`, `getCategories()`, `syncProducts()`, `getLocalProducts()`, `cacheProducts(list)`, `watchLocalProducts()` (Stream) |
| `CartRepository` | `getCart()`, `addToCart(...)`, `updateCartItem(...)`, `removeFromCart(id)`, `clearCart()`, `watchCart()` (Stream), `getCartItemCount()` |
| `OrderRepository` | `createOrder(cart, ...)`, `getOrders(...)`, `getOrderById(id)`, `updateOrderStatus(id, status)`, `getOrderSummary(date)`, `syncOrders()` (returns `SyncResult`: synced and rejected sales), `cacheOrders(list)`. A sync without errors also removes old sent sales, at most once a day |
| `SettingsRepository` | `getSettings()`, `updateSettings(settings)`, `resetSettings()`, `watchSettings()` (Stream) |

---

### 4.3 Domain Use Cases

| Use Case | Params Class | Input Fields | Repository | Output |
|----------|-------------|-------------|------------|--------|
| `LoginUseCase` | `LoginParams` | `tenant`, `username`, `password` | `AuthRepository` | `AuthToken` |
| `LogoutUseCase` | `NoParams` | — | `AuthRepository` | `void` |
| `GetProductsUseCase` | `GetProductsParams` | `limit?`, `offset?`, `category?`, `searchQuery?` | `ProductRepository` | `List<Product>` |
| `SearchProductsUseCase` | `SearchProductsParams` | `query` | `ProductRepository` | `List<Product>` |
| `AddToCartUseCase` | `AddToCartParams` | `productId`, `quantity`, `discount?`, `notes?` | `CartRepository` | `Cart` |
| `GetCartUseCase` | `NoParams` | — | `CartRepository` | `Cart` |
| `ChangePackUseCase` | `ChangePackParams` | `cartItemId`, `packId?` | `CartRepository` | `Cart` |
| `UpdateCartItemUseCase` | `UpdateCartItemParams` | `cartItemId`, `quantity?`, `discount?`, `notes?` | `CartRepository` | `Cart` |
| `RemoveFromCartUseCase` | `RemoveFromCartParams` | `cartItemId` | `CartRepository` | `Cart` |
| `ClearCartUseCase` | `NoParams` | — | `CartRepository` | `Cart` |
| `CreateOrderUseCase` | `CreateOrderParams` | `cart`, `customerName?`, `customerPhone?`, `customerId?`, `newCustomer`, `notes?` | `OrderRepository` | `Order` |
| `GetOrdersUseCase` | `GetOrdersParams` | `limit?`, `offset?`, `status?`, `startDate?`, `endDate?` | `OrderRepository` | `List<Order>` |
| `GetSettingsUseCase` | `NoParams` | — | `SettingsRepository` | `AppSettings` |
| `UpdateSettingsUseCase` | `UpdateSettingsParams` | `settings` | `SettingsRepository` | `void` |

> All use cases implement `UseCase<Type, Params>` (returns `Either<Failure, Type>`). All params classes with input validation call `validate()` before repository call.

---

### 4.4 Core Layer

#### `core/error/failures.dart` — Failure Hierarchy

| Class | Constructor Args |
|-------|-----------------|
| `Failure` (abstract) | `message`, `errors?`, `code?` |
| `ServerFailure` | `message`, `code?` |
| `NetworkFailure` | `message`, `code?` |
| `CacheFailure` | `message`, `code?` |
| `AuthFailure` | `message`, `code?` |
| `ValidationFailure` | `errors: List<String>`, `code?` |
| `BusinessLogicFailure` | `message`, `code?` |
| `UnknownFailure` | `message`, `code?` |

#### `core/localized_text.dart`
- `productName(l10n, product)`: the Bangla name in Bangla, else the English one
- `errorText(l10n, message)`: what a screen shows for a failure message

#### `core/usecase/usecase.dart`
- `UseCase<Type, Params>` (abstract) — `call(Params) -> Future<Either<Failure, Type>>`
- `NoParams` extends `Equatable`

#### `core/validation/validation.dart`

**class `ValidationResult`**
| Factory / Method | Description |
|---|---|
| `ValidationResult.valid()` | No errors |
| `ValidationResult.invalid(errors)` | With error list |
| `merge(other)` | Combine results |

**class `ValidationUtils`** — static methods:
`validateRequired`, `validateMinLength`, `validateMaxLength`, `validateLengthRange`, `validatePositiveNumber`, `validateNonNegativeNumber`, `validateNonNegativeInteger`, `validatePrice`, `validatePercentage`, `validateEmail`, `validatePhone`, `validateUrl`, `validateBarcode`, `validateDateNotInFuture`, `validateDateNotInPast`, `validateDateNotTooOld`

---

### 4.5 BLoC Layer (State Management)

**Root:** `shopper-mobile/lib/core/bloc/`

#### `AuthBloc` (Events, States)
| Events | States | Dependencies |
|--------|--------|--------------|
| `LoginRequested({tenant, username, password})` | `AuthInitial` | `LoginUseCase` |
| `LogoutRequested` | `AuthLoading` | `LogoutUseCase` |
| `AuthStatusChecked` | `AuthAuthenticated` / `AuthUnauthenticated` / `AuthError(message)` | |

#### `ProductsBloc`
| Events | States | Dependencies |
|--------|--------|--------------|
| `ProductsLoaded(limit?, offset?, category?, searchQuery?)` | `ProductsInitial` | `GetProductsUseCase` |
| `ProductsSearched(query)` | `ProductsLoading` | `SearchProductsUseCase` |
| `ProductsRefreshed` | `ProductsLoaded(products, hasReachedMax)` / `ProductsError(message)` | |

#### `CartBloc`
| Events | States | Dependencies |
|--------|--------|--------------|
| `CartLoaded` | `CartInitial` | `AddToCartUseCase` |
| `ItemAddedToCart(productId, quantity, packId?, discount?, notes?)` | `CartLoading` | `GetCartUseCase` |
| `CartItemUpdated(cartItemId, quantity?, discount?, notes?)` | `CartLoaded(cart)` | `UpdateCartItemUseCase` |
| `ItemRemovedFromCart(cartItemId)` | `CartError(message)` | `RemoveFromCartUseCase` |
| `CartCleared` | | `ClearCartUseCase` |

#### `OrdersBloc`
| Events | States | Dependencies |
|--------|--------|--------------|
| `OrdersLoaded(limit?, offset?, status?, startDate?, endDate?)` | `OrdersInitial` / `OrdersLoading` | `CreateOrderUseCase` |
| `OrderCreated(cart, customerName?, customerPhone?, notes?)` | `OrdersLoaded(orders, hasReachedMax)` | `GetOrdersUseCase` |
| `OrdersRefreshed`, `OrdersMoreRequested(count?)` (the next page) | `OrderCreatedSuccess(order)` / `OrdersError(message)` | |

#### `SettingsBloc`
| Events | States | Dependencies |
|--------|--------|--------------|
| `SettingsLoaded` | `SettingsInitial` / `SettingsLoading` | `GetSettingsUseCase` |
| `SettingsUpdated(settings)` | `SettingsLoaded(settings)` | `UpdateSettingsUseCase` |
| `SettingsReset` | `SettingsUpdatedSuccess(settings)` / `SettingsError(message)` | |

### 4.6 Data Layer (Sources & Repositories)

#### `core/config/api_config.dart` & `data/sources/remote/api_client.dart` — `ApiClient`
| Symbol | Type / Signature | Purpose |
|--------|------------------|---------|
| `ApiConfig.baseFor` | `String Function(String tenant)` | Resolves `SHOPPER_API_URL` (for example `https://{tenant}.shop.example/api`; no default) |
| `login` | `({tenant, username, password}) -> Either<Failure, AuthToken>` | Saves `tenant_code`, POST `/v1/tenant/auth/login`, decodes JWT claims |
| `fetchPosCatalog` | `({String? since}) -> Either<Failure, PosCatalog>` | GET `/v1/tenant/pos/sync` (with `since`: only what changed, plus removed ids), marks the till sales in `cancelled_invoices` as cancelled, saves `branch_id` and `shop` (header, payment lines and footer for receipts), maps categories, brand, manufacturer, low-stock level (`reorder_level`) & Decimal prices |
| `offlinePunchOrders` | `(orders) -> Either<Failure, Map>` | POST `/v1/tenant/pos/offline-punch` |
| `adjustStock` | `({adjustmentData}) -> Either<Failure, void>` | POST `/v1/tenant/inventory/adjust` |

Private: `_base()`, `_isConnected()`, `_getHeaders()` (sends `Authorization`, `X-Shopper-Tenant`, `X-Shopper-Branch`), `_handleResponse()` (clears token on 401), `_validateApiResponse()`.

#### `data/sources/local/database/app_database.dart` — `AppDatabase`

**Drift Tables:**
| Table | Columns |
|-------|---------|
| `Products` | Indexed on name, barcode, SKU. `id`(PK), `name`, `description?`, `barcode?`, `sku?`, `price`, `costPrice?`, `sellPrice?`, `category?`, `categoryId?`, `brand?`, `manufacturer?`, `imageUrl?`, `images?`(JSON), `stockQuantity`, `minStockLevel?`, `isActive`, `isTaxable`, `taxRate?`, `unit?`, `color?`, `size?`, `attributes?`(JSON), `specifications?`(JSON), `variants?`(JSON), `createdAt`, `updatedAt` |
| `CartItems` | `id`(PK), `productId`, `productName`, `productImageUrl?`, `quantity`, `unitPrice`, `pack?`, `discount?`, `notes?`, `addedAt` |
| `Orders` | `id`(PK), `orderNumber`, `subtotal`, `discount?`, `taxAmount?`, `total`, `status`, `paymentStatus`, `customerId?`, `newCustomer`, `customerName?`, `customerPhone?`, `notes?`, `createdAt`, `updatedAt`, `lineDecimals`, `totalDecimals`, `rounding` |
| `OrderItems` | `id`(PK), `orderId`(FK->Orders), `productId`, `productName`, `quantity`, `unitPrice`, `pack?`, `discount?`, `taxAmount?`, `notes?` |
| `TillCustomers` | Customers from the last sync; emptied at sign-out |
| `CatalogCategories` | `id`(PK), `name` |

**Schema version:** 14  
**Methods:** CRUD for products, cart items, orders, order items (get, insert, update, delete, clear, batch)

#### `data/sources/local/preferences/app_preferences.dart` — `AppPreferences`
| Method | Description |
|--------|-------------|
| `saveAuthToken(token)` | Secure storage (JSON) |
| `getAuthToken()` | Read + parse |
| `clearAuthToken()` | Delete |
| `isLoggedIn()` | Check token validity |
| `getTenantCode()` / `setTenantCode(code)` | Stored tenant shop code (`tenant_code`) |
| `getBranchId()` / `setBranchId(id)` | Stored POS catalog branch ID (`branch_id`) |
| `getSaleLineDecimals()`, `getBillTotalDecimals()` and their setters | The shop's rounding, 2 when unknown |
| `getDiscountLimit()` and its setter | The cashier discount limit from the last sync, for offline sales. Till customers are in the local database (`TillCustomers`); `moveTillCustomers` moves an older app's list there once |
| `catalogSince`, `setCatalogSince(since, branch)` | Where the next catalog sync starts; cleared with the shop |
| `getCatalogTime()`, `getCatalogNoteHours()`, `getCatalogWarnHours()` and their setters | Time of the last complete catalog download, and the shop's two ages for old prices (1 and 24 hours until read) |
| `phone_sale_days` | How long sent sales stay on the phone. Nothing is removed until it has been read |
| `buyer_number_from` | From this amount a sale needs the buyer's number. 200,000 until it has been read |
| `saveSettings(settings)` | SharedPreferences |
| `getSettings()` | Read all settings keys |
| `clearAll()` | Wipe everything |

#### `data/repositories/auth_repository.dart` — `AuthRepository` (impl)
Dependencies: `ApiClient`, `AppPreferences`

### 4.8 Global UI Widgets (Theming & Base)

**Root:** `shopper-mobile/lib/widgets/`

#### Shared Base Components (`common.dart`)
| Widget | Purpose |
|---|---|
| `ShopperAppBar` | Custom header with primary color and back action |
| `ShopperScreen` | Base scaffold for all screens (auto padding/appbar) |
| `ShopperFieldLabel` | Standard label with required asterisk (*) support |
| `ShopperErrorText` | Captioned error message for form validation |
| `ShopperThemeSwitcher` | Visual theme picker (Light/Dark/System) |
| `ShopperProductCard` | Grid item showing image, name, a short line (the manufacturer), price, stock status |
| `ShopperQuantitySelector` | +/- control for cart/order items; tapping the number can ask for it (`onTapCount`) |
| `data/repositories/till_desk.dart` | `TillDesk`: till customers, cashier discount limit and manager approval |
| `ShopperEmptyState` | Full-screen placeholder with icon and CTA |

#### Interaction Controls (`buttons.dart`)
| Widget | Purpose |
|---|---|
| `ShopperPrimaryButton` | Solid elevated button with loading state |
| `ShopperSecondaryButton` | Outlined button for secondary actions |
| `ShopperGhostButton` | Text button for low-priority links |
| `ShopperLoadingIndicator` | Circular progress in brand colors |
| `ShopperInputField` | Wrapped `TextFormField` with label and error display |
| `ShopperCard` | Custom styled container with InkWell support |
| `ShopperBottomSheet` | Animated drawer for auxiliary info/actions |

#### Validation Overlays (`validation_errors.dart`)
| Widget | Purpose |
|---|---|
| `ValidationErrorDisplay` | Error banner showing bulleted list of failures |
| `ValidationErrorText` | Bottom-field error message widget |
| `ValidatedTextFormField` | `TextFormField` with direct `errorText` binding |

### 4.9 Data Display & List Widgets

**File:** `widgets/data_display.dart`

| Widget | Purpose | Key Properties |
|---|---|---|
| `ShopperSearchBar` | Top-level search input | `controller`, `hintText`, `onChanged`, `onClear` |
| `ShopperFilterChip` | Selectable tag for categories | `label`, `selected`, `onSelected` |
| `ShopperGrid` | Static grid layout | `crossAxisCount`, `childAspectRatio` |
| `ShopperDropdown<T>` | Selection menu with label | `items`, `value`, `onChanged`, `error` |
| `ShopperDatePicker` | Calendar picker field | `initialDate`, `onDateSelected`, `error` |
| `ShopperCardList` | Vertical list of card items | `children`, `spacing` |
| `ShopperInfiniteScroll` | Lazy-loading list | `itemBuilder`, `onLoadMore`, `isLoading` |
| `ShopperPagination` | Page number controls | `currentPage`, `totalPages`, `onPageChanged` |
| `ShopperSortDropdown` | Specifically for sorting options | `options`, `value`, `onChanged` |
| `ShopperFilterBar` | Horizontal scroll of filters | `filters`, `onClearAll` |

### 4.10 Layout & Spacer Widgets

**File:** `widgets/layouts.dart`

| Widget | Purpose | Key Properties |
|---|---|---|
| `ShopperResponsiveLayout` | Breakpoint-based switcher | `mobile`, `tablet`, `desktop` |
| `ShopperResponsiveGrid` | Multi-column adaptive grid | `mobile/tablet/desktopCrossAxisCount` |
| `ShopperSliverGrid` | Scrolling grid for Silvers | `children`, `crossAxisCount` |
| `ShopperSectionHeader` | Title + Subtitle + Action | `title`, `subtitle`, `action` |
| `ShopperSpacer` | General purpose spacer | `height`, `width` |
| `ShopperHorizontalSpacer`| Fixed width spacer | `width` |
| `ShopperVerticalSpacer` | Fixed height spacer | `height` |
| `ShopperDivider` | Visual rule | `thickness`, `color`, `margin` |
| `ShopperCardContainer` | Styled box with padding/elevation | `child`, `backgroundColor`, `elevated` |
| `ShopperRow` | Flex row with auto-spacing | `children`, `spacing`, `responsive` (wrap) |
| `ShopperColumn` | Flex column with auto-spacing | `children`, `spacing` |
| `ShopperExpandablePanel` | Accordion/Collapsible section | `title`, `child`, `initiallyExpanded` |
| `ShopperTabBar` | Tabbed navigation header | `tabs`, `selectedIndex`, `onTabSelected` |

---

## 5. Database Schema

**Root:** `database/`

### 5.1 Schemas
- `platform` — Platform-level admin data
- `tenant_data` — RLS-protected tenant-scoped data

### 5.2 Tables

#### `platform.tenants`
| Column | Type | Constraints |
|--------|------|-------------|
| `id` | `UUID` | PK, auto |
| `subdomain` | `CITEXT` | UNIQUE, regex `^[a-z0-9]...` |
| `display_name_en` | `TEXT` | NOT NULL |
| `display_name_bn` | `TEXT` | NOT NULL |
| `status` | `TEXT` | CHECK: `pending/active/suspended/deleted/trialing/past_due/canceled` |
| `dedicated_database_name` | `TEXT` | nullable |
| `created_at` | `TIMESTAMPTZ` | auto |
| `updated_at` | `TIMESTAMPTZ` | auto (trigger) |

#### `tenant_data.customers`
| Column | Type | Constraints |
|--------|------|-------------|
| `id` | `UUID` | PK |
| `tenant_id` | `UUID` | FK->tenants, NOT NULL |
| `code` | `TEXT` | UNIQUE(tenant_id, code) |
| `name_en`, `name_bn` | `TEXT` | NOT NULL |
| `phone`, `email` | `TEXT` | nullable |
| `billing_address_en`, `billing_address_bn` | `TEXT` | nullable |
| `credit_allowed`, `credit_unlimited` | `BOOLEAN` | NOT NULL, default true and false |
| `credit_limit` | `NUMERIC(18,4)` | nullable: the shop's default counts |
| `created_at`, `updated_at` | `TIMESTAMPTZ` | auto |

#### `tenant_data.product_categories`
| Column | Type | Constraints |
|--------|------|-------------|
| `id` | `UUID` | PK |
| `tenant_id` | `UUID` | FK->tenants |
| `name_en`, `name_bn` | `TEXT` | NOT NULL |
| `slug` | `CITEXT` | UNIQUE(tenant_id, slug) |
| `parent_id` | `UUID` | FK->self, nullable |
| `sort_order` | `INT` | default 0 |

#### `tenant_data.products`
| Column | Type | Constraints |
|--------|------|-------------|
| `id` | `UUID` | PK |
| `tenant_id` | `UUID` | FK->tenants |
| `category_id` | `UUID` | FK->categories, nullable |
| `sku` | `TEXT` | UNIQUE(tenant_id, sku) |
| `name_en`, `name_bn` | `TEXT` | NOT NULL |
| `description_en`, `description_bn` | `TEXT` | nullable |
| `unit` | `TEXT` | default `'pcs'` |
| `buy_price` | `NUMERIC(18,4)` | nullable |
| `sell_price` | `NUMERIC(18,4)` | nullable |
| `mrp` | `NUMERIC(18,4)` | nullable |
| `vat_rate_pct` | `NUMERIC(5,2)` | default 0 |
| `barcode`, `qr_payload` | `TEXT` | nullable |
| `is_active` | `BOOLEAN` | default true |

#### `tenant_data.vat_sales_register_lines`
| Column | Type |
|--------|------|
| `id` | `UUID` PK |
| `tenant_id` | `UUID` FK |
| `mushak_form` | `TEXT` CHECK: 6.1/6.2/6.3/6.6 |
| `invoice_no`, `invoice_date` | `TEXT`, `DATE` |
| `buyer_name_en/bn`, `tin`, `hs_code` | `TEXT` nullable |
| `description_en/bn` | `TEXT` nullable |
| `qty`, `taxable_value`, `vat_amount`, `total_amount` | `NUMERIC(18,4)` |

#### `tenant_data.invoices`
| Column | Type | Constraints |
|--------|------|-------------|
| `id` | `UUID` | PK |
| `tenant_id` | `UUID` | FK->tenants |
| `branch_id` | `UUID` | nullable composite FK->`branches (tenant_id, id)` (`034`) |
| `invoice_no` | `TEXT` | UNIQUE(tenant_id, invoice_no) |
| `buyer_name_en/bn`, `phone`, `buyer_address_en/bn`, `buyer_bin`, `buyer_nid`, `buyer_tin` | `TEXT` | nullable; copied from the customer at issue (`047`) |
| `grand_total`, `balance_due` | `NUMERIC(18,4)` | NOT NULL |
| `status` | `TEXT` | `draft/issued/partially_paid/paid/cancelled` |

#### `tenant_data.invoice_lines`
| Column | Type | Constraints |
|--------|------|-------------|
| `id` | `UUID` | PK |
| `invoice_id` | `UUID` | FK->invoices |
| `description_en`, `description_bn` | `TEXT` | NOT NULL |
| `qty`, `unit_price`, `line_vat` | `NUMERIC(18,4)` | NOT NULL |

### 5.3 Migrations (`database/migrations/`)

| File | Purpose |
|------|---------|
| `002_tenant_settings.sql` – `015_audit_chaining.sql` | Core settings, payments, audit log, stock, ledger, billing, VAT register, invoices, valuation, RBAC, hash chaining |
| `016_customer_tin_nid.sql` – `029_payment_review.sql` | TIN/NID, subscription states, suppliers/PO, expenses, COA, Mushak 6.5–6.10, payment reconciliation & review queue |
| `030_branch_stock.sql` | Branches, per-branch `stock_levels`, product stock sync trigger |
| `031_leftovers.sql` | Debit note links, `staff.branch_id`, `payment_refunds`, refund balance recalculation |
| `032_tenant_fks.sql` | Tenant-qualified `(tenant_id, fk)` constraints across 35 links + `po_lines.tenant_id` |
| `033_cost_layer_after_insert.sql` | Move FIFO cost-layer insert AFTER INSERT; backfill cost layers for legacy stock |
| `034_invoice_branch.sql` | `invoices.branch_id`, sale `stock_transactions` backfill then main-branch fallback, composite FK, created index |
| `035_marketplace_status.sql` | Marketplace public search includes `active`, `trialing`, and `past_due` tenants |
| `036_tenant_deletions.sql` | `platform.tenant_deletions`: record of shops deleted by the platform owner |
| `037_ledger_and_account_fixes.sql` | Operating Expenses account `5001` for every shop; old `EXPENSE` and `AR-CUSTOMER-*` ledger rows moved to `5001` and `1100`; collection trigger credits `1100` |
| `038_shop_profile.sql` | Shop address, contacts, tax numbers, footer, bank and wallet fields; longer `logo_url` |
| `039_product_variants.sql` | 12 product columns (brand, size, colour, ..., `attributes`), variant group index, supplier FK |
| `040_batch_expiry.sql` | `cost_layers.batch_no` and `expiry_date`; valuation takes earliest expiry first |
| `041_invoice_rounding.sql` | `invoices.created_by` (seller); `refresh_invoice_balance` compares and stores the due with 2 decimals |
| `042_staff_sessions.sql` | `staff.sessions_valid_from`: older staff tokens are refused after a password reset or disable |
| `043_invoice_money.sql` | Settlement sources `counter` and `collection`; `customer_collections.request_id`; new `invoice_refunds`, taken off the paid amount |
| `044_migrate_role_grants.sql` | All tenant tables, present and later, granted to `shopper_migrate` |
| `045_product_manufacturer.sql` | `products.manufacturer` |
| `046_stock_request_id.sql` | `stock_transactions.request_id` and `credit_notes.request_id`, unique per shop |
| `047_party_tax.sql` | `suppliers.bin`, `nid`, `tin`; the buyer's details on `invoices`, filled for invoices already issued |
| `048_money_request_id.sql` | `request_id` on `expenses`, `supplier_payments`, `debit_notes` and `account_transfers`, unique per shop |
| `049_ledger_posting.sql` | `ledger_entries.journal_id`, `entry_date`, `branch_id`, `created_by`; accounts `1002`, `1003`, `1200`, `1300`, `1900`, `2200`, `2300`, `5002`; collection trigger dropped |
| `050_money_methods.sql` | `expenses.payment_method`, `supplier_payments.is_advance`, `stock_transactions.paid_by` |
| `051_opening_balances.sql` | One opening entry per existing shop; `accounts.opening_as_of` |
| `052_party_credit.sql` | Credit terms on `customers`, `suppliers.payment_terms_days`, `tenant_settings.default_credit_limit`, `is_opening` on `invoices` and `purchase_orders`, `invoices.over_credit_limit` |
| `053_product_packs.sql` | `product_packs`; `pack_id`, `pack_qty`, `pack_factor` on purchase and invoice lines; `invoice_counters` (running number of a blank invoice number) |
| `054_rounding.sql` | `sale_line_decimals`, `purchase_line_decimals`, `bill_total_decimals` on `tenant_settings`; `invoices.rounding`; system account `5003` "Rounding" (removed by 055) |
| `055_rounding_in_sales.sql` | Moves the ledger lines of `5003` to sales income (`4000`) and removes that account |
| `056_party_details.sql` | `customer_type`, `delivery_address`, `attributes` on `customers`; `trade_license_no`, bank and wallet fields, `attributes` on `suppliers` |
| `057_till_limits.sql` | `cashier_discount_limit_pct` on `tenants`; `review_flags` on `invoices` |
| `058_shifts.sql` | `shifts`; `shift_id` on money records, filled by a trigger from the caller's open shift; `paid_amount` on `stock_transactions` |
| `059_stock_counts.sql` | `stock_counts`, `stock_count_lines` |
| `060_change_log.sql` | change-log index and triggers on 11 more tables, cancelled invoices and `platform.tenant_settings`; secrets removed |
| `061_branch_details.sql` | branch address, phone and manager; setting `mushak_branch_line` |
| `062_staff_pay.sql` | staff contact details and salary; `paid_staff_id`, `pay_month`, `pay_kind` on `expenses` |
| `063_expense_details.sql` | `payee`, `reference_no` on `expenses`; `expense_templates`, `expense_receipts` |
| `064_bank_accounts.sql` | `bank_accounts` |
| `065_invoice_delivery.sql` | delivery address, delivered by, salesperson and terms on `invoices`; `invoice_terms` in `tenant_settings` |
| `070_purchase_vat.sql` | `vat_registered`, `default_profit_type`, `default_profit_value` on `tenant_settings`; `purchase_receipts`, `purchase_receipt_lines`; `received_qty` on `po_lines`; status `partially_received` |
| `071_login_attempts.sql` | wrong sign-ins per account and address, for the sign-in limit |
| `072_terms_accepted.sql` | the accepted terms version and its time on the shop |
| `073_catalog_age.sql` | the two ages, in hours, at which the till calls prices old |
| `074_phone_sale_days.sql` | how long sent sales stay on the phone: 30, 90 or 365 days, 0 for ever |
| `077_discount_share.sql` | the bill discount shared over sale lines, for VAT after the discount |
| `078_vat_forms.sql` | the VAT forms a shop uses, the address on Mushak 6.3, 6.3 on the till receipt |
| `079_owner_staff.sql` | only the current platform owner's staff row stays active in a shop |
| `080_prices_include_vat.sql` | the shop's "prices include VAT" setting, kept on each invoice |
| `081_storefront_orders.sql` | `storefront_orders` (RLS, audited) and the shop's online order and delivery settings |
| `082_invoice_advances.sql` | `invoice_advances` (RLS, audited, shift), settlement source `advance` |
| `083_payment_previous_status.sql` | `billing_transactions.previous_status`: the shop status a billing payment replaced |
| `084_invoice_create_request_id.sql` | `invoices.create_request_id`, unique per tenant: a retried new invoice makes no second draft |
| `085_keep_cost_layers.sql` | An `out` movement leaves the cost layers alone when `shopper.keep_layers` is on: editing only the note of a write-off |
| `086_layers_taken.sql` | `stock_transactions.layers_taken`: the cost layers an `out` movement took, so changing it puts the goods back where they came from |
| `087_line_warranty.sql` | `invoice_lines.warranty_months`: the product's warranty on the day of the sale, for the bill and the receipt |
| `088_bangla_qr.sql` | `tenant_settings.bangla_qr`: the text inside the shop's own Bangla QR |
| `089_quotations.sql` | `quotations` (lines as JSONB) and `quotation_counters` (forced RLS), `tenant_settings.quotation_days` |
| `090_vat_deductions.sql` | `vat_deductions` and its counters (forced RLS): VAT the shop deducted from a supplier, with the Mushak 6.6 certificate |
| `091_serial_numbers.sql` | `products.has_serials`, `invoice_lines.serials` and `serials_missing`, `serial_numbers` and its events (forced RLS) |

### 5.4 RLS Policies

| Policy | Table | Rule |
|--------|-------|------|
| `tenant_isolation_customers` | `customers` | `tenant_id = app_tenant_id()` |
| `tenant_isolation_categories` | `product_categories` | `tenant_id = app_tenant_id()` |
| `tenant_isolation_products` | `products` | `tenant_id = app_tenant_id()` |
| `tenant_isolation_vat_sales` | `vat_sales_register_lines` | `tenant_id = app_tenant_id()` |

**Roles:** `shopper_app` (RLS enforced), `shopper_migrate` (BYPASSRLS)

---

## 6. Test Suites

### 6.1 API Tests (`apps/api/tests/`)

| File | Tests | Type |
|------|-------|------|
| `api/test_api_smoke.py` | Health and route smoke tests with no database | API |
| `test_codes.py` | Barcode/QR payload generation | Unit |
| `test_host_tenant.py` | Host-based subdomain resolution | Unit |
| `test_billing.py` | VAT and Invoice math validation | Unit |
| `test_pos_e2e.py` | Full transaction sync lifecycle; weighed goods sold, printed and returned; the unit rule on every route with a quantity | E2E |
| `test_isolation.py` | Cross-tenant data leakage prevention | Integration |
| `test_rls_isolation.py` | `test_tenant_a_cannot_see_tenant_b_products` and other row-level security checks | Integration (needs real DB) |
| `test_openapi_current.py` | OpenAPI JSON freshness vs FastAPI app | Unit |
| `test_migration_031`..`037` | Static SQL migration safety & RLS assertions | Unit |
| `test_role_matrix.py` | Every role on every row of the role table; fails when a new write route has no rule | Integration |
| `test_invoice_issue.py` | Invoice issue/cancel stock deduction on `invoice.branch_id` | Unit |
| `test_commerce_flows.py` | Product, invoice branch, return, refund, cost layer flows | Integration (needs PostgreSQL) |
| `test_repeated_requests.py` | A stock change or return sent again, one after the other or at once; an id used for something else | Integration (needs PostgreSQL) |
| `test_invoice_money.py` | Counter payments, collections, refunds, retries, simultaneous payments, branch and shop limits | Integration (needs PostgreSQL) |
| `test_ledger_sales.py` | One journal per sales event, retries, rejected till orders, two branches, gateway payments; `1100` equals what customers owe | Integration (needs PostgreSQL) |
| `test_ledger_purchases.py` | One journal per purchase, supplier payment, return, stock change, expense and transfer; `2100` equals what the shop owes, `1200` the stock at cost | Integration (needs PostgreSQL) |
| `test_opening_balances.py` | Migration 051 on a shop with history, run twice; the money the owner enters | Integration (needs PostgreSQL) |
| `test_books.py` | The books balance after a mixed run, per branch too; profit and loss, balance sheet and cash book against amounts worked out by hand; the Excel files | Integration (needs PostgreSQL) |
| `test_check_books.py` | `check_books.py` finds each kind of fault, its exit codes and output, and no difference after 200 random events | Integration (needs PostgreSQL) |
| `test_party_credit.py` | Statements, credit limit (part paid, override, two issues at once, shop default), opening dues left out of sales and VAT, each role | Integration (needs PostgreSQL) |
| `test_till_limits.py` | Till discount and price flags, till customers (known and new), over-credit flag on linking | Integration (needs PostgreSQL) |
| `test_units.py` | Quantities by unit, and the table `line_money.json` on invoices and at the till | Unit |
| `test_discount_vat.py`, `test_till_discount_vat.py` | VAT after the bill discount (table `discount_vat.json`, shared with web and mobile), and new and old till sales | Unit |
| `test_packs.py`, `test_product_packs.py` | Lines given in packs; buy a box, sell and return pieces, the fixed size of a used pack | Unit, integration |
| `test_statement_pdf.py` | Money format, both languages, one font per word | Unit |
| `test_ledger.py` | The posting service refuses unbalanced journals and missing accounts | Unit |
| `test_tenant_fks.py` | Cross-tenant composite FK checks (`032`) | Integration (needs PostgreSQL) |
| `test_public_and_lifecycle.py` | Marketplace search & tenant lifecycle statuses | Integration (needs PostgreSQL) |
| `test_api_fixes.py` | Health breakdown, customer/supplier/staff updates, collection and expense double entry, Bangla PDF receipt, export tables | Unit |
| `test_receipts.py` | Text and PDF receipts: discount, received, cashier, decimals, Bangla letters | Unit |
| `test_own_database.py` | A shop with sales moves to its own database (provision-db, migrate, export) | Integration |
| `test_sales_reports.py` | Sales in groups and dues by age against account `4000` | Integration (needs PostgreSQL) |
| `test_activity_reports.py` | Purchase, expense, stock and collection reports, their files, sales before or after returns, old and new invoice links | Integration (needs PostgreSQL) |
| `test_reports_and_admin.py` | Reports, sales by day, dunning on a real DB | Integration (needs PostgreSQL) |
| `test_platform_billing.py`, `test_closed_shops.py` | Platform billing and closed-shop reminder | Integration (needs PostgreSQL) |
| `test_platform_reports.py` | Platform admin reports | Integration (needs PostgreSQL) |
| `conftest.py` | Shared fixtures | Config |

### 6.2 Mobile Tests (`shopper-mobile/test/`)

| File | Test Groups | Description |
|------|-------------|-------------|
| `api_paths_test.dart` | OpenAPI contract | Asserts every `_base()` path in `ApiClient` exists in `docs/openapi.json` |
| `release_build_test.dart` | Release signing | Application id, debug key only on request, key files ignored by git, what `tool/build_release.sh` refuses |
| `core/localized_text_test.dart` | Product names and failure messages | No English in Bangla for common failures |
| `core/config/api_config_test.dart` | URL template & headers | Verifies `ApiConfig.baseFor` and tenant/branch headers |
| `data/sources/remote/api_client_auth_test.dart` | Login payload & endpoint | Verifies `MockClient` POST `/v1/tenant/auth/login` with `{username, password}` |
| `data/repositories/product_repository_test.dart` | Catalog sync mapping | Verifies `/pos/sync` numeric/string prices & `branch_id` storage |
| `data/repositories/product_catalog_test.dart` | Many products | 5,000 products found, barcode, literal search, changes and removals, full download |
| `core/receipt_test.dart` | Till receipt | Lines without VAT, totals, widths, Bangla as image, "Copy" |
| `domain/entities/product_validation_test.dart` | `Product.validate()` | Entity rules |
| `domain/usecases/auth/login_usecase_test.dart` | `LoginUseCase` | Params checks and result |

### 6.3 Web Tests (`apps/shopper-web/`)
| File | Tests |
|------|-------|
| `app.component.spec.ts` | App component unit test |
| `karma.conf.js` | Karma config; `ChromeHeadlessCI` launcher (`--no-sandbox`) for CI and local headless runs |
| `core/nav/nav-items.spec.ts` | Role/module nav filtering & route guards (`/branches` admin-only) |
| `core/i18n/i18n-keys.spec.ts` | Verifies identical key sets in `en.json` and `bn.json` |
| `features/branches/*.spec.ts` | `BranchService` HTTP & `BranchesPageComponent` tests |
| `e2e/*.spec.ts` | Playwright layout/overflow/Bangla letter-spacing checks |

---

## 7. Dependency Injection Maps

### 7.1 Mobile DI (`core/di/injection.dart`)

```mermaid
graph LR
    subgraph "External"
        SP[SharedPreferences]
        SS[FlutterSecureStorage]
        CON[Connectivity]
        HTTP["http.Client"]
    end
    subgraph "Data Sources"
        DB[AppDatabase]
        PREF[AppPreferences]
        CLIENT[ApiClient]
    end
    subgraph "Repositories"
        AR[AuthRepository]
        PR[ProductRepository]
        CR[CartRepository]
        OR[OrderRepository]
        SR[SettingsRepository]
    end
    subgraph "Use Cases"
        LU[LoginUseCase]
        LOU[LogoutUseCase]
        GPU[GetProductsUseCase]
        SPU[SearchProductsUseCase]
        ACU[AddToCartUseCase]
        GCU[GetCartUseCase]
        UCU[UpdateCartItemUseCase]
        RCU[RemoveFromCartUseCase]
        CCU[ClearCartUseCase]
        COU[CreateOrderUseCase]
        GOU[GetOrdersUseCase]
        GSU[GetSettingsUseCase]
        USU[UpdateSettingsUseCase]
    end
    subgraph "BLoCs"
        AB[AuthBloc]
        PB[ProductsBloc]
        CB[CartBloc]
        OB[OrdersBloc]
        SB[SettingsBloc]
    end
    SP --> PREF
    SS --> PREF
    HTTP --> CLIENT
    PREF --> CLIENT
    CON --> CLIENT
    CLIENT --> AR
    PREF --> AR
    CLIENT --> PR
    DB --> PR
    CON --> PR
    DB --> CR
    CLIENT --> OR
    DB --> OR
    CON --> OR
    PREF --> SR
    AR --> LU
    AR --> LOU
    PR --> GPU
    PR --> SPU
    CR --> ACU
    CR --> GCU
    CR --> UCU
    CR --> RCU
    CR --> CCU
    OR --> COU
    OR --> GOU
    SR --> GSU
    SR --> USU
    LU --> AB
    LOU --> AB
    GPU --> PB
    SPU --> PB
    ACU --> CB
    GCU --> CB
    UCU --> CB
    RCU --> CB
    CCU --> CB
    COU --> OB
    GOU --> OB
    GSU --> SB
    USU --> SB
```

### 7.2 API DI (Implicit via FastAPI)

```
main.py lifespan():
  |- asyncpg.Pool -> app.state.db_pool
  |- asyncpg.Pool -> app.state.migrate_pool (admin only)
  |- Redis -> app.state.redis
  |- Settings -> app.state.settings

Routers access via:
  request.app.state.db_pool  (all tenant routers)
  request.app.state.migrate_pool  (admin router only)
  Depends(configure_settings)  (SettingsDep)
```

---

## 8. Cross-Service Dependency Matrix

| API Endpoint | Web Component / Service | Mobile Use Case / BLoC |
|---|---|---|
| `GET /v1/tenant/products` | `ProductService.list()` -> `ProductsPageComponent` | `GetProductsUseCase` -> `ProductsBloc` |
| `POST /v1/tenant/products` | `ProductService.create()` -> `ProductsPageComponent.submit()` | *(not wired yet)* |
| `POST /v1/tenant/inventory/adjust` | `InventoryPageComponent` | `AdjustStockRequested` -> `SyncAdjustmentsUseCase` |
| `DELETE /v1/tenant/products/{id}` | `ProductService.deactivate()` -> `ProductsPageComponent.deactivate()` | *(not wired yet)* |
| `PATCH /v1/tenant/products/{id}` | *(not wired yet)* | *(not wired yet)* |
| `GET /v1/tenant/settings` | `TenantSettingsService.load()` -> `tenantBootstrap` | `GetSettingsUseCase` -> `SettingsBloc` |
| `GET /v1/admin/tenants` | `AdminPlatformService.listTenants()` -> `AdminTenantsComponent` | *(no mobile admin)* |
| `PATCH /v1/admin/tenants/{id}/status` | `AdminPlatformService.setTenantStatus()` -> `AdminTenantsComponent` | *(no mobile admin)* |
| `POST /v1/tenant/payments` | *(not wired yet)* | *(not wired yet)* |
| `POST /v1/tenant/payments/ipn/{gw}` | *(server-to-server webhook)* | *(N/A)* |
| `GET /v1/storefront/products` | `features/shop/shop-page.component.ts` (`/shop`) | *(not wired yet)* |
| `POST /v1/storefront/orders` | `features/shop/shop-page.component.ts` (`/shop`) | *(not wired yet)* |
| `/v1/tenant/orders` | `features/orders/orders-page.component.ts` (`/orders`) | *(not wired yet)* |
| `GET /v1/tenant/reports/summary` | `HomeComponent` | *(home uses the phone's own data)* |
| `GET /v1/tenant/reports/sales`, `/due-ages` | `SalesBreakdownComponent`, `DueAgesComponent` | *(web only)* |
| `GET /v1/tenant/reports/sales-by-day` | `SalesByDayComponent` (Reports page, first tab) | *(web only)* |
| `GET /v1/tenant/reports/purchases`, `/expenses`, `/stock-movements`, `/stock-losses`, `/collections` | `ActivityReportsComponent` (Reports page) | *(web only)* |
| `GET /v1/tenant/books/*` | `BooksComponent` (Reports page, second tab) | *(web only)* |
| `GET /v1/tenant/reports/inventory-aging` | `ReportsPageComponent` (also stock-valuation, business-analytics, vat-register, mushak-6-1, mushak-6-10) | *(mobile reports read local data)* |
| `GET /v1/tenant/customers/{id}/statement`, `GET /v1/tenant/suppliers/{id}/statement`, `POST .../opening-due` | `PartyStatementComponent`, `OpeningDueComponent` (customers and suppliers pages) | *(web only)* |
| `GET /v1/tenant/suppliers` | `SuppliersPageComponent`, `ProcurementPageComponent` | *(not wired yet)* |
| `GET`, `POST /v1/tenant/expenses` | `ExpensesPageComponent` | *(not wired yet)* |
| `POST /v1/register` | `RegisterPageComponent` (`/register`) | *(not wired yet)* |
| `GET /v1/tenant/staff`, `PATCH /v1/tenant/staff/{id}` | `StaffPageComponent` | *(not wired yet)* |
| `GET /v1/tenant/accounts` | `AccountingPageComponent` | *(web only)* |
| `POST /v1/tenant/accounts/transfer` | `AccountingPageComponent` | *(web only)* |
| `POST /v1/tenant/accounts/opening` | `AccountingPageComponent` | *(web only)* |
| `GET /v1/tenant/receipts/{id}/pdf` | *(not wired yet)* | *(not wired yet)* |
| `GET /v1/marketplace/search` | `MarketplacePageComponent` (`/marketplace`) | *(N/A)* |
| `GET /health` | `ApiHealthStatusComponent` | *(N/A)* |
| `POST /v1/admin/tenants/provision-db`, `POST /v1/admin/cron/dunning` | `AdminTenantsComponent` | *(no mobile admin)* |
| `GET /v1/tenant/inventory/transfer` | *(not wired yet)* | *(not wired yet)* |
| `GET /v1/admin/tenants/{id}/export` | *(platform admin only)* | *(N/A)* |
| `GET /v1/admin/reports/*` | `AdminReportsComponent` | *(no mobile admin)* |

---

## 9. Form Controls Inventory

### 9.1 Web — Products Page (`products-page.component.html`)

| Control ID | Type | Binding | Validation |
|---|---|---|---|
| `sku` | `<input text>` | `[(ngModel)]="sku"` | Required (JS check) |
| `nameEn` | `<input text>` | `[(ngModel)]="nameEn"` | Required (JS check) |
| `nameBn` | `<input text>` | `[(ngModel)]="nameBn"` | Required (JS check) |
| `sellPrice` | `<input number>` | `[(ngModel)]="sellPrice"` | Optional |
| `vatRate` | `<input number>` | `[(ngModel)]="vatRate"` | Default 0 |
| Submit | `<button>` | `(click)="submit()"` | Disabled if `saving()` |
| Deactivate | `<button>` per row | `(click)="deactivate(p)"` | Confirm dialog |

### 9.2 Web — Admin Tenants (`admin-tenants.component.html`)

| Control ID | Type | Binding | Validation |
|---|---|---|---|
| Admin Key Input | `<input text>` | `[(ngModel)]="adminKeyInput"` | — |
| Save Key | `<button>` | `(click)="saveKey()"` | — |
| Clear Key | `<button>` | `(click)="clearKey()"` | — |
| Status Dropdown | `<select>` per row | `(change)="onStatusSelectChange(row, $event)"` | Lifecycle status enum |

### 9.3 Mobile — Form Controls via BLoC Events

| Feature | BLoC Event | Input Fields | Validation |
|---|---|---|---|
| Login | `LoginRequested` | `tenant`, `username`, `password` | `LoginParams.validate()` |
| Add to Cart | `ItemAddedToCart` | `productId`, `quantity`, `discount?`, `notes?` | `AddToCartParams.validate()` |
| Update Cart Item | `CartItemUpdated` | `cartItemId`, `quantity?`, `discount?`, `notes?` | *(none explicit)* |
| Create Order | `OrderCreated` | `cart`, `customerName?`, `customerPhone?`, `customerId?`, `newCustomer`, `notes?`, `paymentMethod`, `amountPaid` | `CreateOrderParams.validate()` |
| Product Search | `ProductsSearched` | `query` | `SearchProductsParams.validate()` |
| Adjust Stock | `AdjustStockRequested` | `sku`, `quantity`, `type`, `notes?`, `reasonCode` | `AdjustStockParams.validate()` |
| Update Settings | `SettingsUpdated` | `AppSettings` object | `UpdateSettingsParams.validate()` |

---

## 10. UI Layer File Inventory

### 10.1 Web (Angular) File Map

| Path | Type | Purpose |
|------|------|---------|
| `apps/shopper-web/src/app/` | | |
| ├── `app.component.ts` | TS | Root Component Logic |
| ├── `app.component.html` | HTML | Global Shell Template |
| ├── `app.component.scss` | CSS | Root Layout Styles |
| ├── `app.config.ts` | TS | Dependency Providers |
| ├── `app.routes.ts` | TS | Main Routing Table |
| `apps/shopper-web/src/app/core/` | | |
| ├── `http/shopper-admin.interceptor.ts` | TS | Admin Key Injection |
| ├── `http/shopper-tenant.interceptor.ts` | TS | Tenant Header Injection |
| ├── `i18n/locale.service.ts` | TS | Multi-language Logic |
| ├── `shop-date.ts` | TS | Bangladesh Date Helper |
| ├── `tenant/tenant-settings.service.ts` | TS | Dynamic Tenant Loader |
| ├── `tenant/tenant-bootstrap.ts` | TS | Boot-time Theme Applicator |
| `core/nav/nav-items.ts` | TS | Role/module nav filtering |
| `core/nav/module.guard.ts` | TS | Route module & role guards |
| `core/nav/unsaved-changes.guard.ts` | TS | Unsaved settings prompt guard |
| `apps/shopper-web/src/app/features/` | | |
| ├── `admin/admin-tenants.component.ts` | TS | Tenant Admin Logic |
| ├── `admin/admin-tenants.component.html`| HTML | Tenant Admin UI |
| ├── `admin/admin-platform.service.ts` | TS | Admin API Service |
| ├── `branches/branches-page.component.ts` | TS | Branch management UI (`admin`) |
| ├── `branches/branches-page.component.html` | HTML | Branch list/create/edit template |
| ├── `branches/branch.service.ts` | TS | Branch HTTP service |
| ├── `checkout/checkout-page.component.ts` | TS | Public pay-link checkout UI |
| ├── `checkout/checkout-result.component.ts` | TS | Gateway return result page |
| ├── `payments/payments-page.component.ts` | TS | Payment review & refunds UI |
| ├── `settings/settings-page.component.ts` | TS | Shop theme, VAT & modules settings |
| ├── `login/login-page.component.ts` | TS | Staff sign-in page |
| ├── `home/home.component.ts` | TS | Landing Component |
| ├── `home/home.component.html` | HTML | Landing UI |
| ├── `products/products-page.component.ts`| TS | Product Management Logic |
| ├── `products/products-page.component.html`| HTML | Product Management UI |
| ├── `products/product.service.ts` | TS | Product API Service |
| ├── `products/product-edit.component.ts` | TS | Product edit form |
| ├── `products/catalog-page.component.ts` | TS | Catalog import page |
| ├── `products/catalog.service.ts` | TS | Catalog API Service |
| ├── `inventory/expiry-panel.component.ts` | TS | Expiring stock panel |
| `apps/shopper-web/src/assets/i18n/` | | |
| ├── `en.json` | JSON | English Translations |
| ├── `bn.json` | JSON | Bengali Translations |

### 10.2 Mobile (Flutter) File Map

| Path | Type | Purpose |
|------|------|---------|
| `shopper-mobile/lib/` | | |
| ├── `main.dart` | Dart | App Entry Point & DI Init |
| `shopper-mobile/lib/navigation/` | | |
| ├── `app_router.dart` | Dart | GoRouter Definitions |
| `shopper-mobile/lib/screens/` | | |
| ├── `scan_screen.dart` | Dart | Scan product and add to cart |
| `shopper-mobile/lib/widgets/` | | |
| ├── `buttons.dart` | Dart | Brand-standard Buttons |
| ├── `common.dart` | Dart | Shared Scaffold & Headers |
| ├── `data_display.dart` | Dart | Lists, Grids, Search, Inputs |
| ├── `layouts.dart` | Dart | Responsive Spacing & Flex |
| ├── `validation_errors.dart` | Dart | Error Banners & Popups |
| ├── `index.dart` | Dart | Barrel Export |
| `shopper-mobile/lib/core/` | | |
| ├── `config/api_config.dart` | Dart | Multi-tenant API URL template (`SHOPPER_API_URL`) |
| ├── `design_system.dart` | Dart | Color & Typography Tokens |
| ├── `localized_text.dart` | Dart | Product names and error messages in the app language |
| ├── `theme_provider.dart` | Dart | Theme Management Logic |
| `shopper-mobile/lib/screens/login_screen.dart` | Dart | Shop code + username + password login |
| `shopper-mobile/lib/l10n/` | | |
| ├── `app_en.arb` | ARB | Internationalized Strings (EN) |
| ├── `app_bn.arb` | ARB | Internationalized Strings (BN) |
| `shopper-mobile/tool/build_release.sh` | Bash | Builds the signed APK and checks its signature |
| `shopper-mobile/android/key.properties.example` | Properties | Template for the signing key settings (`key.properties` is never committed) |

---

> [!IMPORTANT]
> **Update Protocol:** You MUST update this map as the final step of ANY architectural or structural change. This includes adding or renaming classes, properties, methods, database tables, or API endpoints. Specifically, this map MUST be updated whenever a new UI file (component, widget, template), form control, or any code-relevant structural element is added or modified. Ensuring this inventory stays in sync with the codebase is critical for impact analysis and long-term project maintainability.
