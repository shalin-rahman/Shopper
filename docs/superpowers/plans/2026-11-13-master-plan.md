# Master Implementation Plan (2026-11-13)

This is the only plan for the work left in Shopper, and the place to pick work from.
[tasks.md](../../../.specify/specs/shopper-platform/tasks.md) only lists requirement status and open items.
Older plans are finished and kept as history in [docs/archive](../../archive/).

## How to use this plan

1. Read [AGENTS.md](../../../AGENTS.md) and [rules.md](rules.md).
2. Take the first `todo` row below whose `Needs` are all `done`. The rows are in working order.
3. Read only that session's file in `sessions/` (the ID links to it), then what its **Read first** names. Do not open other session files.
4. When done: set the row to `done` with the date and at most one line, move the session file's text and the long notes into [the finished sessions file](2026-11-13-master-plan-done.md) (append; do not read it whole), delete the session file, and update the docs the change makes out of date. Commit only when the user asks.

A new session gets a row and a file in the same form. If it needs a decision, ask the user first (question dialog, options explained, recommended first) and record it in [decisions.md](decisions.md).

## Tracker

Status: `todo`, `doing`, `done`, `blocked`.

| ID | Session | Needs | Status | Result |
|---|---|---|---|---|
| [V7](sessions/V7.md) | Android app signed with the user's own key | none | blocked | 2026-12-24, committed in da4d5bb: built in a Flutter 3.41.5 container. Without a key the release build stops; with a throwaway key `build_release.sh` made an APK signed by that key (`apksigner`), application id unchanged; the debug key is used only with `SHOPPER_DEBUG_SIGNING=1` and no key file. Mobile 121 passed (8 new), analyze clean. Also refreshed `pubspec.lock` (it still listed removed packages, so every build dirtied the tree). **Waits for the user:** make the real key and keep two copies outside the computer (README, "Release build"). Not installed on a phone. |
| U8 | Low stock, stock count, cost rules | T6, U2 | done | Decided here (2026-12-26): low is a tracked product with a reorder level above 0 and at most that much at the branch; suggested quantity is twice the level less what is there; a count is one open per branch, over the goods the branch has a stock row for; movements after a line is entered are allowed for by comparing with the stock at entry; approving needs a manager; one journal per count, so check_books.py is unchanged |
| U9 | Sales reports | T6, U5 | done | 2026-12-26: sales by product, category, brand, cashier, branch and payment method, cost and profit by day, dues by age, branch and Excel; API unit 760, integration 388, web 314 unit and 79 e2e |
| R7 | Expenses: payee, reference, receipt photo, repeating | U6 | done | 2026-12-27: migration 063, receipt and monthly-expense routes |
| R8 | Size and colour on the scan card, more than one bank account | U4, U6 | done | 2026-12-27: migration 064, till variant choice |
| R5 | Sales: delivery challan, salesperson, terms | U4, U7, U17, R1, R4 | done | 2026-12-27: migration 065, challan PDF, sales by salesperson |
| U13 | DB+API+web: cancel or edit any saved entry, cancel a purchase order, manage categories, change own password | T6, U6, U12, R3, R7 | done | 2026-12-27, migration 066; phone check not run |
| U14 | API+web: purchase, expense and stock reports; Excel and PDF for every report | U9, U13, R4 | done | 2026-12-28, migration 067; phone check not run |
| V8 | API+web+mobile: error reports and an outside check | S9 | done | 2026-12-28, migration 068; phone check not run |
| U15 | DB+API+web: platform billing: trial end and subscription payments | S9, V8 | done | 2026-12-28, with V17 (D34); migration 069 |
| V17 | DB+API+web: reminder to delete a closed shop's data | V8, with U15 | done | 2026-12-28, with U15 (D34) |
| U16 | API+web: platform admin reports | U14, U15 | done | 2026-12-28: `/admin/reports` |
| [U10](sessions/U10.md) | Gate: a grocery and a cloth shop | U4, U6, U7, U8, U9, U11, U12, U13, U14, U17, U18, U19, R1, R2, R3, R4, R5, R7, R8 | todo |  |
| V2 | Purchases with supplier invoice and input VAT | V1, T6, U13, U14 | done | 2026-12-28, migration 070 |
| V9 | API+infra: security headers and a limit per account | U13 | done | 2026-12-28, migration 071; phone check not run |
| V10 | DB+API+web+mobile: say when prices are old; change a price at the till | U5, U6 | done | 2026-12-29, migration 073; phone check not run |
| V11 | CI: known security faults and code checks | none | done | 2026-12-28; ruff rule B904 is off (50 hits); the two workflows have not run on GitHub yet |
| V12 | API+web: privacy and terms pages, consent, sales total for the platform | V8, U16 | done | 2026-12-28, migration 072; legal text approved 2026-12-28 |
| [V13](sessions/V13.md) | Infra: containers do not run as root | V9, V11 | done | 2026-12-29: API and Render images uid 10001, web image uid 101 on 8080; the Compose stack started, signed in and sold once, smoke.sh passed, openresty -t passed. openresty Dockerfile unchanged. CI jobs not run on GitHub |
| V14 | DB+API+web+mobile: how long sent sales stay on the phone, set per shop | U3, U5, U6, V10 | done | 2026-12-29, migration 074; phone check not run |
| V15 | API+infra: server limits as settings, old owner accounts | V9, V13 | done | 2026-12-30, migration 079 |
| V16 | API+web+mobile: operator's details and the buyer-number limit from the server | V12, U5 | done | 2026-12-29; set `OPERATOR_*` on Render before the deploy; phone check not run |
| [V3](sessions/V3.md) | VAT consultant review | user | blocked | Answers written 2026-12-29 (D44 to D48). Waits for a VAT consultant. Needed before a VAT-registered shop, not for the pilot (D37). |
| V18 | API: checks at the start and at sign-in | U13 | done | 2026-12-29, no migration. Before the deploy: remove `CORS_ALLOW_ORIGINS=*` from the `.env` of a server with a real domain, or the API does not start. After it everyone signs in again once. |
| [V19](sessions/V19.md) | DB+API+web: limits on the public pages | V9 | done | 2026-12-29, migration 075. Also edited outside Files (user agreed): tenant_context.py and the sign-in page; also conftest.py, admin-platform.service.ts and two tests. API unit 908, integration 514, web 382 unit and 115 e2e. The Compose gateway did not install lua-resty-auto-ssl; fixed the same day, real certificate issuance not tried (tasks.md) |
| V20 | Infra: transport, gateway and Compose hardening | V13 | done | 2026-12-30. What Render sends: not checked live |
| [V21](sessions/V21.md) | API: encrypted gateway secrets and a fixed image | V11, V13 | done | 2026-12-29: gateway secrets encrypted, saved through the settings API (no web form); hashed lock file, no test packages in the images. Also added `scripts/make_keys.py`. Waits for the owner: `SECRETS_KEY` on Render, then `encrypt_secrets.py` |
| [V22](sessions/V22.md) | Mobile: data on the phone | V10 | done | 2026-12-30: release APK built with a throwaway key (60.1 MB, obfuscated, symbol files made). Not run on a phone. |
| V23 | DB+API: long lists in pages, no query per row, indexes | U13, U14 | done | 2026-12-29, migration 076; release with V24 and V25. |
| V24 | Web: paged lists and search on the server | V23 | done | 2026-12-29; release with V23 and V25. |
| [V25](sessions/V25.md) | Mobile: a shop with many products | V23, V14, V22 | done | 2026-12-30; release with V23 and V24. A sale the server refuses leaves local stock reduced until "refresh all". |
| V26 | API+infra: load check and server size | V23, V15 | done | 2026-12-30. 10 users: all under 1 s |
| [V27](sessions/V27.md) | API+web+infra: smaller audit findings | V9, V18 | done | 2026-12-30: common passwords refused, admin key limited and kept in memory, token issuer and audience, encrypted local dumps. |
| V28 | Web: Angular 19 or later (before 2027-03-28) | V11 | done | 2026-12-29, Angular 21. |
| V29 | API: "Mushak 6.3" only on a VAT-registered shop's papers (before the pilot) | V2 | done | 2026-12-30, only a registered shop's A4 invoice is Mushak 6.3. |
| V30 | DB+API+web+mobile: VAT after the bill discount (before a VAT-registered shop) | V10 | done | 2026-12-30, the discount is shared over the lines before VAT; migration 077. |
| V31 | DB+API+web+mobile: VAT forms, 6.3 on the receipt and its address, set per shop (before a VAT-registered shop) | V29, V30 | done | 2026-12-30, three shop settings and the 6.2.1 book; migration 078. |
| [V32](sessions/V32.md) | DB+API+web: VAT when an advance is received (before a VAT-registered shop) | V3, V30, V31 | blocked | Decided (D48); waits for the consultant. |
| [V6](sessions/V6.md) | Gate: pilot shop | S11, U10, U15, U16, V2, V4, V5, V7, V8, V9, V10, V11, V12, V13, V14, V15, V16, V17, V18, V19, V20, V21, V22, V23, V24, V25, V26, V27, V29, X7 | todo |  |

**Done** (notes in the finished sessions file): P0, A1, A2, A3, A4, B1, B2, B3, B4, B5, B6, B7, C1, C2, D1, D2, D3, E1, E2, E3, E4, F1, F2, G1, G2, F3, H3, I0, I1, I2, I3, I4, G3, H1, H4, M1, M2, H2, N1, N2, N3, N4, N5, N6, K1, S1, V4, S10, S2, S5, S3, S4, S6, S7, S8, S9, S11, V5, V1, S12, T1, T2, T3, S13, S14, T4, T5, T6, U1, U2, U3, U17, U18, U19, U7, R1, R2, U4, K2.

## Blocked and deferred

| ID | Item | Why not now | What unblocks it, then what to do |
|---|---|---|---|
| X1 | bKash, Nagad, Rocket gateways (Rocket returns 501; bKash and Nagad fail closed) | No provider API contracts | Contracts with sandbox keys. Then: add a gateway class like `SSLCommerzGateway` with provider-verified callback (transaction, order, amount, currency, terminal status), tests with recorded sandbox responses, keep fail-closed when keys are missing. |
| X2 | Per-branch FIFO costing | Accounting policy decision (D5) | User decides per-branch or tenant-wide cost layers. Then: `cost_layers.branch_id` migration and COGS by branch. |
| X3 | API enforcement of `module_access` | D3 | User asks for it. Then: a dependency `ModuleDep("inventory")` that returns 403 when off, applied per router; mobile must handle 403 on `pos`. |
| X4 | Live deploy checks (before the second shop, D37) | Needs the real host | Wildcard DNS and TLS for `*.<root>`; one SSLCommerz sandbox payment end to end (initiate → gateway → return page → IPN marks it completed); printed QR opens the right tenant. |
| X5 | Storefront orders taking stock | There is no storefront ordering; the storefront lists products and pays existing invoices | A storefront ordering feature is specified. Not a defect. |
| X7 | Emulator checks of I2 to I4 | No Android SDK or emulator on the dev machine | A phone or emulator. Then: owner login and offline messages in EN and BN, picker Close, home numbers, no action overflow. Left from finished sessions: the till's discount and customer screens (U5), shifts and the day-end report on a printer (U6), the size and colour choice (R8), corrections (U13). From S9: sell offline, reconnect, and see the sale on the web. A test APK can be built in Docker (`shopper-mobile/README.md`, "Test build for your own phone"). Before merging `drift_flutter` 0.3: update over an older version and check that saved data stays. |
