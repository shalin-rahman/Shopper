import 'package:dartz/dartz.dart' hide Order;
import 'package:drift/drift.dart' hide isNull;
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:shopper_mobile/data/repositories/cart_repository_impl.dart';
import 'package:shopper_mobile/core/error/failures.dart';
import 'package:shopper_mobile/data/sources/local/database/app_database.dart' hide CartItem;
import 'package:shopper_mobile/data/sources/local/pack_json.dart';
import 'package:shopper_mobile/data/sources/local/preferences/app_preferences.dart';
import 'package:shopper_mobile/domain/entities/cart.dart';
import 'package:shopper_mobile/domain/entities/product.dart' show ProductPack;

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
    test('two quick taps count twice', () async {
      await Future.wait([
        repository.addToCart(productId: 'prod-1', quantity: 1),
        repository.addToCart(productId: 'prod-1', quantity: 1),
      ]);
      final cart = (await repository.getCart()).getOrElse(() => throw AssertionError());
      expect(cart.items.single.quantity, 2);
    });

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

    test('a box and loose pieces are two lines, and a line changes from one to the other', () async {
      const box = ProductPack(id: 'k1', nameEn: 'box', factor: 24);
      const carton = ProductPack(id: 'k2', nameEn: 'carton', factor: 7, sellPrice: 100);
      await database.insertProduct(ProductsCompanion.insert(
        id: 'soap', nameEn: 'Soap', price: 6.1, stockQuantity: 100, unit: const Value('pcs'),
        packs: Value(packsToText(const [box, carton])),
        createdAt: DateTime.utc(2026, 12, 1), updatedAt: DateTime.utc(2026, 12, 1),
      ));
      Cart cart(Either<Failure, Cart> result) => result.getOrElse(() => fail('$result'));

      await repository.addToCart(productId: 'soap', quantity: 3);
      var now = cart(await repository.addToCart(productId: 'soap', quantity: 2, packId: 'k1'));
      expect(now.validate().errors.where((e) => e.contains('duplicate')), isEmpty);
      // The box has no price of its own: 24 x 6.10.
      expect([for (final i in now.items) (i.count, i.quantity, i.amount)], [(3, 3, 18.3), (2, 48, 292.8)]);
      expect(now.totalItems, 5);

      // Seven for 100: the piece price does not divide, the money does.
      now = cart(await repository.changePack(cartItemId: now.items.last.id, packId: 'k2'));
      expect((now.items.last.count, now.items.last.quantity, now.items.last.amount), (2, 14, 200));
      expect(now.items.last.unitPrice, 14.2857);

      // Back to pieces: they join the pieces already there.
      now = cart(await repository.changePack(cartItemId: now.items.last.id));
      expect((now.items.single.count, now.items.single.pack), (5, null));
      expect((await repository.addToCart(productId: 'soap', quantity: 1, packId: 'gone')).isLeft(), isTrue);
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

    test('lines and the bill are rounded as the shop has it', () async {
      SharedPreferences.setMockInitialValues({});
      final preferences = AppPreferences(await SharedPreferences.getInstance(), const FlutterSecureStorage());
      repository = CartRepositoryImpl(database, preferences);
      await database.insertProduct(ProductsCompanion.insert(
        id: 'prod-2', nameEn: 'Biscuit', price: 34.27, stockQuantity: 20,
        createdAt: DateTime.utc(2026, 12, 1), updatedAt: DateTime.utc(2026, 12, 1),
      ));
      Future<Cart> load() async => (await repository.getCart()).getOrElse(() => fail('cart'));
      await repository.addToCart(productId: 'prod-2', quantity: 1);
      expect(((await load()).total, (await load()).rounding), (34.27, 0));

      await preferences.setBillTotalDecimals(0);
      var cart = await load();
      expect((cart.subtotal, cart.total, cart.rounding), (34.27, 34, -0.27));

      // VAT is taken on the rounded line, and keeps its 2 decimals.
      await preferences.setSaleLineDecimals(0);
      await database.updateProduct((await database.getProductById('prod-2'))!
          .toCompanion(false)
          .copyWith(taxRate: const Value(7.5)));
      cart = await load();
      expect((cart.subtotal, cart.taxAmount, cart.total, cart.rounding), (34, 2.55, 37, 0.45));
    });

    test('with VAT inside the prices it is shown and not added', () async {
      SharedPreferences.setMockInitialValues({});
      final preferences = AppPreferences(await SharedPreferences.getInstance(), const FlutterSecureStorage());
      await preferences.setPricesIncludeVat(true);
      repository = CartRepositoryImpl(database, preferences);
      final cart = (await repository.addToCart(productId: 'prod-1', quantity: 2)).getOrElse(() => fail('cart'));
      expect((cart.subtotal, cart.taxAmount, cart.total), (180, 23.48, 180));
    });

    group('held sales', () {
      Future<Cart> load() async => (await repository.getCart()).getOrElse(() => fail('cart'));
      Stream<List<HeldSaleRow>> held({String user = ''}) =>
          database.watchHeld(tenant: '', branch: '', username: user);
      Future<String> hold([String? note]) async {
        expect((await repository.holdCart(note: note)).isRight(), isTrue);
        return (await held().first).firstWhere((h) => h.note == (note ?? '')).id;
      }

      test('a held cart leaves the cart empty, takes no stock and comes back whole', () async {
        await repository.addToCart(productId: 'prod-1', quantity: 3);
        final total = (await load()).total;
        final id = await hold('blue shirt');
        expect((await load()).items, isEmpty);
        final row = (await held().first).single;
        expect((row.note, row.total, row.items), ('blue shirt', total, 1));
        expect((await database.getProductById('prod-1'))!.stockQuantity, 20);

        // The app was closed in between: another repository on the same database.
        repository = CartRepositoryImpl(database);
        final back = (await repository.restoreHeld(id)).getOrElse(() => fail('restore'));
        expect((back.cart.items.single.quantity, back.cart.total), (3, total));
        expect((back.priceChanges.length, back.missing.length, back.heldCurrent), (0, 0, false));
        expect(await held().first, isEmpty);
        expect((await repository.restoreHeld(id)).isLeft(), isTrue);
      });

      test('an empty cart is not held', () async {
        expect((await repository.holdCart()).isLeft(), isTrue);
        expect(await held().first, isEmpty);
      });

      test('the open cart is held first, and a changed price is used and told', () async {
        await repository.addToCart(productId: 'prod-1', quantity: 1);
        final id = await hold('first');
        await repository.addToCart(productId: 'prod-1', quantity: 5);
        await database.updateProduct((await database.getProductById('prod-1'))!
            .toCompanion(false)
            .copyWith(sellPrice: const Value(95.0)));
        final back = (await repository.restoreHeld(id)).getOrElse(() => fail('restore'));
        expect((back.cart.items.single.quantity, back.cart.items.single.unitPrice), (1, 95));
        expect((back.priceChanges.single.from, back.priceChanges.single.to), (90, 95));
        expect(back.heldCurrent, isTrue);
        expect((await held().first).single.items, 1);
      });

      test('a product that is gone is left out; with nothing left the sale and the cart stay', () async {
        await database.insertProduct(ProductsCompanion.insert(
          id: 'prod-2', nameEn: 'Biscuit', price: 10, stockQuantity: 20,
          createdAt: DateTime.utc(2026, 12, 1), updatedAt: DateTime.utc(2026, 12, 1),
        ));
        await repository.addToCart(productId: 'prod-2', quantity: 1);
        final only = await hold('only');
        await repository.addToCart(productId: 'prod-2', quantity: 1);
        await repository.addToCart(productId: 'prod-1', quantity: 2);
        final both = await hold('both');
        await database.updateProduct((await database.getProductById('prod-2'))!
            .toCompanion(false)
            .copyWith(isActive: const Value(false)));

        final back = (await repository.restoreHeld(both)).getOrElse(() => fail('restore'));
        expect(back.missing.single.nameEn, 'Biscuit');
        expect(back.cart.items.single.productId, 'prod-1');
        expect((await repository.restoreHeld(only)).isLeft(), isTrue);
        expect((await held().first).single.id, only);
        expect((await load()).items.single.productId, 'prod-1');
      });

      test('what was typed at the checkout is held with the cart and ends with it', () async {
        await repository.addToCart(productId: 'prod-1', quantity: 1);
        Future<void> draft() => database.saveHeld(HeldSalesCompanion.insert(
            id: AppDatabase.currentCart, heldAt: DateTime(2027), draft: const Value('{"name":"Karim"}')));
        await draft();
        expect(await held().first, isEmpty);
        final id = await hold();
        expect(await database.heldById(AppDatabase.currentCart), isNull);
        await repository.restoreHeld(id);
        expect((await database.heldById(AppDatabase.currentCart))?.draft, contains('Karim'));
        await repository.clearCart();
        expect(await database.heldById(AppDatabase.currentCart), isNull);
      });

      test('another user does not see them, and logging out deletes them', () async {
        await repository.addToCart(productId: 'prod-1', quantity: 1);
        await hold();
        expect(await held(user: 'other').first, isEmpty);
        await database.clearTenantData();
        expect(await held().first, isEmpty);
      });
    });
  });
}
