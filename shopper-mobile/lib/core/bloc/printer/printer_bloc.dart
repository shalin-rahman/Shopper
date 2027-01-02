import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:equatable/equatable.dart';
import 'package:blue_thermal_printer/blue_thermal_printer.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import '../../../data/sources/local/preferences/app_preferences.dart';
import '../../../data/sources/remote/api_client.dart';
import '../../../domain/entities/order.dart';
import '../../../domain/entities/product.dart';
import '../../../domain/repositories/product_repository.dart';
import '../../receipt.dart';
import '../../services/printer_service.dart';

// Events
abstract class PrinterEvent extends Equatable {
  const PrinterEvent();
  @override
  List<Object?> get props => [];
}

class PrinterScanRequested extends PrinterEvent {}

class PrinterConnectRequested extends PrinterEvent {
  final BluetoothDevice device;
  const PrinterConnectRequested(this.device);
  @override
  List<Object?> get props => [device];
}

class PrinterDisconnectRequested extends PrinterEvent {}

class PrinterTestPrintRequested extends PrinterEvent {
  final AppLocalizations l10n;
  const PrinterTestPrintRequested(this.l10n);
  @override
  List<Object?> get props => [l10n];
}

class PrinterReceiptRequested extends PrinterEvent {
  final Order order;
  final AppLocalizations l10n;

  /// The cash handed over. Null for a sale on credit and for a copy.
  final double? received;
  final bool copy;
  const PrinterReceiptRequested({
    required this.order,
    required this.l10n,
    this.received,
    this.copy = false,
  });
  @override
  List<Object?> get props => [order, l10n, received, copy];
}

// States
abstract class PrinterState extends Equatable {
  const PrinterState();
  @override
  List<Object?> get props => [];
}

class PrinterInitial extends PrinterState {}

class PrinterScanning extends PrinterState {}

class PrinterScanSuccess extends PrinterState {
  final List<BluetoothDevice> devices;
  const PrinterScanSuccess(this.devices);
  @override
  List<Object?> get props => [devices];
}

class PrinterConnecting extends PrinterState {}

class PrinterConnected extends PrinterState {
  final BluetoothDevice device;
  const PrinterConnected(this.device);
  @override
  List<Object?> get props => [device];
}

class PrinterDisconnected extends PrinterState {}

class PrinterError extends PrinterState {
  final String message;
  const PrinterError(this.message);
  @override
  List<Object?> get props => [message];
}

// BLoC
class PrinterBloc extends Bloc<PrinterEvent, PrinterState> {
  final PrinterService printerService;
  final AppPreferences preferences;
  final ProductRepository products;

  PrinterBloc(this.printerService, this.preferences, this.products) : super(PrinterInitial()) {
    on<PrinterScanRequested>(_onScanRequested);
    on<PrinterConnectRequested>(_onConnectRequested);
    on<PrinterDisconnectRequested>(_onDisconnectRequested);
    on<PrinterTestPrintRequested>(_onTestPrintRequested);
    on<PrinterReceiptRequested>(_onReceiptRequested);
  }

  Future<void> _onScanRequested(PrinterScanRequested event, Emitter<PrinterState> emit) async {
    emit(PrinterScanning());
    try {
      emit(PrinterScanSuccess(await printerService.getDevices()));
    } on PrinterScanException catch (e) {
      emit(PrinterError(e.message));
    }
  }

  Future<void> _onConnectRequested(PrinterConnectRequested event, Emitter<PrinterState> emit) async {
    emit(PrinterConnecting());
    final success = await printerService.connect(event.device);
    if (success) {
      emit(PrinterConnected(event.device));
    } else {
      emit(const PrinterError('Failed to connect to printer'));
    }
  }

  Future<void> _onDisconnectRequested(PrinterDisconnectRequested event, Emitter<PrinterState> emit) async {
    await printerService.disconnect();
    emit(PrinterDisconnected());
  }

  Future<void> _onTestPrintRequested(PrinterTestPrintRequested event, Emitter<PrinterState> emit) =>
      _print(emit, () async => [
            ...receiptHeader(await _shop(event.l10n)),
            ReceiptRow.centre(event.l10n.testPrint),
          ]);

  Future<void> _onReceiptRequested(PrinterReceiptRequested event, Emitter<PrinterState> emit) async {
    if (!await printerService.isConnected) return;
    await _print(emit, () async => buildReceipt(
          order: event.order,
          l10n: event.l10n,
          shop: await _shop(event.l10n),
          cashier: await _cashier(event),
          received: event.received,
          copy: event.copy,
          products: await _products(event.order),
        ));
  }

  Future<void> _print(Emitter<PrinterState> emit, Future<List<ReceiptRow>> Function() build) async {
    var success = false;
    try {
      final paper = (await preferences.getSettings()).paperWidthMm;
      success = await printerService.printReceipt(await build(), paper);
    } catch (_) {
      // Told below: the sale itself is safe.
    }
    if (!success) emit(const PrinterError('Failed to print receipt'));
  }

  /// Until the first sync with a server that sends it, only the shop's code is known.
  Future<Map<String, dynamic>> _shop(AppLocalizations l10n) async {
    final papers = (await preferences.getShopPapers())?[l10n.localeName];
    if (papers is Map<String, dynamic>) return papers;
    return {'name': await preferences.getTenantCode()};
  }

  /// The till knows only the name of who is signed in, so a copy of another person's sale has none.
  Future<String?> _cashier(PrinterReceiptRequested event) async {
    if (event.copy) {
      final soldBy = event.order.soldBy;
      if (soldBy == null) return null;
      try {
        final token = await preferences.getAuthToken();
        if (token == null || ApiClient.decodeJwtPayload(token.accessToken)['uid'] != soldBy) return null;
      } catch (_) {
        return null;
      }
    }
    return preferences.getUsername();
  }

  /// For the units and the Bangla names. A product no longer in the catalog is left out.
  Future<Map<String, Product>> _products(Order order) async {
    final found = <String, Product>{};
    for (final id in {for (final item in order.items) item.productId}) {
      (await products.getProductById(id)).fold((_) {}, (product) => found[id] = product);
    }
    return found;
  }
}
