import 'package:dartz/dartz.dart' hide Order;
import 'package:drift/drift.dart';
import '../../core/error/failures.dart';
import '../../domain/entities/cart.dart';
import '../../domain/entities/product.dart';
import '../../domain/repositories/cart_repository.dart';
import '../../data/sources/local/database/app_database.dart' as db;

import '../sources/local/preferences/app_preferences.dart';

class CartRepositoryImpl implements CartRepository {
  final db.AppDatabase database;
  final AppPreferences? preferences;
  CartRepositoryImpl(this.database, [this.preferences]);

  double _round2(double value) => (value * 100).roundToDouble() / 100.0;

  Product _mapProduct(db.Product row) {
    return Product(
      id: row.id,
      nameEn: row.nameEn,
      nameBn: row.nameBn,
      barcode: row.barcode,
      sku: row.sku,
      price: row.price,
      costPrice: row.costPrice,
      sellPrice: row.sellPrice,
      category: row.category,
      brand: row.brand,
      manufacturer: row.manufacturer,
      imageUrl: row.imageUrl,
      stockQuantity: row.stockQuantity,
      minStockLevel: row.minStockLevel,
      isActive: row.isActive,
      isTaxable: row.isTaxable,
      taxRate: row.taxRate,
      createdAt: row.createdAt,
      updatedAt: row.updatedAt,
    );
  }

  Future<Cart> _buildCartFromRows(List<db.CartItem> rows) async {
    if (rows.isEmpty) {
      return Cart.empty();
    }

    final products = await database.getAllProducts();
    final productById = {for (final p in products) p.id: p};
    final tenantDefaultVat = preferences != null ? await preferences!.getDefaultVatRate() : 0.0;

    final items = <CartItem>[];
    var createdAt = rows.first.addedAt;
    var updatedAt = rows.first.addedAt;

    for (final row in rows) {
      if (row.addedAt.isBefore(createdAt)) createdAt = row.addedAt;
      if (row.addedAt.isAfter(updatedAt)) updatedAt = row.addedAt;

      final productRow = productById[row.productId];
      final product = productRow != null
          ? _mapProduct(productRow)
          : Product(
              id: row.productId,
              nameEn: row.productName,
              price: row.unitPrice,
              imageUrl: row.productImageUrl,
              stockQuantity: 0,
              isActive: true,
              isTaxable: tenantDefaultVat > 0,
              createdAt: row.addedAt,
              updatedAt: row.addedAt,
            );

      final vatRatePct = product.taxRate ?? tenantDefaultVat;
      final taxable = row.unitPrice * row.quantity;
      final vatAmount = _round2(taxable * vatRatePct / 100.0);

      items.add(
        CartItem(
          id: row.id,
          product: product,
          quantity: row.quantity,
          unitPrice: row.unitPrice,
          discount: row.discount,
          notes: row.notes,
          addedAt: row.addedAt,
          taxAmount: vatAmount,
          vatRatePct: vatRatePct,
          vatAmount: vatAmount,
        ),
      );
    }

    return Cart(
      id: 'local_cart',
      items: items,
      createdAt: createdAt,
      updatedAt: updatedAt,
    );
  }

  @override
  Future<Either<Failure, Cart>> getCart() async {
    try {
      final rows = await database.getAllCartItems();
      return Right(await _buildCartFromRows(rows));
    } catch (e) {
      return Left(DatabaseFailure('Failed to load cart: ${e.toString()}'));
    }
  }

  @override
  Future<Either<Failure, Cart>> addToCart({
    required String productId,
    required int quantity,
    double? discount,
    String? notes,
  }) async {
    try {
      if (quantity <= 0) {
        return Left(ValidationFailure(const ['Quantity must be greater than 0']));
      }

      final product = await database.getProductById(productId);
      if (product == null) {
        return const Left(CacheFailure('Product not found in local catalog'));
      }

      final existingRows = await database.getAllCartItems();
      db.CartItem? existing;
      for (final row in existingRows) {
        if (row.productId == productId) {
          existing = row;
          break;
        }
      }

      final unitPrice = product.sellPrice ?? product.price;
      final now = DateTime.now();

      if (existing != null) {
        await database.updateCartItem(
          existing.toCompanion(false).copyWith(
            productName: Value(product.nameEn),
            productImageUrl: Value(product.imageUrl),
            quantity: Value(existing.quantity + quantity),
            unitPrice: Value(unitPrice),
            discount: discount != null ? Value(discount) : Value(existing.discount),
            notes: notes != null ? Value(notes) : Value(existing.notes),
          ),
        );
      } else {
        await database.insertCartItem(
          db.CartItemsCompanion.insert(
            id: 'cart_$productId',
            productId: productId,
            productName: product.nameEn,
            productImageUrl: Value(product.imageUrl),
            quantity: quantity,
            unitPrice: unitPrice,
            discount: Value(discount),
            notes: Value(notes),
            addedAt: now,
          ),
        );
      }

      return getCart();
    } catch (e) {
      return Left(DatabaseFailure('Failed to add item to cart: ${e.toString()}'));
    }
  }

  @override
  Future<Either<Failure, Cart>> updateCartItem({
    required String cartItemId,
    int? quantity,
    double? discount,
    String? notes,
  }) async {
    try {
      final existing = await database.getCartItemById(cartItemId);
      if (existing == null) {
        return const Left(CacheFailure('Cart item not found'));
      }

      if (quantity != null && quantity <= 0) {
        await database.deleteCartItem(cartItemId);
        return getCart();
      }

      await database.updateCartItem(
        existing.toCompanion(false).copyWith(
          quantity: quantity != null ? Value(quantity) : Value(existing.quantity),
          discount: discount != null ? Value(discount) : Value(existing.discount),
          notes: notes != null ? Value(notes) : Value(existing.notes),
        ),
      );

      return getCart();
    } catch (e) {
      return Left(DatabaseFailure('Failed to update cart item: ${e.toString()}'));
    }
  }

  @override
  Future<Either<Failure, Cart>> removeFromCart(String cartItemId) async {
    try {
      await database.deleteCartItem(cartItemId);
      return getCart();
    } catch (e) {
      return Left(DatabaseFailure('Failed to remove cart item: ${e.toString()}'));
    }
  }

  @override
  Future<Either<Failure, Cart>> clearCart() async {
    try {
      await database.clearCart();
      return Right(Cart.empty());
    } catch (e) {
      return Left(DatabaseFailure('Failed to clear cart: ${e.toString()}'));
    }
  }

  @override
  Stream<Cart> watchCart() {
    return database.select(database.cartItems).watch().asyncMap(_buildCartFromRows);
  }

  @override
  Future<Either<Failure, int>> getCartItemCount() async {
    try {
      final rows = await database.getAllCartItems();
      final count = rows.fold<int>(0, (sum, row) => sum + row.quantity);
      return Right(count);
    } catch (e) {
      return Left(DatabaseFailure('Failed to count cart items: ${e.toString()}'));
    }
  }
}
