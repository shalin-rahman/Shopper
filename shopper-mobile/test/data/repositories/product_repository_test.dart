import 'package:dartz/dartz.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:shopper_mobile/core/error/failures.dart';
import 'package:shopper_mobile/data/repositories/product_repository_impl.dart';
import 'package:shopper_mobile/data/sources/local/database/app_database.dart' hide Product;
import 'package:shopper_mobile/data/sources/local/preferences/app_preferences.dart';
import 'package:shopper_mobile/data/sources/remote/pos_catalog.dart';
import 'package:drift/drift.dart' hide isNull, isNotNull;
import 'package:drift/native.dart';

import '../../helpers/test_database.dart';
import 'package:shopper_mobile/domain/entities/product.dart';
import '../../helpers/demo_data.dart';
import '../../helpers/mocks.dart';

class _SignsOutWhileSaving extends AppDatabase {
  _SignsOutWhileSaving(this.signOut) : super.forTesting(NativeDatabase.memory());
  final Future<void> Function() signOut;

  @override
  Future<void> applyCatalog({
    required bool full,
    required List<ProductsCompanion> changed,
    required Map<String, String> categories,
    List<String> removedProducts = const [],
    List<String> removedCategories = const [],
  }) async {
    await signOut();
  }
}

void main() {
  late AppDatabase database;
  late MockApiClient mockApiClient;
  late ProductRepositoryImpl repository;

  setUpAll(() {
    // Register fallback values for mocktail
    registerFallbackValue(null);
  });

  setUp(() {
    database = createTestDatabase();
    mockApiClient = MockApiClient();
    repository = ProductRepositoryImpl(
      apiClient: mockApiClient,
      database: database,
    );

    // Stub API to return a failure -> repo will fallback to local DB
    when(() => mockApiClient.fetchPosCatalog(since: any(named: 'since'))).thenAnswer(
      (_) async => const Left(ServerFailure('No network')),
    );
  });

  tearDown(() async {
    await database.close();
  });

  group('ProductRepositoryImpl - Local DB', () {
    test('insert and get all products returns both products', () async {
      // 1. Seed sample products directly into in-memory DB
      await database.insertProducts([
        ProductsCompanion(
          id: Value(DemoData.sampleProduct1.id),
          nameEn: Value(DemoData.sampleProduct1.nameEn),
          price: Value(DemoData.sampleProduct1.price),
          stockQuantity: Value(DemoData.sampleProduct1.stockQuantity),
          isActive: Value(DemoData.sampleProduct1.isActive),
          isTaxable: Value(DemoData.sampleProduct1.isTaxable),
          category: Value(DemoData.sampleProduct1.category),
          brand: Value(DemoData.sampleProduct1.brand),
          barcode: Value(DemoData.sampleProduct1.barcode),
          createdAt: Value(DemoData.sampleProduct1.createdAt),
          updatedAt: Value(DemoData.sampleProduct1.updatedAt),
        ),
        ProductsCompanion(
          id: Value(DemoData.sampleProduct2.id),
          nameEn: Value(DemoData.sampleProduct2.nameEn),
          price: Value(DemoData.sampleProduct2.price),
          stockQuantity: Value(DemoData.sampleProduct2.stockQuantity),
          isActive: Value(DemoData.sampleProduct2.isActive),
          isTaxable: Value(DemoData.sampleProduct2.isTaxable),
          category: Value(DemoData.sampleProduct2.category),
          brand: Value(DemoData.sampleProduct2.brand),
          barcode: Value(DemoData.sampleProduct2.barcode),
          createdAt: Value(DemoData.sampleProduct2.createdAt),
          updatedAt: Value(DemoData.sampleProduct2.updatedAt),
        ),
      ]);

      // 2. Fetch via repository (will fallback to local due to stubbed failure)
      final result = await repository.getProducts();

      // 3. Verify
      result.fold(
        (failure) => fail('Should not fail: $failure'),
        (products) {
          expect(products.length, 2);
          expect(products.map((p) => p.id), containsAll([
            DemoData.sampleProduct1.id,
            DemoData.sampleProduct2.id,
          ]));
        },
      );
    });

    test('searchProducts returns matching products from local DB', () async {
      // 1. Seed
      await database.insertProducts([
        ProductsCompanion(
          id: Value(DemoData.sampleProduct1.id),
          nameEn: Value(DemoData.sampleProduct1.nameEn),
          price: Value(DemoData.sampleProduct1.price),
          stockQuantity: Value(DemoData.sampleProduct1.stockQuantity),
          createdAt: Value(DemoData.sampleProduct1.createdAt),
          updatedAt: Value(DemoData.sampleProduct1.updatedAt),
        ),
        ProductsCompanion(
          id: Value(DemoData.sampleProduct2.id),
          nameEn: Value(DemoData.sampleProduct2.nameEn),
          price: Value(DemoData.sampleProduct2.price),
          stockQuantity: Value(DemoData.sampleProduct2.stockQuantity),
          createdAt: Value(DemoData.sampleProduct2.createdAt),
          updatedAt: Value(DemoData.sampleProduct2.updatedAt),
        ),
      ]);

      // 2. Search via repository.searchProducts (pure local — no API involved)
      final result = await repository.searchProducts('Laptop');

      // 3. Verify
      result.fold(
        (failure) => fail('Should not fail: $failure'),
        (products) {
          expect(products.length, 1);
          expect(products.first.nameEn, 'Sample Laptop');
        },
      );
    });

    test('searchProducts by barcode returns exact match', () async {
      await database.insertProducts([
        ProductsCompanion(
          id: Value(DemoData.sampleProduct1.id),
          nameEn: Value(DemoData.sampleProduct1.nameEn),
          price: Value(DemoData.sampleProduct1.price),
          stockQuantity: Value(DemoData.sampleProduct1.stockQuantity),
          barcode: Value(DemoData.sampleProduct1.barcode),
          createdAt: Value(DemoData.sampleProduct1.createdAt),
          updatedAt: Value(DemoData.sampleProduct1.updatedAt),
        ),
      ]);

      final result = await repository.searchProducts('1234567890');

      result.fold(
        (failure) => fail('Should not fail: $failure'),
        (products) {
          expect(products.length, 1);
          expect(products.first.barcode, '1234567890');
        },
      );
    });

    test('getLocalProducts returns all seeded products', () async {
      await database.insertProducts([
        ProductsCompanion(
          id: Value(DemoData.sampleProduct1.id),
          nameEn: Value(DemoData.sampleProduct1.nameEn),
          price: Value(DemoData.sampleProduct1.price),
          stockQuantity: Value(DemoData.sampleProduct1.stockQuantity),
          createdAt: Value(DemoData.sampleProduct1.createdAt),
          updatedAt: Value(DemoData.sampleProduct1.updatedAt),
        ),
      ]);

      final result = await repository.getLocalProducts();

      result.fold(
        (failure) => fail('Should not fail: $failure'),
        (products) => expect(products.length, 1),
      );
    });

    test('syncAdjustments sends qty key expected by /inventory/adjust and marks synced', () async {
      await database.insertAdjustment(
        StockAdjustmentsCompanion(
          id: const Value('adj-1'),
          sku: const Value('SKU-1'),
          quantity: const Value(3.0),
          type: const Value('damage'),
          notes: const Value('Broken seal'),
          reasonCode: const Value('damage'),
          isSynced: const Value(false),
          createdAt: Value(DateTime.utc(2026, 12, 1)),
        ),
      );

      when(() => mockApiClient.adjustStock(adjustmentData: any(named: 'adjustmentData')))
          .thenAnswer((_) async => const Right(null));

      final result = await repository.syncAdjustments();
      expect(result.isRight(), isTrue);

      final captured = verify(
        () => mockApiClient.adjustStock(adjustmentData: captureAny(named: 'adjustmentData')),
      ).captured.single as Map<String, dynamic>;

      expect(captured['sku'], 'SKU-1');
      expect(captured['qty'], 3.0);
      expect(captured.containsKey('quantity'), isFalse);
      expect(await database.getUnsyncedAdjustments(), isEmpty);
    });

    test('getProducts propagates AuthFailure without returning stale local cache', () async {
      await database.insertProduct(
        ProductsCompanion(
          id: Value(DemoData.sampleProduct1.id),
          nameEn: Value(DemoData.sampleProduct1.nameEn),
          price: Value(DemoData.sampleProduct1.price),
          stockQuantity: Value(DemoData.sampleProduct1.stockQuantity),
          createdAt: Value(DemoData.sampleProduct1.createdAt),
          updatedAt: Value(DemoData.sampleProduct1.updatedAt),
        ),
      );

      when(() => mockApiClient.fetchPosCatalog(since: any(named: 'since'))).thenAnswer(
        (_) async => const Left(AuthFailure('Session expired')),
      );

      final result = await repository.getProducts();
      expect(result.isLeft(), isTrue);
      result.fold(
        (failure) => expect(failure, isA<AuthFailure>()),
        (_) => fail('Expected AuthFailure'),
      );
    });

    test('cacheProducts replaces stale catalog products cleanly', () async {
      await repository.cacheProducts([DemoData.sampleProduct1]);
      expect((await database.getAllProducts()).map((p) => p.id), [DemoData.sampleProduct1.id]);

      await repository.cacheProducts([DemoData.sampleProduct2]);
      expect((await database.getAllProducts()).map((p) => p.id), [DemoData.sampleProduct2.id]);
    });

    test('the maker is cached and can be searched', () async {
      final now = DateTime(2026);
      await repository.cacheProducts([
        Product(
          id: 'p9', nameEn: 'Turmeric Powder', price: 110, brand: 'Radhuni', manufacturer: 'Square Food & Beverage',
          stockQuantity: 5, isActive: true, isTaxable: false, createdAt: now, updatedAt: now,
        ),
        DemoData.sampleProduct2,
      ]);
      for (final query in ['radhuni', 'square food']) {
        final found = (await repository.searchProducts(query)).getOrElse(() => []);
        expect(found.map((p) => (p.id, p.brand, p.manufacturer)), [('p9', 'Radhuni', 'Square Food & Beverage')]);
      }
    });

    test('syncAdjustments returns failure when API adjustment fails', () async {
      await database.insertAdjustment(
        StockAdjustmentsCompanion(
          id: const Value('adj-fail'),
          sku: const Value('SKU-2'),
          quantity: const Value(2.0),
          type: const Value('damage'),
          isSynced: const Value(false),
          createdAt: Value(DateTime.utc(2026, 12, 1)),
        ),
      );

      when(() => mockApiClient.adjustStock(adjustmentData: any(named: 'adjustmentData')))
          .thenAnswer((_) async => const Left(ServerFailure('Conflict', code: '409')));

      final result = await repository.syncAdjustments();
      expect(result.isLeft(), isTrue);
      expect((await database.getUnsyncedAdjustments()).length, 1);
    });

    Future<void> queue(String id) => database.insertAdjustment(StockAdjustmentsCompanion.insert(
          id: id,
          sku: id,
          quantity: 1,
          type: 'damage',
          createdAt: DateTime.utc(2026, 12, 1),
        ));
    void answer(Future<Either<Failure, void>> Function(String sku) reply) =>
        when(() => mockApiClient.adjustStock(adjustmentData: any(named: 'adjustmentData'))).thenAnswer(
            (inv) => reply((inv.namedArguments[#adjustmentData] as Map<String, dynamic>)['sku'] as String));

    test('a stock change refused with 403 is kept and not sent again', () async {
      final sent = <String>[];
      answer((sku) async {
        sent.add(sku);
        return sku == 'ok' ? const Right(null) : const Left(ServerFailure('Adjustment failed', code: '403'));
      });
      await queue('00000000-0000-4000-8000-000000000001');
      await queue('ok');

      expect((await repository.syncAdjustments()).isRight(), isTrue);
      await repository.syncAdjustments();
      await repository.getProducts();
      expect(sent..sort(), ['00000000-0000-4000-8000-000000000001', 'ok']);
      expect((await database.getUnsyncedAdjustments()).map((a) => a.id), ['00000000-0000-4000-8000-000000000001']);
      expect(database.refusedAdjustments.value, {'00000000-0000-4000-8000-000000000001'});
    });

    test('a stock change the server will not take is kept and told of', () async {
      var code = '422';
      answer((sku) async => code.isEmpty ? const Right(null) : Left(ServerFailure('Adjustment failed', code: code)));
      await queue('00000000-0000-4000-8000-000000000001');

      await repository.syncAdjustments();
      expect(database.rejectedAdjustments.value, {'00000000-0000-4000-8000-000000000001'});
      code = '';
      await repository.syncAdjustments();
      expect(database.rejectedAdjustments.value, isEmpty);
    });

    List<Map<String, dynamic>> recordAnswers(List<Either<Failure, void>> replies) {
      final sent = <Map<String, dynamic>>[];
      when(() => mockApiClient.adjustStock(adjustmentData: any(named: 'adjustmentData'))).thenAnswer((inv) async {
        sent.add(inv.namedArguments[#adjustmentData] as Map<String, dynamic>);
        return replies[sent.length - 1];
      });
      return sent;
    }

    test('a stock change sent again after a lost answer keeps its request id', () async {
      final sent = recordAnswers(const [Left(NetworkFailure('Lost')), Right(null), Right(null)]);
      await repository.adjustStock(sku: 'SKU-1', quantity: 1, type: 'damage');
      expect((await repository.syncAdjustments()).isLeft(), isTrue);
      expect((await repository.syncAdjustments()).isRight(), isTrue);
      await repository.adjustStock(sku: 'SKU-1', quantity: 1, type: 'damage');
      await repository.syncAdjustments();

      final ids = sent.map((s) => s['request_id']).toList();
      expect(ids[0], matches(r'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$'));
      expect(ids[1], ids[0]);
      expect(ids[2], isNot(ids[0]));
    });

    test('a stock change waiting since before request ids gets one that stays the same', () async {
      final sent = recordAnswers(const [Left(NetworkFailure('Network error: timeout')), Right(null)]);
      await queue('1766534400000');
      await repository.syncAdjustments();
      await repository.syncAdjustments();
      final ids = sent.map((s) => s['request_id']).toList();
      expect(ids, hasLength(2));
      expect(ids[0], matches(r'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$'));
      expect(ids[1], ids[0]);
      expect(await database.getUnsyncedAdjustments(), isEmpty);
    });

    test('two syncs at once send a stock change once', () async {
      var calls = 0;
      answer((_) async {
        calls++;
        await Future<void>.delayed(const Duration(milliseconds: 20));
        return const Right(null);
      });
      await queue('a');
      await Future.wait([repository.syncAdjustments(), repository.getProducts()]);
      expect(calls, 1);
    });
  });

  group('the time of the last complete download', () {
    final before = DateTime.utc(2026, 12, 1);
    final now = DateTime.utc(2026, 12, 29, 9);
    late AppPreferences preferences;

    setUp(() async {
      SharedPreferences.setMockInitialValues({});
      FlutterSecureStorage.setMockInitialValues({});
      preferences = AppPreferences(await SharedPreferences.getInstance(), const FlutterSecureStorage());
      await preferences.setCatalogTime(before);
      repository = ProductRepositoryImpl(
        apiClient: mockApiClient,
        database: database,
        preferences: preferences,
        clock: () => now,
      );
    });

    test('is kept once the products are saved', () async {
      when(() => mockApiClient.fetchPosCatalog(since: any(named: 'since'))).thenAnswer((_) async => Right(PosCatalog(full: true, products: DemoData.sampleProducts)));
      await repository.getProducts();
      expect(await preferences.getCatalogTime(), now);
    });

    test('stays when the download fails', () async {
      await repository.getProducts();
      expect(await preferences.getCatalogTime(), before);
    });

    test('stays when saving fails', () async {
      await database.customStatement(
        "CREATE TRIGGER full BEFORE INSERT ON products BEGIN SELECT RAISE(ABORT, 'disk full'); END",
      );
      when(() => mockApiClient.fetchPosCatalog(since: any(named: 'since'))).thenAnswer((_) async => Right(PosCatalog(full: true, products: DemoData.sampleProducts)));
      expect((await repository.getProducts()).isLeft(), isTrue);
      expect(await preferences.getCatalogTime(), before);
    });

    test('a download that ends after logout writes nothing', () async {
      await preferences.setTenantCode('shop-a');
      when(() => mockApiClient.fetchPosCatalog(since: any(named: 'since'))).thenAnswer((_) async {
        await preferences.clearTenantContext();
        return Right(PosCatalog(full: true, products: DemoData.sampleProducts, serverTime: '2026-12-29T09:00:00Z'));
      });
      await repository.getProducts();
      expect(await database.hasProducts(), isFalse);
      expect(preferences.catalogSince, isNull);
      expect(await preferences.getCatalogTime(), isNull);
    });

    test('a logout while the products are saved keeps no cursor', () async {
      await preferences.setTenantCode('shop-a');
      final slow = _SignsOutWhileSaving(preferences.clearTenantContext);
      addTearDown(slow.close);
      repository = ProductRepositoryImpl(apiClient: mockApiClient, database: slow, preferences: preferences, clock: () => now);
      when(() => mockApiClient.fetchPosCatalog(since: any(named: 'since'))).thenAnswer((_) async =>
          Right(PosCatalog(full: true, products: DemoData.sampleProducts, serverTime: '2026-12-29T09:00:00Z')));
      await repository.getProducts();
      expect(preferences.catalogSince, isNull);
      expect(await preferences.getCatalogTime(), isNull);
    });

    test('logout forgets where the last download ended', () async {
      await preferences.setCatalogSince('2026-12-29T09:00:00Z', 'b1');
      await preferences.clearTenantContext();
      expect(preferences.catalogSince, isNull);
    });

    test('goes with a change of shop, and the hours of the shop too', () async {
      await preferences.setTenantCode('shop-a');
      await preferences.setCatalogTime(before);
      await preferences.setCatalogHours(2, 48);
      await preferences.setTenantCode('shop-a');
      expect(await preferences.getCatalogTime(), before);
      await preferences.setTenantCode('shop-b');
      expect(await preferences.getCatalogTime(), isNull);

      await preferences.setCatalogTime(before);
      await preferences.clearTenantContext();
      expect(await preferences.getCatalogTime(), isNull);
      expect((await preferences.getCatalogNoteHours(), await preferences.getCatalogWarnHours()), (1, 24));
    });
  });
}
