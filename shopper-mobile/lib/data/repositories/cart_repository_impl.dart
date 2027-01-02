import 'dart:convert';

import 'package:dartz/dartz.dart' hide Order;
import 'package:drift/drift.dart';
import '../../core/error/failures.dart';
import '../../core/money.dart';
import '../../domain/entities/cart.dart';
import '../../domain/entities/held_sale.dart';
import '../../domain/entities/product.dart';
import '../../domain/repositories/cart_repository.dart';
import '../../data/sources/local/database/app_database.dart' as db;

import '../sources/local/pack_json.dart';
import '../sources/local/preferences/app_preferences.dart';

class CartRepositoryImpl implements CartRepository {
  final db.AppDatabase database;
  final AppPreferences? preferences;
  CartRepositoryImpl(this.database, [this.preferences]);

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
      warrantyMonths: row.warrantyMonths,
      hasSerials: row.hasSerials,
      isActive: row.isActive,
      isTaxable: row.isTaxable,
      taxRate: row.taxRate,
      unit: row.unit,
      allowDecimal: row.allowDecimal,
      packs: packsFromText(row.packs),
      createdAt: row.createdAt,
      updatedAt: row.updatedAt,
    );
  }

  Future<Cart> _buildCartFromRows(List<db.CartItem> rows) async {
    if (rows.isEmpty) {
      return Cart.empty();
    }

    final products = await database.productsByIds(rows.map((r) => r.productId));
    final productById = {for (final p in products) p.id: p};
    final tenantDefaultVat = preferences != null ? await preferences!.getDefaultVatRate() : 0.0;
    final lineDecimals = await preferences?.getSaleLineDecimals() ?? 2;
    final totalDecimals = await preferences?.getBillTotalDecimals() ?? 2;

    final inclusive = await preferences?.getPricesIncludeVat() ?? false;

    // Changing the pack of a line saves it anew; it keeps its place.
    rows = [...rows]..sort((a, b) => a.addedAt.compareTo(b.addedAt));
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
      final item = CartItem(
        id: row.id,
        product: product,
        quantity: row.quantity,
        unitPrice: row.unitPrice,
        pack: packFromText(row.pack),
        discount: row.discount,
        notes: row.notes,
        addedAt: row.addedAt,
        lineDecimals: lineDecimals,
      );
      final vatAmount = vatOf(item.amount, vatRatePct, inclusive);
      items.add(item.copyWith(taxAmount: vatAmount, vatRatePct: vatRatePct, vatAmount: vatAmount));
    }

    return Cart(
      id: 'local_cart',
      items: items,
      lineDecimals: lineDecimals,
      totalDecimals: totalDecimals,
      pricesIncludeVat: inclusive,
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

  String _lineId(String productId, String? packId) =>
      packId == null ? 'cart_$productId' : 'cart_${productId}_$packId';

  @override
  Future<Either<Failure, Cart>> addToCart({
    required String productId,
    required double quantity,
    String? packId,
    double? discount,
    String? notes,
  }) async {
    try {
      if (quantity <= 0) {
        return Left(ValidationFailure(const ['Quantity must be greater than 0']));
      }
      final added = await _add(
        productId: productId,
        packId: packId,
        count: quantity,
        discount: discount,
        notes: notes,
        addedAt: DateTime.now(),
      );
      if (!added) return const Left(CacheFailure('Product not found in local catalog'));
      return getCart();
    } catch (e) {
      return Left(DatabaseFailure('Failed to add item to cart: ${e.toString()}'));
    }
  }

  /// The price of one unit in a pack, to 4 decimals. The line's money comes from the pack price.
  double _unitPrice(double packPrice, double factor) => (packPrice / factor * 10000).round() / 10000;

  /// Adds to the line of this product and pack, at the price of today, or at the price that was
  /// typed for that line. False when the catalog has
  /// no such product or pack.
  Future<bool> _add({
    required String productId,
    String? packId,
    required double count,
    double? discount,
    String? notes,
    required DateTime addedAt,
  }) =>
      // Read and write together, so that two quick taps count twice.
      database.transaction(() => _addLine(
          productId: productId, packId: packId, count: count, discount: discount, notes: notes, addedAt: addedAt));

  Future<bool> _addLine({
    required String productId,
    String? packId,
    required double count,
    double? discount,
    String? notes,
    required DateTime addedAt,
  }) async {
    final row = await database.getProductById(productId);
    if (row == null) return false;
    final product = _mapProduct(row);
    ProductPack? pack;
    if (packId != null) {
      final found = product.packs.where((p) => p.id == packId);
      if (found.isEmpty) return false;
      pack = found.first.pricedFor(product);
    }

    final id = _lineId(productId, packId);
    final existing = await database.getCartItemById(id);
    final edited = existing != null && isEditedPrice(existing.pack);
    await database.insertCartItem(
      db.CartItemsCompanion.insert(
        id: id,
        productId: productId,
        productName: product.nameEn,
        productImageUrl: Value(product.imageUrl),
        quantity: roundQty((existing?.quantity ?? 0) + count * (pack?.factor ?? 1)),
        unitPrice: edited
            ? existing.unitPrice
            : pack == null
                ? product.effectivePrice
                : _unitPrice(pack.sellPrice!, pack.factor),
        pack: Value(edited ? existing.pack : packToText(pack)),
        discount: Value(discount ?? existing?.discount),
        notes: Value(notes ?? existing?.notes),
        addedAt: existing?.addedAt ?? addedAt,
      ),
    );
    return true;
  }

  @override
  Future<Either<Failure, Cart>> updateCartItem({
    required String cartItemId,
    double? quantity,
    double? price,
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

      final newPrice = price == null ? null : roundMoney(price);
      if (newPrice != null && newPrice <= 0) {
        return Left(ValidationFailure(const ['Price must be greater than 0']));
      }

      final pack = packFromText(existing.pack);
      final factor = pack?.factor ?? 1;
      await database.updateCartItem(
        existing.toCompanion(false).copyWith(
          quantity: Value(quantity != null ? roundQty(quantity * factor) : existing.quantity),
          unitPrice: Value(newPrice == null
              ? existing.unitPrice
              : pack == null
                  ? newPrice
                  : _unitPrice(newPrice, pack.factor)),
          pack: Value(newPrice == null ? existing.pack : editedPackToText(pack, newPrice)),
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
  Future<Either<Failure, Cart>> changePack({required String cartItemId, String? packId}) async {
    try {
      final done = await database.transaction(() async {
        final existing = await database.getCartItemById(cartItemId);
        if (existing == null) return false;
        final old = packFromText(existing.pack);
        if (old?.id == packId) return true;
        // The number stays: 3 pieces become 3 boxes. A part, such as 1.5 kg, becomes 1.
        final count = existing.quantity / (old?.factor ?? 1);
        final added = await _add(
          productId: existing.productId,
          packId: packId,
          count: count == count.roundToDouble() ? count : 1,
          discount: existing.discount,
          notes: existing.notes,
          addedAt: existing.addedAt,
        );
        if (added) await database.deleteCartItem(cartItemId);
        return added;
      });
      if (!done) return const Left(CacheFailure('Product not found in local catalog'));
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

  Future<void> _hold(List<db.CartItem> rows, String note) async {
    final cart = await _buildCartFromRows(rows);
    final draft = (await database.heldById(db.AppDatabase.currentCart))?.draft;
    final bangla = {for (final item in cart.items) item.productId: item.product.nameBn};
    final now = DateTime.now();
    await database.saveHeld(
      db.HeldSalesCompanion.insert(
        id: 'held_${now.microsecondsSinceEpoch}',
        tenant: Value(await preferences?.getTenantCode() ?? ''),
        branch: Value(await preferences?.getBranchId() ?? ''),
        username: Value(await preferences?.getUsername() ?? ''),
        heldAt: now,
        note: Value(note),
        draft: Value(draft),
        lines: Value(jsonEncode([
          for (final row in [...rows]..sort((a, b) => a.addedAt.compareTo(b.addedAt)))
            {
              'product_id': row.productId,
              'name': row.productName,
              'name_bn': bangla[row.productId],
              'quantity': row.quantity,
              'unit_price': row.unitPrice,
              'pack': row.pack,
              'discount': row.discount,
              'notes': row.notes,
            },
        ])),
        total: Value(cart.total),
        items: Value(rows.length),
      ),
    );
    await database.clearCart();
  }

  @override
  Future<Either<Failure, Cart>> holdCart({String? note}) async {
    try {
      final held = await database.transaction(() async {
        final rows = await database.getAllCartItems();
        if (rows.isEmpty) return false;
        await _hold(rows, note?.trim() ?? '');
        return true;
      });
      if (!held) return Left(ValidationFailure(const ['Cart must contain at least one item']));
      return Right(Cart.empty());
    } catch (e) {
      return Left(DatabaseFailure('Failed to hold the cart: ${e.toString()}'));
    }
  }

  @override
  Future<Either<Failure, RestoredSale>> restoreHeld(String id) async {
    try {
      return await database.transaction(() => _restore(id));
    } catch (e) {
      return Left(DatabaseFailure('Failed to bring back the sale: ${e.toString()}'));
    }
  }

  Future<Either<Failure, RestoredSale>> _restore(String id) async {
    final held = await database.heldById(id);
    if (held == null) return const Left(CacheFailure('Held sale not found'));

    final lines = (jsonDecode(held.lines) as List).cast<Map<String, dynamic>>();
    final products = {
      for (final row in await database.productsByIds(lines.map((l) => l['product_id'] as String)))
        if (row.isActive) row.id: _mapProduct(row),
    };
    final missing = <({String nameEn, String? nameBn})>[];
    final sellable = <Map<String, dynamic>>[];
    for (final line in lines) {
      final product = products[line['product_id']];
      final pack = packFromText(line['pack'] as String?);
      if (product == null || (pack != null && !product.packs.any((p) => p.id == pack.id))) {
        missing.add((nameEn: line['name'] as String, nameBn: line['name_bn'] as String?));
      } else {
        sellable.add(line);
      }
    }
    if (sellable.isEmpty) return const Left(CacheFailure('Nothing in this held sale can be sold now'));

    final current = await database.getAllCartItems();
    if (current.isNotEmpty) await _hold(current, '');
    await database.clearCart();

    final changes = <PriceChange>[];
    // A cart older than 30 days is refused, so the lines are dated now, in their old order.
    final start = DateTime.now().subtract(Duration(milliseconds: sellable.length));
    for (final (index, line) in sellable.indexed) {
      final productId = line['product_id'] as String;
      final packText = line['pack'] as String?;
      final pack = packFromText(packText);
      final quantity = (line['quantity'] as num).toDouble();
      final unitPrice = (line['unit_price'] as num).toDouble();
      await _addLine(
        productId: productId,
        packId: pack?.id,
        count: quantity / (pack?.factor ?? 1),
        discount: (line['discount'] as num?)?.toDouble(),
        notes: line['notes'] as String?,
        addedAt: start.add(Duration(milliseconds: index)),
      );
      final added = (await database.getCartItemById(_lineId(productId, pack?.id)))!;
      final newPack = packFromText(added.pack);
      // A price typed for this line stays, unless the pack now holds another number of pieces.
      if (isEditedPrice(packText) && newPack?.factor == pack?.factor) {
        await database.updateCartItem(
            added.toCompanion(false).copyWith(unitPrice: Value(unitPrice), pack: Value(packText)));
        continue;
      }
      final from = pack?.sellPrice ?? unitPrice;
      final to = newPack?.sellPrice ?? added.unitPrice;
      if ((from - to).abs() >= 0.005) {
        final product = products[productId]!;
        changes.add(PriceChange(nameEn: product.nameEn, nameBn: product.nameBn, from: from, to: to));
      }
    }
    if (held.draft != null) {
      await database.saveHeld(db.HeldSalesCompanion.insert(
          id: db.AppDatabase.currentCart, heldAt: DateTime.now(), draft: Value(held.draft)));
    }
    await database.deleteHeld(id);
    return Right(RestoredSale(
      cart: await _buildCartFromRows(await database.getAllCartItems()),
      priceChanges: changes,
      missing: missing,
      heldCurrent: current.isNotEmpty,
    ));
  }

  @override
  Stream<Cart> watchCart() {
    return database.select(database.cartItems).watch().asyncMap(_buildCartFromRows);
  }

  @override
  Future<Either<Failure, int>> getCartItemCount() async {
    try {
      return Right((await _buildCartFromRows(await database.getAllCartItems())).totalItems);
    } catch (e) {
      return Left(DatabaseFailure('Failed to count cart items: ${e.toString()}'));
    }
  }
}
