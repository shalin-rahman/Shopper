# VAT-inclusive pricing, then storefront orders (X5)

Owner decisions 2026-12-31. Order: part A, then part B. Status: A and B built.

## A. Per-shop "prices include VAT" (migration 080)
- `platform.tenant_settings.prices_include_vat` (default false, admin only). `tenant_data.invoices.prices_include_vat`
  records the mode a bill was made in; a till order carries its own mode, like its rounding.
- Convert once, when the bill is calculated; stored values stay "net + VAT", so returns, Mushak, ledger are unchanged.
  Per line: G = qty x price, g = discount share of the typed discount on G, r = rate.
  vat = round((G-g)*r/(100+r)); net_full = G - round(G*r/(100+r)); line_total = net_full + vat;
  discount_share = net_full - (G-g-vat). Invoice: subtotal = sum(net_full), discount = sum(discount_share),
  total = sum(G-g). unit_price stays as typed (the shelf price).
- Touch: services/invoice_lines.py, routers/invoices.py, routers/pos.py, prints (services/shop_print.py,
  web, till receipt: Mushak 6.3 unit price must be before VAT), web invoice form preview and settings (en+bn),
  till cart (shopper-mobile/lib/core/money.dart, cart, sync), shared case table for API/web/till.
- Purchases are not affected.

## B. Storefront orders (migration 081)
- A public order is a request: name, phone, no account; address for delivery. Rate limited, cap on open
  orders per phone, request_id idempotent. Ordering is a shop setting, default off.
- Any staff (cashier too) accepts or rejects. Accept makes a normal invoice; stock moves then, not before.
- Pickup or delivery, with delivery status. Delivery is its own invoice line, fee and VAT rate set per shop
  (rate default: the shop's standard rate). No new ledger posting. VAT treatment unconfirmed (V3).
- Pay on handover; after accept, staff may share the SSLCommerz checkout link.
