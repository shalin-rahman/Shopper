import 'package:dartz/dartz.dart' hide Order;
import 'package:equatable/equatable.dart';
import '../../../core/error/failures.dart';
import '../../../core/usecase/usecase.dart';
import '../../repositories/order_repository.dart';

class SyncOrdersParams extends Equatable {
  /// Started by the app: an expired session is reported, not ended.
  final bool automatic;

  const SyncOrdersParams({this.automatic = false});

  @override
  List<Object?> get props => [automatic];
}

class SyncOrdersUseCase implements UseCase<SyncResult, SyncOrdersParams> {
  final OrderRepository repository;

  SyncOrdersUseCase(this.repository);

  @override
  Future<Either<Failure, SyncResult>> call(SyncOrdersParams params) async {
    return await repository.syncOrders(automatic: params.automatic);
  }
}
