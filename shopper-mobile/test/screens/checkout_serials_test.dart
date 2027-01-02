import 'package:bloc_test/bloc_test.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shopper_mobile/core/bloc/cart/cart_bloc.dart';
import 'package:shopper_mobile/core/bloc/orders/orders_bloc.dart';
import 'package:shopper_mobile/core/bloc/printer/printer_bloc.dart';
import 'package:shopper_mobile/data/repositories/till_desk.dart';
import 'package:shopper_mobile/domain/entities/cart.dart';
import 'package:shopper_mobile/domain/entities/held_sale.dart';
import 'package:shopper_mobile/domain/entities/product.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import 'package:shopper_mobile/screens/checkout_screen.dart';

class _Orders extends MockBloc<OrdersEvent, OrdersState> implements OrdersBloc {}

class _Cart extends MockBloc<CartEvent, CartState> implements CartBloc {}

class _Printer extends MockBloc<PrinterEvent, PrinterState> implements PrinterBloc {}

class _Desk extends TillDesk {
  CartDraft? kept;

  @override
  Future<CartDraft?> draft() async => kept;

  @override
  Future<void> saveDraft(CartDraft draft) async => kept = draft;

  @override
  Future<List<TillCustomer>> customers() async => const [];

  @override
  Future<double> discountLimit() async => 5;

  @override
  Future<bool> isManager() async => true;
}

void main() {
  final l10n = lookupAppLocalizations(const Locale('en'));
  final now = DateTime(2027);
  late _Orders orders;
  late _Desk desk;

  setUp(() => desk = _Desk());

  setUpAll(() => registerFallbackValue(const OrdersSyncRequested()));

  CartItem line(String id, {bool numbered = true, double quantity = 2}) => CartItem(
        id: id, quantity: quantity, unitPrice: 100, addedAt: now,
        product: Product(
            id: 'p-$id', nameEn: 'Phone $id', price: 100, stockQuantity: 10, isActive: true, isTaxable: false,
            hasSerials: numbered, createdAt: now, updatedAt: now),
      );

  Future<void> pump(WidgetTester tester, List<CartItem> items) async {
    orders = _Orders();
    final cart = _Cart();
    final printer = _Printer();
    whenListen(printer, const Stream<PrinterState>.empty(), initialState: PrinterInitial());
    whenListen(orders, const Stream<OrdersState>.empty(), initialState: OrdersInitial());
    whenListen(cart, const Stream<CartState>.empty(),
        initialState: CartLoadSuccess(Cart(id: 'c1', items: items, createdAt: now, updatedAt: now)));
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

  Future<void> type(WidgetTester tester, String id, String text) async {
    await tester.enterText(
        find.descendant(of: find.byKey(Key('serials-$id')), matching: find.byType(EditableText)), text);
    await tester.pumpAndSettle();
  }

  Future<void> place(WidgetTester tester) async {
    await tester.tap(find.text(l10n.placeOrder));
    for (var i = 0; i < 4; i++) {
      await tester.pump(const Duration(milliseconds: 250));
    }
  }

  testWidgets('only a product with serial numbers asks for them, and they go with the sale', (tester) async {
    await pump(tester, [line('a'), line('b', numbered: false)]);
    expect(find.byKey(const Key('serials-b')), findsNothing);
    await type(tester, 'a', 'sn 1\nsn2\n');
    expect(find.text(l10n.serialsCount(2, 2)), findsOneWidget);
    await place(tester);
    final sent = verify(() => orders.add(captureAny())).captured.single as OrderCreated;
    expect(sent.serials, {'a': ['SN1', 'SN2']});
  });

  testWidgets('typed numbers are still there after leaving the checkout', (tester) async {
    await pump(tester, [line('a')]);
    final navigator = tester.state<NavigatorState>(find.byType(Navigator).first);
    Future<void> open() async {
      navigator.push(MaterialPageRoute<void>(builder: (_) => CheckoutScreen(desk: desk)));
      await tester.pumpAndSettle();
    }

    await open();
    await type(tester, 'a', 'sn1');
    navigator.pop();
    await tester.pumpAndSettle();
    expect(CartDraft.fromJson(desk.kept!.toJson()).serials, {'a': 'sn1'});
    await open();
    expect(find.text('sn1'), findsOneWidget);
  });

  testWidgets('a sale goes through without the numbers', (tester) async {
    await pump(tester, [line('a')]);
    await place(tester);
    final sent = verify(() => orders.add(captureAny())).captured.single as OrderCreated;
    expect(sent.serials, {'a': <String>[]});
  });

  testWidgets('more numbers than pieces, or one number on two lines, is refused', (tester) async {
    await pump(tester, [line('a', quantity: 1), line('b')]);
    await type(tester, 'a', 'X1\nX2');
    await place(tester);
    await type(tester, 'a', 'X1');
    await type(tester, 'b', 'x1');
    await place(tester);
    expect(find.text(l10n.serialsTwice('X1')), findsOneWidget);
    verifyNever(() => orders.add(any()));
  });

  testWidgets('no card when nothing in the sale has numbers', (tester) async {
    await pump(tester, [line('b', numbered: false)]);
    expect(find.text(l10n.serials), findsNothing);
  });
}
