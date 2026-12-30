import '../../../domain/entities/product.dart';

/// What `/tenant/pos/sync` sent for the catalog.
class PosCatalog {
  /// The whole catalog, not only what changed.
  final bool full;
  final List<Product> products;

  /// Category id by product id.
  final Map<String, String> categoryIds;

  /// Category name by id.
  final Map<String, String> categories;
  final List<String> removedProducts;
  final List<String> removedCategories;

  /// To send as `since` next time.
  final String? serverTime;
  final String? branchId;

  const PosCatalog({
    required this.full,
    required this.products,
    this.categoryIds = const {},
    this.categories = const {},
    this.removedProducts = const [],
    this.removedCategories = const [],
    this.serverTime,
    this.branchId,
  });
}
