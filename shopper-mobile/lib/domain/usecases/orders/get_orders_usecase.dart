import 'package:dartz/dartz.dart' hide Order;
import 'package:equatable/equatable.dart';
import '../../../core/error/failures.dart';
import '../../../core/usecase/usecase.dart';
import '../../entities/order.dart';
import '../../repositories/order_repository.dart';

class GetOrdersUseCase implements UseCase<List<Order>, GetOrdersParams> {
  final OrderRepository repository;

  GetOrdersUseCase(this.repository);

  @override
  Future<Either<Failure, List<Order>>> call(GetOrdersParams params) async {
    return await repository.getOrders(
      limit: params.limit,
      offset: params.offset,
      status: params.status,
      startDate: params.startDate,
      endDate: params.endDate,
      withUnsent: params.withUnsent,
    );
  }
}

class GetOrdersParams extends Equatable {
  final int? limit;
  final int? offset;
  final OrderStatus? status;
  final DateTime? startDate;
  final DateTime? endDate;

  /// Also every sale that is not sent yet, whatever its age.
  final bool withUnsent;

  const GetOrdersParams({
    this.limit,
    this.offset,
    this.status,
    this.startDate,
    this.endDate,
    this.withUnsent = false,
  });

  @override
  List<Object?> get props => [limit, offset, status, startDate, endDate, withUnsent];
}
