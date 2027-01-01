import 'package:dartz/dartz.dart';
import '../../../core/usecase/usecase.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:equatable/equatable.dart';
import '../../../domain/entities/product.dart';
import '../../../domain/usecases/products/get_products_usecase.dart';
import '../../../domain/usecases/products/search_products_usecase.dart';
import '../../../domain/usecases/products/adjust_stock_usecase.dart';
import '../../../domain/usecases/products/sync_adjustments_usecase.dart';
import '../../../core/error/failures.dart';

// Events
abstract class ProductsEvent extends Equatable {
  const ProductsEvent();

  @override
  List<Object?> get props => [];
}

class ProductsLoaded extends ProductsEvent {
  final int? limit;
  final int? offset;
  final String? category;
  final String? searchQuery;

  const ProductsLoaded({
    this.limit,
    this.offset,
    this.category,
    this.searchQuery,
  });

  @override
  List<Object?> get props => [limit, offset, category, searchQuery];
}

class ProductsSearched extends ProductsEvent {
  final String query;

  const ProductsSearched(this.query);

  @override
  List<Object?> get props => [query];
}

class ProductsRefreshed extends ProductsEvent {
  /// The text in the search box, so a refresh keeps showing what was searched for.
  final String query;

  /// Download every product again, not only the changes.
  final bool all;

  const ProductsRefreshed({this.query = '', this.all = false});

  @override
  List<Object?> get props => [query, all];
}

// Repeats the search on newly saved products, without a loading state.
class _SearchRepeated extends ProductsEvent {}

class AdjustStockRequested extends ProductsEvent {
  final String sku;
  final double quantity;
  final String type;
  final String? notes;
  final String? reasonCode;

  /// Told once the adjustment is saved (null) or could not be (the reason).
  final void Function(String? error)? onDone;

  const AdjustStockRequested({
    required this.sku,
    required this.quantity,
    required this.type,
    this.notes,
    this.reasonCode,
    this.onDone,
  });

  @override
  List<Object?> get props => [sku, quantity, type, notes, reasonCode];
}

class SyncAdjustmentsRequested extends ProductsEvent {}

// States
abstract class ProductsState extends Equatable {
  const ProductsState();

  @override
  List<Object?> get props => [];
}

class ProductsInitial extends ProductsState {}

class ProductsLoading extends ProductsState {}

class ProductsLoadSuccess extends ProductsState {
  final List<Product> products;
  final bool hasReachedMax;

  /// The server is being asked for newer products.
  final bool refreshing;

  /// The last try to get newer products failed, so these are the saved ones.
  final bool refreshFailed;

  const ProductsLoadSuccess({
    required this.products,
    this.hasReachedMax = false,
    this.refreshing = false,
    this.refreshFailed = false,
  });

  @override
  List<Object?> get props => [products, hasReachedMax, refreshing, refreshFailed];
}

class ProductsError extends ProductsState {
  final String message;

  const ProductsError(this.message);

  @override
  List<Object?> get props => [message];
}

// BLoC
class ProductsBloc extends Bloc<ProductsEvent, ProductsState> {
  final GetProductsUseCase getProductsUseCase;
  final SearchProductsUseCase searchProductsUseCase;
  final AdjustStockUseCase adjustStockUseCase;
  final SyncAdjustmentsUseCase syncAdjustmentsUseCase;

  /// The products on this phone, shown while the server is asked for newer ones.
  final Future<List<Product>> Function()? savedProducts;

  /// When the products were last downloaded. It stays the same when the server did not answer
  /// and [getProductsUseCase] gave the saved products instead.
  final Future<DateTime?> Function()? catalogTime;

  // A slow answer must not replace what a later search or refresh shows.
  int _latest = 0;
  String _query = '';
  int _loads = 0;
  bool _refreshing = false;
  bool _refreshFailed = false;

  /// The search now shown; empty when there is none.
  String get query => _query;

  ProductsBloc({
    required this.getProductsUseCase,
    required this.searchProductsUseCase,
    required this.adjustStockUseCase,
    required this.syncAdjustmentsUseCase,
    this.savedProducts,
    this.catalogTime,
  }) : super(ProductsInitial()) {
    on<ProductsLoaded>(_onProductsLoaded);
    on<ProductsSearched>(_onProductsSearched);
    on<ProductsRefreshed>(_onProductsRefreshed);
    on<_SearchRepeated>((_, emit) => _search(emit));
    on<AdjustStockRequested>(_onAdjustStockRequested);
    on<SyncAdjustmentsRequested>(_onSyncAdjustmentsRequested);
  }

  Future<void> _onProductsLoaded(ProductsLoaded event, Emitter<ProductsState> emit) {
    _query = '';
    return _load(
      emit,
      GetProductsParams(
        limit: event.limit,
        offset: event.offset,
        category: event.category,
        searchQuery: event.searchQuery,
      ),
      savedFirst: event == const ProductsLoaded(),
    );
  }

  Future<void> _onProductsRefreshed(ProductsRefreshed event, Emitter<ProductsState> emit) {
    _query = event.query.trim();
    return _load(emit, GetProductsParams(refreshAll: event.all), savedFirst: _query.isEmpty);
  }

  Future<void> _onProductsSearched(ProductsSearched event, Emitter<ProductsState> emit) async {
    _query = event.query.trim();
    if (_query.isEmpty) {
      add(const ProductsLoaded());
      return;
    }
    emit(ProductsLoading());
    await _search(emit);
  }

  Future<void> _load(Emitter<ProductsState> emit, GetProductsParams params, {required bool savedFirst}) async {
    final request = ++_latest;
    final load = ++_loads;
    _refreshing = true;
    _refreshFailed = false;
    final shown = state;
    // A refresh of a search keeps its list on the screen.
    emit(!savedFirst && _query.isNotEmpty && shown is ProductsLoadSuccess ? _list(shown.products) : ProductsLoading());

    if (savedFirst) {
      final saved = await _saved();
      if (request == _latest && saved.isNotEmpty) emit(_list(saved));
    }

    final before = await catalogTime?.call();
    final result = await getProductsUseCase(params);
    final after = await catalogTime?.call();
    if (load == _loads) {
      _refreshing = false;
      _refreshFailed = result.isLeft() || (catalogTime != null && after == before);
    }
    final now = state;
    if (_query.isNotEmpty && result.isRight()) {
      add(_SearchRepeated());
    } else if (result.isLeft() && now is ProductsLoadSuccess) {
      emit(_list(now.products));
    } else if (request == _latest) {
      _show(result, emit);
    }
  }

  ProductsLoadSuccess _list(List<Product> products) =>
      ProductsLoadSuccess(products: products, refreshing: _refreshing, refreshFailed: _refreshFailed);

  // An unreadable database is no reason to stop: the server may still answer.
  Future<List<Product>> _saved() async {
    try {
      return await savedProducts?.call() ?? const [];
    } catch (_) {
      return const [];
    }
  }

  Future<void> _search(Emitter<ProductsState> emit) async {
    if (_query.isEmpty) return;
    final request = ++_latest;
    final result = await searchProductsUseCase(SearchProductsParams(_query));
    if (request == _latest) _show(result, emit);
  }

  void _show(Either<Failure, List<Product>> result, Emitter<ProductsState> emit) {
    result.fold(
      (failure) => emit(ProductsError(
        failure is ValidationFailure && failure.errors?.isNotEmpty == true ? failure.errors!.first : failure.message,
      )),
      (products) => emit(_list(products)),
    );
  }

  Future<void> _onAdjustStockRequested(
    AdjustStockRequested event,
    Emitter<ProductsState> emit,
  ) async {
    final result = await adjustStockUseCase(
      AdjustStockParams(
        sku: event.sku,
        quantity: event.quantity,
        type: event.type,
        notes: event.notes,
        reasonCode: event.reasonCode,
      ),
    );

    result.fold(
      (failure) {
        _failed(failure, emit);
        event.onDone?.call(failure.message);
      },
      (_) {
        event.onDone?.call(null);
        add(SyncAdjustmentsRequested());
      },
    );
  }

  Future<void> _onSyncAdjustmentsRequested(
    SyncAdjustmentsRequested event,
    Emitter<ProductsState> emit,
  ) async {
    final result = await syncAdjustmentsUseCase(NoParams());
    
    result.fold(
      (failure) => _failed(failure, emit),
      (_) {},
    );
    // Sent or not, the list shows the stock as this phone now has it.
    if (state is ProductsLoadSuccess || result.isRight()) add(ProductsRefreshed(query: _query));
  }

  // A list on the screen is not taken away by a failed adjustment.
  void _failed(Failure failure, Emitter<ProductsState> emit) {
    if (state is! ProductsLoadSuccess) emit(ProductsError(failure.message));
  }
}