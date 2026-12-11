# shopper_mobile

Flutter POS app for Shopper. It keeps products and sales in a local database (drift) and sends finished sales to the API with offline-punch.

## Commands
- `flutter pub get`
- `flutter test` and `flutter analyze` (pending re-verification after E1–E4 updates)
- `flutter run --dart-define=SHOPPER_API_URL=http://10.0.2.2:8000` (dev against local API with `ALLOW_TENANT_OVERRIDE=true`)
- `flutter run` (defaults to `https://{tenant}.shopper.com/api`)

## API configuration (E1–E3)
- `ApiConfig.baseFor(tenant)` resolves `SHOPPER_API_URL` (default `https://{tenant}.shopper.com/api`) and appends `/v1`.
- Requests include `X-Shopper-Tenant` and, after POS catalog sync returns `branch_id`, `X-Shopper-Branch`.
- Login posts `{username, password}` to `/v1/tenant/auth/login` after saving the shop code (tenant), decodes JWT claims (`uid`, `role`, `exp`), and clears expired/401 sessions without refresh.
- Product sync calls `GET /v1/tenant/pos/sync` and stores catalog items and `branch_id` locally.
