# Decisions

Session files already state the rules that come from these. Search by ID; read all only when planning.

The user confirmed D2, D3, D4 and D6 on 2026-11-13. D1 and D5 are defaults. If the user changes one, edit the sessions listed next to it before running them.

| ID | Decision | Sessions |
|---|---|---|
| D1 | The Admin link leaves the staff nav. The platform admin opens `/admin/tenants` directly with the platform API key. | B2 |
| D2 | Account transfers and supplier payments need accountant, manager or admin. Expenses stay open to all staff. Staff create stays admin only. | A3 |
| D3 | `module_access` hides web nav links and routes, and (user, 2026-12-31, X3) the API refuses changes to a module that is off. Reads stay open, since other pages use them. With `pos` off the till gets no product download, but sales already made are still accepted. A missing key means the module is on. | B2 |
| D4 | Theme: the user's own saved choice wins. The tenant theme applies only when the user has not picked one. | B1 |
| D5 | (user, 2026-12-31) FIFO cost layers stay shop-wide; no per-branch costing (X2 closed). The QR link expiry stays an app setting (closed, no work). | none |
| D6 | Mobile login takes a shop code (tenant subdomain), username and password. | E1, E2 |
| D7 | (user, 2026-12-23) A cashier sells, takes payments, collects dues and takes returns with refunds. Price, stock and product changes, deletes and cancelling an issued invoice need a manager. Buying price is hidden from cashiers. | S5, S6, S7 |
| D8 | (user, 2026-12-23) Staff always picks the invoice when collecting a due. No automatic "oldest first". | S3, S4 |
| D9 | (user, 2026-12-23) Old sales and purchases are not posted one by one. One opening entry per shop sets stock, dues and payables; the owner enters cash and bank. | T3 |
| D10 | (user, 2026-12-23) Decimal quantities for weighed and measured units, and buying by box with selling by piece. | U1, U2, U3 |
| D11 | (user, 2026-12-23) Excel import of products with opening stock, customers and suppliers with old dues, before the pilot. | U11 |
| D12 | (user, 2026-12-23) The Android app is given to shops as an APK file signed with the user's own key. Google Play may come later with the same key. | V7 |
| D13 | (user, 2026-12-23) The change log records the staff member, and the owner gets a screen for it before the pilot. | S5, U12 |
| D14 | (user, 2026-12-23) Goods received without a purchase order: the form asks how they were paid (cash, bank, mobile wallet, supplier credit, owner's money). Default: owner's money. | T2 |
| D15 | (user, 2026-12-24) The pilot waits for everything: all sessions, the leftover details (R1 to R8) and the VAT consultant's answers (V3). Accounting (T) comes before the shop features (U). Changed by D37. | order, V6 |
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
| D33 | (user, 2026-12-25) Rounding is a setting of each shop: the number of decimals (0, 1 or 2, always half up), separately for sale lines, purchase lines and the bill total. All three start at 2, so nothing changes until a shop chooses. The difference on a bill is shown on the receipt and is part of sales income in the books, with no account of its own; VAT always keeps 2 decimals; a return worth more than what is left on a rounded bill takes the rounding back at once (user, 2026-12-25). D32 is the default for purchase lines. | U18, U19 |
| D34 | (user, 2026-12-26) Two pairs of sessions change the same files and are done as one: R1 with R2, placed before U4, and U15 with V17, placed after V8. Each pair is one sitting with one migration, one full test run and one OpenAPI export. Both IDs stay, and both rows are set to `done` together. No other sessions are merged. | R1, R2, U15, V17 |
| D35 | (user, 2026-12-26) Public sign-up gets a limit per address and reserved names, and a server setting that makes a new shop wait for the platform owner's approval, off by default. No captcha service. | V19 |
| D36 | (user, 2026-12-26) Shops' payment gateway passwords and keys are saved encrypted with a new server key. A lost key means shops enter them again. | V21 |
| D37 | (user, 2026-12-28) The pilot starts with one shop that is not registered for VAT, without V3, on the onrender.com address under the code `shopper-ksuo`. V3 comes before any VAT-registered shop, X4 before the second shop. Changes D15. | V6, V3, X4 |
| D38 | (user, 2026-12-28) Shop setting "VAT registered": off for new shops, on for shops that already have a BIN. Off: input VAT is part of the goods' cost. On: it is posted to `1300`. | V2 |
| D39 | (user, 2026-12-28) Kept as built: only managers and admins set a supplier's opening due (D31); costs have a minus sign in the profit and loss. A shop setting chooses whether sales reports show sales before returns (default) or after. | U14 |
| D40 | (user, 2026-12-28) Staff still give the unit cost of paid goods. A shop may set a default profit, percent or amount (none at first); purchase and stock receiving then suggest the sale price from the cost, and it can be changed. | V2 |
| D41 | (user, 2026-12-28) An edited invoice keeps getting a new number, and a corrected purchase stays a return plus a new order. The old and new invoice show and link each other. | U14 |
| D42 | (user, 2026-12-28) The two ages for "old prices" on the till (1 and 24 hours) are settings of each shop. | V10 |
| D43 | (user, 2026-12-28) Staff may change a line's price while selling, on the web and the till, to any price, for bargaining. No limit; the bill discount limit stays. | V10 |
| D44 | (user, 2026-12-29) VAT is worked out after the bill discount, not before it. | V30 |
| D45 | (user, 2026-12-29) Which Mushak forms a shop uses is a setting of the shop, among those Shopper can make. | V31 |
| D46 | (user, 2026-12-29) Which address Mushak 6.3 shows when a branch sells is a setting of the shop. | V31 |
| D47 | (user, 2026-12-29) A till receipt may stand as Mushak 6.3 only for a VAT-registered shop and only with every particular. Such a shop has a setting: receipt as 6.3 (default), or 6.3 on A4 only. | V29, V31 |
| D48 | (user, 2026-12-29) A VAT-registered shop owes VAT when it takes an advance for named goods; the later invoice charges the rest. Built after the consultant answers on money with no sale named. | V32 |
| D49 | (user, 2026-12-30) The API's own access log is off: it printed checkout link signatures. The gateways log requests. | V20 |
| D50 | (user, 2026-12-30) To meet the load target, V26 may change `routers/auth.py` (the platform owner's password is checked only for the owner's name, so a sign-in costs one bcrypt check) and `routers/pos.py` (a till sync works out dues only for the changed customers). | V26 |
| D51 | (user, 2026-12-31) Whether sale prices include VAT is a setting of the shop, off by default. Built (migration 080); the consultant still has to confirm the method (V3). | none |
| D52 | (user, 2026-12-31, X5) Storefront orders: a request by name and phone, no account; any staff accepts, and stock moves only then; pickup or delivery, the delivery fee its own invoice line with a fee and VAT rate set by the shop; pay on handover, or an online link after accepting. Built (migration 081). | X5 |
| D53 | (user, 2026-12-31) V32 is built without waiting for V3: VAT only on an advance for named goods, taken on a draft sale that then cannot be cancelled while it holds money; money with no sale named gets none. | V32 |
| D54 | (user, 2026-12-31 review, answered 2027-01-01) When a record is edited, the reversal of the old journal is dated as the old entry, so a period's figures stay right even if that period already passed. The edit must show in the audit log (who, when, old and new values, reason). | V48 |
| D55 | (user, 2027-01-02, feature review) Build, smaller ones first: the shop admin downloads the shop's own data; due reminders by WhatsApp or SMS link, sent by hand; warranty on the receipt; holding a sale on the till; then quotations, IMEI and serial numbers, Mushak 6.6 and a Bangla QR with the bill amount. | V53 to V60 |
| D56 | (agent, 2027-01-02, from D55) The Bangla QR is made from the shop's own merchant QR text with the amount added. Staff confirm the payment by hand, as for other bank and wallet payments; no gateway contract is needed. | V57 |
