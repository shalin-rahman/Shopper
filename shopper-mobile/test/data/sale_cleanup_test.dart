import 'package:dartz/dartz.dart' hide Order;
import 'package:drift/drift.dart' show Value;
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:shopper_mobile/core/bloc/orders/orders_bloc.dart';
import 'package:shopper_mobile/core/phone_sales.dart';
import 'package:shopper_mobile/data/repositories/order_repository_impl.dart';
import 'package:shopper_mobile/data/sources/local/database/app_database.dart';
import 'package:shopper_mobile/data/sources/local/preferences/app_preferences.dart';
import 'package:shopper_mobile/domain/entities/cart.dart' as cart_entity;
import 'package:shopper_mobile/domain/usecases/orders/create_order_usecase.dart';
import 'package:shopper_mobile/domain/usecases/orders/get_orders_usecase.dart';
import 'package:shopper_mobile/domain/usecases/orders/sync_orders_usecase.dart';

import '../helpers/demo_data.dart';
import '../helpers/mocks.dart';
import '../helpers/test_database.dart';

/// The phone removes old sales that the server has.
void main() {
  late AppDatabase database;
  late MockApiClient api;
  late AppPreferences preferences;
  late OrderRepositoryImpl repository;

  // 10:00 in Bangladesh on 29 December 2026.
  final now = DateTime.utc(2026, 12, 29, 4);
  // The first moment of 29 November in Bangladesh, 30 days earlier.
  final limit = DateTime.utc(2026, 11, 28, 18);

  OrdersCompanion row(String id, DateTime at, {bool synced = true, String? invoice = 'inv', String? shift}) =>
      OrdersCompanion.insert(
        id: id,
        orderNumber: 'ORD-$id',
        subtotal: 100,
        total: 100,
        status: 'completed',
        paymentStatus: 'paid',
        isSynced: Value(synced),
        serverInvoiceId: Value(invoice),
        shiftId: Value(shift),
        createdAt: at,
        updatedAt: at,
      );

  OrderItemsCompanion itemOf(String id) => OrderItemsCompanion.insert(
        id: 'i-$id',
        orderId: id,
        productId: 'p1',
        productName: 'Rice',
        quantity: 1,
        unitPrice: 100,
      );

  Future<void> store(String id, DateTime at, {bool synced = true, String? invoice = 'inv', String? shift}) async {
    await database.insertOrder(row(id, at, synced: synced, invoice: invoice, shift: shift));
    await database.into(database.orderItems).insert(itemOf(id));
  }

  DateTime daysAgo(int days) => now.subtract(Duration(days: days));

  // Sends one sale of today; the server accepts it, refuses [refused], and gives its time.
  Future<void> sync({DateTime? serverTime, List<String> refused = const []}) async {
    final id = 'new-${DateTime.now().microsecondsSinceEpoch}';
    await store(id, now, synced: false, invoice: null);
    when(() => api.offlinePunchOrders(any(), keepSession: any(named: 'keepSession'))).thenAnswer((_) async => Right({
          'synced_local_ids': [id],
          'server_ids': {id: 'inv-$id'},
          'server_time': (serverTime ?? now).toIso8601String(),
          'rejected': [
            for (final r in refused) {'local_id': r, 'error': 'no'},
          ],
        }));
    expect((await repository.syncOrders(automatic: true)).isRight(), isTrue);
  }

  Future<Set<String>> left() async =>
      {for (final o in await database.getAllOrders()) o.id}..removeWhere((id) => id.startsWith('new-'));

  Future<Set<String>> itemsLeft() async =>
      {for (final i in await database.select(database.orderItems).get()) i.orderId}
        ..removeWhere((id) => id.startsWith('new-'));

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    preferences = AppPreferences(await SharedPreferences.getInstance(), const FlutterSecureStorage());
    database = createTestDatabase();
    api = MockApiClient();
    repository = OrderRepositoryImpl(database, api, preferences)..clock = () => now;
  });

  tearDown(() => database.close());

  test('a sale goes with its items the day after the limit, by the date in Bangladesh', () async {
    await preferences.setPhoneSaleDays(30);
    await store('before', limit.subtract(const Duration(seconds: 1)));
    await store('on', limit);
    await store('after', limit.add(const Duration(days: 1)));

    await sync();

    expect(await left(), {'on', 'after'});
    expect(await itemsLeft(), {'on', 'after'});
    expect(preferences.salesRemovedBefore?.isAtSameMomentAs(limit), isTrue);
  });

  for (final (days, kept) in [
    (30, {'d10'}),
    (90, {'d10', 'd60'}),
    (365, {'d10', 'd60', 'd200'}),
    (0, {'d10', 'd60', 'd200', 'd500'}),
    (null, {'d10', 'd60', 'd200', 'd500'}),
  ]) {
    test('setting $days keeps ${kept.length} of 4', () async {
      if (days != null) await preferences.setPhoneSaleDays(days);
      for (final d in [10, 60, 200, 500]) {
        await store('d$d', daysAgo(d));
      }
      await sync();
      expect(await left(), kept);
    });
  }

  test('unsent, refused and without the server id: they stay', () async {
    await preferences.setPhoneSaleDays(30);
    await store('refused', daysAgo(60), synced: false, invoice: null);
    await store('no-id', daysAgo(60), invoice: null);
    await store('gone', daysAgo(60));

    await sync(refused: ['refused']);

    expect(await left(), {'refused', 'no-id'});
    expect(await itemsLeft(), {'refused', 'no-id'});
  });

  test('sales of an open shift and of one not yet sent stay', () async {
    await preferences.setPhoneSaleDays(30);
    Future<void> shift(String id, {bool closed = false, bool openSent = true, bool closeSent = false}) =>
        database.into(database.tillShifts).insert(TillShiftsCompanion.insert(
              id: id,
              staffId: 'someone-else',
              openedAt: daysAgo(60),
              openingCash: 0,
              closedAt: Value(closed ? daysAgo(59) : null),
              openSynced: Value(openSent),
              closeSynced: Value(closeSent),
            ));
    await shift('open');
    await shift('close-unsent', closed: true);
    await shift('unsent', closed: true, openSent: false);
    await shift('sent', closed: true, closeSent: true);
    for (final s in ['open', 'close-unsent', 'unsent', 'sent']) {
      await store('in-$s', daysAgo(60), shift: s);
    }

    await sync();

    expect(await left(), {'in-open', 'in-close-unsent', 'in-unsent'});
  });

  test('a wrong clock removes nothing', () async {
    await preferences.setPhoneSaleDays(30);
    await store('old', daysAgo(60));

    await sync(serverTime: now.add(const Duration(hours: 25)));
    expect(await left(), {'old'});
    await sync(serverTime: now.subtract(const Duration(hours: 25)));
    expect(await left(), {'old'});

    // The clock was put back: there is a sale from later.
    await store('later', now.add(const Duration(hours: 1)));
    await sync();
    expect(await left(), {'old', 'later'});
  });

  test('an answer without the time removes nothing, nor does a failed sync', () async {
    await preferences.setPhoneSaleDays(30);
    await store('old', daysAgo(60));
    await store('new-1', now, synced: false, invoice: null);
    when(() => api.offlinePunchOrders(any(), keepSession: any(named: 'keepSession')))
        .thenAnswer((_) async => const Right({'synced_local_ids': ['new-1']}));

    await repository.syncOrders();
    expect(await left(), {'old'});
  });

  test('at most once a day', () async {
    await preferences.setPhoneSaleDays(30);
    await sync();
    await store('old', daysAgo(60));
    await sync();
    expect(await left(), {'old'});

    final tomorrow = now.add(const Duration(days: 1));
    repository.clock = () => tomorrow;
    await sync(serverTime: tomorrow);
    expect(await left(), isEmpty);
  });

  test('a stop halfway leaves no items without a sale, and the sync still counts', () async {
    await preferences.setPhoneSaleDays(30);
    await store('a', daysAgo(61));
    await store('b', daysAgo(60));
    await database.customStatement("CREATE TRIGGER stop BEFORE DELETE ON orders WHEN old.id = 'b' "
        "BEGIN SELECT RAISE(ABORT, 'stop'); END");

    await sync();
    expect(await left(), {'a', 'b'});
    expect(await itemsLeft(), {'a', 'b'});

    // It did not finish, so the next sync tries again.
    await database.customStatement('DROP TRIGGER stop');
    await sync();
    expect(await left(), isEmpty);
    expect(await itemsLeft(), isEmpty);
  });

  test('the totals of the days that are kept do not change', () async {
    await preferences.setPhoneSaleDays(30);
    for (var d = 1; d < 50; d++) {
      await store('d$d', daysAgo(d));
    }
    Future<double> total() async => (await repository.getOrders(startDate: limit, endDate: daysAgo(1)))
        .getOrElse(() => fail('orders'))
        .fold<double>(0, (sum, o) => sum + o.total);

    final before = await total();
    await sync();
    expect(before, 3000);
    expect(await total(), before);
    expect((await left()).length, 30);
  });

  test('20,000 sales go without holding up a new sale', () async {
    await preferences.setPhoneSaleDays(30);
    await database.batch((b) {
      b.insertAll(database.orders, [for (var i = 0; i < 20000; i++) row('s$i', daysAgo(40 + i % 300))]);
      b.insertAll(database.orderItems, [for (var i = 0; i < 20000; i++) itemOf('s$i')]);
    });

    Future<int> countOrders() async =>
        (await database.customSelect('SELECT COUNT(*) AS n FROM orders').getSingle()).read<int>('n');
    final cleaning = sync();
    while (await countOrders() > 19000) {
      await Future<void>.delayed(const Duration(milliseconds: 1));
    }
    final sale = await repository.createOrder(
      cart: cart_entity.Cart(
        id: 'c1',
        items: [
          cart_entity.CartItem(id: 'ci1', product: DemoData.sampleProduct2, quantity: 1, unitPrice: 100, addedAt: now),
        ],
        createdAt: now,
        updatedAt: now,
      ),
    );
    expect(sale.isRight(), isTrue);
    expect(await countOrders(), greaterThan(1000), reason: 'the sale did not wait for the end');

    await cleaning;
    expect(await countOrders(), 2);
    expect((await database.select(database.orderItems).get()).length, 2);
  });

  test('the setting and the clean-up day belong to one shop', () async {
    await preferences.setTenantCode('one');
    await preferences.setPhoneSaleDays(90);
    await preferences.setSaleCleanupDay('2026-12-29');
    await preferences.setSalesRemovedBefore(limit);

    await preferences.setTenantCode('one');
    expect(preferences.phoneSaleDays, 90);
    await preferences.setTenantCode('two');
    expect((preferences.phoneSaleDays, preferences.saleCleanupDay, preferences.salesRemovedBefore), (null, null, null));

    await preferences.setPhoneSaleDays(90);
    await preferences.clearTenantContext();
    expect(preferences.phoneSaleDays, isNull);
  });

  test('a report covers the days of the setting, and says when some were removed', () async {
    PhoneSales range() => PhoneSales.of(preferences, now: now);
    expect(range().days, 30);
    await preferences.setPhoneSaleDays(0);
    expect(range().days, 365);

    await preferences.setPhoneSaleDays(30);
    await preferences.setSalesRemovedBefore(limit);
    expect(range().from.isAtSameMomentAs(limit.add(const Duration(days: 1))), isTrue);
    expect(range().incomplete, isFalse);

    // A longer time does not bring back what is gone.
    await preferences.setPhoneSaleDays(90);
    expect((range().days, range().incomplete), (90, true));
  });

  group('the list of sales', () {
    late OrdersBloc bloc;

    setUp(() {
      bloc = OrdersBloc(
        createOrderUseCase: CreateOrderUseCase(repository),
        getOrdersUseCase: GetOrdersUseCase(repository),
        syncOrdersUseCase: SyncOrdersUseCase(repository),
      );
    });

    tearDown(() => bloc.close());

    Future<OrdersLoadSuccess> next(OrdersEvent event) async {
      final state = bloc.stream.firstWhere((s) => s is OrdersLoadSuccess);
      bloc.add(event);
      return await state as OrdersLoadSuccess;
    }

    test('a refresh keeps the dates of the screen', () async {
      await store('old', daysAgo(60));
      await store('recent', daysAgo(2));
      final first = await next(OrdersLoaded(startDate: daysAgo(30)));
      expect([for (final o in first.orders) o.id], ['recent']);
      final again = await next(OrdersRefreshed());
      expect([for (final o in again.orders) o.id], ['recent']);
    });

    test('pages, with every unsent sale whatever its age', () async {
      for (var d = 1; d <= 5; d++) {
        await store('d$d', daysAgo(d));
      }
      await store('unsent', daysAgo(60), synced: false, invoice: null);

      final first = await next(const OrdersLoaded(limit: 2, withUnsent: true));
      expect([for (final o in first.orders) o.id], ['d1', 'd2', 'unsent']);
      expect(first.hasReachedMax, isFalse);

      final more = await next(const OrdersMoreRequested(2));
      expect([for (final o in more.orders) o.id], ['d1', 'd2', 'd3', 'd4', 'unsent']);
      final all = await next(const OrdersMoreRequested(4));
      expect(all.orders.length, 6);
      expect(all.hasReachedMax, isTrue);
    });

    test('a refresh before any screen loaded one page only', () async {
      await database.batch((b) => b.insertAll(database.orders, [for (var i = 0; i < 150; i++) row('s$i', daysAgo(1))]));
      final state = await next(OrdersRefreshed());
      expect((state.orders.length, state.hasReachedMax), (kSalesPage, false));
    });
  });
}
