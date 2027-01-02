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
| [V3](sessions/V3.md) | VAT consultant review | user | blocked | Answers written 2026-12-29 (D44 to D48). Waits for a VAT consultant. Needed before a VAT-registered shop, not for the pilot (D37). |
| V39 | Web and mobile: tighter spacing in every form | V37, V38 | done | 2026-12-31: shared form classes on web, dense theme inputs on mobile. |
| V40 | Access checks and throttles | - | done | 2027-01-01: branch checks and throttles; one item did not reproduce. |
| V41 | Edited invoices, payments and customer codes | - | done | 2027-01-01: edited invoices, payments, input VAT check, customer codes. |
| V42 | Platform billing | - | done | 2027-01-01: billing cancel, trial and reused request; migration 083. |
| V43 | Till: selling and scanning | - | done | 2027-01-01: selling, scanning, cart and checkout faults fixed. |
| V44 | Till: logout, sync and screens | V43 | done | 2027-01-01; items 5 and 6 did not reproduce. |
| V45 | Web: retries and lost responses | V41 | done | 2027-01-01: a retry no longer repeats money or drafts; migration 084. |
| V46 | Web: stale forms, panels and responses | - | done | 2027-01-01: stale forms, panels and responses fixed. |
| V47 | Web: public shop, labels and small faults | V46 | done | 2027-01-01 |
| V48 | Date of reversals when a record is edited | - | done | 2027-01-01: an edit's reversal is dated as the old entry; a cancel stays today. |
| V49 | Editing stock-ins and write-offs | - | done | 2027-01-01: note edits leave stock alone (migration 085); a paid stock-in keeps its account and money. |
| V50 | Marketplace search, activity reports and CI paths | - | done | 2027-01-01, all six fixed: a busy own-database shop is left out of the public search and all such shops are searched (no cap of 20); "not received" has no drafts and is hidden for one branch; a manager's salary lines keep the payment method; `requirements.lock` in `audit.yml` paths; `REDIS_URL` gone from `.env.example`. Unit 1020 and the two touched integration files pass. |
| V52 | Finish the stock-date, write-off and privacy fixes | - | done | 2027-01-02: sale movements carry the sale's time, a changed write-off returns to its batches (migration 086), privacy text covers online orders; older rows not changed. |
| V53 | Shop downloads its own data | - | done | 2027-01-02: the admin downloads a ZIP of every table and the receipt photos; each download is in the change log. |
| V54 | Due reminder by WhatsApp or SMS | - | done | 2027-01-02: a ready message opens from the customer page and the dues report; staff send it. |
| V55 | Warranty on invoice and receipt | - | done | 2027-01-02: the months are kept on the sale line (migration 087) and shown with the end date. |
| V56 | Hold a sale on the till | - | done | 2027-01-02: several sales can be held on the phone, with a note; logging out deletes them. |
| V57 | Bangla QR with the bill amount | V56 | done | 2027-01-02: the shop QR with the amount on the till and the payment box (migration 088); real bank app check is in X4. |
| V58 | Quotations | - | done | 2027-01-02: own tables and `QT-` numbers, PDF, one draft invoice at the quoted prices (migration 089). |
| V59 | Mushak 6.6, VAT deducted at source | - | done | 2027-01-02: VAT deducted from a supplier as its own payment kind, 6.6 certificate and register (migration 090); the form waits for V3. |
| V60 | IMEI and serial numbers | V55 | done | 2027-01-02: numbers entered at stock-in, chosen at the sale, found with their history, on web and till (migration 091); a till sale without numbers is listed until filled in. |
| [V6](sessions/V6.md) | Gate: pilot shop | S11, U10, U15, U16, V2, V4, V5, V7, V8, V9, V10, V11, V12, V13, V14, V15, V16, V17, V18, V19, V20, V21, V22, V23, V24, V25, V26, V27, V29, V33, V34, V35, V51, V36, V37, V38, V39, V40, V41, V42, V43, V44, V45, V46, V47, V48, V49, V50, V52, X7 | blocked | Desk parts done 2026-12-30: status table in `README.landing.md` updated; `infra/backup/test.sh` backed up and restored scratch databases (no real shop's data). Waits for X7 (phone checks), then the owner's two weeks in the shop. |

**Done** (notes in the finished sessions file): P0, A1, A2, A3, A4, B1, B2, B3, B4, B5, B6, B7, C1, C2, D1, D2, D3, E1, E2, E3, E4, F1, F2, G1, G2, F3, H3, I0, I1, I2, I3, I4, G3, H1, H4, M1, M2, H2, N1, N2, N3, N4, N5, N6, K1, S1, V4, S10, S2, S5, S3, S4, S6, S7, S8, S9, S11, V5, V7, V1, S12, T1, T2, T3, S13, S14, T4, T5, T6, U1, U2, U3, U17, U18, U19, U7, R1, R2, U4, K2, V7, U8, U9, R7, R8, R5, U13, U14, V8, U15, V17, U16, U10, V2, V9, V10, V11, V12, V13, V14, V15, V16, V18, V19, V20, V21, V22, V23, V24, V25, V26, V27, V28, V29, V30, V31, V32, V34, V35, V36, V37, V38.

## Blocked and deferred

| ID | Item | Why not now | What unblocks it, then what to do |
|---|---|---|---|
| X1 | bKash, Nagad, Rocket gateways (Rocket returns 501; bKash and Nagad fail closed) | No provider API contracts | Contracts with sandbox keys. Then: add a gateway class like `SSLCommerzGateway` with provider-verified callback (transaction, order, amount, currency, terminal status), tests with recorded sandbox responses, keep fail-closed when keys are missing. |
| X4 | Live deploy checks (before the second shop, D37) | Needs the real host | Wildcard DNS and TLS for `*.<root>`; one SSLCommerz sandbox payment end to end (initiate → gateway → return page → IPN marks it completed); printed QR opens the right tenant; a Bangla QR with an amount from the till opens in a real bank or wallet app with that amount (V57). |
| X5 | Storefront orders taking stock | Built 2026-12-31 (D52, migration 081), not released | Release with migration 081 and both nginx configs; V3 confirms the delivery fee's VAT. |
| X8 | Collect a due against the customer's total, oldest invoice first (no invoice pick) | Requirements section 11 says staff always choose the invoice; also changes the collection API and how money is posted | The owner asks for it. Then: a session with API, books check and web form. |
| X7 | Emulator checks of I2 to I4 | No Android SDK or emulator on the dev machine | A phone or emulator. Then: owner login and offline messages in EN and BN, picker Close, home numbers, no action overflow. Left from finished sessions: the till's discount and customer screens (U5), shifts and the day-end report on a printer (U6), the size and colour choice (R8), corrections (U13), the server-unreachable banner and tabs (V35), checkout with the keyboard open, scan auto-add and login Enter (V37). From S9: sell offline, reconnect, and see the sale on the web. A test APK can be built in Docker (`shopper-mobile/README.md`, "Test build for your own phone"). Before merging `drift_flutter` 0.3: update over an older version and check that saved data stays. From the 2026-12-31 review, on a cheap real phone: the largest system font in Bangla, TalkBack on a sale, the back button, camera and Bluetooth permission refused, and a weak network. Fix what breaks. |
