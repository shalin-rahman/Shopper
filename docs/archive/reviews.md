# Review reports and where each item went

Status on 2026-12-31. A new review gets a row here, and its accepted items become plan sessions, open items in `tasks.md` or "Blocked and deferred" entries.

| Review | Status |
|---|---|
| 2026-12-31 usability check (less typing, fewer taps; in chat, from reading the code) | Planned: V37 (mobile), V38 (web), V39 (form spacing, asked by the owner); due collection against the total is X8 |
| [2026-12-31 read-only review](2026-12-31-read-only-review-report.md) | Judged; accepted items planned (below) |
| [2026-12-11 review findings](2026-12-11-review-findings.md) | Key items fixed; nothing new to plan |
| [2026-10-23 remediation plan](2026-10-23-review-remediation.md) | Key items in place; mobile logout clearing the shop and branch not verified |
| [Architecture and security review](ARCHITECTURE_AND_SECURITY_REVIEW.md) | Superseded; nothing new to plan |
| [Comprehensive review](COMPREHENSIVE_ARCHITECTURE_SECURITY_REVIEW.md) | Superseded; only the Rocket, bKash and Nagad gateways stay open (X1) |

The four older reviews were checked by searching the code for their key items, not by running tests.

## 2026-12-31 review, item by item

| Item | Status |
|---|---|
| No `todo` row in the tracker | Done: V33 to V36 added |
| Stale or contradictory docs | Done: V34 |
| Schema isolation mode cannot be used | Planned: V33 |
| Public order limit under concurrent orders | Planned: V33 |
| Web order acceptance writes after the ledger | No change: the order row is locked first, so the later update takes no new lock |
| Storefront orders (X5) not built | Out of date: built 2026-12-31 (D52, migration 081), not released |
| Device checks too narrow | Done: X7 extended (large Bangla text, TalkBack, back button, refused permissions, weak network) |
| Mobile button labels | Planned: V35 |
| Large text and small screens on mobile | Waits: X7 |
| Mobile tabs lose their state | Planned: V35 |
| Offline and waiting sales not shown | Planned: V35 |
| Web lists say "empty" while loading | Planned: V36 |
| Automated accessibility and mobile emulation checks, nav label, table captions, `npm test` | Skipped |
| App size budgets, general NFR, operations and release lists | Skipped |
| Other testing gaps | Mostly covered by X1, X4 and X7 |
