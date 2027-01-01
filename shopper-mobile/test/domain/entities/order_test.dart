import 'package:flutter_test/flutter_test.dart';
import 'package:shopper_mobile/domain/entities/order.dart';

Order _order({bool isSynced = false, String? serverInvoiceId}) => Order(
      id: 'o1',
      orderNumber: 'POS-1',
      items: const [],
      subtotal: 10,
      total: 10,
      status: OrderStatus.completed,
      paymentStatus: PaymentStatus.paid,
      createdAt: DateTime(2026, 12, 31),
      updatedAt: DateTime(2026, 12, 31),
      isSynced: isSynced,
      serverInvoiceId: serverInvoiceId,
    );

void main() {
  test('a sale that has been sent differs from one still waiting', () {
    expect(_order(isSynced: true), isNot(_order()));
    expect(_order(serverInvoiceId: 'inv-1'), isNot(_order()));
  });
}
