import 'package:dartz/dartz.dart' hide Order;
import 'package:drift/drift.dart' show Value;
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
          expect(order.amountPaid, 200.0);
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

      when(() => mockApiClient.offlinePunchOrders(any(), keepSession: any(named: 'keepSession')))
          .thenAnswer((_) async => const Right({'synced_local_ids': <String>[]}));

      await repository.syncOrders();

      final payload = verify(() => mockApiClient.offlinePunchOrders(captureAny(), keepSession: any(named: 'keepSession'))).captured.single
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

    test('a sale keeps the warranty its product had, and sends it', () async {
      final now = DateTime(2027);
      Future<void> saved(int? months) => database.insertProduct(ProductsCompanion.insert(
          id: 'p1', nameEn: 'Fan', price: 900, stockQuantity: 10, warrantyMonths: Value(months),
          createdAt: now, updatedAt: now));
      cart_entity.Cart fans() => cart_entity.Cart(id: 'c1', createdAt: now, updatedAt: now, items: [
            cart_entity.CartItem(
              id: 'ci1', quantity: 1, unitPrice: 900, addedAt: now,
              product: product_entity.Product(
                  id: 'p1', nameEn: 'Fan', price: 900, stockQuantity: 10, isActive: true, isTaxable: false,
                  createdAt: now, updatedAt: now),
            ),
          ]);
      for (final months in [12, 0, null]) {
        await saved(months);
        final order = (await repository.createOrder(cart: fans(), paymentMethod: 'Cash', amountPaid: 900))
            .getOrElse(() => fail('sale'));
        expect(order.items.single.warrantyMonths, months);
      }
      await saved(6);

      when(() => mockApiClient.offlinePunchOrders(any(), keepSession: any(named: 'keepSession')))
          .thenAnswer((_) async => const Right({'synced_local_ids': <String>[]}));
      await repository.syncOrders();
      final sent = verify(() => mockApiClient.offlinePunchOrders(captureAny(), keepSession: any(named: 'keepSession')))
          .captured.single as List<Map<String, dynamic>>;
      final lines = [for (final order in sent) (order['items'] as List).single as Map];
      expect(lines.map((line) => line['warrantyMonths']), unorderedEquals([12, 0, null]));
      // Not known on this phone: the server takes the product's.
      expect(lines.where((line) => line.containsKey('warrantyMonths')), hasLength(2));
    });

    test('a sale keeps its serial numbers and sends them; without numbers nothing is sent', () async {
      final now = DateTime(2027);
      final product = product_entity.Product(
          id: 'p1', nameEn: 'Phone', price: 900, stockQuantity: 10, isActive: true, isTaxable: false,
          hasSerials: true, createdAt: now, updatedAt: now);
      await database.insertProduct(ProductsCompanion.insert(
          id: 'p1', nameEn: 'Phone', price: 900, stockQuantity: 10, hasSerials: const Value(true),
          createdAt: now, updatedAt: now));
      final cart = cart_entity.Cart(id: 'c1', createdAt: now, updatedAt: now, items: [
        cart_entity.CartItem(id: 'ci1', quantity: 2, unitPrice: 900, addedAt: now, product: product),
      ]);
      for (final numbers in [['SN1', 'SN2'], <String>[]]) {
        final order = (await repository.createOrder(
                cart: cart, paymentMethod: 'Cash', amountPaid: 1800, serials: {'ci1': numbers}))
            .getOrElse(() => fail('sale'));
        expect(order.items.single.serials, numbers);
      }

      when(() => mockApiClient.offlinePunchOrders(any(), keepSession: any(named: 'keepSession')))
          .thenAnswer((_) async => const Right({'synced_local_ids': <String>[]}));
      await repository.syncOrders();
      final sent = verify(() => mockApiClient.offlinePunchOrders(captureAny(), keepSession: any(named: 'keepSession')))
          .captured.single as List<Map<String, dynamic>>;
      final lines = [for (final order in sent) (order['items'] as List).single as Map];
      expect(lines.where((line) => line.containsKey('serials')).single['serials'], ['SN1', 'SN2']);
    });

    test('getOrders returns persisted orders with items', () async {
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
      await repository.createOrder(cart: cart, paymentMethod: 'cash', amountPaid: 500);

      final ordersRes = await repository.getOrders();
      expect(ordersRes.isRight(), isTrue);
      final orders = ordersRes.getOrElse(() => throw AssertionError());
      expect(orders.length, 1);
      expect(orders.single.total, 240.0);
      // Of the 500 handed over, 260 went back as change.
      expect(orders.single.amountPaid, 240.0);
      expect(orders.single.items.length, 1);
      expect(orders.single.items.single.productId, 'p1');
    });

    test('persists cart VAT, sends lowercase payment_method, and marks synced orders', () async {
      final cartItem = cart_entity.CartItem(
        id: 'ci-vat',
        product: product_entity.Product(
          id: 'p1',
          nameEn: 'Spiced Tea',
          price: 100.0,
          stockQuantity: 10,
          isActive: true,
          isTaxable: true,
          taxRate: 15.0,
          createdAt: DateTime.now(),
          updatedAt: DateTime.now(),
        ),
        quantity: 2,
        unitPrice: 100.0,
        taxAmount: 30.0,
        vatRatePct: 15.0,
        vatAmount: 30.0,
        addedAt: DateTime.now(),
      );
      final cart = cart_entity.Cart(
        id: 'c-vat',
        items: [cartItem],
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
      );

      final createdRes = await repository.createOrder(
        cart: cart,
        paymentMethod: 'bKash',
        amountPaid: 230.0,
      );
      final created = createdRes.getOrElse(() => throw AssertionError());
      expect(created.taxAmount, 30.0);
      expect(created.total, 230.0);

      when(() => mockApiClient.offlinePunchOrders(any(), keepSession: any(named: 'keepSession'))).thenAnswer(
        (_) async => Right({'synced_local_ids': <String>[created.id]}),
      );

      final syncRes = await repository.syncOrders();
      expect(syncRes.isRight(), isTrue);

      final payload = verify(() => mockApiClient.offlinePunchOrders(captureAny(), keepSession: any(named: 'keepSession'))).captured.single
          as List<Map<String, dynamic>>;
      final sent = payload.single;
      expect(sent['payment_method'], 'bkash');
      expect(sent['subtotal'], '200.00');
      expect(sent['taxAmount'], '30.00');
      expect(sent['total'], '230.00');

      final reloaded = (await repository.getOrderById(created.id)).getOrElse(() => throw AssertionError());
      expect(reloaded.isSynced, isTrue);
      expect(reloaded.taxAmount, 30.0);
    });

    test('a discounted sale has VAT on what is left, and says so to the server', () async {
      final product = product_entity.Product(
        id: 'p1',
        nameEn: 'Rice',
        price: 1000.0,
        stockQuantity: 10,
        isActive: true,
        isTaxable: true,
        taxRate: 15.0,
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
      );
      final cart = cart_entity.Cart(
        id: 'c-off',
        billDiscount: 100,
        items: [
          cart_entity.CartItem(
            id: 'ci-off',
            product: product,
            quantity: 1,
            unitPrice: 1000,
            taxAmount: 150,
            vatRatePct: 15,
            vatAmount: 150,
            addedAt: DateTime.now(),
          ),
        ],
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
      );
      expect(cart.total, 1035);
      when(() => mockApiClient.offlinePunchOrders(any(), keepSession: any(named: 'keepSession')))
          .thenThrow(Exception('offline'));

      final made = (await repository.createOrder(cart: cart, paymentMethod: 'cash', amountPaid: 1035))
          .getOrElse(() => throw AssertionError());
      await repository.syncOrders();

      final sent = (verify(() => mockApiClient.offlinePunchOrders(captureAny(), keepSession: any(named: 'keepSession')))
              .captured
              .single as List<Map<String, dynamic>>)
          .single;
      expect(made.taxAmount, 135);
      expect(sent['taxAmount'], '135.00');
      expect((sent['items'] as List).single['vatAmount'], '135.00');
      expect(sent['total'], '1035.00');
      expect(sent['vatAfterDiscount'], true);
      expect(sent.containsKey('pricesIncludeVat'), false);
    });

    test('updateOrderStatus persists new status and returns BusinessLogicFailure when missing', () async {
      final missing = await repository.updateOrderStatus(
        orderId: 'missing-id',
        status: order_entity.OrderStatus.cancelled,
      );
      expect(missing.isLeft(), isTrue);

      final cartItem = cart_entity.CartItem(
        id: 'ci-status',
        product: product_entity.Product(
          id: 'p1',
          nameEn: 'Status Product',
          price: 50.0,
          stockQuantity: 10,
          isActive: true,
          isTaxable: false,
          createdAt: DateTime.now(),
          updatedAt: DateTime.now(),
        ),
        quantity: 2,
        unitPrice: 50.0,
        addedAt: DateTime.now(),
      );
      final cart = cart_entity.Cart(
        id: 'c-status',
        items: [cartItem],
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
      );
      final created = (await repository.createOrder(cart: cart)).getOrElse(() => throw AssertionError());

      final updatedRes = await repository.updateOrderStatus(
        orderId: created.id,
        status: order_entity.OrderStatus.pending,
      );
      expect(updatedRes.isRight(), isTrue);
      final updated = updatedRes.getOrElse(() => throw AssertionError());
      expect(updated.status, order_entity.OrderStatus.pending);
    });

    test('getOrderSummary aggregates orders for the target calendar day only', () async {
      final now = DateTime.now();
      final yesterday = now.subtract(const Duration(days: 1));

      await database.insertOrder(
        OrdersCompanion.insert(
          id: 'ord-done',
          orderNumber: 'ORD-100001',
          subtotal: 200.0,
          total: 230.0,
          status: order_entity.OrderStatus.completed.value,
          paymentStatus: order_entity.PaymentStatus.paid.value,
          createdAt: now,
          updatedAt: now,
        ),
      );
      await database.insertOrder(
        OrdersCompanion.insert(
          id: 'ord-pending',
          orderNumber: 'ORD-100002',
          subtotal: 100.0,
          total: 100.0,
          status: order_entity.OrderStatus.pending.value,
          paymentStatus: order_entity.PaymentStatus.pending.value,
          createdAt: now,
          updatedAt: now,
        ),
      );
      await database.insertOrder(
        OrdersCompanion.insert(
          id: 'ord-cancelled',
          orderNumber: 'ORD-100003',
          subtotal: 500.0,
          total: 500.0,
          status: order_entity.OrderStatus.cancelled.value,
          paymentStatus: order_entity.PaymentStatus.pending.value,
          createdAt: now,
          updatedAt: now,
        ),
      );
      await database.insertOrder(
        OrdersCompanion.insert(
          id: 'ord-yesterday',
          orderNumber: 'ORD-100004',
          subtotal: 900.0,
          total: 900.0,
          status: order_entity.OrderStatus.completed.value,
          paymentStatus: order_entity.PaymentStatus.paid.value,
          createdAt: yesterday,
          updatedAt: yesterday,
        ),
      );

      final summaryRes = await repository.getOrderSummary(now);
      expect(summaryRes.isRight(), isTrue);
      final summary = summaryRes.getOrElse(() => throw AssertionError());
      expect(summary.totalOrders, 3);
      expect(summary.completedOrders, 1);
      expect(summary.pendingOrders, 1);
      expect(summary.totalRevenue, 330.0);
      expect(summary.validate().isValid, isTrue);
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
