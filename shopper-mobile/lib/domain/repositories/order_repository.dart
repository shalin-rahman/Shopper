import 'package:dartz/dartz.dart' hide Order;
import 'package:equatable/equatable.dart';
import '../../core/error/failures.dart';
import '../entities/order.dart';
import '../entities/cart.dart';

/// A sale the server refused. It stays on the phone and is sent again on every sync.
class SyncRejection extends Equatable {
  final String localId;
  final String orderNumber;
  final String message;

  const SyncRejection({
    required this.localId,
    required this.orderNumber,
    required this.message,
  });

  @override
  List<Object?> get props => [localId, orderNumber, message];
}

class SyncResult extends Equatable {
  final int synced;
  final List<SyncRejection> rejected;

  /// Why the rest was not sent, when the sync stopped halfway.
  final Failure? stoppedBy;

  const SyncResult({this.synced = 0, this.rejected = const [], this.stoppedBy});

  @override
  List<Object?> get props => [synced, rejected, stoppedBy];
}

abstract class OrderRepository {
  Future<Either<Failure, Order>> createOrder({
    required Cart cart,
    String? customerId,
    bool newCustomer = false,
    String? customerName,
    String? customerPhone,
    String? notes,
    String? paymentMethod,
    double? amountPaid,

    /// The serial numbers of a line, by the id of its cart item.
    Map<String, List<String>> serials,
  });

  Future<Either<Failure, List<Order>>> getOrders({
    int? limit,
    int? offset,
    OrderStatus? status,
    DateTime? startDate,
    DateTime? endDate,

    /// Also every sale that is not sent yet, whatever its age.
    bool withUnsent = false,
  });

  Future<Either<Failure, Order>> getOrderById(String id);

  Future<Either<Failure, Order>> updateOrderStatus({
    required String orderId,
    required OrderStatus status,
  });

  Future<Either<Failure, OrderSummary>> getOrderSummary(DateTime date);

  Future<Either<Failure, SyncResult>> syncOrders({bool automatic = false});

  Future<Either<Failure, void>> cacheOrders(List<Order> orders);
}
