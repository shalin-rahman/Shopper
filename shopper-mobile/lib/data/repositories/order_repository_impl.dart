import 'dart:math';
import 'package:dartz/dartz.dart' hide Order;
import 'package:drift/drift.dart';
import 'package:flutter/foundation.dart' show visibleForTesting;
import '../../core/error/failures.dart';
import '../../domain/entities/cart.dart';
import '../../domain/entities/order.dart' as entity;
import '../../domain/repositories/order_repository.dart';
import '../sources/local/database/app_database.dart';
import '../sources/remote/api_client.dart';

final _random = Random.secure();

String _randomBase36(int length) =>
    [for (var i = 0; i < length; i++) _random.nextInt(36).toRadixString(36)].join();

@visibleForTesting
String newLocalId() => '${DateTime.now().millisecondsSinceEpoch}_${_randomBase36(8)}';

String _numberSecond = '';
final _secondSuffixes = <String>{};

/// `ORD-<yyMMdd>-<HHmmss>-<4 random base36>`. Never repeats on this phone; the random
/// part keeps two phones apart.
@visibleForTesting
String newOrderNumber(DateTime now) {
  String two(int v) => (v % 100).toString().padLeft(2, '0');
  final second = '${two(now.year)}${two(now.month)}${two(now.day)}'
      '-${two(now.hour)}${two(now.minute)}${two(now.second)}';
  if (second != _numberSecond) {
    _numberSecond = second;
    _secondSuffixes.clear();
  }
  String suffix;
  do {
    suffix = _randomBase36(4).toUpperCase();
  } while (!_secondSuffixes.add(suffix));
  return 'ORD-$second-$suffix';
}

class OrderRepositoryImpl implements OrderRepository {
  final AppDatabase database;
  final ApiClient remoteDataSource;

  OrderRepositoryImpl(this.database, this.remoteDataSource);

  // The server takes money with at most 2 decimals; raw doubles carry float noise.
  String? _money(double? v) => v?.toStringAsFixed(2);

  // What the shop keeps: never more than the total, and nothing on credit.
  double _collected(String method, double paid, double total) =>
      method == 'credit' ? 0 : max(0, min(paid, total));

  // `error` is a list of validation errors, or plain text.
  String _rejectionMessage(dynamic error) {
    if (error is List && error.isNotEmpty) {
      final first = error.first;
      return (first is Map ? first['msg'] ?? first : first).toString();
    }
    return error?.toString() ?? '';
  }

  @override
  Future<Either<Failure, entity.Order>> createOrder({
    required Cart cart,
    String? customerName,
    String? customerPhone,
    String? notes,
    String? paymentMethod,
    double? amountPaid,
  }) async {
    try {
      final result = await database.transaction(() async {
        final orderId = newLocalId();
        final now = DateTime.now();
        final orderNumber = newOrderNumber(now);
        final method = (paymentMethod ?? 'cash').trim().toLowerCase();

        // 1. Create Order entry
        final orderCompanion = OrdersCompanion.insert(
          id: orderId,
          orderNumber: orderNumber,
          subtotal: cart.subtotal,
          total: cart.total,
          discount: Value(cart.totalDiscount),
          taxAmount: Value(cart.taxAmount),
          status: entity.OrderStatus.completed.value,
          paymentStatus: entity.PaymentStatus.pending.value,
          customerName: Value(customerName),
          customerPhone: Value(customerPhone),
          notes: Value(notes),
          paymentMethod: Value(method),
          amountPaid: Value(_collected(method, amountPaid ?? 0, cart.total)),
          isSynced: const Value(false),
          createdAt: now,
          updatedAt: now,
        );
        await database.insertOrder(orderCompanion);

        // 2. Process Items and Atomic Stock Deduction
        final List<entity.OrderItem> createdItems = [];
        for (final item in cart.items) {
          final itemId = newLocalId();
          
          await database.insertOrderItem(OrderItemsCompanion.insert(
            id: itemId,
            orderId: orderId,
            productId: item.productId,
            productName: item.productName,
            quantity: item.quantity,
            unitPrice: item.unitPrice,
            discount: Value(item.discount),
            taxAmount: Value(item.taxAmount ?? 0.0),
            vatRatePct: Value(item.vatRatePct ?? 0.0),
            vatAmount: Value(item.vatAmount ?? 0.0),
            notes: Value(item.notes),
          ));

          // Real Transaction Core: Local Stock Deduction
          final product = await database.getProductById(item.productId);
          if (product != null) {
            await database.updateProduct(product.toCompanion(false).copyWith(
              stockQuantity: Value(product.stockQuantity - item.quantity),
              updatedAt: Value(now),
            ));
          }

          createdItems.add(entity.OrderItem(
            id: itemId,
            productId: item.productId,
            productName: item.productName,
            quantity: item.quantity,
            unitPrice: item.unitPrice,
            discount: item.discount,
            taxAmount: item.taxAmount,
            vatRatePct: item.vatRatePct ?? 0.0,
            vatAmount: item.vatAmount ?? 0.0,
            notes: item.notes,
          ));
        }

        // 3. Clear Local Cart
        await database.clearCart();

        return entity.Order(
          id: orderId,
          orderNumber: orderNumber,
          items: createdItems,
          subtotal: cart.subtotal,
          total: cart.total,
          discount: cart.discount,
          taxAmount: cart.taxAmount,
          status: entity.OrderStatus.completed,
          paymentStatus: entity.PaymentStatus.pending,
          customerName: customerName,
          customerPhone: customerPhone,
          notes: notes,
          createdAt: now,
          updatedAt: now,
          isSynced: false,
        );
      });
      
      return Right(result);
    } catch (e) {
      return Left(BusinessLogicFailure('Checkout failed: ${e.toString()}'));
    }
  }

  @override
  Future<Either<Failure, entity.Order>> getOrderById(String id) async {
    try {
      final order = await database.getOrderById(id);
      if (order == null) return const Left(BusinessLogicFailure('Order not found'));
      
      final dbItems = await database.getOrderItems(id);
      final items = dbItems.map((i) => entity.OrderItem(
        id: i.id,
        productId: i.productId,
        productName: i.productName,
        quantity: i.quantity,
        unitPrice: i.unitPrice,
        discount: i.discount,
        taxAmount: i.taxAmount,
        vatRatePct: i.vatRatePct,
        vatAmount: i.vatAmount,
        notes: i.notes,
      )).toList();

      return Right(entity.Order(
        id: order.id,
        orderNumber: order.orderNumber,
        items: items,
        subtotal: order.subtotal,
        total: order.total,
        discount: order.discount,
        taxAmount: order.taxAmount,
        status: entity.OrderStatus.fromString(order.status),
        paymentStatus: entity.PaymentStatus.fromString(order.paymentStatus),
        customerName: order.customerName,
        customerPhone: order.customerPhone,
        notes: order.notes,
        isSynced: order.isSynced,
        serverInvoiceId: order.serverInvoiceId,
        createdAt: order.createdAt,
        updatedAt: order.updatedAt,
      ));
    } catch (e) {
      return Left(BusinessLogicFailure(e.toString()));
    }
  }

  Future<List<entity.Order>> _loadLocalOrders({
    int? limit,
    int? offset,
    entity.OrderStatus? status,
    DateTime? startDate,
    DateTime? endDate,
  }) async {
    final rows = await database.getAllOrders();
    rows.sort((a, b) => b.createdAt.compareTo(a.createdAt));

    Iterable<Order> paged = rows.where((order) {
      if (status != null && entity.OrderStatus.fromString(order.status) != status) {
        return false;
      }
      if (startDate != null && order.createdAt.isBefore(startDate)) return false;
      if (endDate != null && order.createdAt.isAfter(endDate)) return false;
      return true;
    });
    if (offset != null && offset > 0) {
      paged = paged.skip(offset);
    }
    if (limit != null && limit >= 0) {
      paged = paged.take(limit);
    }

    final result = <entity.Order>[];
    for (final order in paged) {
      final orderStatus = entity.OrderStatus.fromString(order.status);
      final dbItems = await database.getOrderItems(order.id);
      final items = dbItems
          .map(
            (i) => entity.OrderItem(
              id: i.id,
              productId: i.productId,
              productName: i.productName,
              quantity: i.quantity,
              unitPrice: i.unitPrice,
              discount: i.discount,
              taxAmount: i.taxAmount,
              vatRatePct: i.vatRatePct,
              vatAmount: i.vatAmount,
              notes: i.notes,
            ),
          )
          .toList();

      result.add(
        entity.Order(
          id: order.id,
          orderNumber: order.orderNumber,
          items: items,
          subtotal: order.subtotal,
          total: order.total,
          discount: order.discount,
          taxAmount: order.taxAmount,
          status: orderStatus,
          paymentStatus: entity.PaymentStatus.fromString(order.paymentStatus),
          customerName: order.customerName,
          customerPhone: order.customerPhone,
          notes: order.notes,
          isSynced: order.isSynced,
          serverInvoiceId: order.serverInvoiceId,
          createdAt: order.createdAt,
          updatedAt: order.updatedAt,
        ),
      );
    }
    return result;
  }

  @override
  Future<Either<Failure, List<entity.Order>>> getOrders({int? limit, int? offset, entity.OrderStatus? status, DateTime? startDate, DateTime? endDate}) async {
    try {
      return Right(
        await _loadLocalOrders(
          limit: limit,
          offset: offset,
          status: status,
          startDate: startDate,
          endDate: endDate,
        ),
      );
    } catch (e) {
      return Left(DatabaseFailure('Failed to load orders: ${e.toString()}'));
    }
  }

  @override
  Future<Either<Failure, entity.Order>> updateOrderStatus({
    required String orderId,
    required entity.OrderStatus status,
  }) async {
    try {
      final existing = await database.getOrderById(orderId);
      if (existing == null) {
        return const Left(BusinessLogicFailure('Order not found'));
      }

      await (database.update(database.orders)
            ..where((tbl) => tbl.id.equals(orderId)))
          .write(OrdersCompanion(
        status: Value(status.value),
        updatedAt: Value(DateTime.now()),
      ));

      return getOrderById(orderId);
    } catch (e) {
      return Left(DatabaseFailure('Failed to update order status: ${e.toString()}'));
    }
  }

  @override
  Future<Either<Failure, entity.OrderSummary>> getOrderSummary(DateTime date) async {
    try {
      final rows = await database.getAllOrders();
      final dayOrders = rows.where(
        (order) =>
            order.createdAt.year == date.year &&
            order.createdAt.month == date.month &&
            order.createdAt.day == date.day,
      );

      var totalOrders = 0;
      var pendingOrders = 0;
      var completedOrders = 0;
      var totalRevenue = 0.0;

      for (final order in dayOrders) {
        totalOrders++;
        final orderStatus = entity.OrderStatus.fromString(order.status);
        if (orderStatus == entity.OrderStatus.cancelled ||
            orderStatus == entity.OrderStatus.refunded) {
          continue;
        }
        totalRevenue += order.total;
        if (orderStatus == entity.OrderStatus.completed) {
          completedOrders++;
        } else {
          pendingOrders++;
        }
      }

      return Right(
        entity.OrderSummary(
          totalOrders: totalOrders,
          totalRevenue: totalRevenue,
          pendingOrders: pendingOrders,
          completedOrders: completedOrders,
          date: date,
        ),
      );
    } catch (e) {
      return Left(DatabaseFailure('Failed to compute order summary: ${e.toString()}'));
    }
  }

  @override
  Future<Either<Failure, SyncResult>> syncOrders({bool automatic = false}) async {
    try {
      // 1. Get all un-synced orders
      final unSyncedOrders = await (database.select(database.orders)
            ..where((t) => t.isSynced.equals(false)))
          .get();

      if (unSyncedOrders.isEmpty) {
        return const Right(SyncResult());
      }

      // 2. Prepare items for each order
      final List<Map<String, dynamic>> orderPayloads = [];
      
      for (final order in unSyncedOrders) {
        final method = order.paymentMethod.trim().toLowerCase();
        final items = await (database.select(database.orderItems)
              ..where((t) => t.orderId.equals(order.id)))
            .get();

        orderPayloads.add({
          'id': order.id,
          'orderNumber': order.orderNumber,
          'total': _money(order.total),
          'subtotal': _money(order.subtotal),
          'discount': _money(order.discount),
          'taxAmount': _money(order.taxAmount),
          'customerName': order.customerName,
          'customerPhone': order.customerPhone,
          'notes': order.notes,
          'payment_method': method,
          'amount_paid': _money(_collected(method, order.amountPaid, order.total)),
          'items': items.map((item) => {
            'productId': item.productId,
            'productName': item.productName,
            'quantity': item.quantity,
            'unitPrice': _money(item.unitPrice),
            'discount': _money(item.discount),
            'taxAmount': _money(item.taxAmount),
            'vatRatePct': item.vatRatePct,
            'vatAmount': _money(item.vatAmount),
          }).toList(),
          'createdAt': order.createdAt.toIso8601String(),
        });
      }

      // 3. Push to server
      final result = await remoteDataSource.offlinePunchOrders(orderPayloads, keepSession: automatic);

      return result.fold(
        (failure) => Left(failure),
        (response) async {
          final syncedLocalIds = List<String>.from(response['synced_local_ids'] ?? []);
          
          if (syncedLocalIds.isNotEmpty) {
            // 4. Mark success sync in local DB
            await (database.update(database.orders)
                  ..where((t) => t.id.isIn(syncedLocalIds)))
                .write(const OrdersCompanion(isSynced: Value(true)));
          }

          final numbers = {for (final o in unSyncedOrders) o.id: o.orderNumber};
          final rejected = [
            for (final r in (response['rejected'] as List? ?? const []).whereType<Map>())
              SyncRejection(
                localId: r['local_id']?.toString() ?? '',
                orderNumber: numbers[r['local_id']] ?? '',
                message: _rejectionMessage(r['error']),
              ),
          ];
          return Right(SyncResult(synced: syncedLocalIds.length, rejected: rejected));
        },
      );
    } catch (e) {
      return Left(DatabaseFailure('Sync failed: ${e.toString()}'));
    }
  }

  @override
  Future<Either<Failure, List<entity.Order>>> getLocalOrders() async {
    try {
      return Right(await _loadLocalOrders());
    } catch (e) {
      return Left(DatabaseFailure('Failed to load local orders: ${e.toString()}'));
    }
  }

  @override
  Future<Either<Failure, void>> cacheOrders(List<entity.Order> orders) async {
    try {
      await database.transaction(() async {
        for (final order in orders) {
          await database.insertOrder(
            OrdersCompanion.insert(
              id: order.id,
              orderNumber: order.orderNumber,
              subtotal: order.subtotal,
              discount: Value(order.discount),
              taxAmount: Value(order.taxAmount),
              total: order.total,
              status: order.status.value,
              paymentStatus: order.paymentStatus.value,
              customerName: Value(order.customerName),
              customerPhone: Value(order.customerPhone),
              notes: Value(order.notes),
              isSynced: Value(order.isSynced),
              serverInvoiceId: Value(order.serverInvoiceId),
              createdAt: order.createdAt,
              updatedAt: order.updatedAt,
            ),
          );
          await database.deleteOrderItems(order.id);
          if (order.items.isNotEmpty) {
            await database.insertOrderItems(
              order.items
                  .map(
                    (i) => OrderItemsCompanion.insert(
                      id: i.id,
                      orderId: order.id,
                      productId: i.productId,
                      productName: i.productName,
                      quantity: i.quantity,
                      unitPrice: i.unitPrice,
                      discount: Value(i.discount),
                      taxAmount: Value(i.taxAmount),
                      vatRatePct: Value(i.vatRatePct),
                      vatAmount: Value(i.vatAmount),
                      notes: Value(i.notes),
                    ),
                  )
                  .toList(),
            );
          }
        }
      });
      return const Right(null);
    } catch (e) {
      return Left(DatabaseFailure('Failed to cache orders: ${e.toString()}'));
    }
  }

  @override
  Stream<List<entity.Order>> watchLocalOrders() {
    return database.select(database.orders).watch().asyncMap((_) => _loadLocalOrders());
  }
}
