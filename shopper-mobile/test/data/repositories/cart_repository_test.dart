import 'package:drift/drift.dart' hide isNull;
import 'package:flutter_test/flutter_test.dart';
import 'package:shopper_mobile/data/repositories/cart_repository_impl.dart';
import 'package:shopper_mobile/data/sources/local/database/app_database.dart';

import '../../helpers/test_database.dart';

void main() {
  late AppDatabase database;
  late CartRepositoryImpl repository;

  setUp(() async {
    database = createTestDatabase();
    repository = CartRepositoryImpl(database);

    await database.insertProduct(
      ProductsCompanion.insert(
        id: 'prod-1',
        nameEn: 'Jasmine Tea',
        price: 100.0,
        sellPrice: const Value(90.0),
        taxRate: const Value(15.0),
        isTaxable: const Value(true),
        stockQuantity: 20,
        createdAt: DateTime.utc(2026, 12, 1),
        updatedAt: DateTime.utc(2026, 12, 1),
      ),
    );
  });

  tearDown(() async {
    await database.close();
  });

  group('CartRepositoryImpl', () {
    test('addToCart inserts and increments quantity cleanly with 2-decimal VAT', () async {
      final first = await repository.addToCart(productId: 'prod-1', quantity: 2);
      expect(first.isRight(), isTrue);
      final cart1 = first.getOrElse(() => throw AssertionError());
      expect(cart1.items.length, 1);
      expect(cart1.items.single.quantity, 2);
      expect(cart1.items.single.unitPrice, 90.0);
      expect(cart1.items.single.vatRatePct, 15.0);
      expect(cart1.items.single.vatAmount, 27.0);
      expect(cart1.subtotal, 180.0);
      expect(cart1.taxAmount, 27.0);
      expect(cart1.total, 207.0);

      final second = await repository.addToCart(productId: 'prod-1', quantity: 1);
      final cart2 = second.getOrElse(() => throw AssertionError());
      expect(cart2.items.length, 1);
      expect(cart2.items.single.quantity, 3);
      expect(cart2.subtotal, 270.0);
      expect(cart2.taxAmount, 40.5);

      final countRes = await repository.getCartItemCount();
      expect(countRes.getOrElse(() => -1), 3);
    });

    test('updateCartItem updates quantity and deletes item when quantity reaches 0', () async {
      final added = await repository.addToCart(productId: 'prod-1', quantity: 2);
      final itemId = added.getOrElse(() => throw AssertionError()).items.single.id;

      final updated = await repository.updateCartItem(cartItemId: itemId, quantity: 5);
      expect(updated.getOrElse(() => throw AssertionError()).items.single.quantity, 5);

      final removed = await repository.updateCartItem(cartItemId: itemId, quantity: 0);
      expect(removed.getOrElse(() => throw AssertionError()).items, isEmpty);
    });

    test('removeFromCart and clearCart empty persisted cart items', () async {
      final added = await repository.addToCart(productId: 'prod-1', quantity: 1);
      final itemId = added.getOrElse(() => throw AssertionError()).items.single.id;

      final removed = await repository.removeFromCart(itemId);
      expect(removed.getOrElse(() => throw AssertionError()).items, isEmpty);

      await repository.addToCart(productId: 'prod-1', quantity: 2);
      final cleared = await repository.clearCart();
      expect(cleared.getOrElse(() => throw AssertionError()).items, isEmpty);
    });
  });
}
