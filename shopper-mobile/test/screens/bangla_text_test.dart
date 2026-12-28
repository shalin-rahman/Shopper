import 'package:bloc_test/bloc_test.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shopper_mobile/core/bloc/orders/orders_bloc.dart';
import 'package:shopper_mobile/core/bloc/products/products_bloc.dart';
import 'package:shopper_mobile/domain/entities/order.dart';
import 'package:shopper_mobile/domain/entities/product.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import 'package:shopper_mobile/screens/business_analytics_screen.dart';
import 'package:shopper_mobile/screens/inventory_summary_screen.dart';
import 'package:shopper_mobile/screens/vat_report_screen.dart';

class _Orders extends MockBloc<OrdersEvent, OrdersState> implements OrdersBloc {}

class _Products extends MockBloc<ProductsEvent, ProductsState> implements ProductsBloc {}

void main() {
  final now = DateTime.now();
  final product = Product(
    id: 'p1',
    nameEn: 'Soap',
    nameBn: 'সাবান',
    price: 100,
    stockQuantity: 2,
    isActive: true,
    isTaxable: true,
    createdAt: now,
    updatedAt: now,
  );
  final order = Order(
    id: 'o1',
    orderNumber: '1',
    items: const [
      OrderItem(id: 'i1', productId: 'p1', productName: 'Soap', quantity: 3, unitPrice: 100),
    ],
    subtotal: 300,
    total: 300,
    status: OrderStatus.completed,
    paymentStatus: PaymentStatus.paid,
    createdAt: now,
    updatedAt: now,
  );

  for (final full in [true, false]) {
    for (final screen in const [
      VatReportScreen(),
      BusinessAnalyticsScreen(),
      InventorySummaryScreen(),
    ]) {
      testWidgets('${screen.runtimeType} has no English at 360 px in Bangla (${full ? 'data' : 'empty'})',
          (tester) async {
        tester.view.physicalSize = const Size(360, 1600);
        tester.view.devicePixelRatio = 1;
        addTearDown(tester.view.reset);
        final orders = _Orders();
        final products = _Products();
        when(() => orders.state).thenReturn(OrdersLoadSuccess(orders: [if (full) order]));
        when(() => products.state).thenReturn(ProductsLoadSuccess(products: [if (full) product]));

        await tester.pumpWidget(MultiBlocProvider(
          providers: [
            BlocProvider<OrdersBloc>.value(value: orders),
            BlocProvider<ProductsBloc>.value(value: products),
          ],
          child: MaterialApp(
            localizationsDelegates: AppLocalizations.localizationsDelegates,
            supportedLocales: AppLocalizations.supportedLocales,
            locale: const Locale('bn'),
            home: screen,
          ),
        ));
        await tester.pump();

        final texts = tester.widgetList<Text>(find.byType(Text)).map((t) => t.data ?? '').toList();
        expect(texts.length, greaterThan(2));
        expect(texts.where(RegExp('[A-Za-z]{2,}').hasMatch), isEmpty);
        expect(tester.takeException(), isNull);
      });
    }
  }
}
