/// Money and quantities of a sale line, worked out in whole numbers: a double gets 1.005 wrong.
/// The value table that the API, the web and the till share is apps/api/tests/unit/line_money.json.
library;

import '../domain/entities/product.dart';

BigInt _scaled(double value, int factor) => BigInt.from((value * factor).round());

double _paisa(BigInt value, int divisor) =>
    ((value + BigInt.from(divisor ~/ 2)) ~/ BigInt.from(divisor)).toInt() / 100;

/// [count] (3 decimals) times [price] (4 decimals), rounded half up to paisa.
double lineMoney(double count, double price) => _paisa(_scaled(count, 1000) * _scaled(price, 10000), 100000);

/// The VAT on an amount that is already in whole paisa, rounded half up.
double vatOf(double amount, double ratePct) => _paisa(_scaled(amount, 100) * _scaled(ratePct, 10000), 1000000);

/// Takes the float noise off a sum of amounts.
double roundMoney(double value) => (value * 100).round() / 100;

/// Quantities have at most 3 decimals.
double roundQty(double value) => (value * 1000).round() / 1000;

/// `1.5`, and `2` instead of `2.000`.
String formatQty(double value) =>
    value.toStringAsFixed(3).replaceFirst(RegExp(r'\.?0+$'), '');

/// Null when the text is not a number of 0 or more. Bangla digits count.
double? parseNumber(String text) {
  final value = double.tryParse(
    text.trim().replaceAllMapped(RegExp('[০-৯]'), (m) => '${m[0]!.codeUnitAt(0) - 0x09E6}'),
  );
  return value != null && value.isFinite && value >= 0 ? value : null;
}

/// How much one gets for [money] with VAT, at 3 decimals. 0 when the price is 0.
double qtyForMoney(double money, double price, double vatRatePct) =>
    price <= 0 ? 0 : roundQty(money / (price * (1 + vatRatePct / 100)));

/// What the lines of a cart and of an order have in common.
mixin SaleLine {
  /// In the product's own unit, also when it was sold by pack.
  double get quantity;

  /// Of one unit. For a pack it is only the pack's price shared out; the money comes from [countPrice].
  double get unitPrice;

  /// With the price it is sold at, or null when the line is counted in units.
  ProductPack? get pack;

  /// Packs, or units.
  double get count => pack == null ? quantity : (quantity / pack!.factor).roundToDouble();

  double get countPrice => pack?.sellPrice ?? unitPrice;

  /// Before VAT and discount.
  double get amount => lineMoney(count, countPrice);

  /// As printed: `1.5`, or `2 box (48 pcs)`.
  String get quantityText => pack == null
      ? formatQty(quantity)
      : '${formatQty(count)} ${pack!.nameEn} (${formatQty(quantity)} ${pack!.unit ?? 'pcs'})';
}
