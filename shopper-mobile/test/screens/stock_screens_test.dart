import 'package:bloc_test/bloc_test.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shopper_mobile/core/bloc/products/products_bloc.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import 'package:shopper_mobile/screens/inventory_screen.dart';
import 'package:shopper_mobile/screens/inventory_summary_screen.dart';
import 'package:shopper_mobile/widgets/index.dart';

import 'package:shopper_mobile/domain/entities/product.dart';

import '../helpers/demo_data.dart';

Product product(String id, {required double stock, required double reorderAt}) => Product(
      id: id,
      nameEn: id,
      price: 1,
      stockQuantity: stock,
      minStockLevel: reorderAt,
      isActive: true,
      isTaxable: true,
      createdAt: DateTime(2026),
      updatedAt: DateTime(2026),
    );

class MockProductsBloc extends MockBloc<ProductsEvent, ProductsState> implements ProductsBloc {}

Future<void> pump(WidgetTester tester, ProductsBloc bloc, Widget home) async {
  await tester.pumpWidget(BlocProvider<ProductsBloc>.value(
    value: bloc,
    child: MaterialApp(
      localizationsDelegates: AppLocalizations.localizationsDelegates,
      supportedLocales: AppLocalizations.supportedLocales,
      home: home,
    ),
  ));
  await tester.pumpAndSettle();
}

MockProductsBloc showing(ProductsState state) {
  final bloc = MockProductsBloc();
  whenListen(bloc, const Stream<ProductsState>.empty(), initialState: state);
  return bloc;
}

void main() {
  testWidgets('totals cover every saved product, not the last search', (tester) async {
    final bloc = ProductsBlocWithSaved(DemoData.sampleProducts);
    whenListen(bloc, const Stream<ProductsState>.empty(),
        initialState: ProductsLoadSuccess(products: [DemoData.sampleProduct1]));
    // Tall enough for the list below the tiles to be built.
    tester.view.physicalSize = const Size(800, 2400);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    await pump(tester, bloc, const InventorySummaryScreen());
    expect(find.text('Sample Shirt'), findsOneWidget);
    // No cost is synced to the till, so no value "at cost" is claimed.
    expect(find.text('Stock value at cost'), findsNothing);
  });

  testWidgets('totals stay while a product search loads or fails', (tester) async {
    for (final state in <ProductsState>[ProductsLoading(), const ProductsError('x')]) {
      final bloc = ProductsBlocWithSaved(DemoData.sampleProducts);
      whenListen(bloc, const Stream<ProductsState>.empty(), initialState: state);
      tester.view.physicalSize = const Size(800, 2400);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.reset);
      await tester.pumpWidget(const SizedBox());
      await tester.pumpWidget(BlocProvider<ProductsBloc>.value(
        value: bloc,
        child: const MaterialApp(
          localizationsDelegates: AppLocalizations.localizationsDelegates,
          supportedLocales: AppLocalizations.supportedLocales,
          home: InventorySummaryScreen(),
        ),
      ));
      await tester.pump();
      await tester.pump();
      expect(find.text('Sample Shirt'), findsOneWidget, reason: '$state');
    }
  });

  testWidgets('stock is red at the reorder level, not at a fixed five', (tester) async {
    final products = [
      product('p1', stock: 10, reorderAt: 20),
      product('p2', stock: 3, reorderAt: 2),
    ];
    await pump(tester, showing(ProductsLoadSuccess(products: products)),
        InventoryScreen(loadRole: () async => 'manager'));
    Color? colour(String text) => tester.widget<Text>(find.text(text)).style?.color;
    expect(colour('Stock: 10'), Colors.red);
    expect(colour('Stock: 3'), Colors.green);
  });

  testWidgets('clearing the search box searches again', (tester) async {
    final controller = TextEditingController(text: 'abc');
    final typed = <String>[];
    await tester.pumpWidget(MaterialApp(
      home: Scaffold(body: ShopperSearchBar(controller: controller, onChanged: typed.add)),
    ));
    await tester.tap(find.byIcon(Icons.clear));
    expect(typed, ['']);
  });

  testWidgets('the clear button of the search box comes and goes with the text', (tester) async {
    final controller = TextEditingController();
    await tester.pumpWidget(MaterialApp(home: Scaffold(body: ShopperSearchBar(controller: controller))));
    expect(find.byIcon(Icons.clear), findsNothing);
    await tester.enterText(find.byType(TextField), 'rice');
    await tester.pump();
    await tester.tap(find.byIcon(Icons.clear));
    await tester.pump();
    expect(controller.text, isEmpty);
    expect(find.byIcon(Icons.clear), findsNothing);
  });
}

class ProductsBlocWithSaved extends MockProductsBloc {
  ProductsBlocWithSaved(this.all);

  final List<Product> all;

  @override
  Future<List<Product>> Function()? get savedProducts => () async => all;
}
