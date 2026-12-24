import 'package:drift/native.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shopper_mobile/data/sources/local/database/app_database.dart';

void main() {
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
      raw.execute('PRAGMA user_version = 5');
    }));
    addTearDown(database.close);

    final product = (await database.getAllProducts()).single;
    expect((product.nameEn, product.manufacturer), ('Rice', null));
  });
}
