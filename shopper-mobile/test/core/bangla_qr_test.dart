import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';
import 'package:shopper_mobile/core/bangla_qr.dart';

void main() {
  final table = jsonDecode(File('../apps/api/tests/unit/bangla_qr.json').readAsStringSync()) as Map<String, dynamic>;
  final good = table['good'] as List;
  final bad = table['bad'] as List;

  test('the amount goes into the shop QR as in the API, by the shared value table', () {
    expect(good, isNotEmpty);
    for (final row in good) {
      expect(
        banglaQrWithAmount(row['text'] as String, double.parse(row['amount'] as String)),
        row['result'],
        reason: row['name'] as String,
      );
    }
  });

  test('another text gives no QR', () {
    expect(bad, isNotEmpty);
    for (final row in bad) {
      expect(banglaQrWithAmount(row['text'] as String, 10), isNull, reason: row['name'] as String);
    }
  });

  test('no QR for nothing', () {
    final text = good.first['text'] as String;
    for (final amount in [0.0, -5.0, 0.001, double.nan, double.infinity]) {
      expect(banglaQrWithAmount(text, amount), isNull);
    }
  });
}
