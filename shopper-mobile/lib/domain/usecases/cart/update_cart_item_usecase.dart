import 'package:dartz/dartz.dart' hide Order;
import 'package:equatable/equatable.dart';
import '../../../core/error/failures.dart';
import '../../../core/usecase/usecase.dart';
import '../../entities/cart.dart';
import '../../repositories/cart_repository.dart';

class UpdateCartItemParams extends Equatable {
  final String cartItemId;
  final double? quantity;
  final double? price;
  final double? discount;
  final String? notes;

  const UpdateCartItemParams({
    required this.cartItemId,
    this.quantity,
    this.price,
    this.discount,
    this.notes,
  });

  @override
  List<Object?> get props => [cartItemId, quantity, price, discount, notes];
}

class ChangePackParams extends Equatable {
  final String cartItemId;
  final String? packId;

  const ChangePackParams({required this.cartItemId, this.packId});

  @override
  List<Object?> get props => [cartItemId, packId];
}

class ChangePackUseCase implements UseCase<Cart, ChangePackParams> {
  final CartRepository repository;

  ChangePackUseCase(this.repository);

  @override
  Future<Either<Failure, Cart>> call(ChangePackParams params) =>
      repository.changePack(cartItemId: params.cartItemId, packId: params.packId);
}

class UpdateCartItemUseCase implements UseCase<Cart, UpdateCartItemParams> {
  final CartRepository repository;

  UpdateCartItemUseCase(this.repository);

  @override
  Future<Either<Failure, Cart>> call(UpdateCartItemParams params) async {
    return await repository.updateCartItem(
      cartItemId: params.cartItemId,
      quantity: params.quantity,
      price: params.price,
      discount: params.discount,
      notes: params.notes,
    );
  }
}
