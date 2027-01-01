import 'package:flutter_test/flutter_test.dart';
import 'package:shopper_mobile/domain/entities/cart.dart';
import 'package:shopper_mobile/domain/entities/product.dart';

void main() {
  test('goods the books show as sold out or below zero can still be sold', () {
    final now = DateTime(2026);
    for (final stock in [0.0, -3.0]) {
      final line = CartItem(
        id: 'i',
        product: Product(
          id: 'p1', nameEn: 'Soap', price: 10, stockQuantity: stock, minStockLevel: 5, isActive: true,
          isTaxable: false, createdAt: now, updatedAt: now,
        ),
        quantity: 1,
        unitPrice: 10,
        addedAt: now,
      );
      expect(line.validate().isValid, isTrue, reason: '$stock: ${line.validate().errors}');
    }
  });
}
