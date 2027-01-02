import 'package:dartz/dartz.dart' hide Order;

import '../../../core/error/failures.dart';
import '../../../core/usecase/usecase.dart';
import '../../entities/cart.dart';
import '../../repositories/cart_repository.dart';

/// Sets the cart aside, with a note if one is given.
class HoldCartUseCase implements UseCase<Cart, String?> {
  final CartRepository repository;

  HoldCartUseCase(this.repository);

  @override
  Future<Either<Failure, Cart>> call(String? params) => repository.holdCart(note: params);
}
