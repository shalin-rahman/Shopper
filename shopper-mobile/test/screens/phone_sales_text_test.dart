import 'package:bloc_test/bloc_test.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:intl/intl.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:shopper_mobile/core/bloc/orders/orders_bloc.dart';
import 'package:shopper_mobile/core/bloc/products/products_bloc.dart';
import 'package:shopper_mobile/core/di/injection.dart';
import 'package:shopper_mobile/core/phone_sales.dart';
import 'package:shopper_mobile/data/sources/local/preferences/app_preferences.dart';
import 'package:shopper_mobile/domain/entities/order.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import 'package:shopper_mobile/screens/business_analytics_screen.dart';
import 'package:shopper_mobile/screens/daily_sales_register_screen.dart';
import 'package:shopper_mobile/screens/vat_report_screen.dart';

class _Orders extends MockBloc<OrdersEvent, OrdersState> implements OrdersBloc {}

class _Products extends MockBloc<ProductsEvent, ProductsState> implements ProductsBloc {}

const _older = 'Older sales are not on this phone. Reprint or return them on the web.';
const _removed = 'Some of these days were already removed from this phone. See the web for full figures.';

void main() {
  final now = DateTime.now();
  final sale = Order(
    id: 'o1',
    orderNumber: '1',
    items: const [OrderItem(id: 'i1', productId: 'p1', productName: 'Soap', quantity: 3, unitPrice: 100)],
    subtotal: 300,
    total: 300,
    status: OrderStatus.completed,
    paymentStatus: PaymentStatus.paid,
    isSynced: true,
    createdAt: now,
    updatedAt: now,
  );
  late AppPreferences preferences;

  setUpAll(() => registerFallbackValue(const OrdersLoaded()));
  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    preferences = AppPreferences(await SharedPreferences.getInstance(), const FlutterSecureStorage());
    getIt.registerSingleton<AppPreferences>(preferences);
  });
  tearDown(() => getIt.unregister<AppPreferences>());

  Future<_Orders> show(WidgetTester tester, Widget screen, OrdersState state) async {
    tester.view.physicalSize = const Size(360, 1600);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    final orders = _Orders();
    final products = _Products();
    whenListen(orders, const Stream<OrdersState>.empty(), initialState: state);
    whenListen(products, const Stream<ProductsState>.empty(),
        initialState: const ProductsLoadSuccess(products: []));
    await tester.pumpWidget(MultiBlocProvider(
      providers: [
        BlocProvider<OrdersBloc>.value(value: orders),
        BlocProvider<ProductsBloc>.value(value: products),
      ],
      child: MaterialApp(
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        locale: const Locale('en'),
        home: screen,
      ),
    ));
    await tester.pump();
    expect(tester.takeException(), isNull);
    return orders;
  }

  testWidgets('the register marks a cancelled sale', (tester) async {
    await show(tester, const DailySalesRegisterScreen(),
        OrdersLoadSuccess(orders: [
          Order(
            id: 'o2',
            orderNumber: '2',
            items: const [],
            subtotal: 30,
            total: 30,
            status: OrderStatus.cancelled,
            paymentStatus: PaymentStatus.paid,
            isSynced: true,
            createdAt: now,
            updatedAt: now,
          ),
        ]));
    expect(find.text('CANCELLED'), findsOneWidget);
    expect(find.text('SYNCED'), findsNothing);
  });

  for (final screen in const [VatReportScreen(), BusinessAnalyticsScreen()]) {
    for (final full in [true, false]) {
      testWidgets('${screen.runtimeType} says which days it covers (${full ? 'data' : 'empty'})', (tester) async {
        await preferences.setPhoneSaleDays(90);
        final state = OrdersLoadSuccess(orders: [if (full) sale]);
        final orders = await show(tester, screen, state);
        expect(find.textContaining('Last 90 days on this phone.'), findsOneWidget);
        expect(find.textContaining(_removed), findsNothing);
        final asked = verify(() => orders.add(captureAny(that: isA<OrdersLoaded>()))).captured.single as OrdersLoaded;
        expect((asked.startDate, asked.limit), (bangladeshDay(DateTime.now(), daysBack: 89), null));

        await preferences.setSalesRemovedBefore(bangladeshDay(now, daysBack: 30));
        await tester.pumpWidget(const SizedBox());
        await show(tester, screen, state);
        expect(find.textContaining(_removed), findsOneWidget);
      });
    }
  }

  testWidgets('a sale in the list shows its day, not only its time', (tester) async {
    await show(tester, const DailySalesRegisterScreen(), OrdersLoadSuccess(orders: [sale]));
    expect(find.textContaining(DateFormat('d MMM').format(sale.createdAt)), findsOneWidget);
  });

  testWidgets('the sales list reads a page, offers more, and sends older sales to the web', (tester) async {
    final orders = await show(tester, const DailySalesRegisterScreen(), OrdersLoadSuccess(orders: [sale]));
    verify(() => orders.add(const OrdersLoaded(limit: kSalesPage, withUnsent: true))).called(1);
    expect(find.text(_older), findsOneWidget);
    await tester.tap(find.text('Show more'));
    verify(() => orders.add(const OrdersMoreRequested())).called(1);
  });

  testWidgets('the sales list has no button at its end, and an empty one says where older sales are', (tester) async {
    await show(tester, const DailySalesRegisterScreen(), OrdersLoadSuccess(orders: [sale], hasReachedMax: true));
    expect(find.text('Show more'), findsNothing);
    await tester.pumpWidget(const SizedBox());
    await show(tester, const DailySalesRegisterScreen(), const OrdersLoadSuccess(orders: [], hasReachedMax: true));
    expect(find.textContaining(_older), findsOneWidget);
  });
}
