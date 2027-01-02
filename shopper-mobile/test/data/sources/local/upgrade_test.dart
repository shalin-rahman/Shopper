import 'dart:io';

import 'package:dartz/dartz.dart' hide Order;
import 'package:drift/native.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shopper_mobile/data/repositories/cart_repository_impl.dart';
import 'package:shopper_mobile/data/repositories/order_repository_impl.dart';
import 'package:shopper_mobile/data/sources/local/database/app_database.dart';

import '../../../helpers/mocks.dart';

/// The tables of version 6 for the cart, the sales and the stock changes, which version 5 had too.
void _version6Sales(void Function(String) execute) {
  execute('''
    CREATE TABLE cart_items (
      id TEXT NOT NULL PRIMARY KEY, product_id TEXT NOT NULL, product_name TEXT NOT NULL, product_image_url TEXT,
      quantity INTEGER NOT NULL, unit_price REAL NOT NULL, discount REAL, notes TEXT, added_at INTEGER NOT NULL)
  ''');
  execute('''
    CREATE TABLE orders (
      id TEXT NOT NULL PRIMARY KEY, order_number TEXT NOT NULL, subtotal REAL NOT NULL, discount REAL,
      tax_amount REAL, total REAL NOT NULL, status TEXT NOT NULL, payment_status TEXT NOT NULL,
      customer_name TEXT, customer_phone TEXT, notes TEXT, is_synced INTEGER NOT NULL DEFAULT 0,
      server_invoice_id TEXT, payment_method TEXT NOT NULL DEFAULT 'cash', amount_paid REAL NOT NULL DEFAULT 0.0,
      created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL)
  ''');
  execute('''
    CREATE TABLE order_items (
      id TEXT NOT NULL PRIMARY KEY, order_id TEXT NOT NULL REFERENCES orders (id) ON DELETE CASCADE,
      product_id TEXT NOT NULL, product_name TEXT NOT NULL, quantity INTEGER NOT NULL, unit_price REAL NOT NULL,
      discount REAL, tax_amount REAL, vat_rate_pct REAL NOT NULL DEFAULT 0.0,
      vat_amount REAL NOT NULL DEFAULT 0.0, notes TEXT)
  ''');
  execute('''
    CREATE TABLE stock_adjustments (
      id TEXT NOT NULL PRIMARY KEY, sku TEXT NOT NULL, quantity REAL NOT NULL, type TEXT NOT NULL, reason_code TEXT,
      notes TEXT, is_synced INTEGER NOT NULL DEFAULT 0, created_at INTEGER NOT NULL)
  ''');
}

void main() {
  for (final version in [7, 8]) {
    test('a phone on version $version sends its unsynced sale with the rounding it was made with', () async {
    final database = AppDatabase.forTesting(NativeDatabase.memory(setup: (raw) {
      raw.execute('''
        CREATE TABLE orders (
          id TEXT NOT NULL PRIMARY KEY, order_number TEXT NOT NULL, subtotal REAL NOT NULL, discount REAL,
          tax_amount REAL, total REAL NOT NULL, status TEXT NOT NULL, payment_status TEXT NOT NULL,
          customer_name TEXT, customer_phone TEXT, notes TEXT, is_synced INTEGER NOT NULL DEFAULT 0,
          server_invoice_id TEXT, payment_method TEXT NOT NULL DEFAULT 'cash', amount_paid REAL NOT NULL DEFAULT 0.0,
          sold_by TEXT, created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL)
      ''');
      raw.execute('''
        CREATE TABLE order_items (
          id TEXT NOT NULL PRIMARY KEY, order_id TEXT NOT NULL REFERENCES orders (id) ON DELETE CASCADE,
          product_id TEXT NOT NULL, product_name TEXT NOT NULL, quantity REAL NOT NULL, unit_price REAL NOT NULL,
          pack TEXT, discount REAL, tax_amount REAL, vat_rate_pct REAL NOT NULL DEFAULT 0.0,
          vat_amount REAL NOT NULL DEFAULT 0.0, notes TEXT)
      ''');
      raw.execute("INSERT INTO orders (id, order_number, subtotal, tax_amount, total, status, payment_status, "
          "amount_paid, sold_by, created_at, updated_at) "
          "VALUES ('o1', 'ORD-1', 34.27, 0, 34.27, 'completed', 'pending', 34.27, 'cashier-1', 0, 0)");
      raw.execute("INSERT INTO order_items (id, order_id, product_id, product_name, quantity, unit_price) "
          "VALUES ('i1', 'o1', 'p1', 'Rice', 1, 34.27)");
      raw.execute('''
        CREATE TABLE products (
          id TEXT NOT NULL PRIMARY KEY, name_en TEXT NOT NULL, name_bn TEXT, description_en TEXT,
          description_bn TEXT, barcode TEXT, sku TEXT, price REAL NOT NULL, cost_price REAL, sell_price REAL,
          category TEXT, brand TEXT, manufacturer TEXT, image_url TEXT, images TEXT, stock_quantity REAL NOT NULL,
          min_stock_level INTEGER, is_active INTEGER NOT NULL DEFAULT 1, is_taxable INTEGER NOT NULL DEFAULT 0,
          tax_rate REAL, unit TEXT, allow_decimal INTEGER NOT NULL DEFAULT 0, packs TEXT, color TEXT, size TEXT,
          attributes TEXT, specifications TEXT, variants TEXT,
          created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL)
      ''');
      raw.execute("INSERT INTO products (id, name_en, price, stock_quantity, created_at, updated_at) "
          "VALUES ('p1', 'Rice', 34.27, 4, 0, 0)");
      if (version == 8) {
        raw.execute('ALTER TABLE orders ADD COLUMN line_decimals INTEGER NOT NULL DEFAULT 2');
        raw.execute('ALTER TABLE orders ADD COLUMN total_decimals INTEGER NOT NULL DEFAULT 2');
        raw.execute('ALTER TABLE orders ADD COLUMN rounding REAL NOT NULL DEFAULT 0.0');
      }
      raw.execute('PRAGMA user_version = $version');
    }));
    addTearDown(database.close);

    final api = MockApiClient();
    when(() => api.offlinePunchOrders(any(), keepSession: any(named: 'keepSession')))
        .thenAnswer((_) async => const Right({'synced_local_ids': ['o1'], 'rejected': []}));
    await OrderRepositoryImpl(database, api).syncOrders();
    final sent = (verify(() => api.offlinePunchOrders(captureAny(), keepSession: any(named: 'keepSession')))
            .captured
            .single as List<Map<String, dynamic>>)
        .single;
    expect((sent['total'], sent['soldBy']), ('34.27', 'cashier-1'));
    // Sold before the update: VAT by the old rule, so the server is not told otherwise.
    expect(sent.containsKey('vatAfterDiscount'), false);
    expect(sent.containsKey('pricesIncludeVat'), false);
    expect((sent['lineDecimals'], sent['totalDecimals'], sent['rounding']), (2, 2, '0.00'));
    expect((sent.containsKey('customerId'), sent.containsKey('newCustomer')), (false, false));
    expect((await database.getAllProducts()).single.variantGroup, isNull);
    // What warranty it had is not known: the server takes the product's.
    expect(((sent['items'] as List).single as Map).containsKey('warrantyMonths'), false);
    });
  }

  test('a phone on version 6 keeps and sends its unsynced sale, and then takes decimals', () async {
    final database = AppDatabase.forTesting(NativeDatabase.memory(setup: (raw) {
      raw.execute('''
        CREATE TABLE products (
          id TEXT NOT NULL PRIMARY KEY, name_en TEXT NOT NULL, name_bn TEXT, description_en TEXT,
          description_bn TEXT, barcode TEXT, sku TEXT, price REAL NOT NULL, cost_price REAL, sell_price REAL,
          category TEXT, brand TEXT, manufacturer TEXT, image_url TEXT, images TEXT, stock_quantity INTEGER NOT NULL,
          min_stock_level INTEGER, is_active INTEGER NOT NULL DEFAULT 1, is_taxable INTEGER NOT NULL DEFAULT 0,
          tax_rate REAL, unit TEXT, color TEXT, size TEXT, attributes TEXT, specifications TEXT, variants TEXT,
          created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL)
      ''');
      _version6Sales(raw.execute);
      raw.execute("INSERT INTO products (id, name_en, price, stock_quantity, created_at, updated_at) "
          "VALUES ('p1', 'Rice', 72.5, 4, 0, 0)");
      raw.execute("INSERT INTO cart_items (id, product_id, product_name, quantity, unit_price, added_at) "
          "VALUES ('cart_p1', 'p1', 'Rice', 2, 72.5, 0)");
      raw.execute("INSERT INTO orders (id, order_number, subtotal, tax_amount, total, status, payment_status, "
          "amount_paid, created_at, updated_at) "
          "VALUES ('o1', 'ORD-1', 217.5, 10.88, 228.38, 'completed', 'pending', 228.38, 0, 0)");
      raw.execute("INSERT INTO order_items (id, order_id, product_id, product_name, quantity, unit_price, "
          "tax_amount, vat_rate_pct, vat_amount) VALUES ('i1', 'o1', 'p1', 'Rice', 3, 72.5, 10.88, 5, 10.88)");
      raw.execute('PRAGMA user_version = 6');
    }));
    addTearDown(database.close);

    expect(await database.hasUnsyncedTenantData(), isTrue);
    final api = MockApiClient();
    when(() => api.offlinePunchOrders(any(), keepSession: any(named: 'keepSession')))
        .thenAnswer((_) async => const Right({'synced_local_ids': ['o1'], 'rejected': []}));
    await OrderRepositoryImpl(database, api).syncOrders();
    final sent = verify(() => api.offlinePunchOrders(captureAny(), keepSession: any(named: 'keepSession')))
        .captured.single as List<Map<String, dynamic>>;
    expect((sent.single['total'], sent.single['soldBy']), ('228.38', null));
    expect((sent.single['lineDecimals'], sent.single['totalDecimals'], sent.single['rounding']), (2, 2, '0.00'));
    final item = (sent.single['items'] as List).single as Map;
    expect((item['quantity'], item['unitPrice'], item['vatAmount']), ('3', '72.50', '10.88'));
    expect(item.containsKey('packId'), isFalse);
    expect(await database.hasUnsyncedTenantData(), isFalse);

    final carts = CartRepositoryImpl(database);
    final cart = (await carts.updateCartItem(cartItemId: 'cart_p1', quantity: 1.255)).getOrElse(() => fail('cart'));
    expect((cart.items.single.quantity, cart.subtotal), (1.255, 90.99));
    expect((await database.getAllProducts()).single.stockQuantity, 4);
  });

  test('a phone on version 5 keeps its products and gets the manufacturer column', () async {
    final database = AppDatabase.forTesting(NativeDatabase.memory(setup: (raw) {
      raw.execute('''
        CREATE TABLE products (
          id TEXT NOT NULL PRIMARY KEY, name_en TEXT NOT NULL, name_bn TEXT, description_en TEXT,
          description_bn TEXT, barcode TEXT, sku TEXT, price REAL NOT NULL, cost_price REAL, sell_price REAL,
          category TEXT, brand TEXT, image_url TEXT, images TEXT, stock_quantity INTEGER NOT NULL,
          min_stock_level INTEGER, is_active INTEGER NOT NULL DEFAULT 1, is_taxable INTEGER NOT NULL DEFAULT 0,
          tax_rate REAL, unit TEXT, color TEXT, size TEXT, attributes TEXT, specifications TEXT, variants TEXT,
          created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL)
      ''');
      raw.execute("INSERT INTO products (id, name_en, price, stock_quantity, created_at, updated_at) "
          "VALUES ('p1', 'Rice', 72.5, 4, 0, 0)");
      _version6Sales(raw.execute);
      raw.execute('PRAGMA user_version = 5');
    }));
    addTearDown(database.close);

    final product = (await database.getAllProducts()).single;
    expect((product.nameEn, product.manufacturer), ('Rice', null));
  });

  test('a phone on version 16 keeps its products and sale lines and gets the warranty columns', () async {
    final folder = Directory.systemTemp.createTempSync();
    addTearDown(() => folder.deleteSync(recursive: true));
    final file = File('${folder.path}/till.db');
    final now = DateTime(2027);
    final before = AppDatabase.forTesting(NativeDatabase(file));
    await before.insertProduct(ProductsCompanion.insert(
        id: 'p1', nameEn: 'Fan', price: 900, stockQuantity: 4, createdAt: now, updatedAt: now));
    await before.insertOrder(OrdersCompanion.insert(
        id: 'o1', orderNumber: 'ORD-1', subtotal: 900, total: 900, status: 'completed', paymentStatus: 'pending',
        createdAt: now, updatedAt: now));
    await before.insertOrderItem(OrderItemsCompanion.insert(
        id: 'i1', orderId: 'o1', productId: 'p1', productName: 'Fan', quantity: 1, unitPrice: 900));
    // Back to version 16, which is this version without the later columns.
    await before.customStatement('ALTER TABLE products DROP COLUMN has_serials');
    await before.customStatement('ALTER TABLE order_items DROP COLUMN serials');
    await before.customStatement('ALTER TABLE products DROP COLUMN warranty_months');
    await before.customStatement('ALTER TABLE order_items DROP COLUMN warranty_months');
    await before.customStatement('DROP TABLE held_sales');
    await before.customStatement('PRAGMA user_version = 16');
    await before.close();

    final database = AppDatabase.forTesting(NativeDatabase(file));
    addTearDown(database.close);
    final product = (await database.getAllProducts()).single;
    expect((product.nameEn, product.warrantyMonths), ('Fan', null));
    final item = (await database.select(database.orderItems).get()).single;
    expect((item.productName, item.warrantyMonths), ('Fan', null));
  });

  test('a phone on version 17 keeps its cart and can hold it', () async {
    final folder = Directory.systemTemp.createTempSync();
    addTearDown(() => folder.deleteSync(recursive: true));
    final file = File('${folder.path}/till.db');
    final now = DateTime(2027);
    final before = AppDatabase.forTesting(NativeDatabase(file));
    await before.insertProduct(ProductsCompanion.insert(
        id: 'p1', nameEn: 'Fan', price: 900, stockQuantity: 4, createdAt: now, updatedAt: now));
    await CartRepositoryImpl(before).addToCart(productId: 'p1', quantity: 2);
    await before.customStatement('DROP TABLE held_sales');
    await before.customStatement('ALTER TABLE products DROP COLUMN has_serials');
    await before.customStatement('ALTER TABLE order_items DROP COLUMN serials');
    await before.customStatement('PRAGMA user_version = 17');
    await before.close();

    final database = AppDatabase.forTesting(NativeDatabase(file));
    addTearDown(database.close);
    expect((await CartRepositoryImpl(database).holdCart()).isRight(), isTrue);
    expect((await database.watchHeld(tenant: '', branch: '', username: '').first).single.items, 1);
  });

  test('a phone on version 18 keeps its products and sale lines and gets the serial number columns', () async {
    final folder = Directory.systemTemp.createTempSync();
    addTearDown(() => folder.deleteSync(recursive: true));
    final file = File('${folder.path}/till.db');
    final now = DateTime(2027);
    final before = AppDatabase.forTesting(NativeDatabase(file));
    await before.insertProduct(ProductsCompanion.insert(
        id: 'p1', nameEn: 'Phone', price: 900, stockQuantity: 4, createdAt: now, updatedAt: now));
    await before.insertOrder(OrdersCompanion.insert(
        id: 'o1', orderNumber: 'ORD-1', subtotal: 900, total: 900, status: 'completed', paymentStatus: 'pending',
        createdAt: now, updatedAt: now));
    await before.insertOrderItem(OrderItemsCompanion.insert(
        id: 'i1', orderId: 'o1', productId: 'p1', productName: 'Phone', quantity: 1, unitPrice: 900));
    await before.customStatement('ALTER TABLE products DROP COLUMN has_serials');
    await before.customStatement('ALTER TABLE order_items DROP COLUMN serials');
    await before.customStatement('PRAGMA user_version = 18');
    await before.close();

    final database = AppDatabase.forTesting(NativeDatabase(file));
    addTearDown(database.close);
    final product = (await database.getAllProducts()).single;
    expect((product.nameEn, product.hasSerials), ('Phone', false));
    final item = (await database.select(database.orderItems).get()).single;
    expect((item.productName, item.serials), ('Phone', null));
  });
}
