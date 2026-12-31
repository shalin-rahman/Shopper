import 'package:bloc_test/bloc_test.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shopper_mobile/core/bloc/cart/cart_bloc.dart';
import 'package:shopper_mobile/core/bloc/products/products_bloc.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import 'package:shopper_mobile/screens/products_screen.dart';

import 'package:shopper_mobile/domain/entities/product.dart';

import '../helpers/demo_data.dart';

class MockProductsBloc extends MockBloc<ProductsEvent, ProductsState> implements ProductsBloc {}
class MockCartBloc extends MockBloc<CartEvent, CartState> implements CartBloc {}

void main() {
  testWidgets('a card with a long name and maker fits at 360 px in Bangla', (tester) async {
    tester.view.physicalSize = const Size(360, 740);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    final products = MockProductsBloc();
    final cart = MockCartBloc();
    final product = Product(
      id: 'p9', nameEn: 'Kazi Farms Kitchen Spicy Chicken Nuggets 250 g',
      nameBn: 'কাজী ফার্মস কিচেন স্পাইসি চিকেন নাগেটস ২৫০ গ্রাম', price: 1234.5,
      manufacturer: "Bangladesh Milk Producers' Cooperative Union", stockQuantity: 0, isActive: true,
      isTaxable: false, createdAt: DateTime(2026), updatedAt: DateTime(2026),
    );
    whenListen(products, const Stream<ProductsState>.empty(),
        initialState: ProductsLoadSuccess(products: [product]));
    whenListen(cart, const Stream<CartState>.empty(), initialState: CartInitial());
    await tester.pumpWidget(MultiBlocProvider(
      providers: [
        BlocProvider<ProductsBloc>.value(value: products),
        BlocProvider<CartBloc>.value(value: cart),
      ],
      child: const MaterialApp(
        locale: Locale('bn'),
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: ProductsScreen(),
      ),
    ));
    await tester.pump();
    expect(find.text(product.manufacturer!), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('many products scroll, and only those in view are built', (tester) async {
    final products = MockProductsBloc();
    final cart = MockCartBloc();
    whenListen(products, const Stream<ProductsState>.empty(), initialState: ProductsLoadSuccess(products: [
      for (var i = 0; i < 2000; i++)
        Product(
          id: 'p$i', nameEn: 'Item $i', price: 10, stockQuantity: 5, isActive: true,
          isTaxable: false, createdAt: DateTime(2026), updatedAt: DateTime(2026),
        ),
    ]));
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
    expect(tester.widgetList(find.textContaining('Item ')).length, lessThan(60));
    expect(find.text('Item 40'), findsNothing);
    await tester.scrollUntilVisible(find.text('Item 40'), 300,
        scrollable: find.descendant(of: find.byType(GridView), matching: find.byType(Scrollable)));
    expect(find.text('Item 40'), findsOneWidget);
  });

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

  testWidgets('an add from search clears the search, and a scan button is beside it', (tester) async {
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
      child: MaterialApp(
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        routes: {'/scan': (_) => const Text('the scanner')},
        home: const ProductsScreen(),
      ),
    ));
    await tester.enterText(find.byType(TextField), 'ri');
    await tester.pump(const Duration(seconds: 1));
    await tester.tap(find.text(product.displayName));
    await tester.pumpAndSettle();
    expect(find.widgetWithText(TextField, 'ri'), findsNothing);
    verify(() => products.add(const ProductsSearched(''))).called(1);

    await tester.tap(find.byKey(const Key('products-scan')));
    await tester.pumpAndSettle();
    expect(find.text('the scanner'), findsOneWidget);
  });
}
