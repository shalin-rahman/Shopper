# Read-only implementation and plan review report

Date: 2026-12-31  
Scope: Full repository review  
Status: Read-only; no files or implementation behavior changed

## Scope

This report reviews:

- The master plan and tracker
- Completed-session evidence
- Requirements and tasks
- API implementation
- Database migrations and RLS
- Angular web implementation
- Flutter mobile implementation
- Tests and validation evidence
- User-friendly UI
- General phone standards
- Accessibility
- Localization
- Offline/sync behavior
- Performance
- Lightweight-app concerns
- Operations and release readiness

## Executive summary

The project has substantial implementation and test coverage, but the current plan is not execution-ready:

- The master plan has no current `todo` row, despite instructions to select the first ready todo.
- The tracker, tasks, requirements status, and current working tree are stale or inconsistent.
- A current API working-tree implementation of storefront orders conflicts with the plan/spec saying X5 is not built.
- X7 real-phone verification remains open, and its current checklist is too narrow for general phone standards.
- Accessibility, responsive text scaling, 48 dp touch targets, system permission recovery, low-end devices, 2G, battery/network efficiency, and lightweight-app budgets are largely absent.
- The API has one high-risk schema-isolation defect and two medium-risk storefront-order concurrency/transaction findings.
- Web has good bundle size and 360 px/Bangla layout tests, but lacks mobile emulation, accessibility automation, and loading-vs-empty-state handling.
- Mobile has good test volume, but icon-only controls are poorly labeled, fixed-height navigation/text controls do not support large text, tab state is lost, and offline/sync status is too silent.

## Highest-priority findings

### 1. The master plan cannot currently select the next work

The plan says to take the first `todo` row whose `Needs` are done. The tracker currently has:

- Done rows
- Blocked rows
- Deferred rows
- No ready `todo` row

This makes the documented execution flow impossible.

Evidence:

- `docs/superpowers/plans/2026-11-13-master-plan.md`
- `.specify/specs/shopper-platform/tasks.md`

Needed correction:

- Rebuild the active queue with explicit status, owner, needs, and dependency rows.
- Include X7, X4, X1, X5, V3/V32, and V6 as explicit current work.
- Define which row is ready now and which is blocked.

### 2. The plan/tasks/requirements are stale or contradictory

Examples:

- REQ-BR-006 is checked complete in tasks, but X7 real-phone verification is open.
- Tasks latest-run counts are stale.
- Next migration is stale.
- Requirements status summary describes many features as partial/not implemented despite completed sessions.
- The requirements key decision says the owner key does not exist, while V7 built a signed APK.
- The master plan says X5 storefront orders “not built,” but the current working tree contains migration 081, API services/routes, integration tests, and unit tests.

Evidence:

- `.specify/specs/shopper-platform/tasks.md`
- `docs/ShopperRequirements.md`
- `docs/superpowers/plans/2026-11-13-master-plan.md`
- `database/migrations/081_storefront_orders.sql`

Needed correction:

- Synchronize requirements status, tasks, tracker, completed-session evidence, and current working tree.
- Do not mark REQ-BR-006 complete until X7 passes.
- Update X5 to reflect current implementation and perform a fresh review.

### 3. Schema isolation mode is currently unusable

The API advertises `tenant_isolation_mode` values `"rls"` and `"schema"`.

The schema branch sets `search_path`, but does not set `app.tenant_id`. Queries remain fully qualified to `tenant_data.*`. No per-tenant schema creation was found.

With schema mode:

- RLS sees no tenant ID.
- Tenant queries are denied.
- The API becomes unusable for tenant routes.

Evidence:

- `apps/api/core/tenant_context.py`
- `apps/api/core/config.py`

Needed correction:

- Reject `tenant_isolation_mode=schema` at startup until fully implemented, or implement schema creation/routing completely.
- Add integration tests proving supported isolation modes work or fail safely.

### 4. Public storefront order cap can be exceeded concurrently

The public order cap uses:

- A per-phone advisory lock
- A total shop open-order count
- A later insert

The shop-wide count is not protected by a shop-level lock.

Concurrent requests from different phones can all observe fewer than 100 open orders and insert simultaneously, exceeding the intended cap.

Evidence:

- `apps/api/services/storefront_orders.py`

Needed correction:

- Acquire a tenant-shop-level advisory lock or lock a tenant-settings/order-cap row before counting.
- Add a concurrency test with simultaneous distinct-phone requests.

### 5. Storefront-order acceptance may violate ledger-last ordering

Storefront acceptance calls `issue_draft(...)`, which posts ledger entries, and updates the storefront order afterward.

Project rules require ledger writes to be last in the transaction.

Evidence:

- `apps/api/routers/orders.py`
- `apps/api/services/storefront_orders.py`

Needed correction:

- Move storefront-order status/invoice update before `issue_draft`.
- Ensure ledger posting remains the final write.
- Add a focused ordering test/static assertion.

### 6. X5 plan/spec conflicts with current implementation

The master plan and spec say X5 storefront orders taking stock is “not built.”

The current working tree contains a working implementation, migration, services/routes, and tests.

This means:

- The plan cannot accurately track completion.
- A future worker may rebuild or skip existing work.
- Current code has not been reviewed against the full X5 acceptance criteria.

Needed correction:

- Update X5/spec status.
- Review current implementation against VAT-inclusive pricing, stock reservation/release, concurrency, callback, RLS, and ledger requirements.
- Mark X5 done only after findings are resolved.

### 7. X7 real-phone verification is too narrow

The current X7 checklist covers:

- Login/offline messages
- Picker Close
- Home numbers
- Overflow
- Discount/customer
- Shifts/printer
- Variants/corrections
- Offline sale/reconnect

It does not cover general phone standards:

- TalkBack/VoiceOver labels
- 48 dp touch targets
- 200–300% text scaling
- Contrast
- Landscape/tablet
- Keyboard/safe areas
- Display cutouts
- System back/deep links
- Permission denial/recovery
- Low-end devices
- 2G/unstable network
- Battery/network efficiency
- Server-refused sale recovery
- Unsynced-sale loss prevention
- App update/data migration
- Large catalog performance
- Bangla large-text layout

Needed correction:

- Expand X7 into a full phone standards matrix.
- Require real-device evidence, not emulator-only evidence.

### 8. Mobile accessibility is incomplete

Icon-only controls are frequently unlabeled:

- Back button
- Close button
- +/- stock controls
- Quantity +/- controls
- Search/clear/pagination controls
- Several custom icon controls

There is almost no `Semantics`, `MergeSemantics`, or `ExcludeSemantics` usage.

Evidence:

- `shopper-mobile/lib/widgets/common.dart`
- `shopper-mobile/lib/screens/inventory_screen.dart`
- `shopper-mobile/lib/widgets/data_display.dart`
- `shopper-mobile/lib/screens/cart_screen.dart`

Needed correction:

- Add localized tooltip/semantic labels to every icon-only control.
- Add semantic traversal tests for all major screens.
- Verify critical actions are understandable with TalkBack.

### 9. Mobile large-text/responsive layouts are not supported

Fixed-height app bars and bottom navigation do not adapt to large text.

The app has no meaningful handling of:

- `TextScaler`
- 200–300% text
- Dynamic app-bar height
- Dynamic bottom-nav height
- Landscape
- Tablet width
- Keyboard inset
- Display cutouts
- System edge-to-edge behavior

Evidence:

- `shopper-mobile/lib/widgets/common.dart`
- `shopper-mobile/lib/navigation/app_router.dart`

Needed correction:

- Use dynamic app-bar/navigation height.
- Support 2-line titles and ellipsis.
- Test 200–300% text, 360×640, landscape 640×360, tablet, keyboard-open, and Bangla.

### 10. Mobile tab navigation loses user state

Switching tabs destroys the previous screen element and recreates it when revisited.

This loses:

- Product search text
- Report filters
- Scroll position
- Cart transient input
- Settings state
- Other screen-local state

Evidence:

- `shopper-mobile/lib/navigation/app_router.dart`

Needed correction:

- Use lazy tab caching or `IndexedStack`/`Offstage`.
- Preserve search/filter/scroll state explicitly.
- Test tab round-trips.

### 11. Mobile offline/sync status is too silent

The app:

- Shows an offline-only banner only for expired-token offline-only state.
- Does not show ordinary network loss.
- Does not show pending unsynced count.
- Does not show last successful sync.
- Silently ignores automatic sync failures.
- Silently returns when automatic sync finds zero sales.

Evidence:

- `shopper-mobile/lib/main.dart`
- `shopper-mobile/lib/core/bloc/orders/orders_bloc.dart`
- `shopper-mobile/lib/navigation/app_router.dart`

Needed correction:

- Add persistent:
  - Offline indicator
  - Pending unsynced count
  - Last successful sync
  - Sync error/retry state
  - Refused-sale status
- Debounce/coalesce automatic sync.
- Prevent duplicate queued sync.
- Show explicit retry/error for automatic sync failure.

### 12. Web is good on bundle size, but phone/accessibility testing is incomplete

The current Angular production build succeeded:

- Initial bundle: 478.49 KB raw
- 128.71 KB transfer
- Good lightweight result

However:

- 360 px tests use desktop Chromium with a narrow viewport.
- No real mobile UA/touch/emulation profile.
- No automated accessibility checks.
- Main navigation has no accessible label.
- Shared grid loading is shown as “Nothing to show yet.”
- Shared grid table lacks caption and column scope.
- Unit test script can enter watch mode.

Evidence:

- `apps/shopper-web/playwright.config.ts`
- `apps/shopper-web/e2e/layout.spec.ts`
- `apps/shopper-web/src/app/shared/components/shopper-data-grid.component.ts`
- `apps/shopper-web/src/app/app.component.html`
- `apps/shopper-web/package.json`

Needed correction:

- Add mobile Playwright project with touch/mobile UA.
- Add axe-core or equivalent accessibility automation.
- Add keyboard-only flow tests.
- Add loading input to the shared grid.
- Add navigation aria-label.
- Make `npm test` CI-safe.

## Additional plan gaps

### Requirements/NFR gaps

The plan/tasks omit or under-cover:

- REQ-NFR-003 localization/data quality
- REQ-NFR-004 operational quality
- Accessibility
- General phone UX standards
- Lightweight app definition
- Low-end device targets
- 2G/offline-first behavior
- Battery/network efficiency
- Large-text behavior
- System permission recovery
- App update/data migration
- Screen-reader support
- Contrast
- Touch target standards
- Reduced motion
- Dark mode/system theme
- OS-level share/payment/scan integrations

### Operational/release gaps

No explicit session covers:

- Go/no-go release candidate
- Canary/staged rollout
- Rollback/hotfix procedure
- Post-deploy smoke
- Monitoring/SLO alerting
- Incident runbook
- Database outage
- Redis outage
- Gateway outage
- Webhook backlog
- Certificate expiry
- Migration failure recovery
- Real S3 backup/restore
- Real wildcard DNS/TLS
- Real Render headers
- Real gateway callbacks
- Old API/till compatibility
- CI first GitHub runs
- Secrets-key activation
- Existing-secret encryption

### Testing gaps

Missing or open:

- X7 real phone/emulator
- Real printer
- Real camera/scan
- Real gateway callback
- Real wildcard DNS/TLS
- Real S3 backup
- Real Render headers
- CI first GitHub runs
- Low-end Android
- 2G/unstable network
- Concurrent public-order cap
- Schema-isolation mode
- Cross-tenant storefront-order RLS
- Ledger-last storefront acceptance
- Old mobile waiting rows without request ID
- Drift upgrade/data preservation
- Concurrent full sync
- Server-refused sale recovery
- Large catalog on low-end phone
- Web mobile touch behavior
- Web accessibility automation
- Mobile semantic traversal
- Mobile text scaling
- Mobile landscape/tablet/keyboard

## General phone standards checklist needed in the plan

### Core UX

- 48 dp minimum touch targets
- 8 dp spacing grid
- Clear primary action
- One-thumb reachability
- Bottom navigation for top-level destinations
- System back behavior
- Deep-link behavior
- Predictable navigation
- Clear loading/empty/error states
- Confirmation for destructive actions
- Undo where practical
- No silent failure

### Accessibility

- TalkBack/VoiceOver labels
- Semantic heading/order
- Contrast 4.5:1 normal text
- 3:1 UI/component contrast
- 200–300% text scaling
- No clipped/overlapping text
- Screen-reader traversal
- Large text/bold text
- Reduced motion
- Haptic feedback only when useful
- Keyboard and external input support

### Layout/device

- 360 px minimum width
- Small-height devices
- Landscape
- Tablet
- Foldables
- Safe areas
- Edge-to-edge
- Display cutouts
- Keyboard-open layout
- System font scaling
- RTL readiness
- Bangla large-text layout

### Permissions

- Rationale before permission
- Denial recovery
- “Open settings” recovery
- Camera denial
- Bluetooth denial
- Notification denial
- Location denial if used
- No repeated permission prompts

### Offline/sync

- General offline banner
- Pending unsynced count
- Last successful sync
- Sync error/retry
- Server-refused sale recovery
- Unsynced-sale loss warning
- Conflict resolution
- Idempotency
- Coalesced sync
- Background sync behavior
- Battery/network efficiency
- 2G/unstable network behavior

### Lightweight app

The plan needs a concrete definition of “lightweight.”

If it means low-end Android/PWA:

- Target devices and RAM
- Minimum Android version
- APK/AAB budget
- Initial startup budget
- Scan latency
- Frame-rate target
- Memory budget
- Storage budget
- Offline database size
- Network-data budget
- 2G startup/sync target
- Battery-use target
- Large-catalog behavior
- Reduced feature set
- Update mechanism
- App-size test
- Low-end-device test

If it means something else, the plan should explicitly rename/remove it.

## Recommended priority order

1. Rebuild the active plan queue.
2. Synchronize tasks, requirements, tracker, and current working tree.
3. Reject unsupported schema isolation or implement it.
4. Fix storefront-order shop-level concurrency lock.
5. Fix storefront acceptance ledger-last ordering.
6. Update/review X5 against current implementation.
7. Make X7 real-device verification the next executable gate.
8. Expand X7 to full phone standards.
9. Add mobile accessibility and text-scaling work.
10. Add mobile offline/sync status and refusal/retry UX.
11. Add mobile tab-state preservation.
12. Add web mobile-touch and accessibility automation.
13. Add operational/release/rollback/monitoring session.
14. Define lightweight-app scope/budgets.
15. Add NFR-003/NFR-004 acceptance and verification.
16. Add old-till/API compatibility and migration-rehearse gates.
17. Add real provider/live host/live S3/CI verification gates.

## Completion note

The report is complete for the requested full-repository scope.

No implementation files were changed.
