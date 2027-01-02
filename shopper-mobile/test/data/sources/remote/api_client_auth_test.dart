import 'package:drift/native.dart';
import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:drift/drift.dart' hide isNotNull, isNull;
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:shopper_mobile/core/error/failures.dart';
import 'package:shopper_mobile/data/repositories/auth_repository.dart';
import 'package:shopper_mobile/data/repositories/product_repository_impl.dart';
import 'package:shopper_mobile/data/sources/local/database/app_database.dart';
import 'package:shopper_mobile/data/sources/local/preferences/app_preferences.dart';
import 'package:shopper_mobile/data/sources/remote/api_client.dart';
import 'package:shopper_mobile/domain/entities/product.dart' show ProductPack;
import 'package:shopper_mobile/domain/repositories/auth_repository.dart';

import '../../../helpers/test_database.dart';

class _MockSecureStorage extends Mock implements FlutterSecureStorage {}

class _MockConnectivity extends Mock implements Connectivity {}

String _makeJwt(Map<String, dynamic> payload) {
  final header = base64Url.encode(utf8.encode('{"alg":"HS256","typ":"JWT"}')).replaceAll('=', '');
  final body = base64Url.encode(utf8.encode(json.encode(payload))).replaceAll('=', '');
  return '$header.$body.sig';
}

class _SignsOutWithCustomers extends AppDatabase {
  _SignsOutWithCustomers(this.signOut) : super.forTesting(NativeDatabase.memory());
  final Future<void> Function() signOut;

  @override
  Future<void> replaceCustomers(List<dynamic> sent, {bool whole = true}) => signOut();
}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  late AppPreferences preferences;
  late _MockSecureStorage secureStorage;
  late _MockConnectivity connectivity;
  final Map<String, String> secureStore = {};

  setUp(() async {
    secureStore.clear();
    SharedPreferences.setMockInitialValues({});
    final sp = await SharedPreferences.getInstance();
    secureStorage = _MockSecureStorage();
    when(() => secureStorage.read(key: any(named: 'key'))).thenAnswer(
      (inv) async => secureStore[inv.namedArguments[#key] as String],
    );
    when(() => secureStorage.write(
          key: any(named: 'key'),
          value: any(named: 'value'),
        )).thenAnswer((inv) async {
      secureStore[inv.namedArguments[#key] as String] =
          inv.namedArguments[#value] as String;
    });
    when(() => secureStorage.delete(key: any(named: 'key'))).thenAnswer((inv) async {
      secureStore.remove(inv.namedArguments[#key] as String);
    });

    connectivity = _MockConnectivity();
    when(() => connectivity.checkConnectivity())
        .thenAnswer((_) async => ConnectivityResult.wifi);

    preferences = AppPreferences(sp, secureStorage);
  });

  group('ApiClient.login', () {
    test('too many tries gives the minutes to wait, or none when the gateway refused', () async {
      Future<Failure?> refused(http.Response answer) async {
        final result = await ApiClient(
          preferences: preferences,
          client: MockClient((_) async => answer),
          connectivity: connectivity,
        ).login(tenant: 'demo', username: 'rina', password: 'wrong');
        return result.fold((failure) => failure, (_) => null);
      }

      final api = await refused(http.Response('{"detail":"x"}', 429, headers: {'retry-after': '841'}));
      expect((api! as RateLimitFailure).minutes, 15);
      final gateway = await refused(http.Response('<html>429</html>', 429));
      expect((gateway! as RateLimitFailure).minutes, isNull);
    });

    test('posts username and password to /v1/tenant/auth/login with X-Shopper-Tenant and decodes JWT', () async {
      final futureExp = DateTime.now().toUtc().add(const Duration(hours: 2)).millisecondsSinceEpoch ~/ 1000;
      final jwt = _makeJwt({
        'uid': 'staff-1',
        'tid': 'tenant-1',
        'role': 'cashier',
        'exp': futureExp,
      });

      late http.Request captured;
      final client = MockClient((request) async {
        captured = request;
        return http.Response(
          json.encode({'access_token': jwt, 'token_type': 'bearer'}),
          200,
        );
      });

      final apiClient = ApiClient(
        client: client,
        preferences: preferences,
        connectivity: connectivity,
      );
      final authRepo = AuthRepositoryImpl(
        apiClient: apiClient,
        preferences: preferences,
      );

      final result = await authRepo.login(
        tenant: 'demo',
        username: 'cashier1',
        password: 'secret',
      );

      expect(captured.url.path, endsWith('/v1/tenant/auth/login'));
      expect(captured.headers['X-Shopper-Tenant'], 'demo');
      expect(json.decode(captured.body), {'username': 'cashier1', 'password': 'secret'});

      expect(result.isRight(), isTrue);
      final token = result.getOrElse(() => throw AssertionError());
      expect(token.accessToken, jwt);
      expect(token.refreshToken, isNull);
      expect(token.isExpired, isFalse);

      final userResult = await authRepo.getCurrentUser();
      expect(userResult.isRight(), isTrue);
      final user = userResult.getOrElse(() => throw AssertionError());
      expect(user.id, 'staff-1');
      expect(user.name, 'cashier1');
      expect(user.role, 'cashier');
      expect(user.email, '');

      authRepo.dispose();
    });

    test('401 clears stored token and returns AuthFailure', () async {
      final futureExp = DateTime.now().toUtc().add(const Duration(hours: 1)).millisecondsSinceEpoch ~/ 1000;
      final jwt = _makeJwt({'uid': 'u1', 'role': 'cashier', 'exp': futureExp});
      await preferences.setTenantCode('demo');
      await preferences.setUsername('cashier1');
      await preferences.saveAuthToken(
        (await ApiClient(
          client: MockClient((_) async => http.Response(json.encode({'access_token': jwt}), 200)),
          preferences: preferences,
          connectivity: connectivity,
        ).login(tenant: 'demo', username: 'cashier1', password: 'pw'))
            .getOrElse(() => throw AssertionError()),
      );

      final client = MockClient((_) async => http.Response('{"detail":"Invalid token"}', 401));
      final apiClient = ApiClient(
        client: client,
        preferences: preferences,
        connectivity: connectivity,
      );

      final res = await apiClient.fetchPosCatalog();
      expect(res.isLeft(), isTrue);
      res.fold(
        (failure) => expect(failure, isA<AuthFailure>()),
        (_) => fail('Expected AuthFailure'),
      );
      expect(await preferences.getAuthToken(), isNull);
    });

    test('any answer of the API counts as reachable, a gateway error or none does not', () async {
      Future<bool> reachable(Future<http.Response> Function(http.Request) server) => ApiClient(
            client: MockClient(server),
            preferences: preferences,
            connectivity: connectivity,
          ).isServerReachable();
      await preferences.setTenantCode('demo');
      Uri? asked;

      expect(await reachable((r) async {
        asked = r.url;
        return http.Response('{}', 404);
      }), isTrue);
      expect(asked!.path, endsWith('/v1/ping'));
      expect(await reachable((_) async => http.Response('', 502)), isFalse);
      expect(await reachable((_) async => throw const SocketException('down')), isFalse);
    });

    test('a logout while a catalog answer is saved keeps nothing after it', () async {
      await preferences.setTenantCode('shop-a');
      final database = _SignsOutWithCustomers(preferences.clearTenantContext);
      addTearDown(database.close);
      final apiClient = ApiClient(
        client: MockClient((_) async => http.Response(
              json.encode({'customers': <dynamic>[], 'products': <dynamic>[], 'cashier_discount_limit_pct': 5}),
              200,
            )),
        preferences: preferences,
        connectivity: connectivity,
        database: database,
      );

      expect((await apiClient.fetchPosCatalog()).isLeft(), isTrue);
      expect(await preferences.getDiscountLimit(), isNull);
    });

    test('a catalog answer that arrives after logout keeps nothing', () async {
      await preferences.setTenantCode('shop-a');
      final database = createTestDatabase();
      addTearDown(database.close);
      final apiClient = ApiClient(
        client: MockClient((_) async {
          await preferences.clearTenantContext();
          return http.Response(
            json.encode({
              'server_time': '2026-12-29T09:00:00Z',
              'branch_id': 'old-branch',
              'customers': [
                {'id': 'c1', 'code': 'C1', 'name_en': 'Old', 'phone': '01700000000', 'due': 5}
              ],
              'products': <dynamic>[],
            }),
            200,
          );
        }),
        preferences: preferences,
        connectivity: connectivity,
        database: database,
      );

      expect((await apiClient.fetchPosCatalog()).isLeft(), isTrue);
      expect(await preferences.getBranchId(), isNull);
      expect(await database.select(database.tillCustomers).get(), isEmpty);
    });

    test('failed login does not overwrite existing tenant_code', () async {
      await preferences.setTenantCode('goodshop');
      final client = MockClient((request) async {
        expect(request.headers['X-Shopper-Tenant'], 'badshop');
        return http.Response('{"detail":"Invalid credentials"}', 401);
      });

      final apiClient = ApiClient(
        client: client,
        preferences: preferences,
        connectivity: connectivity,
      );

      final res = await apiClient.login(
        tenant: 'badshop',
        username: 'cashier1',
        password: 'wrong',
      );
      expect(res.isLeft(), isTrue);
      expect(await preferences.getTenantCode(), 'goodshop');
    });

    test('logout clears token, username, tenant_code, and branch_id', () async {
      await preferences.setTenantCode('shop-a');
      await preferences.setBranchId('branch-a');
      await preferences.setUsername('cashier1');
      final futureExp = DateTime.now().toUtc().add(const Duration(hours: 1)).millisecondsSinceEpoch ~/ 1000;
      final jwt = _makeJwt({'uid': 'u1', 'role': 'cashier', 'exp': futureExp});

      final apiClient = ApiClient(
        client: MockClient((_) async => http.Response(json.encode({'access_token': jwt}), 200)),
        preferences: preferences,
        connectivity: connectivity,
      );
      final authRepo = AuthRepositoryImpl(
        apiClient: apiClient,
        preferences: preferences,
      );
      await authRepo.login(tenant: 'shop-a', username: 'cashier1', password: 'pw');
      expect(await preferences.getTenantCode(), 'shop-a');
      expect(await preferences.getBranchId(), 'branch-a');

      final out = await authRepo.logout();
      expect(out.isRight(), isTrue);
      expect(await preferences.getAuthToken(), isNull);
      expect(await preferences.getUsername(), isNull);
      expect(await preferences.getTenantCode(), isNull);
      expect(await preferences.getBranchId(), isNull);

      authRepo.dispose();
    });

    test('expired stored token clears token and returns AuthFailure on API calls', () async {
      final pastExp = DateTime.now().toUtc().subtract(const Duration(minutes: 5)).millisecondsSinceEpoch ~/ 1000;
      final expiredJwt = _makeJwt({'uid': 'u1', 'role': 'cashier', 'exp': pastExp});
      await preferences.setTenantCode('demo');
      final apiClient = ApiClient(
        client: MockClient((_) async => http.Response(json.encode({'access_token': expiredJwt}), 200)),
        preferences: preferences,
        connectivity: connectivity,
      );
      final authRepo = AuthRepositoryImpl(
        apiClient: apiClient,
        preferences: preferences,
      );
      await authRepo.login(tenant: 'demo', username: 'cashier1', password: 'pw');

      final res = await apiClient.fetchPosCatalog();
      expect(res.isLeft(), isTrue);
      res.fold(
        (failure) => expect(failure, isA<AuthFailure>()),
        (_) => fail('Expected AuthFailure'),
      );
      expect(await preferences.getAuthToken(), isNull);
      authRepo.dispose();
    });

    group('cold start with an expired token', () {
      late ApiClient apiClient;

      Future<AuthRepositoryImpl> signInThenExpire() async {
        final pastExp = DateTime.now().toUtc().subtract(const Duration(minutes: 5)).millisecondsSinceEpoch ~/ 1000;
        final expiredJwt = _makeJwt({'uid': 'u1', 'role': 'cashier', 'exp': pastExp});
        apiClient = ApiClient(
          client: MockClient((_) async => http.Response(json.encode({'access_token': expiredJwt}), 200)),
          preferences: preferences,
          connectivity: connectivity,
        );
        final first = AuthRepositoryImpl(apiClient: apiClient, preferences: preferences);
        await first.login(tenant: 'demo', username: 'cashier1', password: 'pw');
        first.dispose();
        // A new repository stands for the app starting again.
        final repo = AuthRepositoryImpl(apiClient: apiClient, preferences: preferences);
        await Future<void>.delayed(Duration.zero);
        return repo;
      }

      test('offline: opens in offline-only mode and keeps the token', () async {
        final repo = await signInThenExpire();
        when(() => connectivity.checkConnectivity())
            .thenAnswer((_) async => ConnectivityResult.none);

        final status = await repo.sessionStatus();
        expect(status.getOrElse(() => SessionStatus.none), SessionStatus.offlineOnly);
        expect(await preferences.getAuthToken(), isNotNull);
        expect(await preferences.getTenantCode(), 'demo');

        // Network back: the first API call ends the session so the user signs in to sync.
        when(() => connectivity.checkConnectivity())
            .thenAnswer((_) async => ConnectivityResult.wifi);
        final expiredSignals = <bool>[];
        final sub = repo.authStateChanges.listen(expiredSignals.add);
        final res = await apiClient.fetchPosCatalog();
        await Future<void>.delayed(Duration.zero);
        expect(res.fold((f) => f, (_) => null), isA<AuthFailure>());
        expect(expiredSignals.last, isFalse);
        expect(await preferences.getAuthToken(), isNull);
        await sub.cancel();
        repo.dispose();
      });

      test('online: clears the expired token and asks for login', () async {
        final repo = await signInThenExpire();

        final status = await repo.sessionStatus();
        expect(status.getOrElse(() => SessionStatus.offlineOnly), SessionStatus.none);
        expect(await preferences.getAuthToken(), isNull);
        repo.dispose();
      });

      test('no stored token: no session even when offline', () async {
        when(() => connectivity.checkConnectivity())
            .thenAnswer((_) async => ConnectivityResult.none);
        final repo = AuthRepositoryImpl(
          apiClient: ApiClient(
            client: MockClient((_) async => http.Response('{}', 200)),
            preferences: preferences,
            connectivity: connectivity,
          ),
          preferences: preferences,
        );

        final status = await repo.sessionStatus();
        expect(status.getOrElse(() => SessionStatus.active), SessionStatus.none);
        repo.dispose();
      });
    });

    test('logout and cross-tenant login wipe prior shop SQLite data', () async {
      final db = createTestDatabase();
      addTearDown(() async => await db.close());

      final futureExp = DateTime.now().toUtc().add(const Duration(hours: 1)).millisecondsSinceEpoch ~/ 1000;
      final jwt = _makeJwt({'uid': 'u1', 'role': 'cashier', 'exp': futureExp});
      final apiClient = ApiClient(
        client: MockClient((_) async => http.Response(json.encode({'access_token': jwt}), 200)),
        preferences: preferences,
        connectivity: connectivity,
      );
      final authRepo = AuthRepositoryImpl(
        apiClient: apiClient,
        preferences: preferences,
        database: db,
      );

      await authRepo.login(tenant: 'shop-a', username: 'cashier1', password: 'pw');
      await db.insertProduct(ProductsCompanion(
        id: const Value('prod-a'),
        nameEn: const Value('Shop A Item'),
        price: const Value(10.0),
        stockQuantity: const Value(5),
        createdAt: Value(DateTime.utc(2026, 12, 1)),
        updatedAt: Value(DateTime.utc(2026, 12, 1)),
      ));
      expect((await db.getAllProducts()).length, 1);

      await authRepo.logout();
      expect(await db.getAllProducts(), isEmpty);

      // Simulate session expiry without explicit logout, then login into shop-b
      await authRepo.login(tenant: 'shop-a', username: 'cashier1', password: 'pw');
      await preferences.setBranchId('branch-a');
      await db.insertProduct(ProductsCompanion(
        id: const Value('prod-a2'),
        nameEn: const Value('Shop A Item 2'),
        price: const Value(15.0),
        stockQuantity: const Value(3),
        createdAt: Value(DateTime.utc(2026, 12, 1)),
        updatedAt: Value(DateTime.utc(2026, 12, 1)),
      ));
      await preferences.clearAuthToken();

      await authRepo.login(tenant: 'shop-b', username: 'cashier2', password: 'pw');
      expect(await db.getAllProducts(), isEmpty);
      expect(await preferences.getBranchId(), isNull);
      expect(await preferences.getTenantCode(), 'shop-b');

      authRepo.dispose();
    });

    test('logout and shop switch are refused while sales or stock changes are unsynced', () async {
      final db = createTestDatabase();
      addTearDown(() async => await db.close());

      final futureExp = DateTime.now().toUtc().add(const Duration(hours: 1)).millisecondsSinceEpoch ~/ 1000;
      final jwt = _makeJwt({'uid': 'u1', 'role': 'cashier', 'exp': futureExp});
      var loginCalls = 0;
      final apiClient = ApiClient(
        client: MockClient((_) async {
          loginCalls++;
          return http.Response(json.encode({'access_token': jwt}), 200);
        }),
        preferences: preferences,
        connectivity: connectivity,
      );
      final authRepo = AuthRepositoryImpl(
        apiClient: apiClient,
        preferences: preferences,
        database: db,
      );
      addTearDown(authRepo.dispose);

      await authRepo.login(tenant: 'shop-a', username: 'cashier1', password: 'pw');
      await db.insertOrder(OrdersCompanion.insert(
        id: 'offline-1',
        orderNumber: 'OFF-1',
        subtotal: 50.0,
        total: 50.0,
        status: 'completed',
        paymentStatus: 'paid',
        createdAt: DateTime.utc(2026, 12, 1),
        updatedAt: DateTime.utc(2026, 12, 1),
      ));

      final out = await authRepo.logout();
      expect(out.isLeft(), isTrue);
      out.fold((f) => expect(f, isA<BusinessLogicFailure>()), (_) => fail('logout should be refused'));
      expect(await preferences.getAuthToken(), isNotNull);
      expect(await db.getAllOrders(), hasLength(1));

      // Session expiry keeps the order; logging in to another shop must not wipe it.
      await preferences.clearAuthToken();
      final callsBefore = loginCalls;
      final other = await authRepo.login(tenant: 'shop-b', username: 'cashier2', password: 'pw');
      expect(other.isLeft(), isTrue);
      expect(loginCalls, callsBefore);
      expect(await db.getAllOrders(), hasLength(1));
      expect(await preferences.getTenantCode(), 'shop-a');

      // The same shop can still log in to sync.
      final same = await authRepo.login(tenant: 'shop-a', username: 'cashier1', password: 'pw');
      expect(same.isRight(), isTrue);

      // Once synced, logout goes through.
      await db.update(db.orders).write(const OrdersCompanion(isSynced: Value(true)));
      await db.insertAdjustment(StockAdjustmentsCompanion.insert(
        id: '00000000-0000-4000-8000-000000000001',
        sku: 'SKU-1',
        quantity: -1,
        type: 'damage',
        createdAt: DateTime.utc(2026, 12, 1),
      ));
      expect((await authRepo.logout()).isLeft(), isTrue);
      await db.markAdjustmentSynced('00000000-0000-4000-8000-000000000001');
      expect((await authRepo.logout()).isRight(), isTrue);
      expect(await db.getAllOrders(), isEmpty);
    });

    test('a stock change refused to a cashier waits through logout for a manager of the same shop', () async {
      final db = createTestDatabase();
      addTearDown(() async => await db.close());
      final exp = DateTime.now().toUtc().add(const Duration(hours: 1)).millisecondsSinceEpoch ~/ 1000;
      var role = 'cashier';
      var adjustCalls = 0;
      final apiClient = ApiClient(
        client: MockClient((request) async {
          if (request.url.path.endsWith('/inventory/adjust')) {
            adjustCalls++;
            return http.Response('{"detail": "x"}', role == 'manager' ? 200 : 403);
          }
          if (request.url.path.contains('/auth/login')) {
            return http.Response(json.encode({'access_token': _makeJwt({'uid': role, 'role': role, 'exp': exp})}), 200);
          }
          return http.Response('{"detail": "x"}', 500);
        }),
        preferences: preferences,
        connectivity: connectivity,
      );
      final authRepo = AuthRepositoryImpl(apiClient: apiClient, preferences: preferences, database: db);
      addTearDown(authRepo.dispose);
      final products = ProductRepositoryImpl(apiClient: apiClient, database: db);
      Future<List<String>> waiting() async => (await db.getUnsyncedAdjustments()).map((a) => a.id).toList();

      await authRepo.login(tenant: 'shop-a', username: 'cashier1', password: 'pw');
      expect(await signedInRole(preferences), 'cashier');
      await db.insertAdjustment(StockAdjustmentsCompanion.insert(
        id: '00000000-0000-4000-8000-000000000001', sku: 'SKU-1', quantity: 1, type: 'damage', createdAt: DateTime.utc(2026, 12, 1),
      ));
      expect((await authRepo.logout()).isLeft(), isTrue, reason: 'not tried yet, so it may still be sent');

      await products.syncAdjustments();
      expect(adjustCalls, 1);

      // An unsynced sale still blocks logout.
      await db.insertOrder(OrdersCompanion.insert(
        id: 'o1', orderNumber: 'OFF-1', subtotal: 50.0, total: 50.0, status: 'completed', paymentStatus: 'paid',
        createdAt: DateTime.utc(2026, 12, 1), updatedAt: DateTime.utc(2026, 12, 1),
      ));
      expect((await authRepo.logout()).isLeft(), isTrue);
      await db.update(db.orders).write(const OrdersCompanion(isSynced: Value(true)));

      expect((await authRepo.logout()).isRight(), isTrue);
      expect(await preferences.getAuthToken(), isNull);
      expect(await db.getAllOrders(), isEmpty);
      expect(await waiting(), ['00000000-0000-4000-8000-000000000001']);

      // Another shop is refused, and must not wipe it.
      expect((await authRepo.login(tenant: 'shop-b', username: 'x', password: 'pw')).isLeft(), isTrue);
      expect(await waiting(), ['00000000-0000-4000-8000-000000000001']);

      role = 'manager';
      expect((await authRepo.login(tenant: 'shop-a', username: 'boss', password: 'pw')).isRight(), isTrue);
      expect(await waiting(), ['00000000-0000-4000-8000-000000000001']);
      expect(db.refusedAdjustments.value, isEmpty);
      // Opening the products is enough to send it.
      await products.getProducts();
      expect(adjustCalls, 2);
      expect(await waiting(), isEmpty);
    });

    test('logout with discardUnsynced deletes unsynced sales and signs out', () async {
      final db = createTestDatabase();
      addTearDown(() async => await db.close());

      final futureExp = DateTime.now().toUtc().add(const Duration(hours: 1)).millisecondsSinceEpoch ~/ 1000;
      final jwt = _makeJwt({'uid': 'u1', 'role': 'cashier', 'exp': futureExp});
      final authRepo = AuthRepositoryImpl(
        apiClient: ApiClient(
          client: MockClient((_) async => http.Response(json.encode({'access_token': jwt}), 200)),
          preferences: preferences,
          connectivity: connectivity,
        ),
        preferences: preferences,
        database: db,
      );
      addTearDown(authRepo.dispose);

      await authRepo.login(tenant: 'shop-a', username: 'cashier1', password: 'pw');
      await db.insertOrder(OrdersCompanion.insert(
        id: 'rejected-1',
        orderNumber: 'OFF-1',
        subtotal: 50.0,
        total: 50.0,
        status: 'completed',
        paymentStatus: 'paid',
        createdAt: DateTime.utc(2026, 12, 1),
        updatedAt: DateTime.utc(2026, 12, 1),
      ));
      expect((await authRepo.logout()).isLeft(), isTrue);

      final out = await authRepo.logout(discardUnsynced: true);
      expect(out.isRight(), isTrue);
      expect(await db.getAllOrders(), isEmpty);
      expect(await preferences.getAuthToken(), isNull);
      expect(await preferences.getLastTenantCode(), isNull);
    });
  });

  group('ApiClient.ownerShops', () {
    test('signs in on the root domain, lists shops, and stores nothing', () async {
      final requests = <http.Request>[];
      final client = MockClient((request) async {
        requests.add(request);
        if (request.url.path.endsWith('/v1/admin/login')) {
          return http.Response(json.encode({'access_token': 'owner.jwt.sig'}), 200);
        }
        return http.Response.bytes(
          utf8.encode(json.encode({
            'items': [
              {'subdomain': 'demo', 'display_name_en': 'Demo Shop', 'status': 'active'},
              {'subdomain': 'old', 'display_name_en': null, 'status': 'suspended'},
            ],
          })),
          200,
        );
      });
      final apiClient = ApiClient(client: client, preferences: preferences, connectivity: connectivity);

      final res = await apiClient.ownerShops(username: ' shalin ', password: 'pw');

      expect(requests, hasLength(2));
      expect(requests[0].url.toString(), 'https://shop.example/api/v1/admin/login');
      expect(requests[0].headers.containsKey('X-Shopper-Tenant'), isFalse);
      expect(json.decode(requests[0].body), {'username': 'shalin', 'password': 'pw'});
      expect(requests[1].url.path, endsWith('/v1/admin/tenants'));
      expect(requests[1].headers['Authorization'], 'Bearer owner.jwt.sig');
      final shops = res.getOrElse(() => throw AssertionError());
      expect(shops.map((s) => [s.code, s.name, s.status]), [
        ['demo', 'Demo Shop', 'active'],
        ['old', 'old', 'suspended'],
      ]);
      expect(await preferences.getAuthToken(), isNull);
      expect(await preferences.getTenantCode(), isNull);
    });

    test('a wrong password returns AuthFailure without listing shops', () async {
      var calls = 0;
      final apiClient = ApiClient(
        client: MockClient((_) async {
          calls++;
          return http.Response('{"detail":"Invalid credentials"}', 401);
        }),
        preferences: preferences,
        connectivity: connectivity,
      );

      final res = await apiClient.ownerShops(username: 'shalin', password: 'bad');

      expect(res.fold((f) => f, (_) => null), isA<AuthFailure>());
      expect(calls, 1);
    });

    test('offline returns NetworkFailure', () async {
      when(() => connectivity.checkConnectivity())
          .thenAnswer((_) async => ConnectivityResult.none);
      final apiClient = ApiClient(
        client: MockClient((_) async => fail('no request expected')),
        preferences: preferences,
        connectivity: connectivity,
      );
      final res = await apiClient.ownerShops(username: 'shalin', password: 'pw');
      expect(res.fold((f) => f, (_) => null), isA<NetworkFailure>());
    });
  });

  group('ApiClient.fetchPosCatalog', () {
    test('maps numeric and Decimal-string fields, decodes UTF-8 Bangla, and stores branch_id', () async {
      await preferences.setTenantCode('demo');
      final client = MockClient((request) async {
        expect(request.url.path, endsWith('/v1/tenant/pos/sync'));
        return http.Response.bytes(
          utf8.encode(
            json.encode({
              'branch_id': 'branch-99',
              'default_vat_rate_pct': '7.50',
              'sale_line_decimals': 1,
              'bill_total_decimals': 0,
              'buyer_number_from': '300000.00',
              'bangla_qr': '000201',
              'catalog_note_hours': 2,
              'catalog_warn_hours': 48,
              'phone_sale_days': 90,
              'shop': {
                'bn': {'name': 'রহিম স্টোর'},
              },
              'categories': [
                {'id': 'cat-1', 'name_en': 'Beverages', 'name_bn': 'পানীয়'},
              ],
              'products': [
                {
                  'id': 'prod-1',
                  'category_id': 'cat-1',
                  'sku': 'SKU-1',
                  'name_en': 'Green Tea',
                  'name_bn': 'সবুজ চা',
                  'sell_price': '125.50',
                  'brand': 'Mirzapore',
                  'manufacturer': 'Ispahani',
                  'vat_rate_pct': '15.0',
                  'barcode': '89012345',
                  'stock_quantity': '12.5000',
                  'reorder_level': '2.5000',
                  'warranty_months': 12,
                  'has_serials': true,
                  'unit': 'kg',
                  'allow_decimal': true,
                  'packs': [
                    {'id': 'k1', 'name_en': 'sack', 'name_bn': 'বস্তা', 'factor': '50.0000', 'sell_price': null, 'barcode': 'SACK50'},
                  ],
                },
                {
                  'id': 'prod-2',
                  'category_id': null,
                  'sku': 'SKU-2',
                  'name_en': 'Water',
                  'sell_price': 20,
                  'vat_rate_pct': 0,
                  'stock_quantity': 5,
                  'warranty_months': null,
                },
              ],
            }),
          ),
          200,
        );
      });

      final apiClient = ApiClient(
        client: client,
        preferences: preferences,
        connectivity: connectivity,
      );

      expect((await preferences.getSaleLineDecimals(), await preferences.getBillTotalDecimals()), (2, 2));
      final result = await apiClient.fetchPosCatalog();
      expect(result.isRight(), isTrue);
      expect(await preferences.getBranchId(), 'branch-99');
      expect(await preferences.getDefaultVatRate(), 7.5);
      expect((await preferences.getSaleLineDecimals(), await preferences.getBillTotalDecimals()), (1, 0));
      expect((await preferences.getCatalogNoteHours(), await preferences.getCatalogWarnHours()), (2, 48));
      expect(preferences.phoneSaleDays, 90);
      expect(await preferences.getBuyerNumberFrom(), 300000);
      expect(await preferences.getBanglaQr(), '000201');
      expect(await preferences.getShopPapers(), {
        'bn': {'name': 'রহিম স্টোর'},
      });

      final products = result.getOrElse(() => throw AssertionError()).products;
      expect(products.length, 2);

      expect(products[0].nameEn, 'Green Tea');
      expect((products[0].minStockLevel, products[1].minStockLevel), (2.5, null));
      expect((products[0].warrantyMonths, products[1].warrantyMonths), (12, 0));
      expect((products[0].hasSerials, products[1].hasSerials), (true, false));
      expect(products[0].nameBn, 'সবুজ চা');
      expect(products[0].category, 'Beverages');
      expect((products[0].brand, products[0].manufacturer), ('Mirzapore', 'Ispahani'));
      expect(products[1].manufacturer, isNull);
      expect(products[0].price, 125.50);
      expect(products[0].sellPrice, 125.50);
      expect(products[0].taxRate, 15.0);
      expect(products[0].isTaxable, isTrue);
      expect(products[0].stockQuantity, 12.5);
      expect((products[0].unit, products[0].allowDecimal), ('kg', true));
      expect(products[0].packs.single, const ProductPack(id: 'k1', nameEn: 'sack', nameBn: 'বস্তা', factor: 50, barcode: 'SACK50'));
      expect(products[0].packs.single.pricedFor(products[0]).sellPrice, 6275);
      expect(products[1].allowDecimal, isFalse);
      expect(products[1].packs, isEmpty);

      expect(products[1].category, isNull);
      expect(products[1].price, 20.0);
      expect(products[1].taxRate, 0.0);
      expect(products[1].isTaxable, isFalse);
      expect(products[1].stockQuantity, 5);
    });
  });

  testWidgets('a server that never answers ends as a network failure', (tester) async {
    await preferences.setTenantCode('demo');
    final client = ApiClient(
      client: MockClient((_) => Completer<http.Response>().future),
      preferences: preferences,
      connectivity: connectivity,
    );
    Object? settings;
    Object? sync;
    client.fetchTenantSettings().then((r) => settings = r.fold((f) => f, (_) => null)).ignore();
    client.offlinePunchOrders(const []).then((r) => sync = r.fold((f) => f, (_) => null)).ignore();
    await tester.pump();
    await tester.pump(kRequestTimeout);
    await tester.pump();
    expect(settings, isA<NetworkFailure>());
    expect(sync, isNull);
    await tester.pump(kSlowRequestTimeout);
    await tester.pump();
    expect(sync, isA<NetworkFailure>());
  });
}
