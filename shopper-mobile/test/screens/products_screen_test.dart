import 'package:bloc_test/bloc_test.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shopper_mobile/core/bloc/cart/cart_bloc.dart';
import 'package:shopper_mobile/core/bloc/products/products_bloc.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import 'package:shopper_mobile/screens/products_screen.dart';

import '../helpers/demo_data.dart';

class MockProductsBloc extends MockBloc<ProductsEvent, ProductsState> implements ProductsBloc {}
class MockCartBloc extends MockBloc<CartEvent, CartState> implements CartBloc {}

void main() {
  testWidgets('added-to-cart bar closes by itself', (tester) async {
    final products = MockProductsBloc();
    final cart = MockCartBloc();
    final product = DemoData.sampleProduct1;
    whenListen(products, const Stream<ProductsState>.empty(),
        initialState: ProductsLoadSuccess(products: [product]));
    whenListen(cart, const Stream<CartState>.empty(), initialState: CartInitial());

    await tester.pumpWidget(MultiBlocProvider(
      providers: [
        BlocProvider<ProductsBloc>.value(value: products),
        BlocProvider<CartBloc>.value(value: cart),
      ],
      child: const MaterialApp(
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: ProductsScreen(),
      ),
    ));
    await tester.tap(find.text(product.displayName));
    await tester.pumpAndSettle();
    expect(find.byType(SnackBar), findsOneWidget);

    await tester.pump(const Duration(seconds: 3));
    await tester.pumpAndSettle();
    expect(find.byType(SnackBar), findsNothing);
  });
}
