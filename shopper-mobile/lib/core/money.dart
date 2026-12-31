/// Money and quantities of a sale line, worked out in whole numbers: a double gets 1.005 wrong.
/// The value table that the API, the web and the till share is apps/api/tests/unit/line_money.json.
library;

import 'dart:math';

import 'package:intl/intl.dart';

import '../domain/entities/product.dart';

BigInt _scaled(double value, int factor) => BigInt.from((value * factor).round());

/// [value] has [scale] decimals; the answer has [decimals], rounded half up once.
double _halfUp(BigInt value, int scale, int decimals) {
  final divisor = BigInt.from(10).pow(scale - decimals);
  return ((value + divisor ~/ BigInt.two) ~/ divisor).toInt() / pow(10, decimals);
}

/// [count] (3 decimals) times [price] (4 decimals), rounded half up to the shop's [decimals] for a line.
double lineMoney(double count, double price, [int decimals = 2]) =>
    _halfUp(_scaled(count, 1000) * _scaled(price, 10000), 7, decimals);

/// The VAT on an amount that is already in whole paisa, rounded half up to paisa. With [inclusive] the
/// amount has the VAT inside it: the part of the amount that is VAT.
double vatOf(double amount, double ratePct, [bool inclusive = false]) {
  final rate = _scaled(ratePct, 10000);
  final product = _scaled(amount, 100) * rate;
  if (!inclusive) return _halfUp(product, 8, 2);
  final whole = BigInt.from(1000000) + rate;
  return ((BigInt.two * product + whole) ~/ (BigInt.two * whole)).toInt() / 100;
}

/// The bill discount shared over the lines by value, then each line's VAT on what is left (D44), as the
/// API's `share_discount` does; the cases are in apps/api/tests/unit/discount_vat.json.
List<({double share, double vat})> vatAfterDiscount(
    List<({double value, double vatRatePct})> lines, double discount, [bool inclusive = false]) {
  final values = [for (final l in lines) _scaled(l.value, 100).toInt()];
  final total = values.fold(0, (a, b) => a + b);
  final off = _scaled(discount, 100).toInt();
  final shared = off != 0 && total != 0;
  final shares = [
    for (final v in values)
      shared ? ((BigInt.two * BigInt.from(off) * BigInt.from(v) + BigInt.from(total)) ~/ BigInt.from(2 * total)).toInt() : 0,
  ];
  if (shared) {
    var left = off - shares.fold<int>(0, (a, b) => a + b);
    // What rounding leaves over goes to the largest line first, the earlier of two equal ones.
    final order = List.generate(values.length, (i) => i)
      ..sort((a, b) => values[a] == values[b] ? a.compareTo(b) : values[b].compareTo(values[a]));
    for (final i in order) {
      final int step = max(-shares[i], min(left, values[i] - shares[i]));
      shares[i] += step;
      left -= step;
    }
  }
  return [
    for (var i = 0; i < lines.length; i++)
      (share: shares[i] / 100, vat: vatOf((values[i] - shares[i]) / 100, lines[i].vatRatePct, inclusive)),
  ];
}

/// What is paid for a bill of [exact], and what the rounding added to it (less than 0 when it took off).
({double total, double rounding}) roundBill(double exact, int decimals) {
  final paisa = _scaled(exact, 100);
  final total = _halfUp(paisa, 2, decimals);
  return (total: total, rounding: (_scaled(total, 100) - paisa).toInt() / 100);
}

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

/// How much one gets for [money] with VAT, at 3 decimals. 0 when the price is 0. With [inclusive] the
/// price has the VAT in it already.
double qtyForMoney(double money, double price, double vatRatePct, [bool inclusive = false]) =>
    price <= 0 ? 0 : roundQty(money / (price * (inclusive ? 1 : 1 + vatRatePct / 100)));

/// ৳200,000 in English, ৳২,০০,০০০ in Bangla.
String wholeTaka(double amount, String language) => '৳${NumberFormat.decimalPattern(language).format(amount.round())}';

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

  /// The shop's setting when the line was made.
  int get lineDecimals;

  /// Before discount, and before VAT unless the shop's prices include it.
  double get amount => lineMoney(count, countPrice, lineDecimals);
}
