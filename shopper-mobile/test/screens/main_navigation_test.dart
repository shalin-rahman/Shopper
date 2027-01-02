import 'dart:async';

import 'package:bloc_test/bloc_test.dart';
import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shopper_mobile/core/bloc/auth/auth_bloc.dart';
import 'package:shopper_mobile/core/bloc/cart/cart_bloc.dart';
import 'package:shopper_mobile/core/bloc/orders/orders_bloc.dart';
import 'package:shopper_mobile/core/bloc/products/products_bloc.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import 'package:shopper_mobile/navigation/app_router.dart';

class _Auth extends MockBloc<AuthEvent, AuthState> implements AuthBloc {}

class _Orders extends MockBloc<OrdersEvent, OrdersState> implements OrdersBloc {}

class _Products extends MockBloc<ProductsEvent, ProductsState> implements ProductsBloc {}

class _Cart extends MockBloc<CartEvent, CartState> implements CartBloc {}

class _Connectivity extends Mock implements Connectivity {}

void main() {
  late _Auth auth;
  late _Orders orders;
  late _Products products;
  late _Cart cart;
  late _Connectivity connectivity;
  late ValueNotifier<bool> unreachable;
  late StreamController<void> changes;
  late StreamController<ConnectivityResult> network;
  var waiting = 0;
  var homeBuilt = 0;
  late VoidCallback newSale;

  setUpAll(() {
    registerFallbackValue(const OrdersSyncRequested());
    registerFallbackValue(const ProductsLoaded());
  });

  setUp(() {
    auth = _Auth();
    orders = _Orders();
    products = _Products();
    cart = _Cart();
    connectivity = _Connectivity();
    unreachable = ValueNotifier(false);
    changes = StreamController<void>.broadcast();
    network = StreamController<ConnectivityResult>.broadcast();
    waiting = 0;
    homeBuilt = 0;
    when(() => auth.state).thenReturn(AuthInitial());
    when(() => orders.state).thenReturn(OrdersInitial());
    when(() => orders.serverUnreachable).thenReturn(unreachable);
    when(() => products.state).thenReturn(const ProductsLoadSuccess(products: []));
    when(() => cart.state).thenReturn(CartInitial());
    when(() => connectivity.checkConnectivity()).thenAnswer((_) async => ConnectivityResult.wifi);
    when(() => connectivity.onConnectivityChanged).thenAnswer((_) => network.stream);
  });

  Future<AppLocalizations> pump(WidgetTester tester, {String lang = 'en'}) async {
    tester.view.physicalSize = const Size(360, 800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    await tester.pumpWidget(MultiBlocProvider(
      providers: [
        BlocProvider<AuthBloc>.value(value: auth),
        BlocProvider<OrdersBloc>.value(value: orders),
        BlocProvider<ProductsBloc>.value(value: products),
        BlocProvider<CartBloc>.value(value: cart),
      ],
      child: MaterialApp(
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        locale: Locale(lang),
        home: MainNavigation(
          home: (onNewSale) => Builder(builder: (context) {
            homeBuilt++;
            newSale = onNewSale;
            return const SizedBox.shrink();
          }),
          unsentSales: () async => waiting,
          salesChanges: changes.stream,
          connectivity: connectivity,
        ),
      ),
    ));
    await tester.pump();
    return AppLocalizations.of(tester.element(find.byType(MainNavigation)))!;
  }

  final banner = find.byKey(const Key('sync-banner'));

  Future<void> tab(WidgetTester tester, IconData icon) async {
    await tester.tap(find.descendant(of: find.byType(BottomNavigationBar), matching: find.byIcon(icon)));
    await tester.pump();
  }

  testWidgets('a tab is built at its first visit and then kept', (tester) async {
    await pump(tester);
    verifyNever(() => products.add(any()));

    await tab(tester, Icons.inventory);
    verify(() => products.add(const ProductsLoaded())).called(1);
    await tester.enterText(find.byType(TextField), 'rice');

    await tab(tester, Icons.home);
    await tab(tester, Icons.inventory);
    expect(find.widgetWithText(TextField, 'rice'), findsOneWidget);
    // Shows what changed meanwhile, for the same search.
    verify(() => products.add(const ProductsRefreshed(query: 'rice'))).called(1);
    expect(homeBuilt, greaterThan(0));
  });

  testWidgets('nothing shows with nothing waiting and the server reachable', (tester) async {
    await pump(tester);

    expect(banner, findsNothing);
  });

  testWidgets('waiting sales show, a tap syncs, and they go once sent', (tester) async {
    waiting = 2;
    final l10n = await pump(tester);

    expect(find.text(l10n.salesWaiting(2)), findsOneWidget);
    expect(find.text(l10n.serverUnreachable), findsNothing);
    await tester.tap(banner);
    verify(() => orders.add(const OrdersSyncRequested())).called(1);

    waiting = 0;
    changes.add(null);
    await tester.pump();
    await tester.pump();
    expect(banner, findsNothing);
  });

  testWidgets('the status bar area has the colour of the banner below it', (tester) async {
    waiting = 1;
    await pump(tester);
    Color area() => tester.widget<ColoredBox>(find.byKey(const Key('banner-area'))).color;
    final colors = Theme.of(tester.element(find.byType(MainNavigation))).colorScheme;
    expect(area(), colors.secondaryContainer);

    unreachable.value = true;
    await tester.pump();
    expect(area(), colors.errorContainer);
  });

  testWidgets('says the server cannot be reached, without a network or after a failed sync', (tester) async {
    waiting = 1;
    final l10n = await pump(tester, lang: 'bn');

    network.add(ConnectivityResult.none);
    await tester.pumpAndSettle();
    expect(find.text(l10n.serverUnreachable), findsOneWidget);
    expect(find.text(l10n.salesWaiting(1)), findsOneWidget);

    network.add(ConnectivityResult.wifi);
    await tester.pumpAndSettle();
    expect(find.text(l10n.serverUnreachable), findsNothing);

    unreachable.value = true;
    await tester.pump();
    expect(find.text(l10n.serverUnreachable), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('New sale opens the Products tab of the same screen', (tester) async {
    await pump(tester);

    newSale();
    await tester.pump();
    expect(tester.widget<BottomNavigationBar>(find.byType(BottomNavigationBar)).currentIndex, 1);
    verify(() => products.add(const ProductsLoaded())).called(1);
  });

  testWidgets('a banner tap tells how the sync went, on any tab', (tester) async {
    final results = StreamController<OrdersState>.broadcast();
    addTearDown(results.close);
    whenListen(orders, results.stream, initialState: OrdersInitial());
    waiting = 1;
    final l10n = await pump(tester);

    // A sync the till started by itself says nothing here.
    results.add(OrdersSyncSuccess());
    await tester.pumpAndSettle();
    expect(find.byType(SnackBar), findsNothing);

    await tester.tap(banner);
    results.add(OrdersSyncSuccess());
    await tester.pumpAndSettle();
    expect(find.widgetWithText(SnackBar, l10n.syncComplete), findsOneWidget);

    await tester.pump(const Duration(seconds: 5));
    await tester.pumpAndSettle();
    unreachable.value = true;
    await tester.pump();
    await tester.tap(banner);
    results.add(const OrdersSyncFailure('x'));
    await tester.pumpAndSettle();
    expect(find.widgetWithText(SnackBar, l10n.serverUnreachable), findsOneWidget);
  });

  testWidgets('a banner tap that ends in sign-in needed is not answered by a later sync', (tester) async {
    final results = StreamController<OrdersState>.broadcast();
    addTearDown(results.close);
    whenListen(orders, results.stream, initialState: OrdersInitial());
    waiting = 1;
    await pump(tester);
    await tester.tap(banner);
    results.add(OrdersSyncSignInNeeded());
    await tester.pumpAndSettle();
    results.add(OrdersSyncSuccess());
    await tester.pumpAndSettle();
    expect(find.byType(SnackBar), findsNothing);
  });

  testWidgets('the unreachable banner does not outlast the signed-in screens', (tester) async {
    await pump(tester);
    unreachable.value = true;
    await tester.pumpWidget(const SizedBox());
    expect(unreachable.value, isFalse);
  });
}
