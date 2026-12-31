import 'package:drift/drift.dart' show Value;
import 'package:flutter_test/flutter_test.dart';

import 'package:shopper_mobile/data/sources/local/database/app_database.dart';

import '../helpers/test_database.dart';

/// A sale the server has cancelled stops counting on the till.
void main() {
  late AppDatabase database;

  setUp(() => database = createTestDatabase());
  tearDown(() => database.close());

  Future<void> store(String id, String? invoice) => database.insertOrder(OrdersCompanion.insert(
        id: id,
        orderNumber: 'ORD-$id',
        subtotal: 100,
        total: 100,
        status: 'completed',
        paymentStatus: 'pending',
        isSynced: Value(invoice != null),
        serverInvoiceId: Value(invoice),
        createdAt: DateTime.now(),
        updatedAt: DateTime.now(),
      ));

  test('only the sales with a cancelled invoice are marked, past one query part too', () async {
    await store('a', 'inv-a');
    await store('b', 'inv-b');
    await store('unsent', null);

    await database.cancelSales([for (var i = 0; i < 600; i++) 'other-$i', 'inv-a']);

    final status = {for (final o in await database.select(database.orders).get()) o.id: o.status};
    expect(status, {'a': 'cancelled', 'b': 'completed', 'unsent': 'completed'});
  });

  test('only sales still to be sent add to what a customer owes', () async {
    Future<void> sale(String id, double total, double paid, {bool synced = false, String status = 'completed'}) =>
        database.insertOrder(OrdersCompanion.insert(
          id: id,
          orderNumber: 'ORD-$id',
          customerId: const Value('c1'),
          subtotal: total,
          total: total,
          amountPaid: Value(paid),
          status: status,
          paymentStatus: 'pending',
          isSynced: Value(synced),
          createdAt: DateTime.now(),
          updatedAt: DateTime.now(),
        ));
    await sale('a', 100.10, 0);
    await sale('b', 50, 49.80);
    await sale('paid', 30, 30);
    await sale('sent', 500, 0, synced: true);
    await sale('dropped', 70, 0, status: 'cancelled');

    expect(await database.unsentDues(), {'c1': 100.30});
  });
}
