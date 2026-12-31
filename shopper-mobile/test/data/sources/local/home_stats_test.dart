import 'package:drift/drift.dart' hide isNull;
import 'package:flutter_test/flutter_test.dart';
import 'package:shopper_mobile/data/sources/local/database/app_database.dart';

import '../../../helpers/test_database.dart';

void main() {
  test('homeStats counts today, unsynced sales and low stock', () async {
    final db = createTestDatabase();
    addTearDown(db.close);
    final now = DateTime(2026, 12, 18, 15);
    final today = DateTime(2026, 12, 18, 9);
    final yesterday = DateTime(2026, 12, 17, 20);

    Future<void> order(String id, double total, String status, DateTime at, bool synced) =>
        db.into(db.orders).insert(OrdersCompanion.insert(
              id: id,
              orderNumber: id,
              subtotal: total,
              total: total,
              status: status,
              paymentStatus: 'paid',
              createdAt: at,
              updatedAt: at,
              isSynced: Value(synced),
            ));
    await order('o1', 100, 'completed', today, true);
    await order('o2', 50.5, 'completed', today, false);
    await order('o3', 999, 'cancelled', today, false);
    await order('o4', 70, 'completed', yesterday, true);

    Future<void> product(String id, double stock, double? min, bool active) =>
        db.into(db.products).insert(ProductsCompanion.insert(
              id: id,
              nameEn: id,
              price: 10,
              stockQuantity: stock,
              createdAt: now,
              updatedAt: now,
              minStockLevel: Value(min),
              isActive: Value(active),
            ));
    await product('p1', 2, 5, true);
    await product('p2', 10, 5, true);
    await product('p3', 0, null, true);
    await product('p4', 1, 5, false);
    await product('p5', 2.4, 2.5, true);

    final stats = await db.homeStats(now);
    expect(stats.salesTotal, 150.5);
    expect(stats.salesCount, 2);
    expect(stats.unsyncedSales, 2);
    expect(stats.lowStock, 2);
  });
}
