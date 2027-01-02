import 'dart:async';

import 'package:flutter_bloc/flutter_bloc.dart';

import 'package:equatable/equatable.dart';
import 'package:flutter/foundation.dart' show ValueNotifier;
import '../../../domain/entities/order.dart';
import '../../../domain/entities/cart.dart';
import '../../../domain/repositories/order_repository.dart';
import '../../../domain/usecases/orders/create_order_usecase.dart';
import '../../../domain/usecases/orders/get_orders_usecase.dart';
import '../../../domain/usecases/orders/sync_orders_usecase.dart';

import '../../../core/error/failures.dart';
import '../../phone_sales.dart';

export '../../phone_sales.dart' show kSalesPage;

// Events
abstract class OrdersEvent extends Equatable {
  const OrdersEvent();

  @override
  List<Object?> get props => [];
}

class OrdersLoaded extends OrdersEvent {
  final int? limit;
  final int? offset;
  final OrderStatus? status;
  final DateTime? startDate;
  final DateTime? endDate;

  /// Also every sale that is not sent yet, whatever its age.
  final bool withUnsent;

  const OrdersLoaded({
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

/// Reads [count] sales more than the screen asked for so far.
class OrdersMoreRequested extends OrdersEvent {
  final int count;

  const OrdersMoreRequested([this.count = kSalesPage]);

  @override
  List<Object?> get props => [count];
}

class OrderCreated extends OrdersEvent {
  final Cart cart;
  final String? customerId;

  /// The till made this customer up: the server adds them.
  final bool newCustomer;
  final String? customerName;
  final String? customerPhone;
  final String? notes;
  final String paymentMethod;
  final double amountPaid;

  /// The serial numbers of a line, by the id of its cart item.
  final Map<String, List<String>> serials;

  const OrderCreated({
    required this.cart,
    this.customerId,
    this.newCustomer = false,
    this.customerName,
    this.customerPhone,
    this.notes,
    this.paymentMethod = 'cash',
    this.amountPaid = 0,
    this.serials = const {},
  });

  @override
  List<Object?> get props => [cart, customerName, customerPhone, notes, paymentMethod, amountPaid, customerId, newCustomer, serials];
}

class OrdersRefreshed extends OrdersEvent {}

/// Reloads the list without a loading or error state.
class _QuietRefresh extends OrdersRefreshed {}

class OrdersSyncRequested extends OrdersEvent {
  /// Started by the app, not by the sync button: never gives a loading or error state,
  /// and never ends the session.
  final bool automatic;

  const OrdersSyncRequested({this.automatic = false});

  @override
  List<Object?> get props => [automatic];
}

// States
abstract class OrdersState extends Equatable {
  const OrdersState();

  @override
  List<Object?> get props => [];
}

class OrdersInitial extends OrdersState {}

class OrdersLoading extends OrdersState {}

class OrdersLoadSuccess extends OrdersState {
  final List<Order> orders;
  final bool hasReachedMax;

  /// Sales the server refused in the last sync.
  final List<SyncRejection> rejected;

  const OrdersLoadSuccess({
    required this.orders,
    this.hasReachedMax = false,
    this.rejected = const [],
  });

  @override
  List<Object?> get props => [orders, hasReachedMax, rejected];
}

class OrdersSyncSuccess extends OrdersState {}

/// The server refused at least one sale.
class OrdersSyncPartial extends OrdersState {
  final SyncResult result;

  const OrdersSyncPartial(this.result);

  @override
  List<Object?> get props => [result];
}

class OrderCreatedSuccess extends OrdersState {
  final Order order;

  const OrderCreatedSuccess(this.order);

  @override
  List<Object?> get props => [order];
}

class OrdersError extends OrdersState {
  final String message;

  const OrdersError(this.message);

  @override
  List<Object?> get props => [message];
}

/// An automatic sync found the session expired. The user stays signed in.
class OrdersSyncSignInNeeded extends OrdersState {}

/// A sync failed. Not about the sale being made, so checkout ignores it.
class OrdersSyncFailure extends OrdersError {
  const OrdersSyncFailure(super.message);
}

// BLoC
class OrdersBloc extends Bloc<OrdersEvent, OrdersState> {
  OrdersBloc({
    required this.createOrderUseCase,
    required this.getOrdersUseCase,
    required this.syncOrdersUseCase,
    this.serverReachable,
    this.refreshCatalog,
    this.checkEvery = const Duration(minutes: 1),
  }) : super(OrdersInitial()) {
    serverUnreachable.addListener(_watchServer);
    on<OrdersLoaded>(_onOrdersLoaded);
    on<OrdersMoreRequested>(_onMoreRequested);
    on<OrderCreated>(_onOrderCreated);
    on<OrdersRefreshed>(_onOrdersRefreshed);
    on<OrdersSyncRequested>(_onOrdersSyncRequested);
  }

  final CreateOrderUseCase createOrderUseCase;
  final GetOrdersUseCase getOrdersUseCase;
  final SyncOrdersUseCase syncOrdersUseCase;

  /// Asks the server whether it answers; null takes it that it does.
  final Future<bool> Function()? serverReachable;

  /// Downloads what changed on the web, after a sync that the user asked for.
  final Future<void> Function()? refreshCatalog;
  final Duration checkEvery;
  Timer? _check;

  /// Only while the banner is up: nothing else tells the till that the server is back.
  void _watchServer() {
    _check?.cancel();
    final ask = serverReachable;
    if (!serverUnreachable.value || ask == null) return;
    var asking = false;
    _check = Timer.periodic(checkEvery, (timer) async {
      // A slow answer can outlast the period: one request at a time.
      if (asking) return;
      asking = true;
      final answered = await ask();
      asking = false;
      if (!answered || !timer.isActive || isClosed) return;
      serverUnreachable.value = false;
      add(const OrdersSyncRequested(automatic: true));
    });
  }

  @override
  Future<void> close() {
    _check?.cancel();
    return super.close();
  }

  /// What the screen last asked for: a refresh reads the same, never all sales.
  GetOrdersParams _params = const GetOrdersParams(limit: kSalesPage, withUnsent: true);

  /// The last sync could not reach the server. The main screen says so.
  final ValueNotifier<bool> serverUnreachable = ValueNotifier(false);

  bool _syncing = false;
  bool _quiet = false;
  bool _soldDuringSync = false;
  List<SyncRejection> _rejected = const [];

  Future<void> _onOrdersLoaded(
    OrdersLoaded event,
    Emitter<OrdersState> emit,
  ) async {
    emit(OrdersLoading());

    _params = GetOrdersParams(
      limit: event.limit,
      offset: event.offset,
      status: event.status,
      startDate: event.startDate,
      endDate: event.endDate,
      withUnsent: event.withUnsent,
    );
    final result = await getOrdersUseCase(_params);

    result.fold(
      (failure) {
        if (failure is ValidationFailure) {
          emit(OrdersError(failure.errors?.isNotEmpty == true ? failure.errors!.first : failure.message));
        } else {
          emit(OrdersError(failure.message));
        }
      },
      (orders) => emit(_loaded(orders)),
    );
  }

  OrdersLoadSuccess _loaded(List<Order> orders) {
    final limit = _params.limit;
    return OrdersLoadSuccess(
      orders: orders,
      hasReachedMax: limit == null || orders.length < limit,
      rejected: _rejected,
    );
  }

  /// The list stays on the screen meanwhile.
  Future<void> _onMoreRequested(OrdersMoreRequested event, Emitter<OrdersState> emit) async {
    final last = _params;
    _params = GetOrdersParams(
      limit: last.limit == null ? null : last.limit! + event.count,
      offset: last.offset,
      status: last.status,
      startDate: last.startDate,
      endDate: last.endDate,
      withUnsent: last.withUnsent,
    );
    final result = await getOrdersUseCase(_params);
    result.fold((failure) => emit(OrdersError(failure.message)), (orders) => emit(_loaded(orders)));
  }

  Future<void> _onOrderCreated(
    OrderCreated event,
    Emitter<OrdersState> emit,
  ) async {
    emit(OrdersLoading());

    final result = await createOrderUseCase(
      CreateOrderParams(
        cart: event.cart,
        customerId: event.customerId,
      newCustomer: event.newCustomer,
      customerName: event.customerName,
        customerPhone: event.customerPhone,
        notes: event.notes,
        paymentMethod: event.paymentMethod,
        amountPaid: event.amountPaid,
        serials: event.serials,
      ),
    );

    result.fold(
      (failure) {
        if (failure is ValidationFailure) {
          emit(OrdersError(failure.errors?.isNotEmpty == true ? failure.errors!.first : failure.message));
        } else {
          emit(OrdersError(failure.message));
        }
      },
      (order) {
        emit(OrderCreatedSuccess(order));
        if (_syncing) {
          _soldDuringSync = true;
        } else {
          add(const OrdersSyncRequested(automatic: true));
        }
      },
    );
  }

  Future<void> _onOrdersRefreshed(
    OrdersRefreshed event,
    Emitter<OrdersState> emit,
  ) async {
    if (event is! _QuietRefresh) emit(OrdersLoading());

    final result = await getOrdersUseCase(_params);

    result.fold(
      (failure) {
        if (event is _QuietRefresh) return;
        if (failure is ValidationFailure) {
          emit(OrdersError(failure.errors?.isNotEmpty == true ? failure.errors!.first : failure.message));
        } else {
          emit(OrdersError(failure.message));
        }
      },
      (orders) => emit(_loaded(orders)),
    );
  }

  Future<void> _onOrdersSyncRequested(
    OrdersSyncRequested event,
    Emitter<OrdersState> emit,
  ) async {
    if (_syncing) {
      // The running sync answers the button too.
      if (!event.automatic) _quiet = false;
      return;
    }
    _syncing = true;
    _quiet = event.automatic;
    if (!_quiet) emit(OrdersLoading());

    final result = await syncOrdersUseCase(SyncOrdersParams(automatic: event.automatic));
    final stopped = result.fold((f) => f, (s) => s.stoppedBy);
    // With nothing sent or refused, no request may have gone out at all.
    final ask = stopped == null &&
        result.fold((_) => false, (s) => s.synced == 0 && s.rejected.isEmpty);
    if (!ask) serverUnreachable.value = stopped is NetworkFailure;
    // Asked before the result is told: the button must not say "done" to a server that is away.
    final away = ask && !(await serverReachable?.call() ?? true);
    if (ask) serverUnreachable.value = away;
    // The button also brings what changed on the web: corrected sales and prices. An automatic sync
    // does not, to save the shop's data.
    if (!_quiet && stopped == null && !away) await refreshCatalog?.call();
    _syncing = false;
    if (isClosed) return;

    result.fold(
      (failure) {
        if (event.automatic && failure is AuthFailure) {
          emit(OrdersSyncSignInNeeded());
        } else if (_quiet) {
          return;
        } else {
          emit(OrdersSyncFailure(failure.message));
        }
        add(_quiet ? _QuietRefresh() : OrdersRefreshed());
      },
      (sync) {
        _rejected = sync.rejected;
        final stoppedBy = sync.stoppedBy;
        if (event.automatic && stoppedBy is AuthFailure) {
          emit(OrdersSyncSignInNeeded());
        } else if (sync.rejected.isNotEmpty) {
          emit(OrdersSyncPartial(sync));
        } else if (stoppedBy != null) {
          if (!_quiet) emit(OrdersSyncFailure(stoppedBy.message));
        } else if (_quiet && sync.synced == 0) {
          return;
        } else if (away) {
          emit(const OrdersSyncFailure(kNoConnectionMessage));
        } else {
          emit(OrdersSyncSuccess());
        }
        add(_quiet ? _QuietRefresh() : OrdersRefreshed());
      },
    );

    if (_soldDuringSync) {
      _soldDuringSync = false;
      add(const OrdersSyncRequested(automatic: true));
    }
  }
}
