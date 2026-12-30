import 'dart:convert';

import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:shopper_mobile/data/repositories/product_repository_impl.dart';
import 'package:shopper_mobile/data/sources/local/database/app_database.dart' hide Product;
import 'package:shopper_mobile/data/sources/local/preferences/app_preferences.dart';
import 'package:shopper_mobile/data/sources/remote/api_client.dart';
import 'package:shopper_mobile/domain/entities/product.dart';

import '../../helpers/test_database.dart';

class _MockSecureStorage extends Mock implements FlutterSecureStorage {}

class _MockConnectivity extends Mock implements Connectivity {}

Map<String, dynamic> _product(int i, {String? name, String category = 'c1'}) => {
      'id': 'p$i',
      'name_en': name ?? 'Item ${i.toString().padLeft(5, '0')}',
      'sku': 'SKU-$i',
      'barcode': '88${i.toString().padLeft(8, '0')}',
      'sell_price': '10.00',
      'stock_quantity': '5',
      'category_id': category,
    };

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  late AppDatabase database;
  late AppPreferences preferences;
  late ProductRepositoryImpl repository;
  late List<String?> sent;
  late Map<String, dynamic> answer;

  Map<String, dynamic> payload(List<Map<String, dynamic>> products,
          {String serverTime = 't1', String branch = 'b1', Map<String, dynamic>? removed}) =>
      {
        'server_time': serverTime,
        'branch_id': branch,
        'products': products,
        'categories': [
          {'id': 'c1', 'name_en': 'Grocery'},
          {'id': 'c2', 'name_en': 'Drinks'},
        ],
        'removed': removed ?? {'products': [], 'categories': []},
      };

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    final secureStorage = _MockSecureStorage();
    when(() => secureStorage.read(key: any(named: 'key'))).thenAnswer((_) async => null);
    final connectivity = _MockConnectivity();
    when(() => connectivity.checkConnectivity())
        .thenAnswer((_) async => ConnectivityResult.wifi);
    preferences = AppPreferences(await SharedPreferences.getInstance(), secureStorage);
    await preferences.setTenantCode('demo');
    database = createTestDatabase();
    sent = [];
    repository = ProductRepositoryImpl(
      database: database,
      preferences: preferences,
      apiClient: ApiClient(
        preferences: preferences,
        database: database,
        connectivity: connectivity,
        client: MockClient((request) async {
          sent.add(request.url.queryParameters['since']);
          return http.Response.bytes(utf8.encode(json.encode(answer)), 200);
        }),
      ),
    );
  });

  tearDown(() => database.close());

  Future<List<Product>> load({
    String? searchQuery,
    String? category,
    int? limit,
    int? offset,
    bool refreshAll = false,
  }) async =>
      (await repository.getProducts(
        searchQuery: searchQuery,
        category: category,
        limit: limit,
        offset: offset,
        refreshAll: refreshAll,
      ))
          .getOrElse(() => throw StateError('no products'));

  test('5,000 products are all found, and a barcode finds its product', () async {
    answer = payload([for (var i = 0; i < 5000; i++) _product(i)]);

    expect(await load(), hasLength(5000));
    final found = await repository.searchProducts('8800004999');
    expect(found.getOrElse(() => []).map((p) => p.id), ['p4999']);
    expect((await load(searchQuery: 'sku-4321')).map((p) => p.id), ['p4321']);
    expect((await load(limit: 2, offset: 4000)).map((p) => p.id), ['p4000', 'p4001']);
  });

  test('a search takes % and _ as they are written', () async {
    answer = payload([_product(1, name: 'Soap 50% off'), _product(2, name: 'Soap 500')]);

    expect((await load(searchQuery: '50%')).map((p) => p.id), ['p1']);
    expect(await load(searchQuery: 'so_p'), isEmpty);
  });

  test('the next sync asks for changes only, and applies changed and removed rows', () async {
    answer = payload([_product(1), _product(2), _product(3, category: 'c2')]);
    await load();

    answer = payload(
      [_product(1, name: 'Renamed')],
      serverTime: '2026-12-30T10:00:00+06:00',
      removed: {
        'products': ['p2'],
        'categories': ['c2'],
      },
    )..['categories'] = [
        {'id': 'c1', 'name_en': 'Food'},
      ];
    final products = await load();

    expect(products.map((p) => p.id), unorderedEquals(['p1', 'p3']));
    final byId = {for (final p in products) p.id: p};
    expect(byId['p1']!.nameEn, 'Renamed');
    expect(byId['p1']!.category, 'Food');
    expect(byId['p3']!.category, isNull);
    expect((await load(category: 'food')).map((p) => p.id), ['p1']);

    await load();
    expect(sent, [null, 't1', '2026-12-30T10:00:00+06:00', '2026-12-30T10:00:00+06:00']);
  });

  test('a renamed category renames the products that did not change', () async {
    answer = payload([_product(1)]);
    await load();

    answer = payload([], serverTime: 't2')..['categories'] = [
        {'id': 'c1', 'name_en': 'Food'},
      ];

    expect((await load()).single.category, 'Food');
  });

  test('"refresh all", another branch and another shop download everything', () async {
    answer = payload([_product(1), _product(2)]);
    await load();

    answer = payload([_product(1)], serverTime: 't2');
    expect((await load(refreshAll: true)).map((p) => p.id), ['p1']);
    expect(sent, [null, null]);

    // The till moved to another branch: the changes answered are not enough.
    answer = payload([_product(3)], serverTime: 't3', branch: 'b2');
    expect((await load()).map((p) => p.id), ['p3']);
    expect(sent.skip(2), ['t2', null]);

    await preferences.clearTenantContext();
    await database.clearTenantData();
    await preferences.setTenantCode('other');
    await load();
    expect(sent.last, isNull);
  });
}
