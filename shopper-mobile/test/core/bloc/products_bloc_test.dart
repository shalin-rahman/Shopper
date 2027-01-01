import 'dart:async';

import 'package:bloc_test/bloc_test.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:dartz/dartz.dart';
import 'package:shopper_mobile/core/bloc/products/products_bloc.dart';
import 'package:shopper_mobile/core/error/failures.dart';
import 'package:shopper_mobile/domain/entities/product.dart';
import 'package:shopper_mobile/domain/usecases/products/get_products_usecase.dart';
import 'package:shopper_mobile/domain/usecases/products/search_products_usecase.dart';
import 'package:shopper_mobile/domain/usecases/products/adjust_stock_usecase.dart';
import 'package:shopper_mobile/domain/usecases/products/sync_adjustments_usecase.dart';

import 'package:shopper_mobile/core/usecase/usecase.dart';

import '../../helpers/demo_data.dart';

class MockGetProductsUseCase extends Mock implements GetProductsUseCase {}
class MockSearchProductsUseCase extends Mock implements SearchProductsUseCase {}
class MockAdjustStockUseCase extends Mock implements AdjustStockUseCase {}
class MockSyncAdjustmentsUseCase extends Mock implements SyncAdjustmentsUseCase {}

void main() {
  late MockGetProductsUseCase mockGetProducts;
  late MockSearchProductsUseCase mockSearchProducts;
  late MockAdjustStockUseCase mockAdjustStock;
  late MockSyncAdjustmentsUseCase mockSyncAdjustments;

  setUpAll(() {
    registerFallbackValue(const GetProductsParams());
  });

  setUp(() {
    mockGetProducts = MockGetProductsUseCase();
    mockSearchProducts = MockSearchProductsUseCase();
    mockAdjustStock = MockAdjustStockUseCase();
    mockSyncAdjustments = MockSyncAdjustmentsUseCase();
  });

  ProductsBloc buildBloc() {
    return ProductsBloc(
      getProductsUseCase: mockGetProducts,
      searchProductsUseCase: mockSearchProducts,
      adjustStockUseCase: mockAdjustStock,
      syncAdjustmentsUseCase: mockSyncAdjustments,
    );
  }

  group('ProductsBloc', () {
    test('an unreadable phone database does not stop the load', () async {
      when(() => mockGetProducts(any())).thenAnswer((_) async => Right(DemoData.sampleProducts));
      final bloc = ProductsBloc(
        getProductsUseCase: mockGetProducts,
        searchProductsUseCase: mockSearchProducts,
        adjustStockUseCase: mockAdjustStock,
        syncAdjustmentsUseCase: mockSyncAdjustments,
        savedProducts: () async => throw StateError('damaged'),
      );
      bloc.add(const ProductsLoaded());
      await pumpEventQueue();
      expect((bloc.state as ProductsLoadSuccess).products, DemoData.sampleProducts);
      await bloc.close();
    });

    test('shows saved products at once, and a slow answer does not replace a search', () async {
      registerFallbackValue(const SearchProductsParams(''));
      final server = Completer<Either<Failure, List<Product>>>();
      when(() => mockGetProducts(any())).thenAnswer((_) => server.future);
      when(() => mockSearchProducts(any())).thenAnswer((_) async => Right([DemoData.sampleProduct2]));
      final bloc = ProductsBloc(
        getProductsUseCase: mockGetProducts,
        searchProductsUseCase: mockSearchProducts,
        adjustStockUseCase: mockAdjustStock,
        syncAdjustmentsUseCase: mockSyncAdjustments,
        savedProducts: () async => [DemoData.sampleProduct1],
      );
      bloc.add(const ProductsLoaded());
      await pumpEventQueue();
      expect((bloc.state as ProductsLoadSuccess).products, [DemoData.sampleProduct1]);

      bloc.add(const ProductsSearched('x'));
      await pumpEventQueue();
      // The catalog is saved by now, so the search finds more than before.
      when(() => mockSearchProducts(any()))
          .thenAnswer((_) async => Right([DemoData.sampleProduct2, DemoData.sampleProduct1]));
      server.complete(Right(DemoData.sampleProducts));
      await pumpEventQueue();
      expect((bloc.state as ProductsLoadSuccess).products, [DemoData.sampleProduct2, DemoData.sampleProduct1]);

      when(() => mockSearchProducts(any())).thenAnswer((_) async => Right([DemoData.sampleProduct2]));
      bloc.add(const ProductsRefreshed(query: 'x'));
      await pumpEventQueue();
      expect((bloc.state as ProductsLoadSuccess).products, [DemoData.sampleProduct2]);
      await bloc.close();
    });

    test('a failed adjustment or send keeps the list and tells why', () async {
      registerFallbackValue(const SearchProductsParams(''));
      registerFallbackValue(const AdjustStockParams(sku: 's', quantity: 1, type: 'count'));
      registerFallbackValue(NoParams());
      when(() => mockSearchProducts(any())).thenAnswer((_) async => Right([DemoData.sampleProduct1]));
      when(() => mockGetProducts(any())).thenAnswer((_) async => Right(DemoData.sampleProducts));
      when(() => mockAdjustStock(any())).thenAnswer((_) async => const Left(CacheFailure('disk full')));
      final bloc = buildBloc()..add(const ProductsSearched('lap'));
      await pumpEventQueue();

      final told = <String?>[];
      AdjustStockRequested adjust() =>
          AdjustStockRequested(sku: 's', quantity: 1, type: 'count', onDone: told.add);
      bloc.add(adjust());
      await pumpEventQueue();
      expect(told, ['disk full']);
      expect((bloc.state as ProductsLoadSuccess).products, [DemoData.sampleProduct1]);

      when(() => mockAdjustStock(any())).thenAnswer((_) async => const Right(null));
      when(() => mockSyncAdjustments(any())).thenAnswer((_) async => const Left(NetworkFailure('offline')));
      bloc.add(adjust());
      await pumpEventQueue();
      expect(told, ['disk full', null]);
      // Still the search, not the whole catalog.
      expect((bloc.state as ProductsLoadSuccess).products, [DemoData.sampleProduct1]);
      await bloc.close();
    });

    test('initial state is ProductsInitial', () {
      expect(buildBloc().state, isA<ProductsInitial>());
    });

    blocTest<ProductsBloc, ProductsState>(
      'emits [ProductsLoading, ProductsLoadSuccess] when ProductsLoaded is successful',
      build: () {
        when(() => mockGetProducts(any())).thenAnswer(
          (_) async => Right(DemoData.sampleProducts),
        );
        return buildBloc();
      },
      act: (bloc) => bloc.add(const ProductsLoaded()),
      expect: () => [
        isA<ProductsLoading>(),
        isA<ProductsLoadSuccess>().having(
          (s) => s.products,
          'products',
          DemoData.sampleProducts,
        ),
      ],
    );

    blocTest<ProductsBloc, ProductsState>(
      'emits [ProductsLoading, ProductsLoadFailure] when ProductsLoaded fails',
      build: () {
        when(() => mockGetProducts(any())).thenAnswer(
          (_) async => const Left(ServerFailure('Error')),
        );
        return buildBloc();
      },
      act: (bloc) => bloc.add(const ProductsLoaded()),
      expect: () => [
        isA<ProductsLoading>(),
        isA<ProductsError>(),
      ],
    );

    blocTest<ProductsBloc, ProductsState>(
      'reloads products when ProductsSearched receives empty/whitespace query',
      build: () {
        when(() => mockGetProducts(any())).thenAnswer(
          (_) async => Right(DemoData.sampleProducts),
        );
        return buildBloc();
      },
      act: (bloc) => bloc.add(const ProductsSearched('   ')),
      expect: () => [
        isA<ProductsLoading>(),
        isA<ProductsLoadSuccess>().having(
          (s) => s.products,
          'products',
          DemoData.sampleProducts,
        ),
      ],
    );
  });

  group('asking for newer products', () {
    late Completer<Either<Failure, List<Product>>> server;
    DateTime? catalogTime;
    late ProductsBloc bloc;

    setUp(() {
      server = Completer();
      catalogTime = DateTime.utc(2026, 12, 1);
      when(() => mockGetProducts(any())).thenAnswer((_) => server.future);
      bloc = ProductsBloc(
        getProductsUseCase: mockGetProducts,
        searchProductsUseCase: mockSearchProducts,
        adjustStockUseCase: mockAdjustStock,
        syncAdjustmentsUseCase: mockSyncAdjustments,
        savedProducts: () async => [DemoData.sampleProduct1],
        catalogTime: () async => catalogTime,
      );
    });

    tearDown(() => bloc.close());

    final saved = [DemoData.sampleProduct1];

    test('the saved list stays usable, and new products end the progress', () async {
      bloc.add(const ProductsLoaded());
      await pumpEventQueue();
      expect(bloc.state, ProductsLoadSuccess(products: saved, refreshing: true));
      catalogTime = DateTime.utc(2026, 12, 2);
      server.complete(Right(DemoData.sampleProducts));
      await pumpEventQueue();
      expect(bloc.state, ProductsLoadSuccess(products: DemoData.sampleProducts));
    });

    test('no new download says so and keeps the list', () async {
      bloc.add(const ProductsRefreshed());
      await pumpEventQueue();
      server.complete(Right(saved));
      await pumpEventQueue();
      expect(bloc.state, ProductsLoadSuccess(products: saved, refreshFailed: true));
    });

    test('an error does not take the list away', () async {
      bloc.add(const ProductsRefreshed());
      await pumpEventQueue();
      server.complete(const Left(ServerFailure('disk full')));
      await pumpEventQueue();
      expect(bloc.state, ProductsLoadSuccess(products: saved, refreshFailed: true));
    });

    test('a search made meanwhile shows the progress and then the failure', () async {
      registerFallbackValue(const SearchProductsParams(''));
      when(() => mockSearchProducts(any())).thenAnswer((_) async => Right([DemoData.sampleProduct2]));
      bloc.add(const ProductsLoaded());
      await pumpEventQueue();
      bloc.add(const ProductsSearched('tea'));
      await pumpEventQueue();
      expect(bloc.state, ProductsLoadSuccess(products: [DemoData.sampleProduct2], refreshing: true));
      server.complete(const Left(ServerFailure('down')));
      await pumpEventQueue();
      expect(bloc.state, ProductsLoadSuccess(products: [DemoData.sampleProduct2], refreshFailed: true));
    });
  });
}
