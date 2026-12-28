import 'dart:convert';

import 'package:dartz/dartz.dart' hide Order;
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shopper_mobile/core/bloc/printer/printer_bloc.dart';
import 'package:shopper_mobile/core/error/failures.dart';
import 'package:shopper_mobile/core/receipt.dart';
import 'package:shopper_mobile/core/services/printer_service.dart';
import 'package:shopper_mobile/data/sources/local/preferences/app_preferences.dart';
import 'package:shopper_mobile/domain/entities/auth_token.dart';
import 'package:shopper_mobile/domain/entities/order.dart';
import 'package:shopper_mobile/domain/entities/product.dart';
import 'package:shopper_mobile/domain/entities/settings.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';

import '../../helpers/mocks.dart';

class _Service extends Mock implements PrinterService {}

class _Preferences extends Mock implements AppPreferences {}

void main() {
  late _Service service;
  late _Preferences preferences;
  late MockProductRepository products;
  final en = lookupAppLocalizations(const Locale('en'));
  final bn = lookupAppLocalizations(const Locale('bn'));
  final now = DateTime(2026, 12, 25);
  final shirt = Product(
    id: 'p2', nameEn: 'New name', nameBn: 'শার্ট', price: 10, stockQuantity: 5,
    isActive: true, isTaxable: false, createdAt: now, updatedAt: now,
  );

  Order sale({String? soldBy}) => Order(
        id: 'o1',
        orderNumber: 'ORD-1',
        items: const [OrderItem(id: 'i1', productId: 'p2', productName: 'Old name', quantity: 1, unitPrice: 10)],
        subtotal: 10,
        total: 10,
        status: OrderStatus.completed,
        paymentStatus: PaymentStatus.pending,
        amountPaid: 10,
        soldBy: soldBy,
        createdAt: now,
        updatedAt: now,
      );

  setUpAll(() => registerFallbackValue(<ReceiptRow>[]));

  setUp(() {
    service = _Service();
    preferences = _Preferences();
    products = MockProductRepository();
    final payload = base64Url.encode(utf8.encode(json.encode({'uid': 'u1'})));
    when(() => service.isConnected).thenAnswer((_) async => true);
    when(() => service.printReceipt(any(), any())).thenAnswer((_) async => true);
    when(() => preferences.getSettings()).thenAnswer((_) async => const AppSettings(paperWidthMm: 80));
    when(() => preferences.getShopPapers()).thenAnswer((_) async => {
          'en': {'name': 'Rahim Store', 'header': <String>[], 'payment': <String>[], 'footer': ''},
        });
    when(() => preferences.getUsername()).thenAnswer((_) async => 'salma');
    when(() => preferences.getTenantCode()).thenAnswer((_) async => 'rahim');
    when(() => preferences.getAuthToken()).thenAnswer((_) async => AuthToken(
          accessToken: 'h.$payload.s',
        ));
    when(() => products.getProductById(any())).thenAnswer((_) async => Right(shirt));
  });

  Future<String> printed(PrinterEvent event) async {
    clearInteractions(service);
    final bloc = PrinterBloc(service, preferences, products)..add(event);
    await untilCalled(() => service.printReceipt(any(), any()));
    await bloc.close();
    final args = verify(() => service.printReceipt(captureAny(), captureAny())).captured;
    expect(args[1], 80);
    return receiptText(args[0] as List<ReceiptRow>, 80);
  }

  test('a sale prints with the cached shop and the cashier', () async {
    final text = await printed(PrinterReceiptRequested(order: sale(), l10n: en, received: 20));
    expect(text, allOf(contains('Rahim Store'), contains('Cashier: salma'), contains('Old name'), contains('Change')));
    expect(await printed(PrinterReceiptRequested(order: sale(), l10n: bn)), contains('শার্ট'));
  });

  test('a copy names the cashier only when that person is signed in', () async {
    expect(await printed(PrinterReceiptRequested(order: sale(soldBy: 'u1'), l10n: en, copy: true)), contains('Cashier: salma'));
    expect(await printed(PrinterReceiptRequested(order: sale(soldBy: 'u2'), l10n: en, copy: true)), isNot(contains('Cashier')));
    expect(await printed(PrinterReceiptRequested(order: sale(), l10n: en, copy: true)), isNot(contains('Cashier')));
  });

  test('a shop not synced yet and a removed product still print', () async {
    when(() => preferences.getShopPapers()).thenAnswer((_) async => null);
    when(() => products.getProductById(any())).thenAnswer((_) async => const Left(CacheFailure('gone')));
    final text = await printed(PrinterReceiptRequested(order: sale(), l10n: en));
    expect(text, allOf(contains('rahim'), contains('Old name')));
  });

  test('the test print carries the name of the shop', () async {
    final text = await printed(PrinterTestPrintRequested(en));
    expect(text, allOf(contains('Rahim Store'), contains(en.testPrint), isNot(contains('SHOPPER'))));
  });

  test('without a printer nothing is read or printed', () async {
    when(() => service.isConnected).thenAnswer((_) async => false);
    final bloc = PrinterBloc(service, preferences, products)..add(PrinterReceiptRequested(order: sale(), l10n: en));
    await untilCalled(() => service.isConnected);
    await bloc.close();
    verifyNever(() => preferences.getShopPapers());
    verifyNever(() => service.printReceipt(any(), any()));
  });
}
