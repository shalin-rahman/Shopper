# Master Implementation Plan (2026-11-13)

This is the only plan for the work left in Shopper, and the place to pick work from.
[tasks.md](../../../.specify/specs/shopper-platform/tasks.md) only lists requirement status and open items.
Older plans are finished and kept as history in [docs/archive](../../archive/).

## How to use this plan (read first, every session)

1. Read [AGENTS.md](../../../AGENTS.md), then this "How to use" section and the "Global rules". Nothing else is needed to start.
2. Take the first row in the **Tracker** whose status is `todo` and whose `Needs` are all `done`.
3. Read only that session's section. Then read what its **Read first** line names, and search for the rest: never print a whole file over about 300 lines. Do the steps in order. Each step names the files, the code and the test.
4. Run the session's **Verify** commands. Every check must pass. If one fails and the fix is outside the session's files, stop, set the row to `blocked`, and write the reason in the row.
5. Set the row to `done` with the date; the test counts and notes go to the finished sessions file (below). Also update the other docs the session makes out of date (README, DEPLOY, ARCHITECTURE_MAP, tasks.md, spec.md; user, 2026-12-23), only the lines that changed. A session that adds an env var also updates `.env.example` and `docs/DEPLOY.md`.
6. Commit only when the user asks. Use one commit per session, message `<type>(<area>): <session id> <summary>`.

A session is sized for one sitting: at most about 6 files changed and one test file added. Do not merge sessions.

**Finished sessions** (their steps, test counts and "Decided here" notes) are in [2026-11-13-master-plan-done.md](2026-11-13-master-plan-done.md). Do not read it whole: search it for the session ID when an open session names one. When you finish a session, move its section and its long Tracker note there, and leave the row here with `done` and the date.

## How a session is written (so every agent does the same thing)

Any agent, of any make, that follows a session must end with the same files and the same results. So each session from F3 on has these parts, and nothing in them is left to the agent's taste:

- **Needs:** the sessions that must be `done` first.
- **Files:** the closed list of files the session may create, change or delete. Touch no other file.
- **Read first:** the functions to read before editing, and one test to copy. API paths start at `apps/api`; a test without a path is under `apps/api/tests`. If a name is gone, search for it. Whoever changes a session keeps this line right.
- **Steps:** numbered. Each step is one of: full code for a new file; an exact edit (old text → new text, copied from the file); or an exact command. Never "find", "e.g.", "if needed", "where possible", "or similar", or a choice between two ways. The plan makes every decision.
- **Verify:** exact commands, each with the result it must give (a count, `0`, "no output", "exit 0").
- **Done when:** what the Tracker row gets, word for word apart from the counts and the date.
- **Out of scope:** things the agent may notice but must not change. Report them in the row instead.

Sessions S1 to V7 use a shorter **contract form**; its rules are in "Stages S to V".

Placeholders are written `<NAME>`. A step says where each value comes from (for example "`<U_PASS>`: the passed count printed by Verify 1"). Fill them in exactly; do not reword the text around them.

If the tree does not match a step (an old text is missing, a count differs from the one the plan expects, a command fails), stop. Do not adapt the step. Set the row to `blocked` and write what you found. The next planning pass fixes the session.

A new session is added in this same form. If writing it needs a decision, ask the user first (question dialog, options explained, recommended first) and write the answer into the session.

## Global rules

- **Never break what works.** Before the first edit, run the baseline command for the area you touch. The counts must not drop afterwards, except for tests the session deletes on purpose (it says so).
- **Baselines (updated 2026-12-24):** API unit `691 passed, 12 skipped` without `tests/integration`. API integration on shopper_verify `319 passed, 0 skipped`. Web: `ng test` 264 passed, Playwright e2e 66 passed, `ng build` passes. Mobile: `flutter test` 128 passed, `flutter analyze` no issues.
- **Commands**
  - API unit: `cd apps/api && python -m pytest -q`
  - API integration (scratch DB only): from `apps/api`, set `INTEGRATION_TEST=1`, `MIGRATE_DATABASE_URL` (superuser or migrate role), `DATABASE_URL` (login role that is a member of shopper_app, NOBYPASSRLS), `JWT_SECRET_KEY` (32+ chars), then `python -m pytest tests/integration -q`.
  - Web: `cd apps/shopper-web && npx ng test --watch=false --browsers=ChromeHeadless && npx ng build`
  - Mobile: `cd shopper-mobile && flutter test && flutter analyze`
  - Migrations on scratch DB: `python database/run_migrations.py` with `MIGRATE_DATABASE_URL` pointing at the scratch DB.
- **Databases:** use only the scratch DB `shopper_verify`. Never `shopper`, `ShoppersDB`, or any Neon URL.
- **Migrations:** numbered SQL in `database/migrations`, one `BEGIN; … COMMIT;`, safe to rerun, first line a `--` comment. 032 to 035 exist (034 is F2's). 036 to 040 are taken too; the next free number is in `AGENTS.md`. Each new migration gets a static test `apps/api/tests/unit/test_migration_0NN.py` in the style of `test_migration_031.py`.
- **Locks:** lock product rows (`services.stock.lock_products`) before `lock_levels`. A tenant-row lock taken before an audit insert uses `FOR NO KEY UPDATE`.
- **asyncpg:** no JSONB codec. Read JSONB as text and `json.loads` it. Write with `json.dumps(...)` and a `::jsonb` cast.
- **Web:** standalone components with signals, Transloco strings in both `en.json` and `bn.json` (same keys), `--shopper-*` tokens and the shared classes in `src/styles.scss`. Component styles stay under 2 kB where possible (4 kB fails the build). Check new pages at 360 px in Bangla.
- **Line endings:** `.gitattributes` stores text as LF. Do not rewrite whole files to change line endings.
- **Money:** `Decimal` in Python, strings with 2 decimals over the wire from mobile.

## Decisions applied in this plan

The user confirmed D2, D3, D4 and D6 on 2026-11-13. D1 and D5 are defaults. If the user changes one, edit the sessions listed next to it before running them.

| ID | Decision | Sessions |
|---|---|---|
| D1 | The Admin link leaves the staff nav. The platform admin opens `/admin/tenants` directly with the platform API key. | B2 |
| D2 | Account transfers and supplier payments need accountant, manager or admin. Expenses stay open to all staff. Staff create stays admin only. | A3 |
| D3 | `module_access` only hides web nav links and routes. A missing key means the module is on. The API does not enforce modules (deferred X3). | B2 |
| D4 | Theme: the user's own saved choice wins. The tenant theme applies only when the user has not picked one. | B1 |
| D5 | Per-branch FIFO costing is deferred (X2). The QR link expiry stays an app setting (closed, no work). | none |
| D6 | Mobile login takes a shop code (tenant subdomain), username and password. | E1, E2 |
| D7 | (user, 2026-12-23) A cashier sells, takes payments, collects dues and takes returns with refunds. Price, stock and product changes, deletes and cancelling an issued invoice need a manager. Buying price is hidden from cashiers. | S5, S6, S7 |
| D8 | (user, 2026-12-23) Staff always picks the invoice when collecting a due. No automatic "oldest first". | S3, S4 |
| D9 | (user, 2026-12-23) Old sales and purchases are not posted one by one. One opening entry per shop sets stock, dues and payables; the owner enters cash and bank. | T3 |
| D10 | (user, 2026-12-23) Decimal quantities for weighed and measured units, and buying by box with selling by piece. | U1, U2, U3 |
| D11 | (user, 2026-12-23) Excel import of products with opening stock, customers and suppliers with old dues, before the pilot. | U11 |
| D12 | (user, 2026-12-23) The Android app is given to shops as an APK file signed with the user's own key. Google Play may come later with the same key. | V7 |
| D13 | (user, 2026-12-23) The change log records the staff member, and the owner gets a screen for it before the pilot. | S5, U12 |
| D14 | (user, 2026-12-23) Goods received without a purchase order: the form asks how they were paid (cash, bank, mobile wallet, supplier credit, owner's money). Default: owner's money. | T2 |
| D15 | (user, 2026-12-24) The pilot waits for everything: all sessions, the leftover details (R1 to R8) and the VAT consultant's answers (V3). Accounting (T) comes before the shop features (U). | order, V6 |
| D16 | (user, 2026-12-24) Staff: monthly salary and each payment or advance are recorded and posted as an expense. No attendance, overtime or payslips. Staff NID is not stored. | R3 |
| D17 | (user, 2026-12-24) One BIN per shop. A branch has its own address and phone, not its own BIN. | R4 |
| D18 | (user, 2026-12-24) An expense can carry one small receipt photo, kept in the database. | R7 |
| D19 | (user, 2026-12-24) Sessions are added for the missing reports, and for the actions the shop and the platform need but do not have. | U13, U14, U15, U16 |
| D20 | (user, 2026-12-24) A wrong money entry is never overwritten: a manager cancels it with a reason and enters it again. The platform keeps a trial end and a paid-until date per shop; fees are recorded by hand, with no online collection. Platform reports show a shop's activity and its monthly sales total, the total only for a shop that agreed to it; never customers, prices, costs or stock (changed by the user the same day; it was "never its money"). | U13, U15, U16, V12 |
| D21 | (user, 2026-12-24) The shop's admin may edit every entry, and every edit is in the change log with who, when, old and new values. An edit keeps the old row: it cancels it and writes a linked new one (D20). An issued invoice or note is a tax paper with a number, so an edit of it makes a new paper and cancels the old one. | U12, U13 |
| D22 | (user, 2026-12-24) Sales by day for any date range come early, not with the other sales reports. | S13, U9 |
| D23 | (user, 2026-12-24) Added before the pilot: error monitoring, security headers with a sign-in limit per account, a notice for old prices on the till, dependency and code checks in CI, privacy and terms pages. | V8, V9, V10, V11, V12 |
| D24 | (user, 2026-12-24) Error reports stay in Shopper's own database; no outside company such as Sentry gets them. A sign-in limit slows one address down (5 wrong passwords, 15 minutes), so nobody can lock an owner out on purpose from one place. | V8, V9 |
| D25 | (user, 2026-12-24) Real shops are hosted on Render (paid plan) and Neon, both in Singapore. | V12, V6 |
| D26 | (user, 2026-12-24) How long the phone keeps sales that reached the server is a setting of each shop: 30 days at first, or 90 days, 1 year, or never remove. Unsent sales are never removed. | V14 |
| D27 | (user, 2026-12-24) Values that differ per server or owner are settings, not code. Done at once: platform owner's login, shop addresses, default VAT on new products, Redis off in Compose. The rest is V15 and V16. | V15, V16 |
| D28 | (user, 2026-12-24) The owner approved the privacy and terms texts. Before the pilot, the platform admin page reminds the owner to delete a closed shop's data after the promised 90 days. | V12, V17 |
| D29 | (user, 2026-12-24) Issuing an invoice on the web may carry a payment in the same step, saved together or not at all, with a `request_id`. Only the part left unpaid counts against the credit limit, so a customer who pays in full is never stopped. Above the limit is 409; a manager or admin may allow it. | T5, U4 |
| D30 | (user, 2026-12-24) A shop setting holds the default credit limit for customers without their own. It starts as "no limit", so nothing changes for a shop until it chooses. The customer's own `credit_allowed` and `credit_limit` win over it, and the page shows the difference between "use the shop's default" and "no limit". | T5 |
| D31 | (user, 2026-12-24) Only managers and admins set `credit_allowed`, `credit_limit` and an opening due; cashiers and accountants see them, and the API answers a change with 403. The other customer fields stay open to all staff. Assumed, not asked: the same rule for a supplier's opening due. | T5 |
| D32 | (user, 2026-12-24) A purchase line is rounded the same way as a sale line: half up to 2 decimals. With it, as proposed in U1: a unit cost has at most 4 decimals, and the small rest between the line and its cost layer goes to `5002`. | U2 |
| D33 | (user, 2026-12-25) Rounding is a setting of each shop: the number of decimals (0, 1 or 2, always half up), separately for sale lines, purchase lines and the bill total. All three start at 2, so nothing changes until a shop chooses. The difference on a bill is shown on the receipt and posted in the books. D32 is the default for purchase lines. | U18, U19 |

## Tracker

Status values: `todo`, `doing`, `done`, `blocked`. Fill `Result` with date and test counts.

| ID | Session | Needs | Status | Result |
|---|---|---|---|---|
| P0 | Commit pending work, LF line endings, sync docs and agent memory | none | done | 2026-11-13 |
| A1 | API: tenant settings readable by all staff | none | done | 2026-11-22 |
| A2 | API+web: gateway return and IPN URLs | none | done | 2026-11-22 |
| A3 | API: typed bodies and roles for money and staff endpoints | none | done | 2026-11-22 |
| A4 | API: make test_pos_e2e run against the scratch DB | none | done | 2026-11-27 |
| B1 | Web: tenant settings store, theme and language after login | A1 | done | 2026-11-22 |
| B2 | Web: nav by role and module, module guard, module switches | B1 | done | 2026-11-22 |
| B3 | Web: warn before leaving /settings with unsaved changes | none | done | 2026-11-22 |
| B4 | Web: translate home, accounting, customers, expenses | none | done | 2026-11-22 |
| B5 | Web: translate inventory, invoices, procurement, staff, suppliers | B4 | done | 2026-11-22 |
| B6 | Web: Playwright checks (settings 360 px Bangla) and page look-over | B2, B3, B5 | done | 2026-11-22 |
| B7 | Web: Bangla letter-spacing and pale tints | B6 | done | 2026-11-22 |
| C1 | DB: migration 032, tenant-qualified foreign keys | none | done | 2026-11-27 |
| C2 | DB: apply 032 on scratch, cross-tenant FK integration tests | C1 | done | 2026-11-27 |
| D1 | Tests: DB-backed product, invoice, return and refund flows | A4, C2 | done | 2026-11-27 |
| D2 | Tests: marketplace search and suspended tenant on a real DB | A4 | done | 2026-11-27 |
| D3 | DB: marketplace search lists trialing and past_due shops (migration 035) | D2 | done | 2026-11-27 |
| E1 | Mobile: API URL, shop code and request headers | none | done | 2026-12-11 |
| E2 | Mobile: login matches the API | E1 | done | 2026-12-11 |
| E3 | Mobile: products from /pos/sync, remove dead calls | E1 | done | 2026-12-11 |
| E4 | Contract check: openapi.json and a mobile path test | E2, E3 | done | 2026-12-11 |
| F1 | Web: branches screen | B2 | done | 2026-12-11 |
| F2 | DB+API: branch on invoices and POS sales (migration 034) | C2, D1 | done | 2026-12-11 |
| G1 | CI: run on dev, dev2, dev_gStudio, add web unit tests and Flutter | none | done | 2026-12-11 |
| G2 | Repo: remove one-off scripts, mark old docs historical | none | done | 2026-12-11 |
| F3 | DB: reapply the changed 034 on shopper_verify, rerun integration | F2 | done | 2026-12-18 |
| H3 | Web: settings page styles under 2 kB | none | done | 2026-12-19 |
| I0 | Owner login (web+mobile), shop delete, `run_local.bat` | none | done | 2026-12-18 |
| I1 | DB+API+web: shop deletion record, owner-only delete (migration 036) | none | done | 2026-12-19 |
| I2 | OpenResty login rate limit, bcrypt off the event loop | I1 | done | 2026-12-19 |
| I3 | Mobile: owner login and offline messages, picker Close | none | done | 2026-12-19 |
| I4 | Mobile: home shows today's local numbers, fix action overflow | I3 | done | 2026-12-19 |
| G3 | Docs close-out (README, DEPLOY, ARCHITECTURE_MAP, spec, tasks, AGENTS) | F3, H3, I1, I2, I3, I4 | done | 2026-12-19 |
| H1 | Requirements: fold the root `ShopperRequirments.txt` into `docs/ShopperRequirements.txt` | user decision | done | 2026-12-11 |
| H4 | Repo: remove stray untracked copies | user decision | done | 2026-12-11 |
| M1 | Repo: merge dev_gStudio (incl. dev2) into dev, keep dev's own features | none | done | 2026-12-22 |
| M2 | DB: apply 037 on shopper_verify, run integration incl. `test_reports_and_admin.py` | M1 | done | 2026-12-23 |
| H2 | CI: commit the work and watch the first CI run | G3, H1, H4, M2, user commit | done | 2026-12-23 |
| N1 | CI: publish images from `dev`, after the tests pass | H2 | done | 2026-12-23 |
| N2 | Repo: group Dependabot minor and patch updates | H2 | done | 2026-12-23 |
| N3 | CI: first run of the link check | H2 | done | 2026-12-23 |
| N4 | Runtime check of the I2 login rate limit | I2 | done | 2026-12-23 |
| N5 | Docs: bring `spec.md` and `tasks.md` up to date | N1, N2, N3, N4 | done | 2026-12-23 |
| N6 | CI: commit and push N1 to N5, watch the run | N5, user commit | done | 2026-12-23 |
| K1 | Product catalog import, shop profile and logo on papers, price tags, mobile scanning, linked variants, more product fields, batch and expiry (migrations 038 to 040) | none | done | 2026-12-23 |
| S1 | API: sale date, order number clash, Bangladesh dates | none | done | 2026-12-23 |
| V4 | CI runs everything | none | done | 2026-12-23 |
| S10 | API: full returns, money to 2 decimals, sync deadlock, who sold | S1 | done | 2026-12-23 |
| S2 | Mobile: honest sync, automatic sync, change due | S1 | done | 2026-12-23 |
| S5 | API: check staff on every request, reset passwords | none | done | 2026-12-23 |
| S3 | DB+API: pay, collect and refund on an invoice | S10 | done | 2026-12-23 |
| S4 | Web: take payment, collect a due, refund | S3 | done | 2026-12-23 |
| S6 | Web and mobile: show each role only what it may do | S5 | done | 2026-12-23 |
| S7 | API: enforce the roles | S6 | done | 2026-12-23 |
| S8 | API+web: find any invoice, true home totals, marketplace | S4 | done | 2026-12-23 |
| S9 | Gate: one shop day, end to end | S2, S3, S4, S5, S6, S7, S8, S10 | done | 2026-12-24 |
| S11 | API+web+mobile: a repeated stock change or return counts once | S9 | done | 2026-12-24 |
| V5 | Backup and restore | none | done | 2026-12-24 |
| V7 | Android app signed with the user's own key | none | blocked | 2026-12-24, committed in da4d5bb: built in a Flutter 3.41.5 container. Without a key the release build stops; with a throwaway key `build_release.sh` made an APK signed by that key (`apksigner`), application id unchanged; the debug key is used only with `SHOPPER_DEBUG_SIGNING=1` and no key file. Mobile 121 passed (8 new), analyze clean. Also refreshed `pubspec.lock` (it still listed removed packages, so every build dirtied the tree). **Waits for the user:** make the real key and keep two copies outside the computer (README, "Release build"). Not installed on a phone. |
| V1 | Tax numbers for customers and suppliers | S9 | done | 2026-12-24 |
| S12 | API+web: a repeated expense, supplier payment, supplier return or transfer counts once | S9 | done | 2026-12-24 |
| T1 | DB+API: ledger posting service, sales side | S12 | done | 2026-12-24 |
| T2 | API: ledger posting, purchase, stock and expense side | T1 | done | 2026-12-24 |
| T3 | DB+API+web: opening balances | T2 | done | 2026-12-24 |
| S13 | API+web: sales by day, for any date range | S8, T3 | done | 2026-12-24 |
| S14 | API+web: small faults of the back office (month total, dates, stock types, invoice search) | S13 | done | 2026-12-24 |
| T4 | API+web: trial balance, profit and loss, balance sheet, cash book | T3 | done | 2026-12-24 |
| T5 | API+web: customer and supplier statements, credit limit | T4 | done | 2026-12-24 |
| T6 | Gate: the books always balance | T5 | done | 2026-12-24 |
| U1 | DB+API: decimal quantities by unit | S9 | done | 2026-12-24 |
| U2 | DB+API+web: buy by box, sell by piece | U1 | todo |  |
| U3 | Mobile: decimals and packs | U1, U2, S2 | todo |  |
| U17 | API: split `routers/invoices.py` | U2 | todo |  |
| U18 | DB+API+web: rounding as a shop setting | U2, U17 | todo |  |
| U19 | Mobile: the shop's rounding at the till | U3, U18 | todo |  |
| U7 | Receipts with the shop's name | U3, U19 | todo |  |
| U4 | Web: full invoice and counter sale | S8, U2, U17, U18 | todo |  |
| U5 | Till: discount, customer, price limits | U3, U19, T5 | todo |  |
| U6 | Shifts and day-end | T6, U5, U17 | todo |  |
| U8 | Low stock, stock count, cost rules | T6, U2 | todo |  |
| U9 | Sales reports | T6, U5 | todo |  |
| U11 | Excel import: products, customers, suppliers | V1, T5, U2 | todo |  |
| U12 | Change log screen for the owner | S5, T6 | todo |  |
| R1 | Customers: type, delivery address, custom fields | V1, T5 | todo |  |
| R2 | Suppliers: bank and wallet details, custom fields | V1, T5 | todo |  |
| R4 | Branches: address and phone on papers | U7 | todo |  |
| R3 | Staff: contact details, salary and salary payments | U6, U12 | todo |  |
| R7 | Expenses: payee, reference, receipt photo, repeating | U6 | todo |  |
| R8 | Size and colour on the scan card, more than one bank account | U4, U6 | todo |  |
| R5 | Sales: delivery challan, salesperson, terms | U4, U7, U17, R1, R4 | todo |  |
| U13 | DB+API+web: cancel or edit any saved entry, cancel a purchase order, manage categories, change own password | T6, U6, U12, R3, R7 | todo |  |
| U14 | API+web: purchase, expense and stock reports; Excel and PDF for every report | U9, U13, R4 | todo |  |
| U15 | DB+API+web: platform billing: trial end and subscription payments | S9 | todo |  |
| U16 | API+web: platform admin reports | U14, U15 | todo |  |
| U10 | Gate: a grocery and a cloth shop | U4, U6, U7, U8, U9, U11, U12, U13, U14, U17, U18, U19, R1, R2, R3, R4, R5, R7, R8 | todo |  |
| V2 | Purchases with supplier invoice and input VAT | V1, T6 | todo |  |
| V8 | API+web+mobile: error reports and an outside check | S9 | todo |  |
| V9 | API+infra: security headers and a limit per account | U13 | todo |  |
| V10 | Mobile: say when prices are old | U5, U6 | todo |  |
| V11 | CI: known security faults and code checks | none | todo |  |
| V12 | API+web: privacy and terms pages, consent, sales total for the platform | V8, U16 | todo |  |
| V13 | Infra: containers do not run as root | V9, V11 | todo |  |
| V14 | DB+API+web+mobile: how long sent sales stay on the phone, set per shop | U3, U5, U6, V10 | todo |  |
| V15 | API+infra: server limits as settings, old owner accounts | V9, V13 | todo |  |
| V16 | API+web+mobile: operator's details and the buyer-number limit from the server | V12, U5 | todo |  |
| V17 | DB+API+web: reminder to delete a closed shop's data | U15, V8 | todo |  |
| V3 | VAT consultant review | user | blocked | Waits for a VAT consultant. |
| V6 | Gate: pilot shop | S11, U10, U15, U16, V2, V3, V4, V5, V7, V8, V9, V10, V11, V12, V13, V14, V15, V16, V17, X4, X7 | todo |  |
| K2 | Cleanup: untranslated and cut-off app text, sync tooltip, seed script, product forms at 360 px | none | done | 2026-12-23 |

Order when one person works alone: A1, A2, A3, B1, B2, B3, B4, B5, C1, C2, A4, D1, D2, D3, E1, E2, E3, E4, B6, F1, F2, G1, G2, F3, H3, I1, I2, I3, I4, G3, H1, H4, M1, M2, H2, N1, N2, N3, N4, N5, N6. H1 and H4 wait for the user's answer and may run any time after it.

Then, for the stages added on 2026-12-23: S1, V4, S10, S2, S5, S3, S4, S6, S7, S8, S9, S11, V5, V7, V1, S12, T1, T2, T3, S13, S14, T4, T5, T6, U1, U2, U3, U17, U18, U19, U7, U4, U5, U6, U8, U9, U11, U12, R1, R2, R4, R3, R7, R8, R5, U13, U14, U15, U16, U10, V2, V8, V9, V10, V11, V12, V13, V14, V15, V16, V17, V6. R6 is inside V2. The Tracker rows are in this same order, so "first `todo` row" and this list agree. V4 comes first so CI guards every later session; S10 comes before S2 because automatic sync makes its deadlock more frequent; V1 comes early because a sale of 200,000 or more cannot be invoiced on the web until then.

Blocked on outside input (not in the tracker; see "Blocked and deferred"): X1 gateway contracts, X4 live deploy checks, X7 emulator checks, X8 first published images.

---

## Stages S to V: complete business operations (added 2026-12-23)

From the product review of 2026-12-23. Work top to bottom. A stage is finished only when its gate session (S9, T6, U10, V6) is `done`.

### Contract form (S to V, and R)

These sessions fix every decision (files, SQL, routes, amounts, rules, tests) but leave the function bodies to the agent, so the plan stays short and does not go stale while other sessions edit the same files. For S to V this replaces the "full code or exact edit" rule above. Everything else there still holds, plus:

1. Read only `AGENTS.md`, the session's section, "Shared rules" below, and what **Read first** names. Search inside the other files in **Files**; do not read them whole.
2. Before editing: `git status --short` on the **Files**. If another session is changing one of them, wait.
3. Write the listed tests first and see them fail for the stated reason. Then change the code.
4. If a fact in **Facts** is no longer true, or a rule cannot be met inside **Files**, set the row to `blocked` and say why. Do not work around it.
5. Run only the tests of the area while working. Run the full suites once, at Verify.
6. Update the Baselines line and the Tracker row. If a migration was added, update the next free number in `AGENTS.md`.

### Shared rules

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

### Already in the tree (K1, 2026-12-23)

Read before writing code in these sessions.

- Products have brand, size, colour, model, material, supplier, HS code, shelf location, warranty, reorder level, factory barcode, custom `attributes` and linked variants (`variant_group`). Web editing is `features/products/product-edit.component.*`.
- `/pos/sync` leaves out products with no selling price.
- Stock can carry `batch_no` and `expiry_date` on cost layers; dated stock is used first-expiry-first. Purchase order receiving does not ask for them yet (V2).
- `services/shop_print.py` builds the shop header, footer, payment lines and logo (U7 reuses it). Price tags are `services/price_tags.py`.
- Mobile has `screens/scan_screen.dart`, route `/scan` (U3 extends it).

Facts for S2 to V6 rechecked against the tree on 2026-12-23 (after K1): the mobile local schema is still 5, `syncOrders` still returns `void`, receipts still cut quantities with `int()`, the home page still has the sample amount, and the marketplace page reads `items` while the API sends `products`. The next migration was 041 then; see `AGENTS.md` for the present one.

### Second review (2026-12-23)

The plan was checked again against the code, and the main doubts were run on a scratch database. Reproduced: a full return of a till sale is refused when its VAT was rounded down; web invoices store 4 decimals (96.6425), which a 2-decimal payment can never clear; two tills syncing at once deadlock; an order paid 500 with 200 sent back shows 0 owed instead of -200; 12 old migrations cannot be applied twice. From the code: no invoice records who sold it. S10 is new; S2, S3, S5, S6, S8, T1 to T3, T5, T6, U2, U3, U5, U6, U9 and V4 were corrected.

### Report and action check (2026-12-24)

Every report and write route was compared with what a shop and the platform admin do daily (read from the code, nothing run). Most missing shop reports were already in T4, T5, U6, U8, U9, U12 and V2. U13 to U16 cover the rest. Fixed at once: the VAT and 6.1 reports on the web started on the last day of the previous month.

### Coverage: every review finding and its session

| Finding | Session |
|---|---|
| Tendered cash above the total is rejected; app says "sync complete" on rejection; sync only by button | S2 |
| Till order numbers repeat (last 6 digits of the clock), so a sale is refused forever | S1 (server), S2 (till) |
| Late sales dated on the sync day; UTC used as the business date | S1 |
| Full return refused, payment cannot clear a 4-decimal total, two tills deadlock, seller not recorded | S10 |
| Till signs the cashier out every 60 minutes | S5 (12 hours), S2 (automatic sync never signs out) |
| No cash payment on an invoice; collection does not clear a due; no record of cash refunds | S3, S4 |
| Cashier can change price and stock, delete, cancel, see cost; disabled staff keep access; no password reset | S5, S6, S7 |
| Invoice list stops at 10; home totals from 100 invoices; marketplace always empty | S8 |
| Sales, cost, purchases, payments and refunds never reach the ledger | T1, T2, T3 |
| No profit and loss, trial balance, cash book | T4 |
| No statements, credit limit, opening dues | T5 |
| No fractional quantity; receipt cuts 1.5 to 1; no box and piece | U1, U2, U3 |
| Web invoice has one line, no discount, no sell-and-pay | U4 |
| Till has no discount, change due or customer picker | S2 (change), U5 |
| No shift, cash count or day-end | U6 |
| Till receipt says "SHOPPER POS" | U7 |
| No low-stock list, no stock count, receiving without cost halves the average | U8 |
| No sales by product, category, cashier | U9 |
| No sales by day for a chosen date range (2026-12-24) | S13 |
| "Spent this month" adds up every expense; two dates in UTC; stock types in English; a due invoice past the newest 100 cannot be picked (2026-12-24) | S14 |
| The API, web and Render containers run as root (2026-12-24) | V13 |
| Sent sales stay on the phone for ever (2026-12-24) | V14 |
| No purchase, expense or stock movement report; stock history stops at 100 rows; only the 6.3 register exports, and nothing as PDF (2026-12-24) | U14 |
| Stock aging counts days since any movement; the home page and Reports value stock differently (2026-12-24) | U14 |
| A wrong expense, collection, payment or purchase order cannot be cancelled; expense categories cannot be added; staff cannot change their own password (2026-12-24) | U13 |
| No trial has an end date, so the trial check never acts; no subscription payment is recorded (2026-12-24) | U15 |
| The platform admin has no reports (2026-12-24) | U16 |
| Customer and supplier tax numbers; 200,000 rule skipped at the till | V1 |
| Mushak 6.1 lists unreceived orders and guesses VAT | V2 |
| VAT before or after discount, form layouts | V3 |
| CI skips integration and e2e; no automatic backup | V4, V5 |
| A new shop must type in every product, customer and supplier | U11 |
| App signed with a test key; a later change deletes unsynced sales | V7 |
| Change log says "system" for every shop change, and no one in the shop can see it | S5 (names), U12 (screen) |
| Goods received without a purchase order are not tied to money or a supplier | T2 |
| A stock change or a return sent again after a lost answer counts twice | S11 |
| An expense, supplier return or account transfer sent again counts twice | S12 |
| bKash, Nagad, Rocket; SSLCommerz live | X1, X4 (unchanged) |

---

## U2. DB+API+web: buy by box, sell by piece (D10)

**Needs:** U1. **Files:** new `database/migrations/<MIG>_product_packs.sql`; `products.py`, `procurement.py`, `inventory.py`, `invoices.py`, `pos.py`, `migration_service.py`; schemas; web `product-edit.component.*`, purchase and invoice forms; new integration test.

**Rules:** new `product_packs(id, tenant_id, product_id, name_en, name_bn, factor NUMERIC(18,4) CHECK (> 1), sell_price NULL, barcode NULL, is_active)`, unique name per product, and a barcode unique per shop across products and packs. Stock, cost layers and movements stay in the base unit only. Lines gain `pack_id, pack_qty, pack_factor`; `qty = pack_qty * factor` and `unit_cost = pack cost / factor` at 4 decimals, with the line total kept exact. The factor is copied to the line, so a later change does not alter old papers. A factor cannot change once used; make a new pack. Returns are in pieces. Papers print "2 box (24 pcs)".

The same migration adds the invoice number counter that U4 uses: `invoice_counters(tenant_id, day DATE, last_no INT, PRIMARY KEY (tenant_id, day))`.

**Tests:** buy 2 boxes of 24, sell 1 box and 5 pieces: 19 left and the cost is right; return 3 pieces from a box line; changing a used factor 409.

**Found in U1 (2026-12-24), settled by D32.** Purchase lines were not rounded to paisa, and three things follow:
- An exact line total and a unit cost of 4 decimals do not agree: a box of 24 for 100 is 4.1667 a piece, so 24 pieces are 100.0008 in the cost layer and 100 in the books. `check_books.py` allows 0.00005 for a line on `1200`, so it would report this. From reading, not run.
- The same happens today with a unit cost of more than 4 decimals, which the API accepts. Run: 100 at 1.23456 leaves `1200` 0.0040 away. The web sends 2 decimals.
- An order of 1.255 kg at 99.99 is 125.4875. A payment has 2 decimals: 125.49 is refused, and 125.48 leaves 0.0075 owed for ever (run). 1.25 kg does the same, and that was so before U1.

Do (D32): round each purchase line to 2 decimals with `line_money`, refuse a unit cost with more than 4, and post the small rest between the line and its cost layer to `5002`.

## U3. Mobile: decimals and packs

**Needs:** U1, U2, S2. **Files:** drift tables (schema 7; it is 6 since 2026-12-24) and `app_database.g.dart`; cart, order, product entities, repositories, use cases and blocs; cart, products, scan, inventory, checkout, VAT report and Business Analytics screens; `.arb`; `apps/api/routers/pos.py`; tests.

**Read first:** `routers/pos.py` (`OfflinePunchLine`, `parse_offline_punch_orders`, `pos_sync_data`, `pos_offline_punch`); `services/packs.py` (`check_line`, `find_pack`); mobile `app_database.dart` (the upgrade steps), `cart_bloc.dart`, `cart.dart`, `scan_screen.dart`. Test to copy: `shopper-mobile/test/data/sources/local/upgrade_test.dart`.

**Rules:** `orderItems.quantity`, `cartItems.quantity` and `products.stockQuantity` become real, with a tested upgrade from 6 to 7 that keeps unsynced sales. `orders` gains `soldBy` (staff id), sent as `soldBy`; the server stores it in `created_by` when it is a staff member of this shop, else the token's user, because another cashier may do the sync (`routers/pos.py` and its test). `toDouble(stock).round()` goes. Weighed goods open a number pad for quantity or amount ("৳50 worth" gives the quantity at 3 decimals); the plus and minus steps stay for pieces. Pack choice on the scan card and in the cart; a pack barcode selects the pack. Money uses the U1 rounding and value table: `apps/api/tests/unit/line_money.json` (`amount` is before VAT, `vat` is on the rounded amount; round half up on exact decimals, since a `double` gets 1.005 wrong). `/pos/sync` sends `unit` and `allow_decimal`; send `quantity` as text with at most 3 decimals. **Tests:** upgrade with one unsynced sale; value table; scan of a pack.

## U17. API: split `routers/invoices.py`

**Needs:** U2. **Files:** `apps/api/routers/invoices.py`; new `apps/api/routers/invoice_returns.py`, `apps/api/routers/invoice_payments.py`, `apps/api/services/invoice_lines.py`; `apps/api/main.py`; import lines only in `test_checkout_link.py`, `test_credit_note_vat.py`, `test_invoice_issue.py`, `test_product_invoice_core.py`, `test_units.py`; `docs/openapi.json`; `docs/README.landing.md`, `docs/ShopperRequirements.md`, `docs/ARCHITECTURE_MAP.md` where they name the file.

**Read first:** `grep -n "^def \|^async def \|^@router" apps/api/routers/invoices.py`, its imports, and the two lines in `main.py` that name `invoices`. Move by line range with a script; the bodies need no reading.

**Facts:** the file has about 1,360 lines, and U4, U6, U13, R5 and V15 all open it. Only `main.py` and the five tests import it.

**Rules:** a pure move. Function names, bodies, SQL, routes, roles and answers do not change; nothing is renamed, tidied or fixed (a fault found goes into the plan). Each router uses `prefix="/v1/tenant/invoices"` and `tags=["invoices"]`, and `main.py` includes all three. Routers do not import each other.
- `services/invoice_lines.py` (used by more than one router): `_money`, `_line_subtotal`, `_calculate_invoice_totals`, `_split_discount`, `_lines_vat`, `_write_sales_vat_lines`, `_restock_at_sale_cost`, `_earlier_refund`, `_insert_refund`, `_read_invoice`, `_row_to_out`.
- `routers/invoice_returns.py`: `create_sales_return`, `_earlier_return`, `_allocate_return_item`, `_apply_return_discount`, `_write_credit_note_vat_lines`, `_TOTAL_SLACK`.
- `routers/invoice_payments.py`: `take_payment`, `refund_invoice`, `_check_payable`, `create_checkout_link`, `get_invoice_qr`, `get_invoice_mushak_pdf`.
- `routers/invoices.py` keeps the rest: create, list, read, issue, cancel, `set_missing_buyer` and their helpers. A helper that U2 added goes where it is used; if two files use it, into the service.

**Tests:** no new test file. The full unit and integration suites pass with the same counts as before the split. A script compares the source of every function (`ast.get_source_segment`) in `git show HEAD:apps/api/routers/invoices.py` with the new files: all present once, all equal. If the file has uncommitted changes at the start, keep a copy of it outside the repository and compare with that. After `export_openapi.py`, `docs/openapi.json` has the same paths and schemas; only the order may differ.

## U18. DB+API+web: rounding as a shop setting (D33)

**Needs:** U2, U17. **Files:** new `database/migrations/<MIG>_rounding.sql` and its static test; `apps/api/services/units.py`, `invoice_lines.py`, `ledger.py`; `routers/settings.py`, `invoices.py`, `invoice_returns.py`, `invoice_payments.py`, `pos.py`, `procurement.py`, `inventory.py`, `receipts.py`, `books.py`; `schemas/tenant.py`, `invoice.py`, `procurement.py`; `line_money.json`; web settings page, tenant settings service, invoice and purchase forms; `en.json`, `bn.json`; new `tests/integration/test_rounding.py`; `test_check_books.py`, `test_units.py`; `docs/openapi.json`.

**Read first:** `services/units.py`; `services/ledger.py` (`post_sale`, `post_receipt`); `routers/settings.py`; in `routers/pos.py` the class `OfflinePunchOrder`; in `invoice_returns.py` `create_sales_return` and `_TOTAL_SLACK`. Tests to copy: `test_sale_integrity.py`, `test_migration_052.py`.

**Facts (read 2026-12-25):** `line_money` always gives 2 decimals. An invoice's total is subtotal + VAT - discount, with no place for a rounding amount. `post_sale` books income as total less VAT, so a rounded total would change `4000` silently. The profit and loss reads its accounts by code.

**Rules**
1. `platform.tenant_settings` gains `sale_line_decimals`, `purchase_line_decimals` and `bill_total_decimals`, each `SMALLINT NOT NULL DEFAULT 2 CHECK (BETWEEN 0 AND 2)`. `invoices` gains `rounding NUMERIC(18,4) NOT NULL DEFAULT 0`. Managers and admins change the settings, like the others on that page.
2. `line_money(qty, price, decimals=2)`, half up. A line's VAT is taken on the rounded line and always keeps 2 decimals.
3. Bill: exact = subtotal + VAT - discount; total = exact rounded to `bill_total_decimals`; `rounding` = total - exact, which may be below 0. The credit limit, payment and buyer-number rules use the total.
4. A setting counts for new papers only. An invoice, order or draft keeps the amounts it was saved with.
5. Purchases: `purchase_line_decimals` on each line; the rest between the line and its cost layer goes to `5002`, as in U2. There is no bill rounding for purchases.
6. Till: an order may carry `lineDecimals`, `totalDecimals` and `rounding`. The server checks the order against what it carries, not against the present setting, because it may have been sold offline before a change. Without them they are 2, 2 and 0, so an old till's sale is never refused. `/pos/sync` sends `sale_line_decimals` and `bill_total_decimals`.
7. Returns: a partial return gives back its lines in 2 decimals. The return that empties the invoice also takes back `rounding`, so the total ends at 0. A cancel reverses it.
8. Books: new system account `5003` "Rounding" / "রাউন্ডিং", type expense, for new and existing shops. A rounding of +0.27 credits it, -0.27 debits it; `4000` stays total less VAT less rounding. Add it to the profit and loss. The VAT register and its lines do not contain the rounding.
9. Papers (text receipt, 6.3 PDFs) show "Rounding" only when it is not 0.
10. Web: three choices on the settings page (0, 1 or 2 decimals, with an example such as 34.27 to 34), and live totals in the invoice and purchase forms by the same rule.

**Tests:** the three settings at 2 give the same results as before (the existing suites pass with no changed amount); 34.27 at 0 decimals is 34 with -0.27 on `5003`, paid in full with 34, and 0 after a full return in one and in two parts; a cancelled invoice leaves `5003` at 0; a purchase line at 0 decimals can be paid off; an order from an old till passes in a shop with 0 decimals; an order sold before a change passes after it; a wrong `rounding` is rejected; 3 decimals 422; a cashier 403. `line_money.json` gains rows with `decimals` 0 and 1. The random run of `test_check_books.py` changes the settings between events.

## U19. Mobile: the shop's rounding at the till (D33)

**Needs:** U3, U18. **Files:** drift tables (the next schema) and `app_database.g.dart`; `app_preferences.dart`, `api_client.dart`; cart entity and repository, order repository, checkout; `.arb`; tests.

**Read first:** `api_client.dart` (where `default_vat_rate_pct` is saved, twice), `cart_repository_impl.dart`, `order_repository_impl.dart` (`syncOrders`). Test to copy: `test/data/sources/local/upgrade_test.dart`.

**Rules:** the two settings come with `/pos/sync` and are kept in the preferences like the default VAT; 2 until then. The cart rounds lines and the total as in U18, on exact decimals, and shows "Rounding" when it is not 0. An order stores `lineDecimals`, `totalDecimals` and `rounding` when it is sold and sends them, so a later change of the setting does not alter it. Change due uses the rounded total.

**Tests:** the rows of `line_money.json`, with `decimals`; a bill of 34.27 at 0 decimals; an unsynced sale from before the upgrade is sent with 2, 2 and 0; a sale made before a change of the setting is sent with the old values.

## U4. Web: full invoice and counter sale

**Needs:** S8, U2, U17, U18. **Files:** new `features/invoices/invoice-form.component.ts`, `.html`, `.spec.ts`; `invoices-page.component.ts` (its inline form goes); `en.json`, `bn.json`; e2e.

**Read first:** web `invoice.service.ts`, and in `invoices-page.component.ts` only the inline form; `routers/invoices.py` (`create_invoice`, `issue_draft`). Tests to copy: `invoices-page.component.spec.ts`; the invoice part of `apps/shopper-web/e2e/layout.spec.ts`.

**Rules:** many lines; add by search or by scanner (types and presses Enter); quantity by unit or pack; line prices; one invoice discount in taka or percent, sent as taka; live subtotal, VAT and total by the U1 table (`apps/api/tests/unit/line_money.json`); customer or walk-in; notes. Two ways to finish: "Save draft", or "Sell and take payment". Issuing and paying are one step since T5 (D29): reuse `issue_draft` in `routers/invoices.py` and the `issue` mode of `invoice-money.component.ts`, with the credit limit and its 409. If issuing fails, the draft stays and the page says so. The invoices page still has fixed English "Walk-in" and "Custom item" (seen in T5): translate them. The invoice number comes from the server when blank: `INV-<yyMMdd>-<running number>` per shop from the locked `invoice_counters` row (U2's migration). This is the web counter; no separate web POS is planned.

## U5. Till: discount, customer, price limits

**Needs:** U3, U19, T5. **Files:** new `database/migrations/<MIG>_till_limits.sql` (the setting, and `invoices.review_flags JSONB`) and its static test; `apps/api/routers/pos.py`; settings schema, router and page; mobile cart, checkout, customer cache; tests on all three.

**Read first:** `routers/pos.py` (`parse_offline_punch_orders`, `pos_sync_data`, `pos_offline_punch`); `routers/settings.py` (`update_tenant_settings`); mobile `cart_bloc.dart`, `checkout_screen.dart`. Tests to copy: `test_party_credit.py` (`test_a_till_sale_is_never_refused_but_flagged`), `shopper-mobile/test/screens/checkout_change_test.dart`.

**Rules:** invoice discount in taka or percent. `/pos/sync` sends customers (id, code, names, phone, due). Checkout picks a customer or adds one by name and phone; credit needs a customer. `customerId` goes with the order; the server already takes it, checks it is this shop's and flags a sale above the credit limit (`over_credit_limit`, T5). A cashier can still avoid the limit by selling to a walk-in and linking the customer later through a collection (seen in T5): flag that sale when it is linked. New setting `cashier_discount_limit_pct` (default 5): above it the till asks for a manager's login while online; offline it is refused. The server accepts the sale but flags a price below list or a discount above the limit, shown to managers in S8's summary. The till receives no buying price.

## U6. Shifts and day-end

**Needs:** T6, U5, U17. **Files:** new `database/migrations/<MIG>_shifts.sql`; new `apps/api/routers/shifts.py`; `pos.py`, `invoice_payments.py`, `invoice_returns.py`, `services/invoice_lines.py`, `customers.py`, `expenses.py`, `migration_service.py`; web shift page; mobile shift screen; tests.

**Read first:** `routers/pos.py` (`pos_offline_punch`); `routers/invoice_payments.py` (`take_payment`, `refund_invoice`); `services/invoice_lines.py` (`_insert_refund`); `routers/customers.py` (`create_collection`); `routers/expenses.py` (`create_expense`, `_save_expense`); `services/migration_service.py` (`TENANT_EXPORT_TABLES`). Test to copy: `test_repeated_requests.py` (`test_a_repeated_money_entry_counts_once`); for the migration, `test_migration_052.py`.

**Rules:** `shifts(id, tenant_id, branch_id, staff_id, opened_at, opening_cash, closed_at, counted_cash, expected_cash, difference, note, closed_by)`; one open shift per staff member. Payments, refunds, collections, expenses and till sales store `shift_id` (null is allowed for old tills and for managers). Expected cash = opening + cash in - cash refunds - cash expenses - goods bought with cash (T2) - drops to bank. Close posts a difference to `5002` against `1000`. A late sale for a closed shift is kept, the shift is marked "changed after close" and the closing figures are kept beside the new ones. Day-end report per branch and per cashier: sales, returns, by method, due, discount, expected, counted, difference; print and Excel. The till can open and close offline; closing asks to sync first.

## U7. Receipts with the shop's name

**Needs:** U3, U19. **Files:** `apps/api/routers/pos.py`, `receipts.py`; mobile receipt builder (one function used by checkout and register), printer service, settings cache; `.arb`; tests.

**Read first:** `services/shop_print.py` (`header_lines`, `footer_text`, `draw_logo`); `routers/receipts.py` (`get_thermal_receipt`); `services/statement_pdf.py` (`_fonts`, `_marked`); `routers/pos.py` (`pos_sync_data`); mobile `printer_service.dart`. Test to copy: `test_shop_print.py`.

**Rules:** `/pos/sync` sends the shop header, footer, payment lines and BIN from `services/shop_print.py`. The till caches them and prints: shop name, address, BIN, invoice number, date, cashier, customer, lines with unit, subtotal, discount, VAT, total, received, change, due. No "SHOPPER POS". 58 mm and 80 mm widths. Bangla prints as an image when the printer has no Bangla font. API receipts gain discount, received and cashier. Reprints say "Copy". The Bangla PDF in `routers/receipts.py` uses a font without Latin letters and does not join Bangla letters (seen in T5): use the font helpers of `services/statement_pdf.py`. The text receipt prints prices and line totals without paisa, so 0.333 kg at 89.50 reads 90 and 30, and a quantity of 6 characters or more moves its row (seen in U1): print 2 decimals and make room.

## U8. Low stock, stock count, cost rules

**Needs:** T6, U2. **Files:** new `database/migrations/<MIG>_stock_counts.sql`; `apps/api/routers/inventory.py`; `migration_service.py`; web inventory page and new count page; tests.

**Read first:** `routers/inventory.py` (`stock_adjust`, `list_expiring`); `services/stock.py` (`lock_products`, `lock_levels`, `change_stock`, `record_movement`); `services/ledger.py` (`post_stock`). Tests to copy: `test_repeated_requests.py` (one test); `test_migration_052.py`.

**Rules:** `reorder_level` exists (039) and the web product list already has a low-stock badge: add `GET /inventory/low-stock` per branch with a suggested quantity, and a home card. Stock count: start (snapshot), enter counts, review differences, approve (manager), which writes `out` and `in` movements with reason `count` and posts per T2; movements since the snapshot are allowed for. Receiving stock without a cost uses the current average, then the buy price; if both are missing, 422 asks for a cost. Zero is allowed only when typed.

## U9. Sales reports

**Needs:** T6, U5. **Files:** `apps/api/routers/reports.py`; schemas; web reports page; integration test.

**Read first:** `routers/reports.py` (`_check_range`, `sales_by_day`, `_inventory_turnover`); web `sales-by-day.component.ts`. Test to copy: one report test in `test_reports_and_admin.py`.

**Rules:** sales by day, product, category, brand, cashier, branch and payment method: quantity, net sales, VAT, cost, profit, returns. The cashier is `invoices.created_by` (S10); older sales show as "Unknown". Cost from stock movements. Every report takes any date range and a branch, with the quick ranges of S13; Excel. The by-day report is S13's, with cost, profit and the branch filter added. A due list by age (0 to 30, 31 to 60, 61 to 90, over 90 days). Each report's net sales equals account `4000` for the same dates; the test checks this.

## U11. Excel import: products, customers, suppliers (D11)

**Needs:** V1, T5, U2. **Files:** new `apps/api/services/excel_import.py`; new `apps/api/routers/imports.py`; `apps/api/main.py`; schemas; web new `features/settings/import-page.component.ts` and `.spec.ts`; `app.routes.ts`, `nav-items.ts`; `en.json`, `bn.json`; new `apps/api/tests/integration/test_excel_import.py`; the exception or matrix list of `test_role_matrix.py`; `docs/openapi.json`.

**Read first:** `routers/catalog.py` (`_pick`, `import_catalog`); `routers/products.py` (`create_product`, `_check_barcode_free`); `services/party.py` (`set_opening_due`); `services/buyer.py` (`buyer_number`); web `catalog-page.component.ts`. Test to copy: `test_catalog_import.py`.

**Facts:** `openpyxl` and `python-multipart` are already installed. nginx has no `client_max_body_size`, so a request stops at 1 MB. The shared catalog import (`routers/catalog.py`) shows the category and product inserts to follow.

**Rules**
1. ManagerDep. `GET /v1/tenant/import/template` gives one workbook with sheets Products, Customers and Suppliers, headers in English and Bangla, and one example row that the import ignores. `POST /v1/tenant/import?dry_run=true|false` takes the file: `.xlsx`, at most 1 MB and 2,000 rows a sheet, opened with `read_only=True, data_only=True`.
2. Products: SKU, names, category (made if new), unit, buying price, selling price, VAT rate, barcode, reorder level, opening stock, branch (blank: main). Customers and suppliers: code, names, phone, address, BIN, opening due.
3. The page always runs the dry run first and shows counts and each error with sheet, row and column. Import saves all or nothing in one transaction; the server checks everything again.
4. A SKU or code the shop already has is skipped and counted, never changed, so sending a file twice adds nothing. The same key twice in the file is an error.
5. Reuse the rules that exist: `check_qty` (U1), BIN check and Bangla digits (V1), opening dues (T5). Opening stock goes through `record_movement` with the buying price as cost, 422 when stock has no buying price, and posts one journal 1200 against 3000 for the file.
6. Excel drops the leading 0 of a phone and shows long barcodes as `8.9E+12`: a 10-digit phone starting with 1 gets its 0 back; a barcode in that form is an error that says to format the column as text.

**Tests:** the template itself imports nothing and passes; 500 products with stock, then `check_books.py` passes; the same file again adds 0; one bad row saves nothing; the phone and barcode cases; an opening due can be collected; cashier 403; a second shop sees none of it.

## U12. Change log screen for the owner (D13)

**Needs:** S5, T6. **Files:** new `database/migrations/<MIG>_change_log.sql` and its static test; new `apps/api/routers/audit.py`; `apps/api/main.py`; schemas; web new `features/settings/change-log.component.ts` and `.spec.ts`; `app.routes.ts`, `nav-items.ts`; `en.json`, `bn.json`; new `apps/api/tests/integration/test_change_log.py`; `docs/openapi.json`.

**Read first:** `core/dependencies.py` (`has_role`); `routers/books.py` (`ledger_view`) for a paged list; `apps/shopper-web/src/app/core/nav/nav-items.ts`. Test to copy: one test in `test_staff_access.py`.

**Facts:** triggers already log products, stock movements, payments, settlements, refunds and ledger entries. Staff, customers, suppliers, invoices and shop settings are not logged. The log is append-only with a hash chain: never update or delete a row.

**Rules**
1. Migration: index `(tenant_id, changed_at DESC, id DESC)`; triggers on `staff`, `customers`, `suppliers`, `branches`, `expenses`, `customer_collections`, `supplier_payments`, `purchase_orders`, `account_transfers` and both category tables (D21: every edit is logged), on `invoices` only when `status` becomes `cancelled` or a stored buyer number is corrected (allowed for managers since S12), and on `platform.tenant_settings` updates. The staff and settings triggers use their own function that removes `password_hash` and every gateway key or secret before saving. Changes to `updated_at` alone are not logged.
2. `GET /v1/tenant/audit` (AdminDep), 25 a page: filters for staff, kind (price, stock, payment and refund, cancelled invoice, staff, customer and supplier, settings), text (SKU, invoice number, name) and dates. Ordinary sales and ledger rows are left out unless asked for. The staff name comes from `changed_by`; `system` shows as "System", and rows before S5 as "Not recorded".
3. The page shows time, person, what, old value and new value for changed fields only, in plain words, not raw JSON.

**Tests:** a price change, manual stock change, cancel, role change and refund each show the right person and values; no response or stored row holds a password hash or gateway secret; manager 403; another shop's rows never show; paging with equal times has no repeat or gap.

## U13. DB+API+web: cancel or edit any saved entry, manage categories, change own password (D19 to D21)

**Needs:** T6, U6, U12, R3, R7. **Files:** new `database/migrations/<MIG>_money_voids.sql` and its static test; new `apps/api/services/voids.py`; `apps/api/routers/expenses.py`, `customers.py`, `invoices.py`, `invoice_payments.py`, `procurement.py`, `products.py`, `auth.py`, `reports.py`, `shifts.py`; `services/ledger.py`; `scripts/check_books.py`; `infra/openresty/nginx.conf`; schemas; web expenses, customers, invoices, suppliers, procurement and products pages, and the account menu; `en.json`, `bn.json`; new `apps/api/tests/integration/test_money_voids.py`; the lists of `test_role_matrix.py`; `docs/openapi.json`.

**Read first:** `services/ledger.py` (`post_pair`, `post_money`); `services/payment_settlement.py` (`once_per_request`); `routers/customers.py` (`create_collection`, `apply_collection`); `routers/expenses.py` (`_save_expense`); `routers/procurement.py` (`_save_supplier_payment`); `routers/invoice_payments.py` (`take_payment`); `routers/auth.py` (`login`). Tests to copy: `test_repeated_requests.py` (`test_a_repeated_money_entry_counts_once`), `test_check_books.py` (`KINDS`).

**Facts (2026-12-24):** expenses, collections, counter payments and supplier payments have no route that corrects them. `invoice_settlements.status` already allows `reversed`, and `refresh_invoice_balance` counts only `completed` rows. A supplier payment changes `purchase_orders.amount_paid` in Python, not in a trigger. Orders allow `canceled` (one l), but no route sets it, and `receive_po` refuses only `received`. Expense categories are made only by the catalog import. A password is changed only by an admin (`update_staff`).

**Rules**
1. Migration: `voided_at`, `voided_by`, `void_reason`, `void_request_id` on `expenses`, `customer_collections`, `supplier_payments` and `invoice_settlements`; `is_active BOOLEAN NOT NULL DEFAULT true` on `expense_categories`. U12's change log covers the new columns.
2. `POST .../{id}/void` with `reason` (3 to 200 characters) and `request_id`, ManagerDep; a salary payment (R3) needs AdminDep. The row stays and is shown struck through, with who, when and why. Its amount never changes.
3. A void posts the entry's own journal lines with debit and credit swapped, dated today, through `ledger.post`. A closed shift is never changed: cash goes back into the shift open now for the person who cancels, else it carries no shift.
4. Every total leaves voided rows out: dues and payables (`services/party.py`, T5) ("Shared rules"), the S8 summary, statements, U6, `check_books.py`. A sum by day in the ledger shows the reversal on its own day.
5. An invoice payment or a collection applied to an invoice: the settlement becomes `reversed` and the invoice is due again. 409 when the invoice is cancelled, or when refunds already given would exceed what is left paid. Online payments keep their refund route and cannot be voided.
6. Supplier payment: the order's paid and due amounts are worked out again from its payments and returns that are left.
7. Purchase order: `PATCH /procurement/po/{id}` changes a draft's lines, supplier and number; `POST /procurement/po/{id}/cancel` works for `draft` and `sent` without a payment, else 409. `receive_po`, payments and returns refuse a cancelled order.
8. Expense categories: add, rename, switch off (ManagerDep); a switched-off one stays on old expenses. The expense and collection lists and the expense form show categories and payment methods in the chosen language (seen in S14: English only). Product categories: rename; delete only when no product uses it, else 409 (the foreign key would empty the products' category).
9. `POST /v1/tenant/auth/password` (any staff): current and new password. A wrong current password is 403. Add the route to the `shopper_login` limit in both servers of `infra/openresty/nginx.conf`, as login is. Success ends the other sessions (`sessions_valid_from`) and returns a new token.
10. Admin edit (D21): `PATCH .../{id}` with the changed fields, `reason` and `request_id`, AdminDep, for expenses, collections, counter payments, supplier payments, account transfers and stock changes made by hand. In one transaction it voids the old row as rules 2 to 6 say and writes a new one with `replaces_id`; the new row keeps the old business date unless that is the field changed. Lists show the new row with an "edited" mark that opens the earlier ones. A stock change is undone at the cost it was made at, and 409 when its goods were already sold.
11. An issued invoice: "Edit" (AdminDep) opens a copy with the same lines, customer and date. Saving it cancels the old one and issues the copy with a new number and `replaces_id`, in one transaction. 409 when it has a return, an online payment, or a payment not moved first; the page offers to move counter payments to the new invoice. A received purchase order is corrected by a return and a new order.
12. Nobody edits the change log, and nobody edits a row twice at once: a row that was already replaced or voided is 409. An opening due (T5) is corrected with its own route, not with a void; the change log must show its old and new amount.

**Tests:** each kind edited by an admin: old and new row, both journals, one change log entry with old and new values; manager edit 403; two edits at once give one 201 and one 409; an edited invoice leaves one live VAT line; each kind voided once and sent twice; an invoice paid in two parts, one voided, then paid again to 0; a void after a refund 409; a void after the shift closed leaves its figures; cancel then receive 409; cashier 403; another shop's row 404; the old token fails after a password change; `check_books.py` passes after all of them.

## U14. API+web: purchase, expense and stock reports; Excel and PDF for every report (D19)

**Needs:** U9, U13, R4. **Files:** new `apps/api/services/report_files.py`; new `apps/api/routers/activity_reports.py`; `apps/api/main.py`; `apps/api/routers/reports.py`, `books.py`, `inventory.py`; schemas; web new `features/reports/activity-reports.component.ts` and `.spec.ts`; `reports-page.component.ts`, `books.component.ts`; `features/accounting/accounting-page.component.ts`; `en.json`, `bn.json`; new `apps/api/tests/integration/test_activity_reports.py`; `docs/openapi.json`; `docs/ARCHITECTURE_MAP.md`.

**Read first:** `routers/reports.py` (`_check_range`, `_workbook`, `_xlsx`); `services/statement_pdf.py` (`StatementChoice`, `answer_statement`, `statement_pdf`); web `reports-page.component.ts`. Test to copy: `test_books.py` (`test_the_files_hold_the_same_numbers`).

**Facts (2026-12-24):** `GET /inventory/history` returns the newest 100 rows without filters. Only `/reports/vat-register/export/excel` makes a file. `inventory-aging` counts days since the last movement of any kind and lists products with no stock. `stock-valuation` uses `products.wac_cost`, while the home page uses `cost_layers`.

**Rules**
1. All under `/v1/tenant/reports`, AccountantDep, with dates (at most 366 days) and an optional branch where the rows have one:
   - `purchases`: received orders by day, supplier, product or category: quantity, value, returns, net. Orders not yet received are a separate total.
   - `expenses`: by day, category, branch or payment method, with the rows behind each total. Salaries follow R3 rule 4.
   - `stock-movements`: opening, in, out and closing per product, and its lines by reason; filters for product, reason and staff.
   - `stock-losses`: damage, expired, gift and count differences: quantity and cost.
   - `collections`: customer collections and supplier payments by day and method.
2. Lists are paged, 50 rows a page. A file holds every row, up to 20,000; above that 422 asks for a shorter period.
3. `format=json|xlsx|pdf` and `lang=en|bn` on these, U9's, T4's and every older report. One helper, `report_files.py`, makes both kinds: shop name, address and BIN from `services/shop_print.py`, title, period, printed at and by, totals, page numbers. It uses the Bangla font of the receipts and runs in a thread pool. In Excel, text that starts with `=`, `+`, `-` or `@` is stored as text. The old 6.3 export address stays. These are working papers, not the official Mushak forms (V3).
4. Stock value comes from `cost_layers` everywhere, so home, Reports and account `1200` agree. Aging puts the remaining quantity of each cost layer in a bucket by its own date and leaves out products with no stock; "days since last sale" is a separate column.
5. Web: the reports are grouped as Sales, Purchases, Stock, Money and VAT, with one shared date and branch filter that starts from `shopToday()` (`core/shop-date.ts`). The four totals on the stock page come from `stock-losses` for this month, not from the newest 100 movements (seen in S14). Check at 360 px in Bangla.
6. (seen in T4) The cash book says "Payment from customer" but not which one: add the invoice number and the customer or supplier to its lines and its file. Descriptions the API writes itself ("Business Expense", "Transfer from 1000 to 1001", "received (cash)") are English in the Bangla view: show them from `en.json` and `bn.json`.
7. (seen in T4) The account choices of the transfer form on the accounting page show the English names in Bangla too.

**Tests:** purchases equal the debits to `1200` from orders for the same dates; expenses equal `5001`; losses equal the `5002` movements; closing stock equals `stock_levels`; the three stock values are equal; more than 100 movements page without a repeat or gap; each file opens and its total equals the JSON; a customer named `=1+1` stays text; cashier 403; another shop's rows never show.

## U15. DB+API+web: platform billing: trial end and subscription payments (D19, D20)

**Needs:** S9. **Files:** new `database/migrations/<MIG>_platform_billing.sql` and its static test; new `apps/api/routers/platform_billing.py`; `apps/api/main.py`; `apps/api/routers/admin.py`, `registration.py`; `apps/api/core/config.py`; `services/tenant_delete.py`; web `features/admin/*`; `en.json`, `bn.json`; `.env.example`, `docs/DEPLOY.md`; new `apps/api/tests/integration/test_platform_billing.py`; `docs/openapi.json`.

**Read first:** `routers/admin.py` (`require_platform_owner`, `_tenant_row`, `run_dunning_cron`); `routers/registration.py` (`register_tenant`); `services/tenant_delete.py` (`PLATFORM_CHILD_TABLES`); web `admin-platform.service.ts`. Test to copy: `test_admin_delete_tenant.py`.

**Facts (2026-12-24):** registration makes a shop `trialing` but sets no `trial_ends_at`, and no route sets it, so `/cron/dunning` never finds an ended trial. A shop set to `past_due` by hand gets no `last_payment_failed_at`, so it is never suspended. `platform.subscriptions` and `platform.billing_transactions` (007) are never written, and both go when the shop is deleted. Dunning runs only when the admin presses the button.

**Rules**
1. New setting `TRIAL_DAYS`, empty by default: a trial then has no end, as now. With a number, new shops get `trial_ends_at`. Shops that exist get no date from the migration, so no shop stops because of an update.
2. `PATCH /v1/admin/tenants/{id}/billing`: plan name, monthly fee, trial end. One active subscription per shop (unique index); `expires_at` is paid until.
3. `POST /v1/admin/tenants/{id}/payments`: amount, method, reference, date, months, `request_id`. It writes a billing row, moves `expires_at` on from the later of today and its old value, and makes a `trialing` or `past_due` shop `active`. A `suspended` shop becomes active only when the admin ticks it. A wrong payment is cancelled with a reason, not deleted.
4. Dunning also takes an `active` shop to `past_due` when `expires_at` has passed, but never a shop without one. Setting `past_due` by hand sets `last_payment_failed_at`. The admin page first shows which shops a run would change (`dry_run=true`) and asks to confirm.
5. Money already received must outlive the shop: the payment row keeps the shop code, and deleting a shop keeps its payments (change the foreign key and `PLATFORM_CHILD_TABLES`).
6. Every change writes an audit row, as `set_tenant_status` does. Lock the shop row with `FOR NO KEY UPDATE` first.
7. The shop's own admin sees plan, paid until and days left on the settings page, and a notice from 7 days before the end. Other staff do not.

**Tests:** a new shop with and without `TRIAL_DAYS`; an old shop without dates never changes in a run; ended trial, then past due, then suspended after 14 days; a payment sent twice counts once; a cancelled payment moves the date back; dry run changes nothing; delete keeps the payments; staff token 401 or 403 on every route.

## U16. API+web: platform admin reports (D19, D20)

**Needs:** U14, U15. **Files:** new `apps/api/routers/platform_reports.py`; `apps/api/main.py`; schemas; web new `features/admin/admin-reports.component.ts` and `.spec.ts`; `app.routes.ts` (`/admin/reports`); `en.json`, `bn.json`; new `apps/api/tests/integration/test_platform_reports.py`; `docs/openapi.json`.

**Read first:** `routers/admin.py` (`require_platform_admin`, `list_tenants`); web `admin-platform.service.ts`. Test to copy: one admin test in `test_reports_and_admin.py`.

**Rules**
1. All under `/v1/admin/reports`, PlatformAdminDep, on the migrate pool, read only, with `format=json|xlsx` from `report_files.py` under the platform's name:
   - `shops`: count by status; new, suspended and deleted per month (`tenants`, `audit_log`, `tenant_deletions`).
   - `billing`: income per month and plan, expected monthly fees, trials that end within 14 days, shops past due with days overdue and the date they will be suspended.
   - `activity`: per shop, last sale, invoices in the last 30 days, active staff, branches, products, and own or shared database.
   - `changes`: status changes and deletions, with who and when.
2. No sales amounts, customers, prices, costs or stock of a shop in any answer. The monthly sales total (D20) is added by V12, because a shop must agree to it first.
3. A shop with its own database is read there through `admin_connection`, at most 4 at a time with a 5 second limit; one that does not answer shows "not available", never 0. The rows left in the shared database are old and are not counted.
4. Months and days are Bangladesh dates.

**Tests:** counts on shops in each status; a deleted shop still counts in its month; an own database is read there, and one that is down does not fail the report; no answer holds an amount from a shop; no key 401, staff token refused.

## U10. Gate: a grocery and a cloth shop

**Needs:** U4, U6, U7, U8, U9, U11, U12, U13, U14, U17, U18, U19, R1, R2, R3, R4, R5, R7, R8. **Files:** `test_shop_day.py`; new `apps/shopper-web/e2e/shop-day.spec.ts`; docs as in S9. Two scripted shops: a grocery (kg, packs, expiry, dues) and a clothes shop (variants, metres, discounts, returns). Each opens a shift, trades and closes it with no difference, then passes `check_books.py`.

**Read first:** `test_shop_day.py` (`test_one_shop_day`); `seed.py` (`seed_demo`); `apps/shopper-web/e2e/fixtures.ts`.

---

## V2. Purchases with supplier invoice and input VAT

**Needs:** V1, T6. **Files:** new `database/migrations/<MIG>_purchase_vat.sql`; procurement, suppliers, reports routers; schemas; web procurement page; tests. Covers R6.

**Read first:** `routers/procurement.py` (`create_purchase_order`, `receive_po`, `_po_row_to_out`); `routers/suppliers.py` (`_save_purchase_return`); `routers/reports.py` (`mushak_6_1_report`); `core/tax_numbers.py` (`tax_number`). Tests to copy: `test_ledger_purchases.py`, `test_party_tax.py` (one test each).

**Rules:** on receive, enter the supplier's invoice number and date, input VAT per line (rate and amount), other cost (transport, labour), batch and expiry. Other cost is shared over lines by value into `unit_cost`. Post: 1200 goods and other cost, 1300 VAT, credit 2100. Partial receiving: `received_qty` per line; status `partially_received`. 6.1 and 6.10 part A read only received purchases, by supplier invoice date, with the entered VAT. Old orders without VAT show 0 and "VAT not entered", never a guess. A `partially_received` order cannot be cancelled (U13), but the rest of it can be closed. U14's purchase report then counts `received_qty`, uses the supplier's invoice date, and gains input VAT and other cost.

## V3. VAT consultant review

**Blocked on the user.** Give a VAT consultant printed samples of 6.1, 6.2.1, 6.3, 6.5, 6.6, 6.7, 6.8, 6.10 and 9.1 where they exist, and these questions: is VAT due before or after an invoice discount; which forms small shops need; may a till receipt stand as 6.3; is VAT due when an advance is received (account `2300`). Add from R4: which address 6.3 shows when a branch sells. Then write each answer here as a session. Until then the present rule stays (VAT before discount).

## V7. Android app signed with the user's own key (D12)

**Needs:** none; the user makes the key. Do it before any shop installs the app. **Files:** `shopper-mobile/android/app/build.gradle.kts`; new `shopper-mobile/android/key.properties.example`; new `shopper-mobile/tool/build_release.sh`; `shopper-mobile/README.md`; `shopper-mobile/pubspec.yaml` (version only).

**Facts:** the release build uses `signingConfigs.getByName("debug")`. `key.properties`, `*.jks` and `*.keystore` are already ignored by git. Android refuses an update signed with another key, and uninstalling deletes unsynced sales.

**Rules**
1. The release build reads `key.properties` (`storeFile`, `storePassword`, `keyAlias`, `keyPassword`). Without that file it stops with a message that points to the README; it uses the debug key only when `SHOPPER_DEBUG_SIGNING=1` is set.
2. The README gives the `keytool` command (RSA 4096, 30 years). The user runs it and types the passwords. No agent makes, reads, prints or stores the key or a password. It says to keep two copies outside this computer: a lost key means every phone must reinstall.
3. `build_release.sh` needs an `https://` API address, refuses a dirty tree or a `versionCode` not above the last `app-v*` git tag, builds the APK, and prints its version, SHA-256 and signing certificate. It does not make the tag, commit or upload.
4. The application id `com.shopper.shopper_mobile` never changes.
5. README steps for phones that have the test build: sync, check that unsynced sales is 0, uninstall, install the signed one.

**Verify:** a release build without a key fails with the message; one with a throwaway key made for the test is signed by that key (`apksigner verify --print-certs`); `flutter test` and `flutter analyze`; `git status` shows no key file. **Done when** the user says that the real key exists and is copied.

## V8. API+web+mobile: error reports and an outside check (D23, D24)

**Needs:** S9. **Files:** new `database/migrations/<MIG>_error_reports.sql` and its static test; new `apps/api/services/error_reports.py`, `apps/api/routers/error_reports.py`; `apps/api/main.py`; `services/tenant_delete.py`; `infra/openresty/nginx.conf`, `infra/render/nginx.conf`; web new `core/errors/error-reporter.ts` and `.spec.ts`, `app.config.ts`, `features/admin/*`; mobile `lib/main.dart`, `lib/data/sources/remote/api_client.dart`, new `lib/core/error/error_reporter.dart` and its test; `en.json`, `bn.json`; `docs/DEPLOY.md`; new `apps/api/tests/integration/test_error_reports.py`; `docs/openapi.json`.

**Read first:** `main.py` (`lifespan`, `tenant_context`, `health`); `routers/admin.py` (`require_platform_admin`); `services/tenant_delete.py` (`PLATFORM_CHILD_TABLES`); web `app.config.ts`; mobile `main.dart`. Test to copy: one admin test in `test_reports_and_admin.py`.

**Facts (2026-12-24):** API errors go only to the container's log. The web app has no `ErrorHandler` and the phone has no `FlutterError.onError`, so their crashes are seen by nobody. `/health` answers 503 when the database is down, but nothing asks it. On Render, `/healthz` runs no query so that Neon can sleep.

**Rules**
1. Table `platform.error_reports`: source (`api`, `web`, `mobile`), app version, place (route template or screen), error type, message, stack (at most 8 kB), shop id, `trace_id`, first seen, last seen, count. The same source, place and type is one row whose count goes up.
2. Never stored: request bodies, headers, tokens, query strings, names, phone numbers, amounts. A test sends each of them.
3. The API stores each unhandled error and each 503 made by its time limits, on its own connection after the request's transaction has ended. If storing fails, the error is only logged and the answer to the user stays the same.
4. `POST /v1/tenant/errors` (StaffDep) takes web and phone errors, at most 10 a minute per visitor at the gateway. The phone keeps up to 20 while offline and sends them after the next sales sync. A failed report is dropped without a message, and never reports itself.
5. `GET /v1/admin/errors` and `POST /v1/admin/errors/{id}/done` (PlatformAdminDep), and a list on the platform admin page: newest first, with the number not done. A finished error that comes back is open again. Rows not seen for 90 days are deleted when a new one is stored.
6. `docs/DEPLOY.md`: how the user sets up a free outside check with e-mail alerts on `/health` (VPS) or `/healthz` (Render), and what each one does and does not notice. The agent creates no account.

**Tests:** the same error twice is one row with count 2; rule 2; a failing store leaves the first answer unchanged; an error inside a rolled back sale is stored; web and phone reporters send once and do not loop; cashier 403 on the admin routes; deleting a shop deletes its rows.

## V9. API+infra: security headers and a limit per account (D23, D24)

**Needs:** U13 (it changes `auth.py` and the sign-in limits). **Files:** new `database/migrations/<MIG>_login_attempts.sql` and its static test; new `apps/api/services/login_limit.py`; `apps/api/routers/auth.py`, `admin.py`, `staff.py`; `services/tenant_delete.py`; `infra/openresty/nginx.conf`, `infra/render/nginx.conf`, `infra/render/smoke.sh`; `apps/shopper-web/angular.json`; web and mobile sign-in pages and texts; new `apps/shopper-web/e2e/csp.spec.ts`; new `apps/api/tests/integration/test_login_limit.py`; `docs/DEPLOY.md`; `docs/openapi.json`.

**Read first:** `routers/auth.py` (`login`); `routers/admin.py` (`platform_login`); `core/superuser.py` (`is_superuser_login`); `infra/render/smoke.sh`. Test to copy: `test_config_security.py`.

**Facts (2026-12-24):** both gateways limit sign-in to 10 a minute per address and send `X-Frame-Options`, `X-Content-Type-Options` and `Referrer-Policy`, but no HSTS and no CSP. An `add_header` inside a `location` drops the ones above it. The production `index.html` loads its styles with an inline `onload` (Angular's critical CSS), which a strict CSP blocks. Logos, QR codes and PDFs are shown from `blob:` or `data:` addresses. The API does not get the visitor's address.

**Rules**
1. HSTS `max-age=31536000`, without `preload`: in the 443 server of openresty only, and on Render.
2. CSP: `default-src 'self'; img-src 'self' data: blob:; style-src 'self' 'unsafe-inline'; frame-src 'self' blob:; object-src 'none'; base-uri 'self'; form-action 'self'; frame-ancestors 'none'`. Set `inlineCritical` to `false` in `angular.json`, so scripts need no exception. Both gateways answer 404 for `/api/docs`, `/api/redoc` and `/api/openapi.json`, which are open today; `/healthz` on Render asks the API directly and keeps working.
3. Both gateways send the visitor's address as `X-Real-IP` and overwrite one sent by the visitor.
4. After 5 wrong passwords for one account from one address within 15 minutes, that address waits 15 minutes for that account. After 50 from all addresses within an hour, the account waits 15 minutes everywhere. One address alone can therefore not lock the owner out. The answer is 429 with `Retry-After`, the same for a user name that does not exist.
5. A right sign-in clears the count of its address. An admin's password reset (`update_staff`) clears the account's. The platform login follows the same rules. Attempts are stored outside the request's transaction, because a 401 rolls it back.
6. The web and the phone say how many minutes to wait, in English and Bangla.

**Tests:** the 6th try is 429 also with the right password; another address still signs in; an unknown name behaves the same; the wait ends (time injected); reset clears it; two tries at once both count. Both nginx files pass `-t`, and `curl -I` shows each header on `/`, `/assets/`, a hashed file, `/api/` and an error. The e2e opens every page, a PDF, a QR code and a logo under the CSP with no violation in the console.

## V10. Mobile: say when prices are old (D23)

**Needs:** U5, U6 (they change the same screens). **Files:** `shopper-mobile/lib/data/sources/local/preferences/app_preferences.dart`; `lib/data/repositories/product_repository_impl.dart`; `lib/core/bloc/products/products_bloc.dart`; `lib/screens/products_screen.dart`, `scan_screen.dart`, `checkout_screen.dart`; new `lib/widgets/catalog_age_notice.dart` and its test; `.arb` files and generated files; `test/core/bloc/products_bloc_test.dart`.

**Read first:** mobile `app_preferences.dart`, `products_bloc.dart`, `scan_screen.dart`; in `product_repository_impl.dart` only the sync part. Tests to copy: `shopper-mobile/test/core/bloc/products_bloc_test.dart`, `shopper-mobile/test/screens/scan_screen_test.dart`.

**Facts (2026-12-24):** saved products are shown first, then the server is asked. When it does not answer, `getProducts` returns the saved list as a normal success, so the cashier cannot see that prices and stock may be old.

**Rules**
1. The time of the last complete catalog download is stored per shop, only after the products are saved. Signing out or changing shop clears it.
2. Older than 1 hour: a quiet line, "Prices from <time>". Older than 24 hours, or never: a warning with a Refresh button. It appears on products, scan and checkout.
3. A sale is never blocked. Selling offline stays possible.
4. While the server is asked, the saved list stays usable and a small progress line shows. When it fails, the line says so and the list stays.
5. The time is shown in Bangladesh time and, under `bn`, in Bangla digits. Check at 360 px in Bangla.

**Tests:** fresh, 2 hours, 2 days and never (time injected); a failed download keeps the old time; a download that fails while saving keeps the old time; the warning does not disable the pay button; change of shop clears it.

## V11. CI: known security faults and code checks (D23)

**Needs:** none. **Files:** `.github/workflows/ci.yml`; new `.github/workflows/audit.yml`; new `apps/api/ruff.toml`, `apps/api/requirements-dev.txt`; `apps/shopper-web/package.json`, `package-lock.json`, new `eslint.config.js`; `CONTRIBUTING.md`; `AGENTS.md` (Commands).

**Read first:** `.github/workflows/ci.yml`: search for the job names first, then read only the job to change. No example test.

**Facts (2026-12-24):** CI runs tests, builds and CodeQL. Dependabot suggests updates, but nothing fails on a known security fault. Only the phone app has a code check (`flutter analyze`). bcrypt stays below 5, and Flutter 3.41.5 holds some packages back.

**Rules**
1. `audit.yml` runs on a change of a dependency file and once a week: `pip-audit` for the API, `npm audit --omit=dev --audit-level=high` for the web, and a scan of the `shopper-render` image for high and critical faults that have a fix. The weekly run does not stop a release.
2. A fault that cannot be fixed yet goes on a list in the workflow with its reason and an end date of at most 90 days. After that date the check fails again.
3. `ruff check` with rules `E9`, `F` and `B`, and ESLint with the recommended Angular rules and the template accessibility rules, run in `ci.yml`. No formatter and no mass rewrite: a rule with more than 20 hits is switched off and named in the Tracker row.
4. Actions in `audit.yml` are pinned to a commit. The workflow has read-only permissions.

**Tests:** on a throwaway branch or locally, an old package with a known fault, an unused import and an input without a label each make their check fail; the clean tree passes. The whole suite still passes after the lint fixes.

## V12. API+web: privacy and terms pages, consent, sales total for the platform (D20, D23, D25)

**Needs:** V8 (the page names what is stored), U16 (rule 6 adds to its report), and the user's answers to rule 3 (given). **Files:** `apps/api/routers/platform_reports.py`, `settings.py`; schemas; `features/admin/admin-reports.component.ts` and its spec; `features/settings/*`; `tests/integration/test_platform_reports.py`; web new `features/legal/legal-page.component.ts` and `.spec.ts`; `app.routes.ts`; `register-page.component.ts`, `login-page.component.ts`, `checkout-page.component.ts`; `en.json`, `bn.json`; new `database/migrations/<MIG>_terms_accepted.sql` and its static test; `apps/api/routers/registration.py`; `infra/render/smoke.sh`; `tests/unit/test_no_hang.py`, `test_tenant_onboarding.py`; `apps/shopper-web/e2e/layout.spec.ts`; `docs/openapi.json`.

**Read first:** `routers/registration.py` (`register_tenant`); `routers/settings.py` (`update_tenant_settings`); web `legal-page.component.ts`, `register-page.component.ts`. Tests to copy: `test_tenant_onboarding.py`, `apps/shopper-web/e2e/legal.spec.ts`.

**Facts (2026-12-24):** shops store names, phones, addresses and BIN, NID or TIN of customers and suppliers. Registration asks for no consent. A shop's data can be exported and deleted by the platform admin, and the platform account can sign in to every shop as its admin (`core/superuser.py`), which the privacy page says. **Built early on 2026-12-24 at the user's wish:** both pages (rules 1 to 4) as a draft in `features/legal/`, with the owner's details in `legal-info.ts`, the links (`shared/components/legal-links.component.ts`), their unit tests and `e2e/legal.spec.ts`. Left for this session: error reports and the sales total in the privacy text, and rules 5 and 6. The owner approved both texts on 2026-12-24 (D28), so `LEGAL_DRAFT` is `false`; the sentences this session adds need a new approval before release. The owner's answers are in the texts: requests answered within 30 days; a closed shop's data deleted after 90 days (by hand; V17 adds a reminder); 30 days' notice before a fee change or the end of a service; unused full months refunded; no court named, Bangladeshi law applies. Support hours are a setting (`supportHours`, hidden while empty) and are not chosen yet.

**Rules**
1. `/privacy` and `/terms`, open without signing in, in English and Bangla, linked from sign-in, registration and online checkout.
2. The privacy page says only what the code does: what is stored and why, who sees it, where it is hosted, how long backups are kept, SSLCommerz for online payments, error reports (V8), that the platform owner sees the shop's activity and monthly sales total (D20), and how to ask for a copy or deletion. Hosting is Render and Neon in Singapore (D25), so the page says that data is kept outside Bangladesh.
3. The user gives: legal name, address, contact e-mail and phone, and who answers requests. Without them the row is `blocked`. No invented details.
4. The agent writes a draft. It is marked as a draft on the page until the user says that a lawyer or they themselves approved it, and V6 does not start before that.
5. Registration has a tick box that starts empty. The API needs `terms_version`, and stores it with the time on the shop. Shops that exist are not blocked: their admin sees a notice and can agree on the settings page (AdminDep).
6. `/v1/admin/reports/activity` gets the sales total: the net sales figure of U9, by Bangladesh month, one number per shop and month. Opening dues (`invoices.is_opening`, T5) are not sales. A shop that has not agreed shows "not agreed"; its total is not read from the database and is not part of any sum.

**Tests:** both pages in both languages at 360 px without sideways scroll; registration without consent 422, with it the version and time are stored; an old shop still signs in; the total equals U9's for the same month, also for a shop with its own database; a shop that has not agreed gives no amount in JSON or Excel; a cashier or manager cannot agree for the shop.

## V13. Infra: containers do not run as root

**Needs:** V9 and V11 (they change the same files). **Files:** `apps/api/Dockerfile`; `apps/shopper-web/Dockerfile`, `docker-nginx.conf`; `infra/render/Dockerfile`, `start.py`, `nginx.conf`, `smoke.sh`; `infra/openresty/Dockerfile`, `nginx.conf`; `docker-compose.yml`; `.github/workflows/ci.yml`; `docs/DEPLOY.md`.

**Read first:** the Dockerfiles in **Files** (short); `infra/render/start.py`; `infra/render/smoke.sh`. Test to copy: `test_render_start.py`.

**Facts (2026-12-24):** only the backup image has a `USER` line. The API, the web image and the Render image run as root. OpenResty starts as root and its workers run as `nobody`. CI never checks the OpenResty configuration, and the gzip lines added on 2026-12-24 were not checked either.

**Rules**
1. The API and Render images run as a user of their own with a fixed number, without a password or a shell. The code belongs to root and cannot be changed by that user. `start.py` writes only under `/tmp`; the Render port is 10000, so it needs no root.
2. The web image listens on 8080 as the `nginx` user. Compose and the gateway follow; the outside address stays the same.
3. OpenResty needs ports 80 and 443: the master process keeps root and the workers stay `nobody`. Written down in DEPLOY.md, with the certificate folder that `nobody` must be able to write.
4. In Compose the API and web services get `security_opt: no-new-privileges:true` and `cap_drop: [ALL]`.
5. CI runs `openresty -t` in the built image, and `smoke.sh` fails when a process of the Render container runs as root.

**Tests:** `id -u` in the API, web and Render containers is not 0; writing to the code folder fails; `smoke.sh` passes; the whole Compose stack starts, signs in and sells once; a certificate folder from before the change is still readable.

---

## V14. DB+API+web+mobile: how long sent sales stay on the phone, set per shop (D26)

**Needs:** U3, U5, U6 and V10 (they change the same database and screens). **Files:** new `database/migrations/<MIG>_phone_sale_days.sql` and its static test; `apps/api/routers/settings.py` and the settings schema; `services/migration_service.py` if it names the columns; web `features/settings/settings-page.component.*`; `en.json`, `bn.json`; `docs/openapi.json`; `shopper-mobile/lib/data/sources/remote/api_client.dart`; `lib/data/sources/local/preferences/app_preferences.dart`; `lib/data/sources/local/database/app_database.dart`; `lib/data/repositories/order_repository_impl.dart`; `lib/domain/repositories/order_repository.dart`; `lib/core/bloc/orders/orders_bloc.dart`; `lib/screens/business_analytics_screen.dart` and the VAT report screen; `.arb` files and generated files; `test/data/order_sync_test.dart` and a new test of the clean-up.

**Read first:** `routers/settings.py` (`_row_to_out`, `update_tenant_settings`); mobile `app_preferences.dart`, `app_database.dart` (the upgrade steps); in `order_repository_impl.dart` only what the rules below name. Tests to copy: `test_tenant_settings_router.py`, `shopper-mobile/test/data/order_sync_test.dart`.

**Facts (2026-12-24):** a sale gets `isSynced` when the server has it, and stays in the phone's database for ever. `watchLocalOrders` loads all sales again after every change. The server keeps every sale, so nothing is lost by removing a copy. The phone already reads `GET /tenant/settings`.

**Rules**
0. `platform.tenant_settings.phone_sale_days INTEGER NOT NULL DEFAULT 30`, one of 30, 90, 365 or 0 (0 means never remove), with a CHECK; any other value is 422. A manager or admin sets it on the settings page, with a line that says what it does. The phone stores the last value it read, per shop. Before it has read one it removes nothing. A shorter time takes effect at the next clean-up; a longer one does not bring removed sales back.
1. A sale is removed with its items, in one transaction, only when all three hold: `isSynced`, it has the server's invoice id, and it is older than the shop's setting by its sale date in Bangladesh. First read the sync code: when a sent sale can have no server id, fill it in from the sync answer, or keep the sale.
2. Never removed: an unsent or refused sale, whatever its age, and a sale of a shift that is still open or not yet sent (U6).
3. It runs after a sync without errors, at most once a day, 500 sales at a time, and never while a sale is being saved. When the phone's clock is behind the newest sale, or more than a day away from the server's time, it does nothing.
4. Screens load sales by date range or page, never all of them. Reports on the phone say "Last N days on this phone" with the shop's number and point to the web for older ones; a range that starts earlier says it is incomplete.
5. An older sale is reprinted or returned on the web. The phone says so when a search finds nothing.

**Tests:** each setting, and 7 refused; 0 removes nothing; a phone that never read the setting removes nothing; a cashier cannot change it; one day before, on and after the limit; an unsent and a refused sale of 60 days stay; a sent sale without a server id stays; a stop halfway leaves no items without a sale; a wrong phone clock removes nothing; the totals of the days that are kept are the same before and after; 20,000 sales are cleaned up without blocking a sale.

---

## V15. API+infra: server limits as settings, old owner accounts (D27)

**Needs:** V9 and V13 (they change the same nginx files and `auth.py`). **Files:** `apps/api/core/config.py`, `core/db.py`, `core/superuser.py`; `apps/api/main.py`; `routers/auth.py`, `invoices.py`; `services/payment_settlement.py`; `infra/openresty/nginx.conf`, `Dockerfile` and a new start script; new `database/migrations/<MIG>_owner_staff.sql` and its static test; `infra/render/nginx.conf`, `start.py`, `smoke.sh`; `docker-compose.yml`; `.env.example`; `docs/DEPLOY.md`; `tests/unit/test_config_security.py`, `test_no_hang.py`, `test_payment_ipn_replay.py`, `test_render_start.py`; `tests/integration/test_staff_access.py`.

**Read first:** `core/config.py` (`Settings`); `core/db.py` (`get_main_pool`, `get_tenant_pool`); `core/superuser.py` (`ensure_superuser_staff`); `routers/auth.py` (`create_access_token`); `services/payment_settlement.py` (`PENDING_PAYMENT_HOLD`); `routers/invoices.py` (`cancel_invoice`). Test to copy: `test_config_security.py`.

**Facts (2026-12-24):** written in the code: `STAFF_TOKEN_LIFETIME` 12 hours (`routers/auth.py`); pools of 10 and, for migrations and admin, 5 (`main.py`, `core/db.py`; each shop with its own database gets a pool of 10 more); `QUERY_TIMEOUT` 30 s; `PENDING_PAYMENT_HOLD` 30 minutes; in both nginx files 30 requests a second and 10 sign-ins a minute. The gateway waits 100 s, the web 60 and 120 s, the phone 20 and 75 s. `redis_ipn_ttl_seconds` is read by nothing. When `SUPERUSER_USERNAME` changes, the staff row of the old name stays an active admin in every shop where the owner signed in, with its old password.

**Rules**
1. New settings, with today's value as default and a range that the API checks at the start: `STAFF_SESSION_HOURS` 12 (1 to 24), `DB_POOL_SIZE` 10 (2 to 50), `DB_QUERY_TIMEOUT_SECONDS` 30 (5 to 90, so always below the gateway's 100), `PAYMENT_HOLD_MINUTES` 30 (15 to 120). Nobody has to set them.
2. `API_RATE_PER_SECOND` 30 and `LOGIN_RATE_PER_MINUTE` 10 fill both nginx files at the start, the way `__PORT__` is filled on Render. A value that is not a whole number above 0 stops the start with its name.
3. Each one is in Compose, `.env.example` and DEPLOY.md. A test compares the fields of `Settings` with these three, so none is ignored without notice again; `TESTING`, `INTEGRATION_TEST`, `JWT_ALGORITHM` and `TENANT_ISOLATION_MODE` are the only exceptions.
4. The web and phone waiting times stay in the code: they depend on the gateway's, and a comment there says so. Remove `REDIS_IPN_TTL_SECONDS` and the unused IPN key functions, or use them; do not leave a setting that does nothing.
5. The owner's staff row is marked as such (a column, with a migration), not known by its name. At an owner's sign-in, other marked rows of that shop are switched off. First list what tells old rows apart: only `full_name` = "Platform Super User" does, and a shop could have typed that, so the migration marks a row only when the audit log does not show a staff member making it.

**Tests:** default, lowest, highest and refused value of each setting; a session ends after the set hours; a small pool still serves 20 requests at once; both nginx files pass `-t` with changed rates, and the changed sign-in rate gives 429; after a change of the owner's name the old name gets 401 in a shop where it had signed in; a normal admin named "Platform Super User" still signs in.

---

## V16. API+web+mobile: operator's details and the buyer-number limit from the server (D27)

**Needs:** V12 (the legal pages and the user's final details) and U5 (it changes the checkout screen). **Files:** `apps/api/core/config.py`; new `apps/api/routers/platform_info.py` and its schema; `main.py`; `routers/pos.py`; web `features/legal/legal-info.ts`, `legal-page.component.ts` and specs; `e2e/legal.spec.ts`, `fixtures.ts`; mobile `lib/screens/checkout_screen.dart`, `lib/data/sources/remote/api_client.dart`, `lib/data/sources/local/preferences/app_preferences.dart`, `.arb` files and tests; `render.yaml`; `docker-compose.yml`; `.env.example`; `docs/DEPLOY.md`; `docs/openapi.json`.

**Read first:** `core/config.py` (`Settings`); `core/tax_numbers.py` (`HIGH_VALUE`); `routers/pos.py` (`pos_sync_data`); web `legal-info.ts`, `legal-page.component.ts`. Tests to copy: `apps/shopper-web/e2e/legal.spec.ts`, `shopper-mobile/test/screens/checkout_change_test.dart`.

**Facts (2026-12-24):** `legal-info.ts` holds the owner's name, address and e-mail, so another operator of this MIT-licensed code would show them as its own, and a change needs a new build. The limit of 200,000 taka is `HIGH_VALUE` in `core/tax_numbers.py`, and once more in the app (`_buyerNumberFrom` in `checkout_screen.dart`) and in the texts of the web and the app.

**Rules**
1. Settings `OPERATOR_BRAND`, `OPERATOR_NAME`, `OPERATOR_ADDRESS`, `OPERATOR_EMAIL`, `OPERATOR_PHONE`, `OPERATOR_SUPPORT_HOURS_EN`, `OPERATOR_SUPPORT_HOURS_BN` (the user wants the hours configurable), given by `GET /v1/platform-info` without signing in. Nothing else is in that answer. The legal pages read them from there; an empty one is left out, and without name and e-mail the page says that the operator has not given its details.
2. `LEGAL_DRAFT` stays in the code: approval belongs to one version of the text.
3. The buyer-number limit is law, not a setting: it stays one constant in the API. `GET /tenant/pos/sync` gives it as `buyer_number_from`; the phone stores it and uses 200,000 until it has read one. Texts take the amount as a parameter, with Bangla digits in Bangla.

**Tests:** the legal pages with all details, without a phone and without any; the answer holds only the seven fields; 360 px in Bangla; a phone with a changed limit asks from the new amount, also offline after a restart; the OpenAPI file is current.

---

## V17. DB+API+web: reminder to delete a closed shop's data (D28)

**Needs:** U15 (it changes the same status route and admin page) and V8 (its count sits on the same page). **Files:** new `database/migrations/<MIG>_tenant_closed_at.sql` and its static test; `apps/api/routers/admin.py`; schemas; web `features/admin/*`; `en.json`, `bn.json`; `docs/DEPLOY.md`; new `apps/api/tests/integration/test_closed_shops.py`; `docs/openapi.json`.

**Read first:** `routers/admin.py` (`_tenant_row`, `list_tenants`, `set_tenant_status`, `delete_tenant`); web `admin-platform.service.ts`. Test to copy: `test_admin_delete_tenant.py`.

**Facts (2026-12-24):** the approved terms promise that a closed shop's data is kept for 90 days and then deleted. Nothing records when a shop closed: `platform.tenants` has only `status` and `updated_at`, which any later change moves. Deleting is by hand (`DELETE /v1/admin/tenants/{id}`) and refuses a shop with its own database. The API cannot send e-mail.

**Rules**
1. A shop is closed when its status is `canceled` or `deleted`. `suspended` is not closed: it may still pay and come back.
2. New column `platform.tenants.closed_at`. Every route that changes the status sets it when a shop becomes closed, keeps it between `canceled` and `deleted`, and clears it when the shop opens again. For shops closed before the migration it is the time of the latest change to a closed status in `audit_log`, or the time of the migration if there is none.
3. The 90 days are one constant in the API, not a setting: they are a promise in the approved text, so a change needs a new text and a new approval. A test compares the constant with the number in `en.json` and `bn.json`.
4. The admin's shop list gives `closed_at` and `delete_due`, a Bangladesh date. The platform admin page shows above the list how many shops are due within 14 days and how many are overdue, and each of them with its days left or days late, oldest first.
5. Each reminder has the existing export and delete buttons. A shop with its own database points to the steps in `docs/DEPLOY.md` instead, which this session writes. The page also says that the data stays in backups until those run out.
6. Nothing is deleted automatically. The reminder goes away only when the shop is deleted or opened again; it cannot be hidden.
7. The reminder is seen only by someone who opens the admin page. `docs/DEPLOY.md` tells the owner to look at it once a week.

**Tests:** closing sets the date, `canceled` to `deleted` keeps it, opening clears it, closing again starts from zero; a suspended shop is never listed; day 75 not shown, day 76 due, day 90 due today, day 91 overdue, around midnight in Dhaka; an old closed shop with and without an audit row; the migration twice; a deleted shop leaves the list; staff token refused; the notice at 360 px in Bangla.

---

## V6. Gate: pilot shop

**Needs:** S11, U10, U15, U16, V2, V3, V4, V5, V7, V8, V9, V10, V11, V12, V13, V14, V15, V16, V17, X4, X7. Bring the status table in `README.landing.md` up to date, restore one backup, then two weeks in one real shop beside its paper book. Each evening compare cash, dues and stock of ten items. Go live for other shops after seven days in a row with no unexplained difference.

---

## Stage R: details for other records

Asked for on 2026-12-23; written as sessions on 2026-12-24, after the user chose to have them before the pilot (D15 to D18). Contract form and "Shared rules" as S to V. R6 (purchases) is V2. Run them in Tracker order. Every new text field is optional, trimmed, and empty on old rows; every form is checked at 360 px in Bangla.

Left out on purpose: discount per line (U4 has line prices and one invoice discount), batch and expiry per branch (stays shop-wide), a BIN per branch (D17), staff NID (D16).

## R1. Customers: type, delivery address, custom fields

**Needs:** V1, T5. **Files:** new `database/migrations/<MIG>_customer_details.sql` and its static test; `apps/api/routers/customers.py`; `apps/api/schemas/customer.py`; web customers page; `en.json`, `bn.json`; an integration test; `docs/openapi.json`.

**Read first:** `routers/customers.py` (`create_customer`, `update_customer`, `_row_to_out`); `schemas/product.py` (`_attributes`); the edit form in web `customers-page.component.ts`. Test to copy: `test_party_tax.py` (one test).

**Rules:** customers gain `customer_type TEXT NOT NULL DEFAULT 'retail'` (`retail`, `wholesale`), `delivery_address`, and `attributes JSONB` with the limits of products (`_attributes` in `schemas/product.py`; move it to a shared place). The type is a label and a list filter: it changes no price. **Tests:** old rows read as retail; filter; 21 custom fields 422.

## R2. Suppliers: bank and wallet details, custom fields

**Needs:** V1, T5. **Files:** new `database/migrations/<MIG>_supplier_details.sql` and its static test; `apps/api/routers/suppliers.py`; supplier schemas; web supplier form and payment form; `en.json`, `bn.json`; an integration test; `docs/openapi.json`.

**Read first:** `routers/suppliers.py` (`create_supplier`, `update_supplier`); `schemas/product.py` (`_attributes`), and what R1 made for customers; the edit form in web `suppliers-page.component.ts`. Test to copy: the one R1 added.

**Rules:** suppliers gain `trade_license_no`, `bank_name`, `bank_branch`, `bank_account_name`, `bank_account_no`, `bank_routing_no`, `wallet_type` (bkash, nagad, rocket), `wallet_no`, `attributes`. The payment form shows the account or wallet that fits the chosen method. Only roles that may open suppliers now see them. **Tests:** save, read back, clear a field; cashier 403.

## R3. Staff: contact details, salary and salary payments (D16)

**Needs:** U6, U12. **Files:** new `database/migrations/<MIG>_staff_pay.sql` and its static test; `apps/api/routers/staff.py`, `expenses.py`; staff schemas; `services/migration_service.py` if a table is added; web staff page; `en.json`, `bn.json`; new `apps/api/tests/integration/test_staff_pay.py`; the lists of `test_role_matrix.py`; `docs/openapi.json`.

**Read first:** `routers/staff.py` (`create_staff`, `update_staff`); `routers/expenses.py` (`create_expense`, `_save_expense`); web `staff-page.component.ts`. Tests to copy: `test_staff_access.py`, `test_repeated_requests.py` (one test each).

**Facts:** `GET /staff` is open to managers. `GET /expenses` is open to all staff, so a salary saved as an ordinary expense would be seen by every cashier.

**Rules**
1. Staff gain `phone`, `email`, `address`, `joined_on`, `emergency_contact` (managers and admin) and `monthly_salary NUMERIC(18,4)` (admin only: left out of the answer for a manager, not sent as null).
2. A payment is an expense row with `paid_staff_id`, `pay_month` (first day of the month) and `pay_kind` (`salary`, `advance`), in the category Salary (made if missing), posted like any expense (5001 against the money account), with `request_id` (S12) and the shift when paid in cash (U6). AdminDep.
3. For each person and month the page shows salary, paid so far (advances count) and what is left. Paying more than is left asks to confirm; it is not refused.
4. Only an admin sees these rows in the expense list and export. Others get one line per day, "Salary", with the total and no name, so the list still adds up to the cash that left.
5. No attendance, overtime, payslip or NID field.

**Tests:** advance then the rest leaves 0; profit and loss holds the payment once; manager and cashier never receive a salary or a name with an amount, in any route; `check_books.py` passes.

## R4. Branches: address and phone on papers (D17)

**Needs:** U7. **Files:** new `database/migrations/<MIG>_branch_details.sql` and its static test; `apps/api/routers/branches.py`, `pos.py`, `receipts.py`; `apps/api/services/shop_print.py`; web branches page; mobile settings cache and receipt builder; `en.json`, `bn.json`; tests; `docs/openapi.json`.

**Read first:** `routers/branches.py` (`create_branch`, `update_branch`); `services/shop_print.py` (`header_lines`); `routers/receipts.py` (`get_thermal_receipt`); `routers/pos.py` (`pos_sync_data`); web `branches-page.component.ts`. Test to copy: `test_shop_print.py`.

**Rules:** branches gain `address_en`, `address_bn`, `phone`, `manager_id` (active staff of this shop). Receipts, invoices and the till's receipt show the selling branch's address and phone when filled, else the shop's. BIN, TIN and trade licence are always the shop's. Mushak forms keep the shop's registered address, with the branch on a line of its own, until V3 says otherwise. **Tests:** a branch with and without an address; an old invoice without a branch; the till prints its own branch.

## R5. Sales: delivery challan, salesperson, terms

**Needs:** U4, U7, U17, R1, R4. **Files:** new `database/migrations/<MIG>_invoice_delivery.sql` and its static test; `apps/api/routers/invoices.py`, `receipts.py`; `apps/api/schemas/invoice.py`; web invoice form and list; `en.json`, `bn.json`; an integration test; `docs/openapi.json`.

**Read first:** `routers/invoices.py` (`create_invoice`, `list_invoices`); `services/invoice_lines.py` (`_row_to_out`); `routers/receipts.py` (`get_pdf_receipt`); `services/shop_print.py` (`draw_fitted`); web invoice form (from U4). Test to copy: `test_invoice_money.py` (one test).

**Rules:** invoices gain `delivery_address` (filled from the customer, can be changed), `delivered_by`, `salesperson_id` (staff of this shop; `created_by` stays the cashier) and `terms` (default from a new shop setting). The challan is a PDF in both languages: shop and branch header, customer, delivery address, lines with unit, pack and quantity, two signature lines, **no prices**. It is a delivery paper, not a VAT form, moves no stock, and is offered only for issued invoices. U9's report by cashier gains "by salesperson". **Tests:** the challan holds no amount; a later change of the customer's address does not change it; another shop's staff id is refused.

## R7. Expenses: payee, reference, receipt photo, repeating (D18)

**Needs:** U6. **Files:** new `database/migrations/<MIG>_expense_details.sql` and its static test; `apps/api/routers/expenses.py`; expense schemas; `services/migration_service.py`; web expenses page; `en.json`, `bn.json`; new `apps/api/tests/integration/test_expense_details.py`; the lists of `test_role_matrix.py`; `docs/openapi.json`.

**Read first:** `routers/expenses.py` (`list_expenses`, `create_expense`, `_save_expense`); `services/migration_service.py` (`copy_tenant_rows`, `export_tenant_rows`); web `expenses-page.component.ts`. Test to copy: `test_repeated_requests.py` (one test).

**Rules**
1. Expenses gain `payee` and `reference_no`. Date and method are T2's.
2. `expense_receipts(expense_id, tenant_id, mime, data BYTEA)`, one per expense. The page shrinks the photo to about 200 kB; the server takes JPEG, PNG or WebP, checked by content, up to 300 kB, else 422. It has its own route, with `nosniff`; the list only says that there is one. The export and the move to a shop's own database must carry it: check how they write `BYTEA`.
3. `expense_templates(category, amount, payee, method, day_of_month, is_active)`. Nothing is saved by itself: the page lists what is due this month, and one press makes the expense with the amount open to change. `(template_id, month)` is unique, so it cannot be made twice. Day 29 to 31 falls on the last day of a short month.

**Tests:** a file that only claims to be a JPEG 422; another shop's photo 404; export and move keep the bytes; a template pressed twice makes one expense.

## R8. Size and colour on the scan card, more than one bank account

**Needs:** U4, U6. **Files:** new `database/migrations/<MIG>_bank_accounts.sql` and its static test; `apps/api/services/ledger.py`; `apps/api/routers/accounts.py` and the routes that take a payment method; `pos.py`; `services/migration_service.py`; `scripts/check_books.py`; web accounting page and payment forms; mobile product entity, local table and scan screen; tests; `docs/openapi.json`.

**Read first:** `services/ledger.py` (`money_account`, `post_money`); `routers/accounts.py` (`list_accounts`, `transfer_funds`, `_save_transfer`); `routers/pos.py` (`pos_sync_data`); mobile `scan_screen.dart`. Test to copy: `test_ledger_sales.py` (one test).

**Rules:** `/pos/sync` sends `size` and `color` if it does not yet; the scan card shows them, and the choice between linked variants uses them. `bank_accounts(id, tenant_id, name, bank_name, account_no, account_code, is_default, is_active)`: the first is `1001`, each new one gets its own asset account from `1011` on. A payment by bank, check or card may name a `bank_account_id`; without one it goes to the default, so old tills keep working. Transfers (T2) allow these accounts. An account with entries can be switched off, not deleted. Trial balance and balance sheet show each one. If this is more than one sitting, do the scan card first and split the rest into R9.

**Tests:** a payment to the second bank, a transfer between banks, then `check_books.py`; an old payload without an account; the local upgrade keeps an unsynced sale.

## Blocked and deferred

| ID | Item | Why not now | What unblocks it, then what to do |
|---|---|---|---|
| X1 | bKash, Nagad, Rocket gateways (Rocket returns 501; bKash and Nagad fail closed) | No provider API contracts | Contracts with sandbox keys. Then: add a gateway class like `SSLCommerzGateway` with provider-verified callback (transaction, order, amount, currency, terminal status), tests with recorded sandbox responses, keep fail-closed when keys are missing. |
| X2 | Per-branch FIFO costing | Accounting policy decision (D5) | User decides per-branch or tenant-wide cost layers. Then: `cost_layers.branch_id` migration and COGS by branch. |
| X3 | API enforcement of `module_access` | D3 | User asks for it. Then: a dependency `ModuleDep("inventory")` that returns 403 when off, applied per router; mobile must handle 403 on `pos`. |
| X4 | Live deploy checks | Needs the real host | Wildcard DNS and TLS for `*.<root>`; one SSLCommerz sandbox payment end to end (initiate → gateway → return page → IPN marks it completed); printed QR opens the right tenant. |
| X5 | Storefront orders taking stock | There is no storefront ordering; the storefront lists products and pays existing invoices | A storefront ordering feature is specified. Not a defect. |
| X6 | QR link expiry per tenant | D5: stays an app setting | Closed. Reopen only if a tenant asks. |
| X7 | Emulator checks of I2 to I4 | No Android SDK or emulator on the dev machine | A phone or emulator. Then: owner login and offline messages in EN and BN, picker Close, home numbers, no action overflow. From S9: sell offline, reconnect, and see the sale on the web. A test APK can be built in Docker (`shopper-mobile/README.md`, "Test build for your own phone"). Before merging `drift_flutter` 0.3: update over an older version and check that saved data stays. |
| X8 | Docker images on GitHub Packages | Closed 2026-12-24 | The CI run for 050515f published all four images. |

## Plan review (2026-11-13)

Checked while writing this plan, so the sessions do not open new defects:
- A1 widens read access to settings. `TenantSettingsOut` has no gateway secrets (they are only in `TenantSettingsInternalOut`).
- A2 relies on openresty stripping `/api/` on the tenant host (`infra/openresty/nginx.conf`) and on the IPN route accepting a tenant-less host with `?tenant=` (main.py middleware). Path-style base URLs would break it; G3 documents that.
- A3 changes roles. The web hides the forms for roles that now get 403, so no page shows a button that always fails.
- B1/B2 guards allow the route while settings are loading or failed, so an API hiccup cannot lock staff out; the API keeps enforcing roles.
- B2 keeps `/admin/tenants` reachable by URL, so the platform admin flow is unchanged.
- C1 keeps each link's delete rule. `SET NULL (col)` is required for composite FKs (else `tenant_id` would be nulled) and needs PostgreSQL 15+. A failed precheck stops the migration (it is one transaction), so nothing is half applied.
- C1 drops the 025/026 composite FKs that used NO ACTION next to a CASCADE/SET NULL one-column FK; deleting a category with products or an invoice with payments could fail on those. C2 tests both deletes.
- A4 and D1 use their own random tenants and clean up, so they never touch other data in the scratch DB.
- E2 removes refresh: the API has no refresh endpoint, so the app logs out on expiry instead of looping.
- E3 keeps orders local-first through offline-punch, which already exists and is tested.
- F2 makes cancel return stock to the invoice's own branch, not the caller's.
- Web unit tests could not be rerun on 2026-11-13. The first web session runs them first and records the baseline in its row before editing.
