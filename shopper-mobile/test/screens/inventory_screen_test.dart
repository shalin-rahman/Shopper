import 'package:bloc_test/bloc_test.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shopper_mobile/core/bloc/products/products_bloc.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import 'package:shopper_mobile/screens/inventory_screen.dart';
import 'package:shopper_mobile/widgets/index.dart';

import '../helpers/demo_data.dart';

class MockProductsBloc extends MockBloc<ProductsEvent, ProductsState> implements ProductsBloc {}

void main() {
  for (final (role, buttons) in [('cashier', 0), ('accountant', 0), ('manager', 1), ('admin', 1)]) {
    testWidgets('$role sees $buttons adjust buttons', (tester) async {
      final products = MockProductsBloc();
      whenListen(products, const Stream<ProductsState>.empty(),
          initialState: ProductsLoadSuccess(products: [DemoData.sampleProduct1]));
      await tester.pumpWidget(BlocProvider<ProductsBloc>.value(
        value: products,
        child: MaterialApp(
          localizationsDelegates: AppLocalizations.localizationsDelegates,
          supportedLocales: AppLocalizations.supportedLocales,
          home: InventoryScreen(loadRole: () async => role),
        ),
      ));
      await tester.pumpAndSettle();
      expect(find.byType(ShopperSecondaryButton), findsNWidgets(buttons));
      expect(find.text('SKU: ${DemoData.sampleProduct1.sku}'), findsOneWidget);
    });
  }
}
