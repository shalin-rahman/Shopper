import 'package:flutter_test/flutter_test.dart';
import 'package:shopper_mobile/core/error/failures.dart';
import 'package:shopper_mobile/core/localized_text.dart';
import 'package:shopper_mobile/domain/entities/product.dart';
import 'package:shopper_mobile/l10n/app_localizations_bn.dart';
import 'package:shopper_mobile/l10n/app_localizations_en.dart';

void main() {
  final bn = AppLocalizationsBn();
  final en = AppLocalizationsEn();
  final latin = RegExp('[A-Za-z]{2,}');

  Product product(String? nameBn) => Product(
        id: 'p1',
        nameEn: 'Soap',
        nameBn: nameBn,
        price: 1,
        stockQuantity: 1,
        isActive: true,
        isTaxable: true,
        createdAt: DateTime(2026),
        updatedAt: DateTime(2026),
      );

  test('a product shows its Bangla name in Bangla, and the English one when it has none', () {
    expect(productName(bn, product('সাবান')), 'সাবান');
    expect(productName(en, product('সাবান')), 'Soap');
    expect(productName(bn, product(null)), 'Soap');
    expect(productName(bn, product(' ')), 'Soap');
  });

  test('common failures have no English in Bangla', () {
    for (final message in [
      kNoConnectionMessage,
      'Session expired',
      'Authentication failed',
      'Quantity must be greater than 0',
      'Offline punch failed',
      'Adjustment failed',
      'Failed to connect to printer',
      'Failed to print receipt',
      'Network error: SocketException: refused',
      'Failed to load cart: SqliteException(1)',
      'Checkout failed: Bad state',
      'Sync failed: FormatException',
      'Insufficient stock for product 7f3a',
      'Shop code is required',
      'Unknown or inactive tenant',
    ]) {
      expect(errorText(bn, message), isNot(matches(latin)), reason: message);
    }
  });

  test('exceptions are hidden and an unknown reason is kept', () {
    expect(errorText(en, 'Failed to load cart: SqliteException(1)'), en.errorGeneric);
    expect(errorText(en, 'Something new'), 'Something new');
    expect(errorText(bn, 'Something new'), contains('Something new'));
    expect(errorText(bn, 'Shop acme has sales or stock changes that are not synced. x'), bn.errorShopUnsynced('acme'));
  });
}
