import 'dart:async';
import 'dart:math';
import 'package:dartz/dartz.dart' hide Order;
import 'package:drift/drift.dart';
import 'package:flutter/foundation.dart' show visibleForTesting;
import '../../core/error/failures.dart';
import '../../core/money.dart';
import '../../core/phone_sales.dart';
import '../../domain/entities/cart.dart';
import '../../domain/entities/order.dart' as entity;
import '../../domain/repositories/order_repository.dart';
import '../sources/local/database/app_database.dart';
import '../sources/local/pack_json.dart';
import '../sources/local/preferences/app_preferences.dart';
import '../sources/remote/api_client.dart';
import 'till_shifts.dart';

/// Sales sent to the server in one request.
const kSyncBatchSize = 50;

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

  final AppPreferences? preferences;

  @visibleForTesting
  DateTime Function() clock = DateTime.now;

  OrderRepositoryImpl(this.database, this.remoteDataSource, [this.preferences]);

  /// The signed-in staff member. A sale is never stopped for want of it.
  Future<String?> _seller() => signedInStaff(preferences);

  entity.OrderItem _item(OrderItem i, int lineDecimals) => entity.OrderItem(
        id: i.id,
        productId: i.productId,
        productName: i.productName,
        quantity: i.quantity,
        unitPrice: i.unitPrice,
        pack: packFromText(i.pack),
        discount: i.discount,
        taxAmount: i.taxAmount,
        vatRatePct: i.vatRatePct,
        vatAmount: i.vatAmount,
        notes: i.notes,
        warrantyMonths: i.warrantyMonths,
        serials: i.serials?.split('\n') ?? const [],
        lineDecimals: lineDecimals,
      );

  // The server takes money with at most 2 decimals; raw doubles carry float noise.
  String? _money(double? v) => v?.toStringAsFixed(2);

  // Prices may have 4. The line money was worked out with all of them.
  String _price(double v) => v.toStringAsFixed(4).replaceFirst(RegExp(r'0{1,2}$'), '');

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
    String? customerId,
    bool newCustomer = false,
    String? customerName,
    String? customerPhone,
    String? notes,
    String? paymentMethod,
    double? amountPaid,
    Map<String, List<String>> serials = const {},
  }) async {
    try {
      final seller = await _seller();
      final result = await database.transaction(() async {
        final orderId = newLocalId();
        final now = DateTime.now();
        final orderNumber = newOrderNumber(now);
        final method = (paymentMethod ?? 'cash').trim().toLowerCase();

        final shift = seller == null ? null : await database.openShiftOf(seller);

        // 1. Create Order entry
        final orderCompanion = OrdersCompanion.insert(
          id: orderId,
          orderNumber: orderNumber,
          subtotal: cart.subtotal,
          total: cart.total,
          lineDecimals: Value(cart.lineDecimals),
          totalDecimals: Value(cart.totalDecimals),
          rounding: Value(cart.rounding),
          discount: Value(cart.discount),
          taxAmount: Value(cart.taxAmount),
          vatAfterDiscount: const Value(true),
          pricesIncludeVat: Value(cart.pricesIncludeVat),
          status: entity.OrderStatus.completed.value,
          paymentStatus: entity.PaymentStatus.pending.value,
          customerId: Value(customerId),
          newCustomer: Value(newCustomer),
          customerName: Value(customerName),
          customerPhone: Value(customerPhone),
          notes: Value(notes),
          paymentMethod: Value(method),
          amountPaid: Value(_collected(method, amountPaid ?? 0, cart.total)),
          soldBy: Value(seller),
          shiftId: Value(shift?.id),
          isSynced: const Value(false),
          createdAt: now,
          updatedAt: now,
        );
        await database.insertOrder(orderCompanion);

        // 2. Process Items and Atomic Stock Deduction
        final List<entity.OrderItem> createdItems = [];
        for (final item in cart.pricedItems) {
          final itemId = newLocalId();
          final product = await database.getProductById(item.productId);
          final numbers = serials[item.id] ?? const <String>[];

          await database.insertOrderItem(OrderItemsCompanion.insert(
            id: itemId,
            orderId: orderId,
            productId: item.productId,
            productName: item.productName,
            quantity: item.quantity,
            unitPrice: item.unitPrice,
            pack: Value(packToText(item.pack)),
            discount: Value(item.discount),
            taxAmount: Value(item.taxAmount ?? 0.0),
            vatRatePct: Value(item.vatRatePct ?? 0.0),
            vatAmount: Value(item.vatAmount ?? 0.0),
            notes: Value(item.notes),
            warrantyMonths: Value(product?.warrantyMonths),
            serials: Value(numbers.isEmpty ? null : numbers.join('\n')),
          ));

          // Real Transaction Core: Local Stock Deduction
          if (product != null) {
            await database.updateProduct(product.toCompanion(false).copyWith(
              stockQuantity: Value(roundQty(product.stockQuantity - item.quantity)),
              updatedAt: Value(now),
            ));
          }

          createdItems.add(entity.OrderItem(
            id: itemId,
            productId: item.productId,
            productName: item.productName,
            quantity: item.quantity,
            unitPrice: item.unitPrice,
            pack: item.pack,
            discount: item.discount,
            taxAmount: item.taxAmount,
            vatRatePct: item.vatRatePct ?? 0.0,
            vatAmount: item.vatAmount ?? 0.0,
            notes: item.notes,
            warrantyMonths: product?.warrantyMonths,
            serials: numbers,
            lineDecimals: item.lineDecimals,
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
          lineDecimals: cart.lineDecimals,
          totalDecimals: cart.totalDecimals,
          rounding: cart.rounding,
          vatAfterDiscount: true,
          pricesIncludeVat: cart.pricesIncludeVat,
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
          amountPaid: _collected(method, amountPaid ?? 0, cart.total),
          soldBy: seller,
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
      final items = dbItems.map((i) => _item(i, order.lineDecimals)).toList();

      return Right(entity.Order(
        id: order.id,
        orderNumber: order.orderNumber,
        items: items,
        subtotal: order.subtotal,
        total: order.total,
        lineDecimals: order.lineDecimals,
        totalDecimals: order.totalDecimals,
        rounding: order.rounding,
        vatAfterDiscount: order.vatAfterDiscount,
        pricesIncludeVat: order.pricesIncludeVat,
        discount: order.discount,
        taxAmount: order.taxAmount,
        status: entity.OrderStatus.fromString(order.status),
        paymentStatus: entity.PaymentStatus.fromString(order.paymentStatus),
        customerName: order.customerName,
        customerPhone: order.customerPhone,
        notes: order.notes,
        isSynced: order.isSynced,
        serverInvoiceId: order.serverInvoiceId,
        amountPaid: order.amountPaid,
        soldBy: order.soldBy,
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
    bool withUnsent = false,
  }) async {
    final rows = await database.findOrders(
      limit: limit,
      offset: offset,
      status: status?.value,
      from: startDate,
      to: endDate,
    );
    if (withUnsent) {
      final listed = {for (final o in rows) o.id};
      final unsent = database.select(database.orders)
        ..where((t) => t.isSynced.equals(false))
        ..orderBy([(t) => OrderingTerm.desc(t.createdAt)]);
      rows.addAll((await unsent.get()).where((o) => !listed.contains(o.id)));
    }
    final itemsByOrder = await database.getItemsOfOrders([for (final o in rows) o.id]);

    final result = <entity.Order>[];
    for (final order in rows) {
      final orderStatus = entity.OrderStatus.fromString(order.status);
      final items = (itemsByOrder[order.id] ?? const <OrderItem>[])
          .map((i) => _item(i, order.lineDecimals))
          .toList();

      result.add(
        entity.Order(
          id: order.id,
          orderNumber: order.orderNumber,
          items: items,
          subtotal: order.subtotal,
          total: order.total,
          lineDecimals: order.lineDecimals,
          totalDecimals: order.totalDecimals,
          rounding: order.rounding,
          vatAfterDiscount: order.vatAfterDiscount,
          pricesIncludeVat: order.pricesIncludeVat,
          discount: order.discount,
          taxAmount: order.taxAmount,
          status: orderStatus,
          paymentStatus: entity.PaymentStatus.fromString(order.paymentStatus),
          customerName: order.customerName,
          customerPhone: order.customerPhone,
          notes: order.notes,
          isSynced: order.isSynced,
          serverInvoiceId: order.serverInvoiceId,
          amountPaid: order.amountPaid,
          soldBy: order.soldBy,
          createdAt: order.createdAt,
          updatedAt: order.updatedAt,
        ),
      );
    }
    return result;
  }

  @override
  Future<Either<Failure, List<entity.Order>>> getOrders({int? limit, int? offset, entity.OrderStatus? status, DateTime? startDate, DateTime? endDate, bool withUnsent = false}) async {
    try {
      return Right(
        await _loadLocalOrders(
          limit: limit,
          offset: offset,
          status: status,
          startDate: startDate,
          endDate: endDate,
          withUnsent: withUnsent,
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
      final dayOrders = await database.findOrders(
        from: DateTime(date.year, date.month, date.day),
        before: DateTime(date.year, date.month, date.day + 1),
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

  Future<Either<Failure, SyncResult>> _syncBatch(List<Order> batch, {required bool automatic}) async {
    final itemsByOrder = await database.getItemsOfOrders([for (final o in batch) o.id]);
    final payloads = <Map<String, dynamic>>[];
    for (final order in batch) {
      final method = order.paymentMethod.trim().toLowerCase();
      payloads.add({
        'id': order.id,
        'orderNumber': order.orderNumber,
        'total': _money(order.total),
        'subtotal': _money(order.subtotal),
        'discount': _money(order.discount),
        'taxAmount': _money(order.taxAmount),
        'lineDecimals': order.lineDecimals,
        'totalDecimals': order.totalDecimals,
        'rounding': _money(order.rounding),
        if (order.vatAfterDiscount) 'vatAfterDiscount': true,
        if (order.pricesIncludeVat) 'pricesIncludeVat': true,
        if (order.customerId != null) 'customerId': order.customerId,
        if (order.newCustomer) 'newCustomer': true,
        'customerName': order.customerName,
        'customerPhone': order.customerPhone,
        'notes': order.notes,
        'payment_method': method,
        'amount_paid': _money(_collected(method, order.amountPaid, order.total)),
        'items': [
          for (final item in (itemsByOrder[order.id] ?? const <OrderItem>[]).map((i) => _item(i, order.lineDecimals)))
            {
              'productId': item.productId,
              'productName': item.productName,
              'quantity': formatQty(item.quantity),
              'unitPrice': _price(item.unitPrice),
              if (item.pack != null) ...{
                'packId': item.pack!.id,
                'packQty': formatQty(item.count),
                'packPrice': _price(item.countPrice),
              },
              'discount': _money(item.discount),
              'taxAmount': _money(item.taxAmount),
              'vatRatePct': item.vatRatePct,
              'vatAmount': _money(item.vatAmount),
              // Left out when not known: the server then takes the product's.
              if (item.warrantyMonths != null) 'warrantyMonths': item.warrantyMonths,
              if (item.serials.isNotEmpty) 'serials': item.serials,
            },
        ],
        'soldBy': order.soldBy,
        if (order.shiftId != null) 'shiftId': order.shiftId,
        'createdAt': order.createdAt.toIso8601String(),
      });
    }

    final result = await remoteDataSource.offlinePunchOrders(payloads, keepSession: automatic);
    return result.fold(
      (failure) async => Left(failure),
      (response) async {
        final syncedIds = List<String>.from(response['synced_local_ids'] ?? []);
        if (syncedIds.isNotEmpty) {
          // An older server does not give the ids of its invoices.
          final invoices = response['server_ids'] as Map? ?? const {};
          await database.transaction(() async {
            for (final id in syncedIds) {
              final invoice = invoices[id]?.toString();
              await (database.update(database.orders)..where((t) => t.id.equals(id))).write(OrdersCompanion(
                isSynced: const Value(true),
                serverInvoiceId: invoice == null ? const Value.absent() : Value(invoice),
              ));
            }
          });
        }
        _serverTime = DateTime.tryParse('${response['server_time']}');
        final numbers = {for (final o in batch) o.id: o.orderNumber};
        return Right(SyncResult(
          synced: syncedIds.length,
          rejected: [
            for (final r in (response['rejected'] as List? ?? const []).whereType<Map>())
              SyncRejection(
                localId: r['local_id']?.toString() ?? '',
                orderNumber: numbers[r['local_id']] ?? '',
                message: _rejectionMessage(r['error']),
              ),
          ],
        ));
      },
    );
  }

  /// The server's clock in the last answer of this sync.
  DateTime? _serverTime;

  /// Removes sales older than the shop keeps on the phone, once a day.
  Future<void> _removeOldSales() async {
    final preferences = this.preferences;
    final days = preferences?.phoneSaleDays ?? 0;
    final serverTime = _serverTime;
    if (preferences == null || days <= 0 || serverTime == null) return;

    // A phone with a wrong clock would take new sales for old ones.
    final now = clock();
    if (now.difference(serverTime).abs() > const Duration(days: 1)) return;
    final day = bangladeshDay(now).toIso8601String();
    if (preferences.saleCleanupDay == day) return;
    final newest = await database.newestSaleTime();
    if (newest != null && newest.isAfter(now)) return;

    final before = bangladeshDay(now, daysBack: days);
    while (await database.removeOldSales(before) > 0) {
      final earlier = preferences.salesRemovedBefore;
      if (earlier == null || earlier.isBefore(before)) await preferences.setSalesRemovedBefore(before);
      // A sale being made goes first.
      await Future<void>.delayed(Duration.zero);
    }
    await preferences.setSaleCleanupDay(day);
  }

  // Syncs run one after another, so a shift is never sent twice at once.
  Future<void> _lastSync = Future.value();

  @override
  Future<Either<Failure, SyncResult>> syncOrders({bool automatic = false}) {
    final next = _lastSync.then((_) => _syncAll(automatic: automatic));
    _lastSync = next.then<void>((_) {});
    return next;
  }

  /// Shifts and sales go in the order they happened: the server must have a shift before its sales.
  Future<Either<Failure, SyncResult>> _syncAll({required bool automatic}) async {
    try {
      var synced = 0;
      var batches = 0;
      _serverTime = null;
      final rejected = <SyncRejection>[];
      final tried = <String>{};

      // In small batches, so a long time offline does not end in one request too big to finish.
      // Each batch is saved as sent before the next one goes.
      Future<Failure?> send([Expression<bool> Function($OrdersTable t)? which]) async {
        final query = database.select(database.orders)
          ..where((t) => t.isSynced.equals(false))
          ..orderBy([(t) => OrderingTerm.asc(t.createdAt)]);
        if (which != null) query.where(which);
        final unsent = (await query.get()).where((o) => !tried.contains(o.id)).toList();
        for (var start = 0; start < unsent.length; start += kSyncBatchSize) {
          final batch = unsent.sublist(start, min(start + kSyncBatchSize, unsent.length));
          final result = await _syncBatch(batch, automatic: automatic);
          final failure = result.fold<Failure?>((f) => f, (_) => null);
          if (failure != null) return failure;
          batches++;
          tried.addAll(batch.map((o) => o.id));
          result.forEach((r) {
            synced += r.synced;
            rejected.addAll(r.rejected);
          });
        }
        return null;
      }

      Either<Failure, SyncResult> stopped(Failure failure) => batches == 0
          ? Left(failure)
          : Right(SyncResult(synced: synced, rejected: rejected, stoppedBy: failure));

      final staff = await _seller();
      final shifts = staff == null ? const <TillShift>[] : await database.pendingShifts(staff);
      for (var shift in shifts) {
        if (!shift.openSynced) {
          // Sales from before the shift go first: the server puts a sale without one in the open shift.
          var failure = await send((t) => t.shiftId.isNull() & t.createdAt.isSmallerThanValue(shift.openedAt));
          if (failure != null) return stopped(failure);
          final (id, openFailure) = await _sendOpen(shift, automatic: automatic);
          if (openFailure != null) return stopped(openFailure);
          if (id == null) continue;
          shift = shift.copyWith(id: id);
        }
        var failure = await send((t) => t.shiftId.equals(shift.id));
        if (failure != null) return stopped(failure);
        if (shift.closedAt != null) {
          failure = await _sendClose(shift, automatic: automatic);
          if (failure != null) return stopped(failure);
        }
      }

      final failure = await send();
      if (failure != null) return stopped(failure);
      try {
        await _removeOldSales();
      } catch (_) {
        // The sales are sent. The next sync tries again.
      }
      return Right(SyncResult(synced: synced, rejected: rejected));
    } catch (e) {
      return Left(DatabaseFailure('Sync failed: ${e.toString()}'));
    }
  }

  // A refusal of this one shift does not hold back the sales; anything else, "too many tries" too, stops the sync.
  bool _refusedShift(Failure f) =>
      f is ServerFailure && f is! RateLimitFailure && (f.code?.startsWith('4') ?? false);

  /// The id the server knows the shift by, or null when it was refused.
  Future<(String?, Failure?)> _sendOpen(TillShift shift, {required bool automatic}) async {
    final result = await remoteDataSource.openShift({
      'id': shift.id,
      'opening_cash': _money(shift.openingCash),
      'opened_at': shift.openedAt.toIso8601String(),
    }, keepSession: automatic);
    return result.fold((failure) async {
      if (!_refusedShift(failure)) return (null, failure);
      // 409: the id is someone else's. It can never be sent.
      if (failure.code == '409') {
        await database.updateShift(
            shift.id, const TillShiftsCompanion(openSynced: Value(true), closeSynced: Value(true)));
      }
      return (null, null);
    }, (body) async {
      // The server answers with the shift this cashier already had open, if any.
      final id = body['id']?.toString() ?? shift.id;
      await database.transaction(() async {
        if (id != shift.id) {
          await (database.update(database.orders)..where((t) => t.shiftId.equals(shift.id)))
              .write(OrdersCompanion(shiftId: Value(id)));
          await (database.delete(database.tillShifts)..where((t) => t.id.equals(id))).go();
        }
        await database.updateShift(shift.id, TillShiftsCompanion(id: Value(id), openSynced: const Value(true)));
      });
      return (id, null);
    });
  }

  Future<Failure?> _sendClose(TillShift shift, {required bool automatic}) async {
    final result = await remoteDataSource.closeShift(shift.id, {
      'counted_cash': _money(shift.countedCash ?? 0),
      'note': shift.note,
      'closed_at': shift.closedAt!.toIso8601String(),
    }, keepSession: automatic);
    return result.fold((failure) async {
      if (!_refusedShift(failure)) return failure;
      if (failure.code == '404') {
        await database.updateShift(shift.id, const TillShiftsCompanion(closeSynced: Value(true)));
      }
      return null;
    }, (body) async {
      await database.updateShift(
        shift.id,
        TillShiftsCompanion(
          closeSynced: const Value(true),
          expectedCash: Value(double.tryParse('${body['expected_cash']}')),
          difference: Value(double.tryParse('${body['difference']}')),
        ),
      );
      return null;
    });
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
              lineDecimals: Value(order.lineDecimals),
              totalDecimals: Value(order.totalDecimals),
              rounding: Value(order.rounding),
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
                      pack: Value(packToText(i.pack)),
                      discount: Value(i.discount),
                      taxAmount: Value(i.taxAmount),
                      vatRatePct: Value(i.vatRatePct),
                      vatAmount: Value(i.vatAmount),
                      notes: Value(i.notes),
                      warrantyMonths: Value(i.warrantyMonths),
                      serials: Value(i.serials.isEmpty ? null : i.serials.join('\n')),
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
}
