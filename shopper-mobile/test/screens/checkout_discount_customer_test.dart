import 'package:bloc_test/bloc_test.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:shopper_mobile/core/bloc/cart/cart_bloc.dart';
import 'package:shopper_mobile/core/bloc/orders/orders_bloc.dart';
import 'package:shopper_mobile/core/bloc/printer/printer_bloc.dart';
import 'package:shopper_mobile/core/di/injection.dart';
import 'package:shopper_mobile/data/repositories/till_desk.dart';
import 'package:shopper_mobile/data/sources/local/preferences/app_preferences.dart';
import 'package:shopper_mobile/domain/entities/cart.dart';
import 'package:shopper_mobile/domain/entities/held_sale.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import 'package:shopper_mobile/screens/checkout_screen.dart';

import '../helpers/demo_data.dart';

class _Orders extends MockBloc<OrdersEvent, OrdersState> implements OrdersBloc {}

class _Cart extends MockBloc<CartEvent, CartState> implements CartBloc {}

class _Printer extends MockBloc<PrinterEvent, PrinterState> implements PrinterBloc {}

class _Desk extends TillDesk {
  _Desk({this.manager = false, this.answer = Approval.approved});

  final bool manager;
  final Approval answer;
  int asked = 0;
  CartDraft? kept;

  @override
  Future<CartDraft?> draft() async => kept;

  @override
  Future<void> saveDraft(CartDraft draft) async => kept = draft;

  @override
  Future<List<TillCustomer>> customers() async => const [
        TillCustomer(id: 'cu-1', code: 'C1', name: 'Rahim Store', nameBn: 'রহিম স্টোর', phone: '01711000000', due: 250),
      ];

  @override
  Future<double> discountLimit() async => 5;

  @override
  Future<bool> isManager() async => manager;

  @override
  Future<Approval> approve(String username, String password) async {
    asked++;
    return answer;
  }
}

void main() {
  late _Orders orders;
  late _Cart cart;
  late _Printer printer;
  final l10n = lookupAppLocalizations(const Locale('en'));

  setUpAll(() {
    registerFallbackValue(const OrdersSyncRequested());
    registerFallbackValue(PrinterScanRequested());
  });

  setUp(() {
    orders = _Orders();
    cart = _Cart();
    printer = _Printer();
    whenListen(printer, const Stream<PrinterState>.empty(), initialState: PrinterInitial());
    final now = DateTime(2026, 12, 1);
    whenListen(orders, const Stream<OrdersState>.empty(), initialState: OrdersInitial());
    final loaded = CartLoadSuccess(Cart(
      id: 'c1',
      items: [CartItem(id: 'i1', product: DemoData.sampleProduct2, quantity: 8, unitPrice: 100, addedAt: now)],
      createdAt: now,
      updatedAt: now,
    ));
    whenListen(cart, const Stream<CartState>.empty(), initialState: loaded);
  });

  Future<void> pump(WidgetTester tester, TillDesk desk) async {
    tester.view.physicalSize = const Size(360, 2400);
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
        home: CheckoutScreen(desk: desk),
      ),
    ));
    await tester.pumpAndSettle();
  }

  List<OrderCreated> placed() => verify(() => orders.add(captureAny())).captured.cast<OrderCreated>();

  /// A placed sale leaves the button spinning, so wait only for dialogs to open and close.
  Future<void> settle(WidgetTester tester) async {
    for (var i = 0; i < 4; i++) {
      await tester.pump(const Duration(milliseconds: 250));
    }
  }

  Future<void> place(WidgetTester tester) async {
    await tester.tap(find.text(l10n.placeOrder));
    await settle(tester);
  }

  Future<void> type(WidgetTester tester, String key, String text) async {
    await tester.enterText(
        find.descendant(of: find.byKey(Key(key)), matching: find.byType(EditableText), matchRoot: true), text);
    await tester.pumpAndSettle();
  }

  Future<void> openCustomer(WidgetTester tester) async {
    if (find.byKey(const Key('customer-name')).evaluate().isNotEmpty) return;
    await tester.tap(find.byKey(const Key('customer-fold')));
    await tester.pumpAndSettle();
  }

  Future<void> signInAsManager(WidgetTester tester) async {
    await type(tester, 'manager-user', 'boss');
    await type(tester, 'manager-password', 'secret');
    await tester.tap(find.text(l10n.confirm));
    await settle(tester);
  }

  testWidgets('a discount in taka within the limit goes with the sale', (tester) async {
    final desk = _Desk();
    await pump(tester, desk);
    await type(tester, 'discount', '৪০');
    await place(tester);
    final order = placed().single;
    expect(order.cart.discount, 40);
    expect(order.cart.subtotal, 800);
    expect(order.cart.total, 760);
    expect(order.amountPaid, 760);
    expect(desk.asked, 0);
  });

  testWidgets('a discount in percent is worked out from the subtotal', (tester) async {
    await pump(tester, _Desk());
    await tester.tap(find.byKey(const Key('discount-percent')));
    await type(tester, 'discount', '2.5');
    await place(tester);
    expect(placed().single.cart.discount, 20);
  });

  testWidgets('money already entered stays when a discount follows', (tester) async {
    await pump(tester, _Desk());
    await type(tester, 'money-received', '1000');
    await type(tester, 'discount', '40');
    expect(tester.widget<EditableText>(find.descendant(
        of: find.byKey(const Key('money-received')), matching: find.byType(EditableText))).controller.text, '1000');
    await place(tester);
    expect(placed().single.cart.total, 760);
  });

  testWidgets('a discount above the subtotal is refused', (tester) async {
    await pump(tester, _Desk(manager: true));
    await type(tester, 'discount', '801');
    await place(tester);
    expect(find.text(l10n.discountInvalid), findsOneWidget);
    verifyNever(() => orders.add(any()));
  });

  testWidgets('above the limit a cashier needs a manager', (tester) async {
    final desk = _Desk();
    await pump(tester, desk);
    await type(tester, 'discount', '100');
    await place(tester);
    await signInAsManager(tester);
    expect(desk.asked, 1);
    expect(placed().single.cart.discount, 100);
  });

  for (final refusal in [Approval.offline, Approval.refused]) {
    testWidgets('above the limit ${refusal.name} stops the sale', (tester) async {
      await pump(tester, _Desk(answer: refusal));
      await type(tester, 'discount', '100');
      await place(tester);
      await signInAsManager(tester);
      expect(find.text(refusal == Approval.offline ? l10n.managerNeedsConnection : l10n.managerRefused), findsOneWidget);
      verifyNever(() => orders.add(any()));
    });
  }

  testWidgets('a manager gives any discount without asking', (tester) async {
    final desk = _Desk(manager: true);
    await pump(tester, desk);
    await type(tester, 'discount', '100');
    await place(tester);
    expect(desk.asked, 0);
    expect(placed().single.cart.discount, 100);
  });

  testWidgets('the customer header does nothing while the section has to be open', (tester) async {
    await pump(tester, _Desk());
    await tester.tap(find.text(l10n.payCredit));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('customer-fold')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.payCash));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('customer-name')), findsNothing);
  });

  testWidgets('credit without a customer is refused', (tester) async {
    await pump(tester, _Desk());
    await tester.tap(find.text(l10n.payCredit));
    await tester.pumpAndSettle();
    await place(tester);
    expect(find.text(l10n.creditNeedsCustomer), findsOneWidget);
    verifyNever(() => orders.add(any()));
  });

  testWidgets('a customer is picked from the list by phone', (tester) async {
    await pump(tester, _Desk());
    await openCustomer(tester);
    await type(tester, 'customer-phone', '0171');
    await openCustomer(tester);
    await tester.tap(find.byKey(const Key('customer-cu-1')));
    await tester.pumpAndSettle();
    await tester.tap(find.text(l10n.payCredit));
    await tester.pumpAndSettle();
    await place(tester);
    final order = placed().single;
    expect(order.customerId, 'cu-1');
    expect(order.newCustomer, isFalse);
    expect(order.customerName, 'Rahim Store');
    expect(order.customerPhone, '01711000000');
  });

  testWidgets('the customers found stay above the open keyboard, under the field typed in', (tester) async {
    await pump(tester, _Desk());
    await openCustomer(tester);
    const size = Size(360, 640);
    const keyboard = 260.0;
    tester.view.physicalSize = size;
    tester.view.devicePixelRatio = 1;
    tester.view.viewInsets = const FakeViewPadding(bottom: keyboard);
    addTearDown(tester.view.reset);
    final found = find.byKey(const Key('customer-cu-1'));
    for (final (field, text) in [('customer-name', 'Rahim'), ('customer-phone', '0171')]) {
      await tester.showKeyboard(
          find.descendant(of: find.byKey(Key(field)), matching: find.byType(EditableText), matchRoot: true));
      await tester.pumpAndSettle();
      await type(tester, field, text);
      expect(tester.getRect(found).top, greaterThanOrEqualTo(tester.getRect(find.byKey(Key(field))).bottom));
      expect(tester.getRect(found).bottom, lessThanOrEqualTo(size.height - keyboard), reason: field);
    }
  });

  testWidgets('a credit sale adds a new customer by name and phone', (tester) async {
    await pump(tester, _Desk());
    await openCustomer(tester);
    await type(tester, 'customer-name', 'Karim');
    await openCustomer(tester);
    await type(tester, 'customer-phone', '01800000000');
    await tester.tap(find.text(l10n.payCredit));
    await tester.pumpAndSettle();
    await place(tester);
    final order = placed().single;
    expect(order.customerId, matches(r'^[0-9a-f]{8}-[0-9a-f]{4}-4[0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$'));
    expect(order.newCustomer, isTrue);
  });

  testWidgets('a paid sale with a typed name stays a walk-in', (tester) async {
    await pump(tester, _Desk());
    await openCustomer(tester);
    await type(tester, 'customer-name', 'Karim');
    await place(tester);
    final order = placed().single;
    expect(order.customerId, isNull);
    expect(order.newCustomer, isFalse);
  });

  testWidgets('old prices are named, and the sale still goes through', (tester) async {
    FlutterSecureStorage.setMockInitialValues({});
    SharedPreferences.setMockInitialValues({});
    final preferences = AppPreferences(await SharedPreferences.getInstance(), const FlutterSecureStorage());
    await preferences.setCatalogTime(DateTime.now().subtract(const Duration(days: 9)));
    getIt.registerSingleton<AppPreferences>(preferences);
    addTearDown(() => getIt.unregister<AppPreferences>());

    await pump(tester, _Desk());
    await tester.pump();
    expect(find.textContaining(l10n.pricesMayBeOld), findsOneWidget);
    await place(tester);
    expect(placed(), hasLength(1));
  });

  testWidgets('the customer, discount and note come back with the cart and are kept on leaving', (tester) async {
    final desk = _Desk()
      ..kept = const CartDraft(customerId: 'cu-1', name: 'Rahim Store', discount: '20', notes: 'gift');
    await pump(tester, desk);
    expect(tester.takeException(), isNull);
    expect(find.textContaining('Rahim Store'), findsWidgets);
    expect(find.text('20'), findsOneWidget);
    expect(find.text('gift'), findsOneWidget);

    final navigator = tester.state<NavigatorState>(find.byType(Navigator).first);
    navigator.push(MaterialPageRoute<void>(builder: (_) => CheckoutScreen(desk: desk)));
    await tester.pumpAndSettle();
    await tester.enterText(find.text('20'), '30');
    navigator.pop();
    await tester.pumpAndSettle();
    expect((desk.kept?.customerId, desk.kept?.discount, desk.kept?.notes), ('cu-1', '30', 'gift'));
  });
}
