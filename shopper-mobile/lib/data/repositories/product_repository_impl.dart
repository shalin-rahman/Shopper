import 'package:dartz/dartz.dart' hide Order;
import 'package:drift/drift.dart';
import '../../core/error/failures.dart';
import '../../domain/entities/product.dart';
import '../../domain/repositories/product_repository.dart';
import '../sources/local/database/app_database.dart' as db;
import '../sources/remote/api_client.dart';

class ProductRepositoryImpl implements ProductRepository {
  final ApiClient apiClient;
  final db.AppDatabase database;

  ProductRepositoryImpl({
    required this.apiClient,
    required this.database,
  });

  @override
  Future<Either<Failure, List<Product>>> getProducts({
    int? limit,
    int? offset,
    String? category,
    String? searchQuery,
  }) async {
    try {
      // Send waiting stock changes first, such as those a manager's sign-in now allows.
      // The catalog then already counts them. A failure leaves them queued.
      await syncAdjustments();
      final remoteResult = await apiClient.fetchPosCatalog();

      return await remoteResult.fold(
        (failure) async {
          if (failure is AuthFailure) {
            return Left(failure);
          }
          // Fallback to local if network/server fails
          final localProducts = await database.getAllProducts();
          return Right(_filterLocal(
            localProducts.map(_mapToEntity).toList(),
            limit: limit,
            offset: offset,
            category: category,
            searchQuery: searchQuery,
          ));
        },
        (products) async {
          // Cache products locally
          await cacheProducts(products);
          return Right(_filterLocal(
            products,
            limit: limit,
            offset: offset,
            category: category,
            searchQuery: searchQuery,
          ));
        },
      );
    } catch (e) {
      return Left(ServerFailure('Failed to get products: ${e.toString()}'));
    }
  }

  List<Product> _filterLocal(
    List<Product> items, {
    int? limit,
    int? offset,
    String? category,
    String? searchQuery,
  }) {
    Iterable<Product> filtered = items;
    if (category != null && category.trim().isNotEmpty) {
      final cat = category.trim().toLowerCase();
      filtered = filtered.where((p) => (p.category ?? '').toLowerCase() == cat);
    }
    if (searchQuery != null && searchQuery.trim().isNotEmpty) {
      final q = searchQuery.trim().toLowerCase();
      filtered = filtered.where((p) =>
          p.nameEn.toLowerCase().contains(q) ||
          (p.nameBn ?? '').toLowerCase().contains(q) ||
          (p.sku ?? '').toLowerCase().contains(q) ||
          (p.barcode ?? '').toLowerCase().contains(q));
    }
    if (offset != null && offset > 0) {
      filtered = filtered.skip(offset);
    }
    if (limit != null && limit >= 0) {
      filtered = filtered.take(limit);
    }
    return filtered.toList();
  }

  @override
  Future<Either<Failure, Product>> getProductById(String id) async {
    try {
      final localProduct = await database.getProductById(id);
      if (localProduct != null) {
        return Right(_mapToEntity(localProduct));
      }
      return const Left(CacheFailure('Product not found locally'));
    } catch (e) {
      return Left(CacheFailure('Failed to get local product: ${e.toString()}'));
    }
  }

  @override
  Future<Either<Failure, List<Product>>> searchProducts(String query) async {
    try {
      final localResults = await database.searchProducts(query);
      return Right(localResults.map(_mapToEntity).toList());
    } catch (e) {
      return Left(CacheFailure('Search failed locally: ${e.toString()}'));
    }
  }

  @override
  Future<Either<Failure, List<ProductCategory>>> getCategories() async {
    try {
      final localProducts = await database.getAllProducts();
      final seen = <String>{};
      final categories = <ProductCategory>[];
      final now = DateTime.now();
      for (final p in localProducts) {
        final name = p.category;
        if (name != null && name.isNotEmpty && seen.add(name)) {
          categories.add(ProductCategory(
            id: name,
            name: name,
            isActive: true,
            createdAt: now,
          ));
        }
      }
      return Right(categories);
    } catch (e) {
      return const Right([]);
    }
  }

  @override
  Future<Either<Failure, void>> syncProducts() async {
    return await getProducts(limit: 1000);
  }

  @override
  Future<Either<Failure, List<Product>>> getLocalProducts() async {
    final products = await database.getAllProducts();
    return Right(products.map(_mapToEntity).toList());
  }

  @override
  Future<Either<Failure, void>> cacheProducts(List<Product> products) async {
    await database.transaction(() async {
      await database.clearProducts();
      await database.insertProducts(
        products
            .map(
              (p) => db.ProductsCompanion(
                id: Value(p.id),
                nameEn: Value(p.nameEn),
                nameBn: Value(p.nameBn),
                barcode: Value(p.barcode),
                sku: Value(p.sku),
                price: Value(p.price),
                sellPrice: Value(p.sellPrice),
                category: Value(p.category),
                stockQuantity: Value(p.stockQuantity),
                isActive: Value(p.isActive),
                isTaxable: Value(p.isTaxable),
                taxRate: Value(p.taxRate),
                createdAt: Value(p.createdAt),
                updatedAt: Value(p.updatedAt),
              ),
            )
            .toList(),
      );
    });
    return const Right(null);
  }

  @override
  Stream<List<Product>> watchLocalProducts() {
    return database.select(database.products).watch().map((rows) => 
      rows.map(_mapToEntity).toList()
    );
  }

  @override
  Future<Either<Failure, void>> adjustStock({
    required String sku,
    required double quantity,
    required String type,
    String? notes,
    String? reasonCode,
  }) async {
    try {
      final id = DateTime.now().millisecondsSinceEpoch.toString();
      await database.insertAdjustment(db.StockAdjustmentsCompanion(
        id: Value(id),
        sku: Value(sku),
        quantity: Value(quantity),
        type: Value(type),
        notes: Value(notes),
        reasonCode: Value(reasonCode),
        isSynced: const Value(false),
        createdAt: Value(DateTime.now()),
      ));
      return const Right(null);
    } catch (e) {
      return Left(CacheFailure('Failed to record adjustment: ${e.toString()}'));
    }
  }

  Future<void> _lastSync = Future.value();

  /// Runs take turns: two at once would send the same stock change twice.
  @override
  Future<Either<Failure, void>> syncAdjustments() {
    final run = _lastSync.then((_) => _syncAdjustments());
    _lastSync = run;
    return run;
  }

  /// A 403 is not an error here: the change waits for a manager, and
  /// [db.AppDatabase.refusedAdjustments] tells the screens.
  Future<Either<Failure, void>> _syncAdjustments() async {
    try {
      final refused = database.refusedAdjustments;
      final unsynced = (await database.getUnsyncedAdjustments())
          .where((a) => !refused.value.contains(a.id))
          .toList();
      if (unsynced.isEmpty) return const Right(null);

      Failure? firstFailure;
      for (final adj in unsynced) {
        final payload = {
          'sku': adj.sku,
          'qty': adj.quantity,
          'type': adj.type,
          'reason_code': adj.reasonCode,
          'notes': adj.notes,
          'created_at': adj.createdAt.toIso8601String(),
        };

        final result = await apiClient.adjustStock(adjustmentData: payload);
        if (result.isRight()) {
          await database.markAdjustmentSynced(adj.id);
        } else {
          final failure = result.fold((f) => f, (_) => null);
          if (failure is AuthFailure || failure is NetworkFailure) {
            return Left(failure!);
          }
          if (failure is ServerFailure && failure.code == '403') {
            refused.value = {...refused.value, adj.id};
            continue;
          }
          firstFailure ??= failure;
        }
      }
      if (firstFailure != null) {
        return Left(firstFailure);
      }
      return const Right(null);
    } catch (e) {
      return Left(ServerFailure('Sync adjustments failed: ${e.toString()}'));
    }
  }

  Product _mapToEntity(dynamic row) {
    return Product(
      id: row.id,
      nameEn: row.nameEn,
      nameBn: row.nameBn,
      barcode: row.barcode,
      sku: row.sku,
      price: row.price,
      sellPrice: row.sellPrice,
      category: row.category,
      stockQuantity: row.stockQuantity,
      isActive: row.isActive,
      isTaxable: row.isTaxable,
      taxRate: row.taxRate,
      createdAt: row.createdAt,
      updatedAt: row.updatedAt,
    );
  }
}
