import 'package:dartz/dartz.dart' hide Order;

import '../../../core/error/failures.dart';
import '../../../core/usecase/usecase.dart';
import '../../entities/held_sale.dart';
import '../../repositories/cart_repository.dart';

/// Makes a held sale the cart again.
class RestoreHeldUseCase implements UseCase<RestoredSale, String> {
  final CartRepository repository;

  RestoreHeldUseCase(this.repository);

  @override
  Future<Either<Failure, RestoredSale>> call(String params) => repository.restoreHeld(params);
}
