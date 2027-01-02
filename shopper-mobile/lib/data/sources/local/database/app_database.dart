import 'dart:math' show min;

import 'package:drift/drift.dart';
import 'package:drift_flutter/drift_flutter.dart';
import 'package:flutter/foundation.dart' show ValueNotifier;
import '../../../../core/money.dart';

part 'app_database.g.dart';

@TableIndex(name: 'products_barcode', columns: {#barcode})
@TableIndex(name: 'products_sku', columns: {#sku})
@TableIndex(name: 'products_name', columns: {#nameEn})
class Products extends Table {
  TextColumn get id => text()();
  TextColumn get nameEn => text()();
  TextColumn get nameBn => text().nullable()();
  TextColumn get descriptionEn => text().nullable()();
  TextColumn get descriptionBn => text().nullable()();
  TextColumn get barcode => text().nullable()();
  TextColumn get sku => text().nullable()();
  RealColumn get price => real()();
  RealColumn get costPrice => real().nullable()();
  RealColumn get sellPrice => real().nullable()();
  TextColumn get category => text().nullable()(); // Its name
  TextColumn get categoryId => text().nullable()();
  TextColumn get brand => text().nullable()();
  TextColumn get manufacturer => text().nullable()();
  TextColumn get imageUrl => text().nullable()();
  TextColumn get images => text().nullable()(); // JSON string of image URLs
  RealColumn get stockQuantity => real()();
  RealColumn get minStockLevel => real().nullable()();
  IntColumn get warrantyMonths => integer().nullable()(); // 0 is none, null is not known yet
  BoolColumn get hasSerials => boolean().withDefault(const Constant(false))();
  BoolColumn get isActive => boolean().withDefault(const Constant(true))();
  BoolColumn get isTaxable => boolean().withDefault(const Constant(false))();
  RealColumn get taxRate => real().nullable()();
  TextColumn get unit => text().nullable()();
  BoolColumn get allowDecimal => boolean().withDefault(const Constant(false))();
  TextColumn get packs => text().nullable()(); // JSON list of the packs it is sold in
  TextColumn get color => text().nullable()();
  TextColumn get size => text().nullable()();
  TextColumn get variantGroup => text().nullable()();
  TextColumn get attributes => text().nullable()(); // JSON string of attributes
  TextColumn get specifications => text().nullable()(); // JSON string of specifications
  TextColumn get variants => text().nullable()(); // JSON string of variants
  DateTimeColumn get createdAt => dateTime()();
  DateTimeColumn get updatedAt => dateTime()();

  @override
  Set<Column> get primaryKey => {id};
}




class CartItems extends Table {
  TextColumn get id => text()();
  TextColumn get productId => text()();
  TextColumn get productName => text()();
  TextColumn get productImageUrl => text().nullable()();
  RealColumn get quantity => real()(); // In the product's own unit, also when sold by pack
  RealColumn get unitPrice => real()();
  TextColumn get pack => text().nullable()(); // JSON of the pack, with the price it is sold at
  RealColumn get discount => real().nullable()();
  TextColumn get notes => text().nullable()();
  DateTimeColumn get addedAt => dateTime()();

  @override
  Set<Column> get primaryKey => {id};
}

class Orders extends Table {
  TextColumn get id => text()();
  TextColumn get orderNumber => text()();
  RealColumn get subtotal => real()();
  RealColumn get discount => real().nullable()();
  RealColumn get taxAmount => real().nullable()();
  RealColumn get total => real()();
  TextColumn get status => text()();
  TextColumn get paymentStatus => text()();
  TextColumn get customerId => text().nullable()();
  // The till made this customer up: the server adds them when the sale arrives.
  BoolColumn get newCustomer => boolean().withDefault(const Constant(false))();
  TextColumn get customerName => text().nullable()();
  TextColumn get customerPhone => text().nullable()();
  TextColumn get notes => text().nullable()();
  BoolColumn get isSynced => boolean().withDefault(const Constant(false))();
  TextColumn get serverInvoiceId => text().nullable()();
  TextColumn get paymentMethod => text().withDefault(const Constant('cash'))();
  RealColumn get amountPaid => real().withDefault(const Constant(0.0))();
  TextColumn get soldBy => text().nullable()(); // Staff id: another cashier may do the sync
  // The shop's rounding when it was sold
  IntColumn get lineDecimals => integer().withDefault(const Constant(2))();
  IntColumn get totalDecimals => integer().withDefault(const Constant(2))();
  RealColumn get rounding => real().withDefault(const Constant(0.0))();
  DateTimeColumn get createdAt => dateTime()();
  DateTimeColumn get updatedAt => dateTime()();
  TextColumn get shiftId => text().nullable()();
  // VAT was worked out after the bill discount (D44). A sale queued before this keeps the old rule.
  BoolColumn get vatAfterDiscount => boolean().withDefault(const Constant(false))();
  // Sold at prices with the VAT inside.
  BoolColumn get pricesIncludeVat => boolean().withDefault(const Constant(false))();

  @override
  Set<Column> get primaryKey => {id};
}

class OrderItems extends Table {
  TextColumn get id => text()();
  TextColumn get orderId => text().references(Orders, #id, onDelete: KeyAction.cascade)();
  TextColumn get productId => text()();
  TextColumn get productName => text()();
  RealColumn get quantity => real()(); // In the product's own unit, also when sold by pack
  RealColumn get unitPrice => real()();
  TextColumn get pack => text().nullable()(); // JSON of the pack, with the price it is sold at
  RealColumn get discount => real().nullable()();
  RealColumn get taxAmount => real().nullable()();
  RealColumn get vatRatePct => real().withDefault(const Constant(0.0))();
  RealColumn get vatAmount => real().withDefault(const Constant(0.0))();
  TextColumn get notes => text().nullable()();
  IntColumn get warrantyMonths => integer().nullable()(); // As the product had it when it was sold
  TextColumn get serials => text().nullable()(); // One serial number on each line

  @override
  Set<Column> get primaryKey => {id};
}

class StockAdjustments extends Table {
  TextColumn get id => text()();
  TextColumn get sku => text()();
  RealColumn get quantity => real()();
  TextColumn get type => text()(); // damage, gift_out, expired, etc.
  TextColumn get reasonCode => text().nullable()();
  TextColumn get notes => text().nullable()();
  BoolColumn get isSynced => boolean().withDefault(const Constant(false))();
  DateTimeColumn get createdAt => dateTime()();

  @override
  Set<Column> get primaryKey => {id};
}

/// A cashier's shift. It can be opened and closed offline, and is sent with the sales.
@DataClassName('TillShift')
class TillShifts extends Table {
  TextColumn get id => text()(); // A UUID made here: the server keeps it
  TextColumn get staffId => text()();
  DateTimeColumn get openedAt => dateTime()();
  RealColumn get openingCash => real()();
  DateTimeColumn get closedAt => dateTime().nullable()();
  RealColumn get countedCash => real().nullable()();
  TextColumn get note => text().nullable()();
  // Worked out by the server when the close arrives
  RealColumn get expectedCash => real().nullable()();
  RealColumn get difference => real().nullable()();
  BoolColumn get openSynced => boolean().withDefault(const Constant(false))();
  BoolColumn get closeSynced => boolean().withDefault(const Constant(false))();

  @override
  Set<Column> get primaryKey => {id};
}

/// The shop's customers as the last sync sent them, for choosing one at checkout.
@DataClassName('TillCustomerRow')
class TillCustomers extends Table {
  TextColumn get id => text()();
  TextColumn get code => text()();
  TextColumn get nameEn => text()();
  TextColumn get nameBn => text()();
  TextColumn get phone => text()();
  RealColumn get due => real()();

  @override
  Set<Column> get primaryKey => {id};
}

/// Category names by id: a sync of changes only sends the products that changed.
@DataClassName('CatalogCategory')
class CatalogCategories extends Table {
  TextColumn get id => text()();
  TextColumn get name => text()();

  @override
  Set<Column> get primaryKey => {id};
}

/// Carts set aside on this phone. The row [currentCart] has no lines: it keeps what was typed at the
/// checkout for the cart that is open.
@DataClassName('HeldSaleRow')
class HeldSales extends Table {
  TextColumn get id => text()();
  TextColumn get tenant => text().withDefault(const Constant(''))();
  TextColumn get branch => text().withDefault(const Constant(''))();
  TextColumn get username => text().withDefault(const Constant(''))();
  DateTimeColumn get heldAt => dateTime()();
  TextColumn get note => text().withDefault(const Constant(''))();
  TextColumn get draft => text().nullable()();
  TextColumn get lines => text().withDefault(const Constant('[]'))();
  RealColumn get total => real().withDefault(const Constant(0))();
  IntColumn get items => integer().withDefault(const Constant(0))();

  @override
  Set<Column> get primaryKey => {id};
}

@DriftDatabase(tables: [
  Products,
  CartItems,
  Orders,
  OrderItems,
  StockAdjustments,
  TillShifts,
  TillCustomers,
  CatalogCategories,
  HeldSales,
])
class AppDatabase extends _$AppDatabase {
  AppDatabase() : super(_openConnection());
  AppDatabase.forTesting(super.e);

  @override
  int get schemaVersion => 19;

  @override
  MigrationStrategy get migration => MigrationStrategy(
    onCreate: (m) async => await m.createAll(),
    onUpgrade: (m, from, to) async {
      if (from < 2) {
        // Add new columns for version 2
        await m.addColumn(products, products.sellPrice);
        await m.addColumn(products, products.images);
        await m.addColumn(products, products.color);
        await m.addColumn(products, products.size);
        await m.addColumn(products, products.attributes);
        await m.addColumn(products, products.specifications);
        await m.addColumn(products, products.variants);
      }
      if (from < 3) {
        // Version 3: Bilingual and Sync columns
        await m.addColumn(products, products.nameEn);
        await m.addColumn(products, products.nameBn);
        await m.addColumn(products, products.descriptionEn);
        await m.addColumn(products, products.descriptionBn);
        await m.addColumn(orders, orders.isSynced);
        await m.addColumn(orders, orders.serverInvoiceId);
        await m.addColumn(orderItems, orderItems.vatRatePct);
        await m.addColumn(orderItems, orderItems.vatAmount);
      }
      if (from < 4) {
        // Version 4: Stock Adjustments table
        await m.createTable(stockAdjustments);
      }
      if (from < 5) {
        // Version 5: Payment method and amount paid columns
        await m.addColumn(orders, orders.paymentMethod);
        await m.addColumn(orders, orders.amountPaid);
      }
      if (from < 6) {
        // Version 6: Who makes the product
        await m.addColumn(products, products.manufacturer);
      }
      if (from < 7) {
        // Version 7: Decimal quantities, packs, and who made the sale. The tables are copied, since
        // SQLite cannot change the type of a column.
        // ignore_for_file: experimental_member_use
        await m.alterTable(TableMigration(products, newColumns: [products.allowDecimal, products.packs, products.variantGroup, products.categoryId, products.warrantyMonths, products.hasSerials]));
        await m.alterTable(TableMigration(cartItems, newColumns: [cartItems.pack]));
        await m.alterTable(TableMigration(orderItems, newColumns: [orderItems.pack, orderItems.warrantyMonths, orderItems.serials]));
        await m.addColumn(orders, orders.soldBy);
      }
      if (from < 8) {
        // Version 8: The rounding a sale was made with. Older sales had 2 decimals and none.
        await m.addColumn(orders, orders.lineDecimals);
        await m.addColumn(orders, orders.totalDecimals);
        await m.addColumn(orders, orders.rounding);
      }
      if (from < 9) {
        await m.addColumn(orders, orders.customerId);
        await m.addColumn(orders, orders.newCustomer);
      }
      if (from < 10) {
        await m.createTable(tillShifts);
        await m.addColumn(orders, orders.shiftId);
      }
      // Version 11: Sizes and colours of one style. Version 7 copied the table with it already.
      if (from >= 7 && from < 11) {
        await m.addColumn(products, products.variantGroup);
      }
      if (from < 12) {
        await m.addColumn(orders, orders.vatAfterDiscount);
      }
      if (from < 13) {
        await m.createTable(tillCustomers);
      }
      if (from < 14) {
        // Version 14: A sync of changes only, and product search in the database.
        if (from >= 7) await m.addColumn(products, products.categoryId);
        await m.createTable(catalogCategories);
        await m.createIndex(productsBarcode);
        await m.createIndex(productsSku);
        await m.createIndex(productsName);
      }
      if (from < 15) {
        await m.addColumn(orders, orders.pricesIncludeVat);
      }
      // Version 16: A low-stock level can be a part of a unit. Version 7 copies the table with it already.
      if (from >= 7 && from < 16) {
        await m.alterTable(TableMigration(products, newColumns: [products.warrantyMonths, products.hasSerials]));
      }
      // Version 17: Warranty. Versions 7 and 16 copied the products with it already, and 7 the sale lines.
      if (from >= 16 && from < 17) {
        await m.addColumn(products, products.warrantyMonths);
      }
      if (from >= 7 && from < 17) {
        await m.addColumn(orderItems, orderItems.warrantyMonths);
      }
      if (from < 18) await m.createTable(heldSales);
      // Version 19: Serial numbers. The copies of versions 7 and 16 have them already.
      if (from >= 16 && from < 19) await m.addColumn(products, products.hasSerials);
      if (from >= 7 && from < 19) await m.addColumn(orderItems, orderItems.serials);
    },
  );

  static QueryExecutor _openConnection() {
    return driftDatabase(
      name: 'shopper_mobile_db',
      web: DriftWebOptions(
        sqlite3Wasm: Uri.parse('sqlite3.wasm'),
        driftWorker: Uri.parse('drift_worker.js'),
      ),
    );
  }


  /// Ids of queued stock changes the server refused because this role may not change stock.
  /// They stay on the phone but are not sent again until the next sign-in.
  final ValueNotifier<Set<String>> refusedAdjustments = ValueNotifier(const {});

  /// Ids of queued stock changes the server would not take for another reason.
  /// They stay on the phone and are sent again.
  final ValueNotifier<Set<String>> rejectedAdjustments = ValueNotifier(const {});

  // Product operations
  Future<List<Product>> getAllProducts() => select(products).get();

  Future<Product?> getProductById(String id) =>
      (select(products)..where((tbl) => tbl.id.equals(id))).getSingleOrNull();

  Future<void> insertProduct(ProductsCompanion product) =>
      into(products).insert(product, mode: InsertMode.insertOrReplace);

  Future<void> insertProducts(List<ProductsCompanion> productList) async {
    await batch((batch) {
      batch.insertAll(products, productList, mode: InsertMode.insertOrReplace);
    });
  }

  Future<void> updateProduct(ProductsCompanion product) =>
      update(products).replace(product);

  Future<void> deleteProduct(String id) =>
      (delete(products)..where((tbl) => tbl.id.equals(id))).go();

  Future<void> clearProducts() => delete(products).go();

  /// One page of the saved products by name. [searchQuery] is part of a name, maker, code or
  /// barcode, or a whole pack barcode.
  Future<List<Product>> queryProducts({
    String? searchQuery,
    String? category,
    int? limit,
    int? offset,
  }) {
    final query = select(products)..orderBy([(t) => OrderingTerm(expression: t.nameEn)]);
    final wanted = category?.trim().toLowerCase() ?? '';
    if (wanted.isNotEmpty) query.where((t) => t.category.lower().equals(wanted));
    final text = searchQuery?.trim().toLowerCase() ?? '';
    if (text.isNotEmpty) {
      // instr, unlike LIKE, takes % and _ as they are written.
      Expression<bool> has(Expression<String> column, String part) =>
          FunctionCallExpression<int>('instr', [column.lower(), Variable<String>(part)]).isBiggerThanValue(0);
      query.where((t) =>
          has(t.nameEn, text) |
          has(t.nameBn, text) |
          has(t.brand, text) |
          has(t.manufacturer, text) |
          has(t.sku, text) |
          has(t.barcode, text) |
          has(t.packs, '"barcode":"$text"'));
    }
    // SQLite reads a limit of -1 as "no limit".
    if (limit != null || offset != null) query.limit(limit ?? -1, offset: offset);
    return query.get();
  }

  Future<List<Product>> productsByIds(Iterable<String> ids) async {
    final wanted = ids.toSet().toList();
    return [
      for (var i = 0; i < wanted.length; i += 500)
        ...await (select(products)..where((t) => t.id.isIn(wanted.skip(i).take(500)))).get(),
    ];
  }

  Future<bool> hasProducts() async => (await (select(products)..limit(1)).get()).isNotEmpty;

  /// Saves what a sync sent. [full] is the whole catalog; else only what changed or was removed.
  Future<void> applyCatalog({
    required bool full,
    required List<ProductsCompanion> changed,
    required Map<String, String> categories,
    List<String> removedProducts = const [],
    List<String> removedCategories = const [],
  }) async {
    await transaction(() async {
      if (full) {
        await delete(products).go();
        await delete(catalogCategories).go();
      }
      final names = {for (final c in await select(catalogCategories).get()) c.id: c.name};
      for (final entry in categories.entries) {
        if (names[entry.key] == entry.value) continue;
        await into(catalogCategories).insertOnConflictUpdate(
            CatalogCategoriesCompanion.insert(id: entry.key, name: entry.value));
        if (names.containsKey(entry.key)) {
          await (update(products)..where((t) => t.categoryId.equals(entry.key)))
              .write(ProductsCompanion(category: Value(entry.value)));
        }
        names[entry.key] = entry.value;
      }
      for (final id in removedCategories) {
        names.remove(id);
        await (delete(catalogCategories)..where((t) => t.id.equals(id))).go();
        await (update(products)..where((t) => t.categoryId.equals(id)))
            .write(const ProductsCompanion(categoryId: Value(null), category: Value(null)));
      }
      for (final id in removedProducts) {
        await deleteProduct(id);
      }
      await insertProducts([
        for (final p in changed)
          p.categoryId.value == null ? p : p.copyWith(category: Value(names[p.categoryId.value])),
      ]);
    });
  }

  // FTS Search
  Future<List<Product>> getVariants(String group) =>
      (select(products)
            ..where((t) => t.variantGroup.equals(group))
            ..orderBy([(t) => OrderingTerm(expression: t.sku)]))
          .get();

  Future<List<Product>> searchProducts(String query) async {
    final likeQuery = '%$query%';
    return (select(products)
      ..where((tbl) => 
        tbl.nameEn.like(likeQuery) | 
        tbl.nameBn.like(likeQuery) | 
        tbl.brand.like(likeQuery) |
        tbl.manufacturer.like(likeQuery) |
        tbl.barcode.equals(query) | 
        tbl.packs.like('%"barcode":"$query"%') |
        tbl.sku.equals(query)
      )
    ).get();
  }

  // Cart operations
  Future<List<CartItem>> getAllCartItems() => select(cartItems).get();

  Future<CartItem?> getCartItemById(String id) =>
      (select(cartItems)..where((tbl) => tbl.id.equals(id))).getSingleOrNull();

  Future<void> insertCartItem(CartItemsCompanion cartItem) =>
      into(cartItems).insert(cartItem, mode: InsertMode.insertOrReplace);

  Future<void> updateCartItem(CartItemsCompanion cartItem) =>
      update(cartItems).replace(cartItem);

  Future<void> deleteCartItem(String id) => transaction(() async {
        await (delete(cartItems)..where((tbl) => tbl.id.equals(id))).go();
        if ((await getAllCartItems()).isEmpty) await deleteHeld(currentCart);
      });

  Future<void> clearCart() => transaction(() async {
        await delete(cartItems).go();
        await deleteHeld(currentCart);
      });

  /// The id of the row with what was typed at the checkout for the open cart.
  static const currentCart = 'cart';

  Future<HeldSaleRow?> heldById(String id) =>
      (select(heldSales)..where((t) => t.id.equals(id))).getSingleOrNull();

  Future<void> saveHeld(HeldSalesCompanion row) => into(heldSales).insertOnConflictUpdate(row);

  Future<void> deleteHeld(String id) => (delete(heldSales)..where((t) => t.id.equals(id))).go();

  /// The carts this user set aside in this branch, the newest first.
  Stream<List<HeldSaleRow>> watchHeld({required String tenant, required String branch, required String username}) =>
      (select(heldSales)
            ..where((t) =>
                t.id.equals(currentCart).not() &
                t.tenant.equals(tenant) &
                t.username.equals(username) &
                (branch.isEmpty ? const Constant(true) : t.branch.isIn([branch, ''])))
            ..orderBy([(t) => OrderingTerm.desc(t.heldAt)]))
          .watch();

  // Order operations
  Future<List<Order>> getAllOrders() => select(orders).get();

  /// Newest first. [to] is included, [before] is not.
  Future<List<Order>> findOrders({
    int? limit,
    int? offset,
    String? status,
    DateTime? from,
    DateTime? to,
    DateTime? before,
  }) {
    final query = select(orders)..orderBy([(t) => OrderingTerm.desc(t.createdAt)]);
    if (status != null) query.where((t) => t.status.equals(status));
    if (from != null) query.where((t) => t.createdAt.isBiggerOrEqualValue(from));
    if (to != null) query.where((t) => t.createdAt.isSmallerOrEqualValue(to));
    if (before != null) query.where((t) => t.createdAt.isSmallerThanValue(before));
    // SQLite reads a limit of -1 as "no limit".
    if (limit != null || offset != null) query.limit(limit ?? -1, offset: offset);
    return query.get();
  }

  Future<Order?> getOrderById(String id) =>
      (select(orders)..where((tbl) => tbl.id.equals(id))).getSingleOrNull();

  Future<void> insertOrder(OrdersCompanion order) =>
      into(orders).insert(order, mode: InsertMode.insertOrReplace);

  Future<void> updateOrder(OrdersCompanion order) =>
      update(orders).replace(order);

  Future<void> deleteOrder(String id) =>
      (delete(orders)..where((tbl) => tbl.id.equals(id))).go();

  Future<void> clearOrders() => delete(orders).go();

  // Order items operations
  Future<List<OrderItem>> getOrderItems(String orderId) =>
      (select(orderItems)..where((tbl) => tbl.orderId.equals(orderId))).get();

  /// The items of many orders, by order id. In parts, since SQLite limits the values in one query.
  Future<Map<String, List<OrderItem>>> getItemsOfOrders(List<String> orderIds) async {
    final result = <String, List<OrderItem>>{};
    for (var i = 0; i < orderIds.length; i += 500) {
      final part = orderIds.skip(i).take(500);
      for (final item in await (select(orderItems)..where((t) => t.orderId.isIn(part))).get()) {
        (result[item.orderId] ??= []).add(item);
      }
    }
    return result;
  }

  Future<void> insertOrderItem(OrderItemsCompanion orderItem) =>
      into(orderItems).insert(orderItem);

  Future<void> insertOrderItems(List<OrderItemsCompanion> orderItemsList) =>
      batch((batch) {
        batch.insertAll(orderItems, orderItemsList);
      });

  Future<void> deleteOrderItems(String orderId) =>
      (delete(orderItems)..where((tbl) => tbl.orderId.equals(orderId))).go();

  // Stock Adjustment operations
  Future<List<StockAdjustment>> getUnsyncedAdjustments() =>
      (select(stockAdjustments)..where((tbl) => tbl.isSynced.equals(false))).get();

  Future<void> insertAdjustment(StockAdjustmentsCompanion adjustment) =>
      into(stockAdjustments).insert(adjustment, mode: InsertMode.replace);

  Future<void> markAdjustmentSynced(String id) =>
      (update(stockAdjustments)..where((tbl) => tbl.id.equals(id)))
          .write(const StockAdjustmentsCompanion(isSynced: Value(true)));

  Future<void> clearSyncedAdjustments() =>
      (delete(stockAdjustments)..where((tbl) => tbl.isSynced.equals(true))).go();

  Future<void> clearAllAdjustments() => delete(stockAdjustments).go();

  /// With [ignoreRefused], stock changes that wait for a manager do not count.
  Future<bool> hasUnsyncedTenantData({bool ignoreRefused = false}) async {
    final order = await (select(orders)
          ..where((t) => t.isSynced.equals(false))
          ..limit(1))
        .getSingleOrNull();
    if (order != null) return true;
    if ((await _pendingShifts().get()).isNotEmpty) return true;
    return (await getUnsyncedAdjustments())
        .any((a) => !ignoreRefused || !refusedAdjustments.value.contains(a.id));
  }

  /// With [keepUnsyncedAdjustments], stock changes not yet sent stay for the shop's next user.
  Future<void> clearTenantData({bool keepUnsyncedAdjustments = false}) async {
    await transaction(() async {
      await clearCart();
      await delete(heldSales).go();
      await delete(orderItems).go();
      await clearOrders();
      await clearProducts();
      await delete(catalogCategories).go();
      await delete(tillShifts).go();
      await delete(tillCustomers).go();
      await (keepUnsyncedAdjustments ? clearSyncedAdjustments() : clearAllAdjustments());
    });
  }

  Future<List<TillCustomerRow>> customers() => select(tillCustomers).get();

  /// What each customer still owes on sales that are not sent yet; the server's dues do not have them.
  Future<Map<String, double>> unsentDues() async {
    final unsent = await (select(orders)
          ..where((t) => t.isSynced.equals(false) & t.status.equals('completed') & t.customerId.isNotNull()))
        .get();
    final dues = <String, double>{};
    for (final o in unsent) {
      final owed = roundMoney(o.total - o.amountPaid);
      if (owed > 0) dues[o.customerId!] = roundMoney((dues[o.customerId!] ?? 0) + owed);
    }
    return dues;
  }

  /// [sent] is the whole list as the server sends it, or only the changed ones when [whole] is false.
  /// Marks the sales the server has cancelled. In parts, since SQLite limits the values in one query.
  Future<void> cancelSales(List<String> invoiceIds) => transaction(() async {
        for (var start = 0; start < invoiceIds.length; start += 500) {
          final part = invoiceIds.sublist(start, min(start + 500, invoiceIds.length));
          await (update(orders)..where((t) => t.serverInvoiceId.isIn(part)))
              .write(const OrdersCompanion(status: Value('cancelled')));
        }
      });

  Future<void> replaceCustomers(List<dynamic> sent, {bool whole = true}) async {
    String text(Map<dynamic, dynamic> row, String key) => row[key]?.toString() ?? '';
    await transaction(() async {
      if (whole) await delete(tillCustomers).go();
      await batch((b) => b.insertAll(
            tillCustomers,
            [
              for (final row in sent.cast<Map<dynamic, dynamic>>())
                TillCustomersCompanion.insert(
                  id: row['id'].toString(),
                  code: text(row, 'code'),
                  nameEn: text(row, 'name_en'),
                  nameBn: text(row, 'name_bn'),
                  phone: text(row, 'phone'),
                  due: double.tryParse(text(row, 'due')) ?? 0,
                ),
            ],
            mode: InsertMode.insertOrReplace,
          ));
    });
  }

  Future<DateTime?> newestSaleTime() async => (await findOrders(limit: 1)).firstOrNull?.createdAt;

  /// Removes at most [limit] sales from before [before], with their items, and returns how many.
  /// Only a sale the server has as an invoice, and not one of a shift that is open or not yet sent.
  Future<int> removeOldSales(DateTime before, {int limit = 500}) => transaction(() async {
        final unfinished = selectOnly(tillShifts)
          ..addColumns([tillShifts.id])
          ..where(tillShifts.closedAt.isNull() |
              tillShifts.openSynced.equals(false) |
              tillShifts.closeSynced.equals(false));
        final old = await (select(orders)
              ..where((t) =>
                  t.isSynced.equals(true) &
                  t.serverInvoiceId.isNotNull() &
                  t.serverInvoiceId.equals('').not() &
                  t.createdAt.isSmallerThanValue(before) &
                  (t.shiftId.isNull() | t.shiftId.isNotInQuery(unfinished)))
              ..limit(limit))
            .get();
        final ids = [for (final o in old) o.id];
        if (ids.isEmpty) return 0;
        await (delete(orderItems)..where((t) => t.orderId.isIn(ids))).go();
        await (delete(orders)..where((t) => t.id.isIn(ids))).go();
        return ids.length;
      });

  // Shifts
  SimpleSelectStatement<$TillShiftsTable, TillShift> _pendingShifts() => select(tillShifts)
    ..where((t) => t.openSynced.equals(false) | (t.closedAt.isNotNull() & t.closeSynced.equals(false)))
    ..orderBy([(t) => OrderingTerm.asc(t.openedAt)]);

  /// What this staff member still has to send, oldest first.
  Future<List<TillShift>> pendingShifts(String staffId) =>
      (_pendingShifts()..where((t) => t.staffId.equals(staffId))).get();

  Future<TillShift?> openShiftOf(String staffId) => (select(tillShifts)
        ..where((t) => t.staffId.equals(staffId) & t.closedAt.isNull())
        ..limit(1))
      .getSingleOrNull();

  Future<TillShift?> lastClosedShift(String staffId) => (select(tillShifts)
        ..where((t) => t.staffId.equals(staffId) & t.closedAt.isNotNull())
        ..orderBy([(t) => OrderingTerm.desc(t.closedAt)])
        ..limit(1))
      .getSingleOrNull();

  Future<void> updateShift(String id, TillShiftsCompanion changes) =>
      (update(tillShifts)..where((t) => t.id.equals(id))).write(changes);

  Future<int> unsentSales() async =>
      (await (select(orders)..where((t) => t.isSynced.equals(false))).get()).length;

  Future<HomeStats> homeStats(DateTime now) async {
    final dayStart = DateTime(now.year, now.month, now.day);
    final today = await (select(orders)..where((t) => t.createdAt.isBiggerOrEqualValue(dayStart))).get();
    final sales = today.where((o) => o.status == 'completed').toList();
    final unsynced = await (select(orders)..where((t) => t.isSynced.equals(false))).get();
    final active = await (select(products)..where((t) => t.isActive.equals(true))).get();
    return HomeStats(
      salesTotal: sales.fold(0.0, (sum, o) => sum + o.total),
      salesCount: sales.length,
      unsyncedSales: unsynced.length,
      lowStock: active
          .where((p) => p.minStockLevel != null && p.stockQuantity <= p.minStockLevel!)
          .length,
    );
  }
}

class HomeStats {
  const HomeStats({
    required this.salesTotal,
    required this.salesCount,
    required this.unsyncedSales,
    required this.lowStock,
  });

  final double salesTotal;
  final int salesCount;
  final int unsyncedSales;
  final int lowStock;
}
