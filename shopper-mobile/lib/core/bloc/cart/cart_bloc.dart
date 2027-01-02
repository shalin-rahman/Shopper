import '../../../core/usecase/usecase.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:equatable/equatable.dart';
import '../../../domain/entities/cart.dart';
import '../../../domain/usecases/cart/add_to_cart_usecase.dart';
import '../../../domain/usecases/cart/get_cart_usecase.dart';
import '../../../domain/usecases/cart/update_cart_item_usecase.dart';
import '../../../domain/usecases/cart/remove_from_cart_usecase.dart';
import '../../../domain/entities/held_sale.dart';
import '../../../domain/usecases/cart/clear_cart_usecase.dart';
import '../../../domain/usecases/cart/hold_cart_usecase.dart';
import '../../../domain/usecases/cart/restore_held_usecase.dart';
import '../../../core/error/failures.dart';

// Events
abstract class CartEvent extends Equatable {
  const CartEvent();

  @override
  List<Object?> get props => [];
}

class CartLoaded extends CartEvent {}

class ItemAddedToCart extends CartEvent {
  final String productId;
  final double quantity;
  final String? packId;
  final double? discount;
  final String? notes;

  const ItemAddedToCart({
    required this.productId,
    required this.quantity,
    this.packId,
    this.discount,
    this.notes,
  });

  @override
  List<Object?> get props => [productId, quantity, packId, discount, notes];
}

class CartItemUpdated extends CartEvent {
  final String cartItemId;
  final double? quantity;

  /// A new price for what the line counts: a unit or a pack.
  final double? price;
  final double? discount;
  final String? notes;

  const CartItemUpdated({
    required this.cartItemId,
    this.quantity,
    this.price,
    this.discount,
    this.notes,
  });

  @override
  List<Object?> get props => [cartItemId, quantity, price, discount, notes];
}

/// Counts a line in another pack, or in units when [packId] is null.
class CartItemPackChanged extends CartEvent {
  final String cartItemId;
  final String? packId;

  const CartItemPackChanged({required this.cartItemId, this.packId});

  @override
  List<Object?> get props => [cartItemId, packId];
}

class ItemRemovedFromCart extends CartEvent {
  final String cartItemId;

  const ItemRemovedFromCart(this.cartItemId);

  @override
  List<Object?> get props => [cartItemId];
}

class CartCleared extends CartEvent {}

/// The cart is set aside, for a customer who will come back.
class CartHeld extends CartEvent {
  final String note;

  const CartHeld([this.note = '']);

  @override
  List<Object?> get props => [note];
}

class HeldSaleRestored extends CartEvent {
  final String id;

  const HeldSaleRestored(this.id);

  @override
  List<Object?> get props => [id];
}

// States
abstract class CartState extends Equatable {
  const CartState();

  @override
  List<Object?> get props => [];
}

class CartInitial extends CartState {}

class CartLoading extends CartState {}

class CartLoadSuccess extends CartState {
  final Cart cart;

  const CartLoadSuccess(this.cart);

  @override
  List<Object?> get props => [cart];
}

/// A held sale is the cart again.
class CartRestored extends CartLoadSuccess {
  final RestoredSale restored;

  CartRestored(this.restored) : super(restored.cart);

  @override
  List<Object?> get props => [restored];
}

class CartError extends CartState {
  final String message;

  const CartError(this.message);

  @override
  List<Object?> get props => [message];
}

// BLoC
class CartBloc extends Bloc<CartEvent, CartState> {
  final AddToCartUseCase addToCartUseCase;
  final GetCartUseCase getCartUseCase;
  final UpdateCartItemUseCase updateCartItemUseCase;
  final ChangePackUseCase changePackUseCase;
  final RemoveFromCartUseCase removeFromCartUseCase;
  final ClearCartUseCase clearCartUseCase;
  final HoldCartUseCase holdCartUseCase;
  final RestoreHeldUseCase restoreHeldUseCase;

  CartBloc({
    required this.addToCartUseCase,
    required this.getCartUseCase,
    required this.updateCartItemUseCase,
    required this.changePackUseCase,
    required this.removeFromCartUseCase,
    required this.clearCartUseCase,
    required this.holdCartUseCase,
    required this.restoreHeldUseCase,
  }) : super(CartInitial()) {
    on<CartLoaded>(_onCartLoaded);
    on<ItemAddedToCart>(_onItemAddedToCart);
    on<CartItemUpdated>(_onCartItemUpdated);
    on<CartItemPackChanged>(_onCartItemPackChanged);
    on<ItemRemovedFromCart>(_onItemRemovedFromCart);
    on<CartCleared>(_onCartCleared);
    on<CartHeld>(_onCartHeld);
    on<HeldSaleRestored>(_onHeldSaleRestored);
  }

  Future<void> _onCartLoaded(
    CartLoaded event,
    Emitter<CartState> emit,
  ) async {
    emit(CartLoading());

    final result = await getCartUseCase(NoParams());

    result.fold(
      (failure) {
        if (failure is ValidationFailure) {
          emit(CartError(failure.errors?.isNotEmpty == true ? failure.errors!.first : failure.message));
        } else {
          emit(CartError(failure.message));
        }
      },
      (cart) => emit(CartLoadSuccess(cart)),
    );
  }

  Future<void> _onItemAddedToCart(
    ItemAddedToCart event,
    Emitter<CartState> emit,
  ) async {
    emit(CartLoading());

    final result = await addToCartUseCase(
      AddToCartParams(
        productId: event.productId,
        quantity: event.quantity,
        packId: event.packId,
        discount: event.discount,
        notes: event.notes,
      ),
    );

    result.fold(
      (failure) => _fail(
        emit,
        failure is ValidationFailure && failure.errors?.isNotEmpty == true ? failure.errors!.first : failure.message,
      ),
      (cart) => emit(CartLoadSuccess(cart)),
    );
  }

  Future<void> _onCartItemUpdated(
    CartItemUpdated event,
    Emitter<CartState> emit,
  ) async {
    emit(CartLoading());

    final result = await updateCartItemUseCase(
      UpdateCartItemParams(
        cartItemId: event.cartItemId,
        quantity: event.quantity,
        price: event.price,
        discount: event.discount,
        notes: event.notes,
      ),
    );

    result.fold(
      (failure) => _fail(emit, failure.message),
      (cart) => emit(CartLoadSuccess(cart)),
    );
  }

  Future<void> _onCartItemPackChanged(
    CartItemPackChanged event,
    Emitter<CartState> emit,
  ) async {
    emit(CartLoading());

    final result = await changePackUseCase(
      ChangePackParams(cartItemId: event.cartItemId, packId: event.packId),
    );

    result.fold(
      (failure) => _fail(emit, failure.message),
      (cart) => emit(CartLoadSuccess(cart)),
    );
  }

  Future<void> _onItemRemovedFromCart(
    ItemRemovedFromCart event,
    Emitter<CartState> emit,
  ) async {
    emit(CartLoading());

    final result = await removeFromCartUseCase(
      RemoveFromCartParams(cartItemId: event.cartItemId),
    );

    result.fold(
      (failure) => _fail(emit, failure.message),
      (cart) => emit(CartLoadSuccess(cart)),
    );
  }

  Future<void> _onCartCleared(
    CartCleared event,
    Emitter<CartState> emit,
  ) async {
    emit(CartLoading());

    final result = await clearCartUseCase(NoParams());

    result.fold(
      (failure) => _fail(emit, failure.message),
      (cart) => emit(CartLoadSuccess(cart)),
    );
  }

  Future<void> _onCartHeld(CartHeld event, Emitter<CartState> emit) async {
    final result = await holdCartUseCase(event.note);
    result.fold(
      (failure) => _fail(emit, failure.message),
      (cart) => emit(CartLoadSuccess(cart)),
    );
  }

  Future<void> _onHeldSaleRestored(HeldSaleRestored event, Emitter<CartState> emit) async {
    final result = await restoreHeldUseCase(event.id);
    result.fold(
      (failure) => _fail(emit, failure.message),
      (restored) => emit(CartRestored(restored)),
    );
  }

  /// Says why a change failed, then shows the cart as it was.
  void _fail(Emitter<CartState> emit, String message) {
    emit(CartError(message));
    final cart = _lastCart;
    if (cart != null) emit(CartLoadSuccess(cart));
  }

  Cart? _lastCart;

  @override
  void onChange(Change<CartState> change) {
    super.onChange(change);
    final next = change.nextState;
    if (next is CartLoadSuccess) _lastCart = next.cart;
  }
}
