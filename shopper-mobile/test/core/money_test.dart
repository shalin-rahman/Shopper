import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:shopper_mobile/core/money.dart';

void main() {
  test('a line costs the same as in the API, by the shared value table', () {
    final rows = jsonDecode(File('../apps/api/tests/unit/line_money.json').readAsStringSync()) as List;
    expect(rows, isNotEmpty);
    for (final row in rows) {
      // The till rounds to whole paisa only, until it knows the shop's rounding (U19).
      if (row['decimals'] != null) continue;
      double of(String key) => double.parse(row[key] as String);
      final amount = lineMoney(of('qty'), of('unit_price'));
      expect(amount.toStringAsFixed(2), row['amount'], reason: '$row');
      expect(vatOf(amount, of('vat_rate_pct')).toStringAsFixed(2), row['vat'], reason: '$row');
    }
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
