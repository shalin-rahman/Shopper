import 'dart:convert';
import 'dart:io';

import 'package:bloc_test/bloc_test.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:shopper_mobile/core/bloc/cart/cart_bloc.dart';
import 'package:shopper_mobile/core/bloc/orders/orders_bloc.dart';
import 'package:shopper_mobile/core/bloc/printer/printer_bloc.dart';
import 'package:shopper_mobile/core/di/injection.dart';
import 'package:shopper_mobile/core/receipt.dart';
import 'package:shopper_mobile/data/sources/local/preferences/app_preferences.dart';
import 'package:shopper_mobile/domain/entities/cart.dart';
import 'package:shopper_mobile/domain/entities/order.dart';
import 'package:shopper_mobile/domain/repositories/order_repository.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import 'package:shopper_mobile/screens/checkout_screen.dart';
import 'package:shopper_mobile/screens/daily_sales_register_screen.dart';

import '../helpers/demo_data.dart';

class _Orders extends MockBloc<OrdersEvent, OrdersState> implements OrdersBloc {}

class _Cart extends MockBloc<CartEvent, CartState> implements CartBloc {}

class _Printer extends MockBloc<PrinterEvent, PrinterState> implements PrinterBloc {}

void main() {
  late _Orders orders;
  late _Cart cart;
  late _Printer printer;

  final now = DateTime.now();
  final order = Order(
    id: 'b',
    orderNumber: 'ORD-261223-143055-AB12',
    items: const [],
    subtotal: 800,
    total: 800,
    status: OrderStatus.completed,
    paymentStatus: PaymentStatus.pending,
    createdAt: now,
    updatedAt: now,
  );

  setUpAll(() {
    registerFallbackValue(const OrdersSyncRequested());
    registerFallbackValue(PrinterScanRequested());
  });

  setUp(() {
    orders = _Orders();
    cart = _Cart();
    printer = _Printer();
    when(() => orders.state).thenReturn(OrdersInitial());
    when(() => cart.state).thenReturn(CartLoadSuccess(Cart(
      id: 'c1',
      items: [
        CartItem(id: 'i1', product: DemoData.sampleProduct2, quantity: 8, unitPrice: 100, addedAt: now),
      ],
      createdAt: now,
      updatedAt: now,
    )));
  });

  Future<AppLocalizations> pump(WidgetTester tester, Widget screen, {String lang = 'en'}) async {
    tester.view.physicalSize = const Size(360, 1600);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(MultiBlocProvider(
      providers: [
        BlocProvider<OrdersBloc>.value(value: orders),
        BlocProvider<CartBloc>.value(value: cart),
        BlocProvider<PrinterBloc>.value(value: printer),
      ],
      child: MaterialApp(
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        locale: Locale(lang),
        home: screen,
      ),
    ));
    await tester.pump();
    return AppLocalizations.of(tester.element(find.byWidget(screen)))!;
  }

  final money = find.byKey(const Key('money-received'));

  /// Credit needs a customer.
  Future<void> nameBuyer(WidgetTester tester) async {
    if (find.byKey(const Key('customer-name')).evaluate().isEmpty) {
      await tester.tap(find.byKey(const Key('customer-fold')));
      await tester.pump();
    }
    for (final (key, text) in [('customer-name', 'Karim'), ('customer-phone', '01711000000')]) {
      await tester.enterText(
          find.descendant(of: find.byKey(Key(key)), matching: find.byType(EditableText), matchRoot: true), text);
    }
    await tester.pump();
  }

  List<OrderCreated> placed() =>
      verify(() => orders.add(captureAny())).captured.whereType<OrderCreated>().toList();

  testWidgets('received 1000 on 800 shows, sends and prints change 200', (tester) async {
    whenListen(orders, Stream.fromFuture(
      Future.delayed(const Duration(seconds: 1), () => OrderCreatedSuccess(order)),
    ), initialState: OrdersInitial());
    final l10n = await pump(tester, const CheckoutScreen(), lang: 'bn');
    expect(find.text(l10n.changeDue), findsNothing);

    await tester.enterText(find.descendant(of: money, matching: find.byType(TextFormField)), '১০০০');
    await tester.pump();
    expect(find.text(l10n.changeDue), findsOneWidget);
    expect(find.text('৳200.00'), findsOneWidget);

    await tester.tap(find.text(l10n.placeOrder));
    await tester.pump();
    expect(placed().single.amountPaid, 800);

    await tester.pump(const Duration(seconds: 2));
    final receipt = verify(() => printer.add(captureAny())).captured.single as PrinterReceiptRequested;
    expect((receipt.order, receipt.received, receipt.copy), (order, 1000, false));
    expect(receipt.l10n.localeName, 'bn');
    expect(tester.takeException(), isNull);
  });

  testWidgets('change is due on the rounded total, and the receipt shows the rounding', (tester) async {
    when(() => cart.state).thenReturn(CartLoadSuccess(Cart(
      id: 'c1',
      items: [
        CartItem(id: 'i1', product: DemoData.sampleProduct2, quantity: 1, unitPrice: 34.27, addedAt: now),
      ],
      totalDecimals: 0,
      createdAt: now,
      updatedAt: now,
    )));
    final rounded = Order(
      id: 'r',
      orderNumber: 'ORD-R',
      items: const [],
      subtotal: 34.27,
      total: 34,
      totalDecimals: 0,
      rounding: -0.27,
      status: OrderStatus.completed,
      paymentStatus: PaymentStatus.pending,
      createdAt: now,
      updatedAt: now,
    );
    whenListen(orders, Stream.fromFuture(
      Future.delayed(const Duration(seconds: 1), () => OrderCreatedSuccess(rounded)),
    ), initialState: OrdersInitial());
    final l10n = await pump(tester, const CheckoutScreen());
    await tester.enterText(find.descendant(of: money, matching: find.byType(TextFormField)), '50');
    await tester.pump();
    expect(find.text('৳16.00'), findsOneWidget);
    await tester.tap(find.text(l10n.placeOrder));
    await tester.pump();
    expect(placed().single.amountPaid, 34);
    await tester.pump(const Duration(seconds: 2));
    final receipt = verify(() => printer.add(captureAny())).captured.single as PrinterReceiptRequested;
    final printed = receiptText(
      buildReceipt(order: receipt.order, l10n: receipt.l10n, received: receipt.received),
      58,
    );
    expect(printed, matches(RegExp(r'Rounding +-0\.27\nTotal +34\.00\n')));
    expect(printed, matches(RegExp(r'Change +16\.00\n')));
  });

  testWidgets('less than the total asks first', (tester) async {
    final l10n = await pump(tester, const CheckoutScreen(), lang: 'bn');
    await tester.enterText(find.descendant(of: money, matching: find.byType(TextFormField)), '300');
    await nameBuyer(tester);
    await tester.tap(find.text(l10n.placeOrder));
    await tester.pumpAndSettle();
    expect(find.text(l10n.dueConfirmTitle('৳500.00')), findsOneWidget);
    await tester.tap(find.text(l10n.cancel));
    await tester.pumpAndSettle();
    verifyNever(() => orders.add(any()));

    await tester.tap(find.text(l10n.placeOrder));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.confirm));
    await tester.pump(const Duration(seconds: 1));
    expect(placed().single.amountPaid, 300);
  });

  testWidgets('a sale of 200,000 asks for the buyer number first, also on credit', (tester) async {
    when(() => cart.state).thenReturn(CartLoadSuccess(Cart(
      id: 'c1',
      items: [
        CartItem(id: 'i1', product: DemoData.sampleProduct2, quantity: 2000, unitPrice: 100, addedAt: now),
      ],
      createdAt: now,
      updatedAt: now,
    )));
    final l10n = await pump(tester, const CheckoutScreen(), lang: 'bn');
    await tester.tap(find.text(l10n.payCredit));
    await tester.pump();
    await nameBuyer(tester);
    await tester.tap(find.text(l10n.placeOrder));
    await tester.pumpAndSettle();
    expect(find.text(l10n.buyerNumberBody('৳২,০০,০০০')), findsOneWidget);
    expect(tester.takeException(), isNull);
    await tester.tap(find.text(l10n.cancel));
    await tester.pumpAndSettle();
    verifyNever(() => orders.add(any()));

    await tester.tap(find.text(l10n.placeOrder));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.confirm));
    await tester.pump(const Duration(seconds: 1));
    expect(placed().single.cart.total, 200000);
  });

  testWidgets('a limit from the server counts, also offline after a restart', (tester) async {
    SharedPreferences.setMockInitialValues({'buyer_number_from': 500.0});
    getIt.registerSingleton<AppPreferences>(
      AppPreferences(await SharedPreferences.getInstance(), const FlutterSecureStorage()),
    );
    addTearDown(() => getIt.unregister<AppPreferences>());
    final l10n = await pump(tester, const CheckoutScreen());
    await tester.tap(find.text(l10n.placeOrder));
    await tester.pumpAndSettle();
    expect(find.text(l10n.buyerNumberBody('৳500')), findsOneWidget);
    verifyNever(() => orders.add(any()));
  });

  testWidgets('the shop QR shows for a payment by app with what is being paid, in Bangla', (tester) async {
    final table = jsonDecode(File('../apps/api/tests/unit/bangla_qr.json').readAsStringSync()) as Map<String, dynamic>;
    final text = (table['good'] as List).first['text'] as String;
    SharedPreferences.setMockInitialValues({'bangla_qr': text});
    getIt.registerSingleton<AppPreferences>(
      AppPreferences(await SharedPreferences.getInstance(), const FlutterSecureStorage()),
    );
    addTearDown(() => getIt.unregister<AppPreferences>());
    final l10n = await pump(tester, const CheckoutScreen(), lang: 'bn');
    final qr = find.byKey(const Key('bangla-qr'));
    expect(qr, findsNothing);

    await tester.tap(find.text(l10n.payBkash));
    await tester.pump();
    expect(qr, findsOneWidget);
    expect(find.text(l10n.banglaQrHint), findsOneWidget);
    expect(tester.takeException(), isNull);

    for (final method in [l10n.payCard, l10n.payCredit]) {
      await tester.tap(find.text(method));
      await tester.pump();
      expect(qr, findsNothing);
    }
    await tester.tap(find.text(l10n.payNagad));
    await tester.pump();
    await tester.enterText(find.descendant(of: money, matching: find.byType(TextFormField)), '0');
    await tester.pump();
    expect(qr, findsNothing);
  });

  testWidgets('credit does not ask and collects 0', (tester) async {
    final l10n = await pump(tester, const CheckoutScreen());
    await tester.tap(find.text(l10n.payCredit));
    await tester.pump();
    await nameBuyer(tester);
    expect(money, findsNothing);
    await tester.tap(find.text(l10n.placeOrder));
    await tester.pump();
    expect(placed().single.amountPaid, 0);
  });

  testWidgets('leaving credit fills in the total again', (tester) async {
    final l10n = await pump(tester, const CheckoutScreen());
    await tester.enterText(find.descendant(of: money, matching: find.byType(TextFormField)), '5');
    await tester.tap(find.text(l10n.payCredit));
    await tester.pump();
    await tester.tap(find.text(l10n.payCash));
    await tester.pump();
    expect(find.descendant(of: money, matching: find.text('800.00')), findsOneWidget);
  });

  testWidgets('an amount that is not a number saves nothing', (tester) async {
    final l10n = await pump(tester, const CheckoutScreen());
    for (final text in ['abc', '', '-5', 'NaN']) {
      await tester.enterText(find.descendant(of: money, matching: find.byType(TextFormField)), text);
      await tester.tap(find.text(l10n.placeOrder));
      await tester.pump();
      expect(find.text(l10n.amountInvalid), findsWidgets, reason: text);
    }
    verifyNever(() => orders.add(any()));
  });

  testWidgets('a sale on credit prints without cash received', (tester) async {
    whenListen(orders, Stream.fromFuture(
      Future.delayed(const Duration(seconds: 1), () => OrderCreatedSuccess(order)),
    ), initialState: OrdersInitial());
    final l10n = await pump(tester, const CheckoutScreen());
    await tester.tap(find.text(l10n.payCredit));
    await tester.pump();
    await nameBuyer(tester);
    await tester.tap(find.text(l10n.placeOrder));
    await tester.pump();
    await tester.pump(const Duration(seconds: 2));
    final receipt = verify(() => printer.add(captureAny())).captured.single as PrinterReceiptRequested;
    expect(receipt.received, isNull);
  });

  testWidgets('the register prints a copy', (tester) async {
    when(() => orders.state).thenReturn(OrdersLoadSuccess(orders: [order]));
    final l10n = await pump(tester, const DailySalesRegisterScreen());
    await tester.tap(find.byTooltip(l10n.printReceipt));
    final receipt = verify(() => printer.add(captureAny())).captured.single as PrinterReceiptRequested;
    expect((receipt.order, receipt.received, receipt.copy), (order, null, true));
  });

  testWidgets('register lists a rejected sale with its reason at 360 px in Bangla', (tester) async {
    when(() => orders.state).thenReturn(OrdersLoadSuccess(
      orders: [order],
      rejected: const [
        SyncRejection(
          localId: 'b',
          orderNumber: 'ORD-261223-143055-AB12',
          message: 'Insufficient stock for product p1',
        ),
      ],
    ));
    final l10n = await pump(tester, const DailySalesRegisterScreen(), lang: 'bn');
    final card = find.byKey(const Key('rejected-b'));
    expect(find.descendant(of: card, matching: find.text('ORD-261223-143055-AB12')), findsOneWidget);
    expect(find.descendant(of: card, matching: find.text('৳800.00')), findsOneWidget);
    expect(find.descendant(of: card, matching: find.text(l10n.syncNoStock)), findsOneWidget);
    expect(tester.takeException(), isNull);

    clearInteractions(orders);
    await tester.tap(find.text(l10n.retry));
    verify(() => orders.add(const OrdersSyncRequested())).called(1);
  });

  testWidgets('payment is first, customer and notes are folded, and Place order stays in view', (tester) async {
    final l10n = await pump(tester, const CheckoutScreen(), lang: 'bn');
    tester.view.physicalSize = const Size(360, 640);
    tester.platformDispatcher.textScaleFactorTestValue = 2;
    addTearDown(tester.platformDispatcher.clearTextScaleFactorTestValue);
    await tester.pump();
    expect(tester.takeException(), isNull);

    final button = tester.getRect(find.text(l10n.placeOrder));
    expect(button.bottom, lessThanOrEqualTo(640));
    expect(button.top, greaterThan(0));
    expect(find.byKey(const Key('customer-name')), findsNothing);
    expect(find.text(l10n.specialInstructions), findsNothing);
  });

  testWidgets('credit opens the customer by itself', (tester) async {
    final l10n = await pump(tester, const CheckoutScreen());
    expect(find.byKey(const Key('customer-name')), findsNothing);

    await tester.tap(find.text(l10n.payCredit));
    await tester.pump();
    expect(find.byKey(const Key('customer-name')), findsOneWidget);
  });

  testWidgets('the amount received is selected, and there are quick amounts from the total up', (tester) async {
    await pump(tester, const CheckoutScreen());
    final field = find.descendant(of: money, matching: find.byType(EditableText));

    await tester.ensureVisible(money);
    await tester.tap(field);
    await tester.pumpAndSettle();
    final text = tester.widget<EditableText>(field).controller;
    expect(text.selection, TextSelection(baseOffset: 0, extentOffset: text.text.length));

    // The bill is 800.
    expect(find.byKey(const Key('received-500')), findsNothing);
    await tester.tap(find.byKey(const Key('received-1000')));
    await tester.pump();
    expect(text.text, '1000.00');
    await tester.tap(find.byKey(const Key('received-exact')));
    await tester.pump();
    expect(text.text, '800.00');
  });
}
