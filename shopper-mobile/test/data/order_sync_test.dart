import 'dart:async';
import 'dart:convert';

import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:dartz/dartz.dart' hide Order;
import 'package:drift/drift.dart' show Value;
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:mocktail/mocktail.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:shopper_mobile/core/bloc/orders/orders_bloc.dart';
import 'package:shopper_mobile/core/error/failures.dart';
import 'package:shopper_mobile/data/repositories/cart_repository_impl.dart';
import 'package:shopper_mobile/data/repositories/order_repository_impl.dart';
import 'package:shopper_mobile/data/sources/local/database/app_database.dart';
import 'package:shopper_mobile/data/sources/local/pack_json.dart';
import 'package:shopper_mobile/data/sources/local/preferences/app_preferences.dart';
import 'package:shopper_mobile/data/sources/remote/api_client.dart';
import 'package:shopper_mobile/domain/entities/auth_token.dart';
import 'package:shopper_mobile/domain/entities/cart.dart' as cart_entity;
import 'package:shopper_mobile/domain/entities/product.dart' show ProductPack;
import 'package:shopper_mobile/domain/usecases/orders/create_order_usecase.dart';
import 'package:shopper_mobile/domain/usecases/orders/get_orders_usecase.dart';
import 'package:shopper_mobile/domain/usecases/orders/sync_orders_usecase.dart';

import '../helpers/demo_data.dart';
import '../helpers/mocks.dart';
import '../helpers/test_database.dart';

class _MockConnectivity extends Mock implements Connectivity {}

void main() {
  late AppDatabase database;
  late MockApiClient api;
  late OrderRepositoryImpl repository;
  late OrdersBloc bloc;

  final cart = cart_entity.Cart(
    id: 'c1',
    items: [
      cart_entity.CartItem(
        id: 'ci1',
        product: DemoData.sampleProduct2,
        quantity: 8,
        unitPrice: 100,
        addedAt: DateTime.now(),
      ),
    ],
    createdAt: DateTime.now(),
    updatedAt: DateTime.now(),
  );

  // A sale as older versions of the app stored it.
  Future<void> storeSale(String id, {double paid = 800, String method = 'cash'}) =>
      database.insertOrder(OrdersCompanion.insert(
        id: id,
        orderNumber: 'ORD-$id',
        subtotal: 800,
        total: 800,
        status: 'completed',
        paymentStatus: 'pending',
        paymentMethod: Value(method),
        amountPaid: Value(paid),
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
      ));

  void answer(Map<String, dynamic> body) =>
      when(() => api.offlinePunchOrders(any(), keepSession: any(named: 'keepSession'))).thenAnswer((_) async => Right(body));

  List<Map<String, dynamic>> sent() =>
      verify(() => api.offlinePunchOrders(captureAny(), keepSession: any(named: 'keepSession'))).captured.last as List<Map<String, dynamic>>;

  Future<void> settle() => Future<void>.delayed(const Duration(milliseconds: 100));

  setUp(() {
    database = createTestDatabase();
    api = MockApiClient();
    repository = OrderRepositoryImpl(database, api);
    bloc = OrdersBloc(
      createOrderUseCase: CreateOrderUseCase(repository),
      getOrdersUseCase: GetOrdersUseCase(repository),
      syncOrdersUseCase: SyncOrdersUseCase(repository),
    );
  });

  tearDown(() async {
    await bloc.close();
    await database.close();
  });

  test('a stuck sale sends no more than its total, and credit sends 0', () async {
    await storeSale('cash', paid: 1000);
    await storeSale('part', paid: 300);
    await storeSale('credit', paid: 800, method: 'credit');
    answer({'synced_local_ids': <String>[], 'rejected': <dynamic>[]});

    await repository.syncOrders();

    expect(
      {for (final o in sent()) o['id']: o['amount_paid']},
      {'cash': '800.00', 'part': '300.00', 'credit': '0.00'},
    );
  });

  test('a sent sale keeps the id of its invoice; an older server gives none', () async {
    for (final id in ['a', 'b', 'c']) {
      await storeSale(id);
    }
    answer({
      'synced_local_ids': ['a', 'b'],
      'server_ids': {'a': 'inv-a'},
      'rejected': <dynamic>[],
    });

    await repository.syncOrders();

    expect(
      {for (final o in await database.getAllOrders()) o.id: (o.isSynced, o.serverInvoiceId)},
      {'a': (true, 'inv-a'), 'b': (true, null), 'c': (false, null)},
    );
  });

  test('a sale keeps its discount and customer, and sends both', () async {
    await repository.createOrder(
      cart: cart.copyWith(billDiscount: 40),
      customerId: 'cu-1',
      newCustomer: true,
      customerName: 'Karim',
      customerPhone: '01711000000',
      paymentMethod: 'credit',
      amountPaid: 0,
    );
    answer({'synced_local_ids': <String>[], 'rejected': <dynamic>[]});

    await repository.syncOrders();

    final order = sent().single;
    expect((order['customerId'], order['newCustomer'], order['discount']), ('cu-1', true, '40.00'));
    expect((order['subtotal'], order['total']), ('800.00', '760.00'));
  });

  test('a new sale stores what was collected, not what was handed over', () async {
    await repository.createOrder(cart: cart, paymentMethod: 'cash', amountPaid: 1000);
    expect((await database.getAllOrders()).single.amountPaid, 800);
  });

  test('one rejected of two gives OrdersSyncPartial and stays unsynced', () async {
    await storeSale('a');
    await storeSale('b');
    answer({
      'synced_local_ids': ['a'],
      'rejected': [
        {
          'local_id': 'b',
          'error': [
            {'loc': ['order'], 'msg': 'Insufficient stock for product p1', 'type': 'value_error'},
          ],
        },
      ],
    });
    final states = <OrdersState>[];
    final sub = bloc.stream.listen(states.add);

    bloc.add(const OrdersSyncRequested());
    await settle();
    await sub.cancel();

    final partial = states.whereType<OrdersSyncPartial>().single;
    expect(partial.result.synced, 1);
    expect(partial.result.rejected.single.localId, 'b');
    expect(partial.result.rejected.single.orderNumber, 'ORD-b');
    expect(partial.result.rejected.single.message, 'Insufficient stock for product p1');
    expect(states.whereType<OrdersSyncSuccess>(), isEmpty);
    expect((await database.getOrderById('a'))!.isSynced, isTrue);
    expect((await database.getOrderById('b'))!.isSynced, isFalse);
    // The register reads the reasons from the list state, also after an automatic sync.
    expect((bloc.state as OrdersLoadSuccess).rejected.single.localId, 'b');
  });

  test('only a sync that was asked for, and got through, downloads what changed on the web', () async {
    var reachable = true;
    var downloads = 0;
    final asked = OrdersBloc(
      createOrderUseCase: bloc.createOrderUseCase,
      getOrdersUseCase: bloc.getOrdersUseCase,
      syncOrdersUseCase: bloc.syncOrdersUseCase,
      serverReachable: () async => reachable,
      refreshCatalog: () async => downloads++,
    );
    addTearDown(asked.close);

    asked.add(const OrdersSyncRequested(automatic: true));
    await settle();
    expect(downloads, 0);

    asked.add(const OrdersSyncRequested());
    await expectLater(asked.stream, emitsThrough(isA<OrdersSyncSuccess>()));
    expect(downloads, 1);
    await settle();

    reachable = false;
    asked.add(const OrdersSyncRequested());
    await expectLater(asked.stream, emitsThrough(isA<OrdersSyncFailure>()));
    expect(downloads, 1);
    serverUnreachable.value = false;
  });

  test('a rejection with a plain text error keeps the text', () async {
    await storeSale('a');
    answer({
      'synced_local_ids': <String>[],
      'rejected': [
        {'local_id': 'a', 'error': 'Order must be an object'},
      ],
    });
    final result = (await repository.syncOrders()).getOrElse(() => throw AssertionError());
    expect(result.rejected.single.message, 'Order must be an object');
  });

  test('a long time offline goes in batches, and a failure keeps what was sent', () async {
    for (var i = 0; i < kSyncBatchSize * 2 + 1; i++) {
      await storeSale('s$i');
    }
    final sizes = <int>[];
    var fail = true;
    when(() => api.offlinePunchOrders(any(), keepSession: any(named: 'keepSession'))).thenAnswer((call) async {
      final orders = call.positionalArguments.single as List<Map<String, dynamic>>;
      sizes.add(orders.length);
      if (fail && sizes.length == 2) return const Left(NetworkFailure('Network error: timeout'));
      return Right({'synced_local_ids': [for (final o in orders) o['id']], 'rejected': <dynamic>[]});
    });

    final states = <OrdersState>[];
    final sub = bloc.stream.listen(states.add);
    bloc.add(const OrdersSyncRequested());
    await expectLater(bloc.stream, emitsThrough(isA<OrdersLoadSuccess>()));
    await sub.cancel();
    expect(states.whereType<OrdersSyncFailure>().single.message, 'Network error: timeout');
    expect(states.whereType<OrdersSyncSuccess>(), isEmpty);
    expect(sizes, [kSyncBatchSize, kSyncBatchSize]);
    expect((await database.getAllOrders()).where((o) => o.isSynced).length, kSyncBatchSize);

    fail = false;
    sizes.clear();
    final result = (await repository.syncOrders()).getOrElse(() => throw AssertionError());
    expect(sizes, [kSyncBatchSize, 1]);
    expect(result.synced, kSyncBatchSize + 1);
    expect((await database.getAllOrders()).every((o) => o.isSynced), isTrue);
  });

  test('two sync requests at once send one call', () async {
    await storeSale('a');
    final gate = Completer<Either<Failure, Map<String, dynamic>>>();
    when(() => api.offlinePunchOrders(any(), keepSession: any(named: 'keepSession'))).thenAnswer((_) => gate.future);

    bloc.add(const OrdersSyncRequested(automatic: true));
    bloc.add(const OrdersSyncRequested());
    await settle();
    gate.complete(const Right({'synced_local_ids': ['a'], 'rejected': <dynamic>[]}));
    // The second request came from the button, so its result is shown.
    await expectLater(bloc.stream, emitsThrough(isA<OrdersSyncSuccess>()));
    await settle();

    verify(() => api.offlinePunchOrders(any(), keepSession: any(named: 'keepSession'))).called(1);
  });

  test('a completed sale syncs by itself, also when a sync is already running', () async {
    final gate = Completer<Either<Failure, Map<String, dynamic>>>();
    final batches = <int>[];
    when(() => api.offlinePunchOrders(any(), keepSession: any(named: 'keepSession'))).thenAnswer((call) {
      final orders = call.positionalArguments.single as List<Map<String, dynamic>>;
      batches.add(orders.length);
      final ids = [for (final o in orders) o['id'] as String];
      final body = <String, dynamic>{'synced_local_ids': ids, 'rejected': <dynamic>[]};
      return batches.length == 1 ? gate.future.then((_) => Right(body)) : Future.value(Right(body));
    });

    bloc.add(OrderCreated(cart: cart, amountPaid: 800));
    await settle();
    bloc.add(OrderCreated(cart: cart, amountPaid: 800));
    await settle();
    expect(batches, [1]);
    gate.complete(const Right({}));
    await settle();

    expect(batches, [1, 1]);
    expect((await database.getAllOrders()).every((o) => o.isSynced), isTrue);
  });

  test('without a connection an automatic sync is silent and a manual one is not', () async {
    await storeSale('a');
    when(() => api.offlinePunchOrders(any(), keepSession: any(named: 'keepSession')))
        .thenAnswer((_) async => const Left(NetworkFailure(kNoConnectionMessage)));
    final states = <OrdersState>[];
    final sub = bloc.stream.listen(states.add);

    bloc.add(const OrdersSyncRequested(automatic: true));
    await settle();
    expect(states, isEmpty);
    when(() => api.offlinePunchOrders(any(), keepSession: any(named: 'keepSession')))
        .thenAnswer((_) async => const Left(ServerFailure('Offline punch failed', code: '500')));
    bloc.add(const OrdersSyncRequested(automatic: true));
    await settle();
    expect(states, isEmpty);
    when(() => api.offlinePunchOrders(any(), keepSession: any(named: 'keepSession')))
        .thenAnswer((_) async => const Left(NetworkFailure(kNoConnectionMessage)));

    bloc.add(const OrdersSyncRequested());
    await settle();
    expect(states.whereType<OrdersSyncFailure>().single.message, kNoConnectionMessage);
    await sub.cancel();
  });

  test('a failed send marks the server unreachable until a sync gets through', () async {
    await storeSale('a');
    when(() => api.offlinePunchOrders(any(), keepSession: any(named: 'keepSession')))
        .thenAnswer((_) async => const Left(NetworkFailure(kNoConnectionMessage)));
    bloc.add(const OrdersSyncRequested(automatic: true));
    await settle();
    expect(bloc.serverUnreachable.value, isTrue);

    answer({'synced_local_ids': <String>['a'], 'rejected': <dynamic>[]});
    bloc.add(const OrdersSyncRequested(automatic: true));
    await settle();
    expect(bloc.serverUnreachable.value, isFalse);
  });

  OrdersBloc checking(Future<bool> Function() reachable) => OrdersBloc(
        createOrderUseCase: CreateOrderUseCase(repository),
        getOrdersUseCase: GetOrdersUseCase(repository),
        syncOrdersUseCase: SyncOrdersUseCase(repository),
        serverReachable: reachable,
        checkEvery: const Duration(milliseconds: 20),
      );

  test('the server is checked until it answers again, and the waiting sales go', () async {
    await storeSale('a');
    var up = false;
    final checked = checking(() async => up);
    when(() => api.offlinePunchOrders(any(), keepSession: any(named: 'keepSession')))
        .thenAnswer((_) async => const Left(NetworkFailure(kNoConnectionMessage)));
    checked.add(const OrdersSyncRequested(automatic: true));
    await settle();
    expect(checked.serverUnreachable.value, isTrue);

    answer({'synced_local_ids': <String>['a'], 'rejected': <dynamic>[]});
    up = true;
    await settle();
    expect(checked.serverUnreachable.value, isFalse);
    expect(await database.unsentSales(), 0);
    await checked.close();
  });

  test('one check of the server waits for the one before it', () async {
    var asked = 0;
    final answer = Completer<bool>();
    final checked = checking(() {
      asked++;
      return answer.future;
    });
    checked.serverUnreachable.value = false;
    await storeSale('a');
    when(() => api.offlinePunchOrders(any(), keepSession: any(named: 'keepSession')))
        .thenAnswer((_) async => const Left(NetworkFailure(kNoConnectionMessage)));
    checked.add(const OrdersSyncRequested(automatic: true));
    await settle();
    await settle();
    expect(asked, 1);
    answer.complete(false);
    await checked.close();
  });

  test('with nothing to send, a server that does not answer is still noticed', () async {
    var asked = 0;
    var up = false;
    final checked = checking(() async {
      asked++;
      return up;
    });
    checked.add(const OrdersSyncRequested(automatic: true));
    await settle();
    expect(checked.serverUnreachable.value, isTrue);

    up = true;
    await settle();
    expect(checked.serverUnreachable.value, isFalse);
    // No checks while it answers: the database behind it may sleep.
    final before = asked;
    await settle();
    expect(asked, before);
    await checked.close();
  });

  test('an automatic sync that sends sales gives no loading state', () async {
    await storeSale('a');
    answer({'synced_local_ids': ['a'], 'rejected': <dynamic>[]});
    final states = <OrdersState>[];
    final sub = bloc.stream.listen(states.add);
    bloc.add(const OrdersSyncRequested(automatic: true));
    await settle();
    await sub.cancel();
    expect(states.map((s) => s.runtimeType), [OrdersSyncSuccess, OrdersLoadSuccess]);
  });

  test('an automatic sync with an expired token keeps the user signed in', () async {
    await storeSale('a');
    SharedPreferences.setMockInitialValues({});
    FlutterSecureStorage.setMockInitialValues({});
    final preferences = AppPreferences(
      await SharedPreferences.getInstance(),
      const FlutterSecureStorage(),
    );
    await preferences.saveAuthToken(AuthToken(
      accessToken: 'a.b.c',
      expiresAt: DateTime.now().subtract(const Duration(minutes: 1)),
      tokenType: 'Bearer',
    ));
    final connectivity = _MockConnectivity();
    when(connectivity.checkConnectivity).thenAnswer((_) async => ConnectivityResult.wifi);
    final real = OrderRepositoryImpl(
      database,
      ApiClient(client: http.Client(), preferences: preferences, connectivity: connectivity),
    );
    final expired = OrdersBloc(
      createOrderUseCase: CreateOrderUseCase(real),
      getOrdersUseCase: GetOrdersUseCase(real),
      syncOrdersUseCase: SyncOrdersUseCase(real),
    );
    final states = <OrdersState>[];
    final sub = expired.stream.listen(states.add);

    expired.add(const OrdersSyncRequested(automatic: true));
    await settle();
    expect(states.first, isA<OrdersSyncSignInNeeded>());
    expect(states.whereType<OrdersError>(), isEmpty);
    expect(await preferences.getAuthToken(), isNotNull);

    // The sync button does end the session, so the user can sign in again.
    expired.add(const OrdersSyncRequested());
    await settle();
    expect(await preferences.getAuthToken(), isNull);
    await sub.cancel();
    await expired.close();
  });

  test('a sale by weight and by pack is sent with its seller, also when another cashier syncs', () async {
    SharedPreferences.setMockInitialValues({});
    FlutterSecureStorage.setMockInitialValues({});
    final preferences = AppPreferences(await SharedPreferences.getInstance(), const FlutterSecureStorage());
    Future<void> signIn(String uid) => preferences.saveAuthToken(AuthToken(
          accessToken: 'x.${base64Url.encode(utf8.encode('{"uid":"$uid"}'))}.x',
          expiresAt: DateTime.now().add(const Duration(hours: 1)),
        ));
    final carts = CartRepositoryImpl(database);
    final orders = OrderRepositoryImpl(database, api, preferences);
    const box = ProductPack(id: 'k1', nameEn: 'box', factor: 24, sellPrice: 130, barcode: 'BOX24');
    for (final (id, price, stock, unit) in [('dal', 89.5, 7.25, 'kg'), ('soap', 6.0, 100.0, 'pcs')]) {
      await database.insertProduct(ProductsCompanion.insert(
        id: id, nameEn: id, price: price, stockQuantity: stock, unit: Value(unit),
        allowDecimal: Value(unit == 'kg'), packs: Value(packsToText([if (id == 'soap') box])),
        createdAt: DateTime.now(), updatedAt: DateTime.now(),
      ));
    }
    expect((await database.searchProducts('BOX24')).single.id, 'soap');

    await signIn('cashier-1');
    await carts.addToCart(productId: 'dal', quantity: 0.333);
    final cart = (await carts.addToCart(productId: 'soap', quantity: 2, packId: 'k1')).getOrElse(() => fail('cart'));
    final sale = await CreateOrderUseCase(orders)(CreateOrderParams(cart: cart, amountPaid: cart.total));
    expect(sale.getOrElse(() => fail('$sale')).total, 289.8);
    final kept = (await orders.getOrders()).getOrElse(() => fail('orders')).single;
    for (final made in [sale.getOrElse(() => fail('$sale')), kept]) {
      expect((made.amountPaid, made.soldBy), (289.8, 'cashier-1'));
    }
    expect((await database.getProductById('dal'))!.stockQuantity, 6.917);
    expect((await database.getProductById('soap'))!.stockQuantity, 52);

    await signIn('cashier-2');
    answer({'synced_local_ids': [], 'rejected': []});
    await orders.syncOrders();
    final order = sent().single;
    expect((order['soldBy'], order['subtotal']), ('cashier-1', '289.80'));
    final [weighed as Map, packed as Map] = order['items'] as List;
    expect((weighed['quantity'], weighed['unitPrice'], weighed.containsKey('packId')), ('0.333', '89.50', false));
    expect((packed['quantity'], packed['packId'], packed['packQty'], packed['packPrice']), ('48', 'k1', '2', '130.00'));
  });

  test('a sale made before a change of the rounding is sent with the old one', () async {
    SharedPreferences.setMockInitialValues({});
    FlutterSecureStorage.setMockInitialValues({});
    final preferences = AppPreferences(await SharedPreferences.getInstance(), const FlutterSecureStorage());
    final repository = OrderRepositoryImpl(database, api, preferences);
    final carts = CartRepositoryImpl(database, preferences);
    await database.insertProduct(ProductsCompanion.insert(
      id: 'p1', nameEn: 'Lentils', price: 34.27, stockQuantity: 10, createdAt: DateTime.now(), updatedAt: DateTime.now(),
    ));

    Future<void> sell() async {
      final cart = (await carts.addToCart(productId: 'p1', quantity: 1)).getOrElse(() => fail('cart'));
      expect((await repository.createOrder(cart: cart, amountPaid: 100)).isRight(), isTrue);
    }

    await preferences.setSaleLineDecimals(1);
    await preferences.setBillTotalDecimals(0);
    await sell();
    await preferences.setSaleLineDecimals(2);
    await preferences.setBillTotalDecimals(2);
    await sell();

    final stored = (await repository.getOrders()).getOrElse(() => fail('orders'));
    expect({for (final o in stored) (o.total, o.rounding, o.items.single.amount)}, {(34.0, -0.3, 34.3), (34.27, 0.0, 34.27)});

    answer({'synced_local_ids': <String>[], 'rejected': <dynamic>[]});
    await repository.syncOrders();
    expect(
      {
        for (final o in sent())
          (o['lineDecimals'], o['totalDecimals'], o['subtotal'], o['rounding'], o['total'], o['amount_paid'])
      },
      {(1, 0, '34.30', '-0.30', '34.00', '34.00'), (2, 2, '34.27', '0.00', '34.27', '34.27')},
    );
  });

  test('1000 local ids made at once are unique', () {
    expect({for (var i = 0; i < 1000; i++) newLocalId()}.length, 1000);
  });

  test('1000 order numbers made in one second are unique', () {
    final now = DateTime(2026, 12, 3, 9, 5, 7);
    final numbers = {for (var i = 0; i < 1000; i++) newOrderNumber(now)};
    expect(numbers.length, 1000);
    expect(numbers.every(RegExp(r'^ORD-261203-090507-[0-9A-Z]{4}$').hasMatch), isTrue);
  });

  test('a price changed on the till reaches the server, for a piece and a pack', () async {
    final carts = CartRepositoryImpl(database);
    await database.insertProduct(ProductsCompanion.insert(
      id: 'soap', nameEn: 'Soap', price: 10, stockQuantity: 100, createdAt: DateTime.now(), updatedAt: DateTime.now(),
      packs: Value(packsToText(const [ProductPack(id: 'k1', nameEn: 'box', factor: 24, sellPrice: 130)])),
    ));
    await carts.addToCart(productId: 'soap', quantity: 1);
    await carts.addToCart(productId: 'soap', quantity: 1, packId: 'k1');
    for (final wrong in [0.0, -5.0]) {
      expect((await carts.updateCartItem(cartItemId: 'cart_soap', price: wrong)).isLeft(), isTrue);
    }
    await carts.updateCartItem(cartItemId: 'cart_soap', price: 7.55);
    await carts.updateCartItem(cartItemId: 'cart_soap_k1', price: 100);
    // Scanning the product again does not undo the price agreed with the customer.
    await carts.addToCart(productId: 'soap', quantity: 2);
    await carts.addToCart(productId: 'soap', quantity: 1, packId: 'k1');
    final cart = (await carts.getCart()).getOrElse(() => fail('cart'));
    expect([for (final i in cart.items) i.amount], [22.65, 200]);
    expect((await database.getProductById('soap'))!.price, 10);

    expect((await repository.createOrder(cart: cart, amountPaid: 500)).isRight(), isTrue);
    answer({'synced_local_ids': <String>[], 'rejected': <dynamic>[]});
    await repository.syncOrders();
    final order = sent().single;
    expect((order['subtotal'], order['total']), ('222.65', '222.65'));
    final [piece as Map, pack as Map] = order['items'] as List;
    expect((piece['quantity'], piece['unitPrice'], piece.containsKey('packId')), ('3', '7.55', false));
    expect(
      (pack['quantity'], pack['unitPrice'], pack['packId'], pack['packQty'], pack['packPrice']),
      ('48', '4.1667', 'k1', '2', '100.00'),
    );
  });
}
