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
}
