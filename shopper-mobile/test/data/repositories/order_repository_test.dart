import 'package:dartz/dartz.dart' hide Order;
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shopper_mobile/data/repositories/order_repository_impl.dart';
import 'package:shopper_mobile/data/sources/local/database/app_database.dart';
import 'package:shopper_mobile/domain/entities/cart.dart' as cart_entity;
import 'package:shopper_mobile/domain/entities/order.dart' as order_entity;
import 'package:shopper_mobile/domain/entities/product.dart' as product_entity;

import '../../helpers/test_database.dart';
import '../../helpers/mocks.dart';

void main() {
  late AppDatabase database;
  late MockApiClient mockApiClient;
  late OrderRepositoryImpl repository;

  setUp(() {
    database = createTestDatabase();
    mockApiClient = MockApiClient();
    repository = OrderRepositoryImpl(database, mockApiClient);
  });

  tearDown(() async {
    await database.close();
  });

  group('OrderRepositoryImpl Local Operations', () {
    test('createOrder inserts order and items into database', () async {
      final cartItem = cart_entity.CartItem(
        id: 'ci1',
        product: product_entity.Product(
          id: 'p1',
          nameEn: 'Sample Item',
          price: 100.0,
          stockQuantity: 10,
          isActive: true,
          isTaxable: false,
          createdAt: DateTime.now(),
          updatedAt: DateTime.now(),
        ),
        quantity: 2,
        unitPrice: 100.0,
        addedAt: DateTime.now(),
      );

      final cart = cart_entity.Cart(id: 'c1', items: [cartItem], createdAt: DateTime.now(), updatedAt: DateTime.now());

      final result = await repository.createOrder(
        cart: cart,
        paymentMethod: 'Cash',
        amountPaid: 200.0,
      );

      result.fold(
        (failure) => fail('Should not fail: $failure'),
        (order) async {
          expect(order.total, 200.0);
          expect(order.status, order_entity.OrderStatus.completed);

          // Verify DB
          final dbOrders = await database.select(database.orders).get();
          expect(dbOrders.length, 1);
          expect(dbOrders.first.total, 200.0);

          final dbOrderItems = await database.select(database.orderItems).get();
          expect(dbOrderItems.length, 1);
          expect(dbOrderItems.first.productId, 'p1');
        },
      );
    });
  });

  group('OrderRepositoryImpl.syncOrders', () {
    test('sends money as 2-decimal strings', () async {
      // 3 x 0.1 is 0.30000000000000004 as a double; the server rejects more than 2 decimals.
      final cartItem = cart_entity.CartItem(
        id: 'ci1',
        product: product_entity.Product(
          id: 'p1',
          nameEn: 'Sample Item',
          price: 0.1,
          stockQuantity: 10,
          isActive: true,
          isTaxable: false,
          createdAt: DateTime.now(),
          updatedAt: DateTime.now(),
        ),
        quantity: 3,
        unitPrice: 0.1,
        addedAt: DateTime.now(),
      );
      final cart = cart_entity.Cart(id: 'c1', items: [cartItem], createdAt: DateTime.now(), updatedAt: DateTime.now());
      await repository.createOrder(cart: cart, paymentMethod: 'Cash', amountPaid: 0.3);

      when(() => mockApiClient.offlinePunchOrders(any()))
          .thenAnswer((_) async => const Right({'synced_local_ids': <String>[]}));

      await repository.syncOrders();

      final payload = verify(() => mockApiClient.offlinePunchOrders(captureAny())).captured.single
          as List<Map<String, dynamic>>;
      final order = payload.single;
      expect(order['total'], '0.30');
      expect(order['subtotal'], '0.30');
      expect(order['discount'], '0.00');
      expect(order['taxAmount'], '0.00');
      expect(order['amount_paid'], '0.30');
      final item = (order['items'] as List).single as Map<String, dynamic>;
      expect(item['unitPrice'], '0.10');
      // A null line discount stays null; the server ignores the field.
      expect(item['discount'], isNull);
      expect(item['taxAmount'], '0.00');
      expect(item['vatAmount'], '0.00');
    });

    test('getOrders and getLocalOrders return persisted orders with items', () async {
      final cartItem = cart_entity.CartItem(
        id: 'ci1',
        product: product_entity.Product(
          id: 'p1',
          nameEn: 'Green Tea',
          price: 120.0,
          stockQuantity: 10,
          isActive: true,
          isTaxable: false,
          createdAt: DateTime.now(),
          updatedAt: DateTime.now(),
        ),
        quantity: 2,
        unitPrice: 120.0,
        addedAt: DateTime.now(),
      );
      final cart = cart_entity.Cart(id: 'c1', items: [cartItem], createdAt: DateTime.now(), updatedAt: DateTime.now());
      await repository.createOrder(cart: cart, paymentMethod: 'cash', amountPaid: 240.0);

      final ordersRes = await repository.getOrders();
      expect(ordersRes.isRight(), isTrue);
      final orders = ordersRes.getOrElse(() => throw AssertionError());
      expect(orders.length, 1);
      expect(orders.single.total, 240.0);
      expect(orders.single.items.length, 1);
      expect(orders.single.items.single.productId, 'p1');

      final localRes = await repository.getLocalOrders();
      expect(localRes.isRight(), isTrue);
      expect(localRes.getOrElse(() => throw AssertionError()).length, 1);
    });

    test('getOrders filters, then pages newest first', () async {
      for (var i = 0; i < 5; i++) {
        await database.insertOrder(OrdersCompanion.insert(
          id: 'o$i',
          orderNumber: 'N$i',
          subtotal: 10.0 * i,
          total: 10.0 * i,
          status: i == 2 ? 'cancelled' : 'completed',
          paymentStatus: 'paid',
          createdAt: DateTime.utc(2026, 12, 1 + i),
          updatedAt: DateTime.utc(2026, 12, 1 + i),
        ));
      }

      final res = await repository.getOrders(
        status: order_entity.OrderStatus.completed,
        offset: 1,
        limit: 2,
      );
      final orders = res.getOrElse(() => throw AssertionError());
      // Completed, newest first: o4, o3, o1, o0. Skip one, take two.
      expect(orders.map((o) => o.id), ['o3', 'o1']);

      final empty = await repository.getOrders(offset: 10);
      expect(empty.getOrElse(() => throw AssertionError()), isEmpty);
    });
  });
}
