import 'package:dartz/dartz.dart' hide Order;
import '../../core/error/failures.dart';
import '../entities/cart.dart';
import '../entities/held_sale.dart';

abstract class CartRepository {
  Future<Either<Failure, Cart>> getCart();

  /// [quantity] counts packs when [packId] is given, and units otherwise.
  Future<Either<Failure, Cart>> addToCart({
    required String productId,
    required double quantity,
    String? packId,
    double? discount,
    String? notes,
  });

  /// Counts the line in another pack, or in units when [packId] is null.
  Future<Either<Failure, Cart>> changePack({required String cartItemId, String? packId});

  /// [quantity] counts what the line counts: packs or units. [price] is for one of them, above 0;
  /// it is for this sale only and leaves the product as it is.
  Future<Either<Failure, Cart>> updateCartItem({
    required String cartItemId,
    double? quantity,
    double? price,
    double? discount,
    String? notes,
  });

  Future<Either<Failure, Cart>> removeFromCart(String cartItemId);

  Future<Either<Failure, Cart>> clearCart();

  /// Sets the cart aside with its customer and discount, and leaves an empty one.
  Future<Either<Failure, Cart>> holdCart({String? note});

  /// Makes a held sale the cart again, at the prices of today. A cart that is not empty is held first.
  Future<Either<Failure, RestoredSale>> restoreHeld(String id);

  Stream<Cart> watchCart();

  Future<Either<Failure, int>> getCartItemCount();
}
