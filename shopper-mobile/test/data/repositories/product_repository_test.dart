import 'package:dartz/dartz.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shopper_mobile/core/error/failures.dart';
import 'package:shopper_mobile/data/repositories/product_repository_impl.dart';
import 'package:shopper_mobile/data/sources/local/database/app_database.dart';
import 'package:drift/drift.dart';

import '../../helpers/test_database.dart';
import '../../helpers/demo_data.dart';
import '../../helpers/mocks.dart';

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
    when(() => mockApiClient.fetchPosCatalog()).thenAnswer(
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

      when(() => mockApiClient.fetchPosCatalog()).thenAnswer(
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
      await queue('no');
      await queue('ok');

      expect((await repository.syncAdjustments()).isRight(), isTrue);
      await repository.syncAdjustments();
      await repository.getProducts();
      expect(sent..sort(), ['no', 'ok']);
      expect((await database.getUnsyncedAdjustments()).map((a) => a.id), ['no']);
      expect(database.refusedAdjustments.value, {'no'});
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
}
