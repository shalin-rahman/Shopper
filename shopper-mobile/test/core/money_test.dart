import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:shopper_mobile/core/money.dart';

void main() {
  test('a line costs the same as in the API, by the shared value table', () {
    final rows = jsonDecode(File('../apps/api/tests/unit/line_money.json').readAsStringSync()) as List;
    expect(rows, isNotEmpty);
    for (final row in rows) {
      double of(String key) => double.parse(row[key] as String);
      final decimals = row['decimals'] as int? ?? 2;
      final amount = lineMoney(of('qty'), of('unit_price'), decimals);
      expect(amount.toStringAsFixed(decimals), row['amount'], reason: '$row');
      expect(vatOf(amount, of('vat_rate_pct')).toStringAsFixed(2), row['vat'], reason: '$row');
    }
  });

  test('VAT is worked out after the bill discount as in the API, by the shared cases', () {
    final cases = jsonDecode(File('../apps/api/tests/unit/discount_vat.json').readAsStringSync()) as List;
    expect(cases, isNotEmpty);
    for (final c in cases) {
      double of(Object? v) => double.parse(v as String);
      final rows = c['lines'] as List;
      final got = vatAfterDiscount([
        for (final l in rows)
          (value: lineMoney(of(l['qty']), of(l['unit_price'])), vatRatePct: of(l['vat_rate_pct'])),
      ], of(c['discount']));
      expect(
        [for (final g in got) (g.share.toStringAsFixed(2), g.vat.toStringAsFixed(2))],
        [for (final l in rows) (l['share'], l['vat'])],
        reason: '${c['name']}',
      );
    }
  });

  test('VAT inside a price is taken out half up, and a price for money is not raised again', () {
    expect(vatOf(115, 15, true), 15);
    expect(vatOf(100, 15, true), 13.04);
    expect(vatOf(0.1, 5, true), 0);
    expect(vatOf(100, 0, true), 0);
    expect(qtyForMoney(100, 50, 15, true), 2);
    expect(vatAfterDiscount([(value: 115.0, vatRatePct: 15.0)], 15, true).single, (share: 15.0, vat: 13.04));
  });

  test('an amount in a text has the digits and commas of the language', () {
    expect(wholeTaka(200000, 'en'), '৳200,000');
    expect(wholeTaka(200000, 'bn'), '৳২,০০,০০০');
    expect(wholeTaka(1500000, 'bn'), '৳১৫,০০,০০০');
  });

  test('a bill is rounded half up to the decimals of the shop, and tells by how much', () {
    expect(roundBill(34.27, 0), (total: 34, rounding: -0.27));
    expect(roundBill(34.27, 1), (total: 34.3, rounding: 0.03));
    expect(roundBill(34.27, 2), (total: 34.27, rounding: 0));
    expect(roundBill(34.5, 0), (total: 35, rounding: 0.5));
    expect(roundBill(0.4, 0), (total: 0, rounding: -0.4));
  });

  test('money to spend gives a quantity with 3 decimals, VAT included', () {
    expect(qtyForMoney(50, 89.5, 0), 0.559);
    expect(qtyForMoney(115, 100, 15), 1);
    expect(qtyForMoney(50, 0, 0), 0);
  });

  test('quantities are written without needless zeros and read in both scripts', () {
    expect([1.5, 2.0, 10.0, 0.125, 100.0].map(formatQty), ['1.5', '2', '10', '0.125', '100']);
    expect(['১.২৫', ' 3 ', '-1', 'x', ''].map(parseNumber), [1.25, 3, null, null, null]);
  });
}
