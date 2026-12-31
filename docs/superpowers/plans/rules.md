# Rules for every open session

Read once per session, with `AGENTS.md`.

## Global rules

- **Never break what works.** Before the first edit, run the baseline command for the area you touch. The counts must not drop afterwards, except for tests the session deletes on purpose (it says so).
- **Baselines (updated 2026-12-31):** API unit `1015 passed` in `tests/unit` (fewer since V15 deleted the tests of removed code). API integration on shopper_verify `556 passed, 0 skipped`. Web: `ng test` 418 passed, Playwright e2e 126 passed, `ng build` passes. Mobile: `flutter test` 274 passed, `flutter analyze` no issues.
- **Commands**
  - API unit: `cd apps/api && python -m pytest -q`
  - API integration (scratch DB only): from `apps/api`, set `INTEGRATION_TEST=1`, `MIGRATE_DATABASE_URL` (superuser or migrate role), `DATABASE_URL` (login role that is a member of shopper_app, NOBYPASSRLS), `JWT_SECRET_KEY` (32+ chars), then `python -m pytest tests/integration -q`.
  - Web: `cd apps/shopper-web && npx ng test --watch=false --browsers=ChromeHeadlessCI && npx ng build`, then `npm run e2e`
  - Mobile: `cd shopper-mobile && flutter test && flutter analyze`
  - Migrations on scratch DB: `python database/run_migrations.py` with `MIGRATE_DATABASE_URL` pointing at the scratch DB.
- **Databases:** use only the scratch DB `shopper_verify`. Never `shopper`, `ShoppersDB`, or any Neon URL.
- **Migrations:** numbered SQL in `database/migrations`, one `BEGIN; … COMMIT;`, safe to rerun, first line a `--` comment. The next free number is in `AGENTS.md`. Each new migration gets a static test `apps/api/tests/unit/test_migration_0NN.py` in the style of `test_migration_031.py`.
- **Locks:** lock product rows (`services.stock.lock_products`) before `lock_levels`. A tenant-row lock taken before an audit insert uses `FOR NO KEY UPDATE`.
- **asyncpg:** no JSONB codec. Read JSONB as text and `json.loads` it. Write with `json.dumps(...)` and a `::jsonb` cast.
- **Web:** standalone components with signals, Transloco strings in both `en.json` and `bn.json` (same keys), `--shopper-*` tokens and the shared classes in `src/styles.scss`. Component styles stay under 2 kB where possible (4 kB fails the build). Check new pages at 360 px in Bangla.
- **Line endings:** `.gitattributes` stores text as LF. Do not rewrite whole files to change line endings.
- **Money:** `Decimal` in Python, strings with 2 decimals over the wire from mobile.

## Contract form (S to V, and R)

These sessions fix every decision (files, SQL, routes, amounts, rules, tests) but leave the function bodies to the agent, so the plan stays short and does not go stale while other sessions edit the same files. For S to V this replaces the "full code or exact edit" rule above. Everything else there still holds, plus:

1. Read only `AGENTS.md`, the session's section, "Shared rules" below, and what **Read first** names. Search inside the other files in **Files**; do not read them whole.
2. Before editing: `git status --short` on the **Files**. If another session is changing one of them, wait.
3. Write the listed tests first and see them fail for the stated reason. Then change the code.
4. If a fact in **Facts** is no longer true, or a rule cannot be met inside **Files**, set the row to `blocked` and say why. Do not work around it.
5. Run only the tests of the area while working. Run the full suites once, at Verify.
6. Update the Baselines line above and the Tracker row. If a migration was added, update the next free number in `AGENTS.md`.

## Shared rules

- `<MIG>` is the next free migration number in `AGENTS.md` at the time of the session. Every migration gets `test_migration_<MIG>.py`, is applied twice on `shopper_verify`, and forces RLS, tenant-qualified foreign keys and grants on each new table (copy the style of 031 and 032).
- A new `tenant_data` table with a `tenant_id` is also added to `TENANT_EXPORT_TABLES` in `services/migration_service.py`, parents first. Shop delete finds tables by itself.
- Lock order in one transaction: invoice or purchase order, then its customer or supplier (`FOR NO KEY UPDATE`, T5), then **all** products the whole request will touch (`lock_products`, once), then `lock_levels`, then the ledger. The first audited insert takes a lock for the whole shop until commit, so locking another product after it can deadlock (reproduced 2026-12-23, see S10).
- What a customer owes on invoices (used by T1, T3, T5, T6): sum of `total_amount - amount_paid` over invoices that are not draft or cancelled, less the unapplied part of `customer_collections`. Do not sum `balance_due`: it is never negative, and a cancelled invoice keeps its old value.
- What the shop owes suppliers (T2, T3, T5, T6): sum of `total_amount` over received purchase orders, less all `supplier_payments`. Do not sum the orders' `balance_due`: it stops at 0 when paid goods are sent back.
- Both are read in `services/party.py` (T5), per customer or supplier. Opening dues (`is_opening`) count in what is owed, and in no sales, purchase or VAT figure.
- Every money write takes a client `request_id` (UUID) with a unique key per tenant. A repeat returns the first result, not a second row and not an error.
- Business dates are Bangladesh dates: use `core/clock.py` (S1), never `date.today()` or `datetime.now().date()`. In SQL, `CURRENT_DATE` is right inside a shop transaction (S1), but not in migrations.
- Any API route or schema change: `python apps/api/scripts/export_openapi.py`. Any web text: same key in `en.json` and `bn.json`. Any mobile text: both `.arb` files, then `flutter gen-l10n`.
- **Verify, API sessions:** API unit and integration suites pass, counts not below the baseline. **Web sessions:** `ng test`, `ng build`, `npm run e2e`. **Mobile sessions:** `flutter test`, `flutter analyze`.
- Old tills stay in use after an API change. No API session may make a payload from the current till fail that passed before, unless the session says so.

## Already in the tree (K1, 2026-12-23)

Read before writing code in these sessions. Where a session file says otherwise, the code decides.

- Products have brand, size, colour, model, material, supplier, HS code, shelf location, warranty, reorder level, factory barcode, custom `attributes` and linked variants (`variant_group`). Web editing is `features/products/product-edit.component.*`.
- `/pos/sync` leaves out products with no selling price.
- Stock can carry `batch_no` and `expiry_date` on cost layers; dated stock is used first-expiry-first. Purchase order receiving asks for them too.
- `services/shop_print.py` builds the shop header, footer, payment lines and logo (U7 reuses it). Price tags are `services/price_tags.py`.
- Mobile has `screens/scan_screen.dart`, route `/scan` (U3 extends it).
