import 'package:bloc_test/bloc_test.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shopper_mobile/core/bloc/cart/cart_bloc.dart';
import 'package:shopper_mobile/domain/entities/product.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import 'package:shopper_mobile/screens/scan_screen.dart';

class _MockCartBloc extends MockBloc<CartEvent, CartState> implements CartBloc {}

final _rice = Product(
  id: 'p1',
  sku: 'STD-RIC-001',
  barcode: 'STDRIC001',
  nameEn: 'Miniket rice',
  brand: 'Chashi',
  manufacturer: 'Square Food & Beverage',
  price: 72.5,
  isTaxable: false,
  stockQuantity: 4,
  isActive: true,
  createdAt: DateTime(2026),
  updatedAt: DateTime(2026),
);

void main() {
  setUpAll(() => registerFallbackValue(CartLoaded()));

  test('matches the whole barcode or SKU, not part of it', () {
    expect(productForCode([_rice], 'stdric001'), (product: _rice, pack: null));
    expect(productForCode([_rice], ' STD-RIC-001 '), (product: _rice, pack: null));
    expect(productForCode([_rice], 'STDRIC'), isNull);
    expect(productForCode([_rice], ''), isNull);
  });

  const box = ProductPack(id: 'k1', nameEn: 'box', nameBn: 'বক্স', factor: 24, sellPrice: 130, barcode: 'BOX24');
  final soap = Product(
    id: 'p2', nameEn: 'Soap', price: 6, isTaxable: false, stockQuantity: 48, isActive: true, unit: 'pcs',
    barcode: 'ONE', packs: const [box], createdAt: DateTime(2026), updatedAt: DateTime(2026),
  );
  final loose = Product(
    id: 'p3', nameEn: 'Lentils', price: 89.5, taxRate: 0, isTaxable: false, stockQuantity: 7.25, isActive: true,
    unit: 'kg', allowDecimal: true, barcode: 'DAL', createdAt: DateTime(2026), updatedAt: DateTime(2026),
  );

  Product shirt(String id, String size) => Product(
        id: id, nameEn: 'Shirt ($size)', price: 500, isTaxable: false, stockQuantity: 2, isActive: true,
        barcode: 'SHIRT-$size', size: size, color: 'Blue', variantGroup: 'g1',
        createdAt: DateTime(2026), updatedAt: DateTime(2026),
      );

  Future<List<ItemAddedToCart>> scanAndAdd(
    WidgetTester tester, Product product, String code, {Future<void> Function()? before, Future<void> Function()? after,
  }) async {
    final bloc = _MockCartBloc();
    when(() => bloc.state).thenReturn(CartInitial());
    await tester.pumpWidget(BlocProvider<CartBloc>.value(
      value: bloc,
      child: MaterialApp(
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: ScanScreen(
          camera: false,
          findProducts: (_) async => [product],
          findVariants: (_) async => [shirt('s', 'M'), shirt('l', 'L')],
        ),
      ),
    ));
    await tester.enterText(find.byType(TextField), code);
    await tester.testTextInput.receiveAction(TextInputAction.search);
    await tester.pumpAndSettle();
    await before?.call();
    await tester.tap(find.text('Add to sale'));
    await tester.pumpAndSettle();
    await after?.call();
    return verify(() => bloc.add(captureAny())).captured.cast<ItemAddedToCart>();
  }

  testWidgets('the card shows size and colour, and another variant can be chosen', (tester) async {
    expect(await scanAndAdd(tester, shirt('s', 'M'), 'SHIRT-M', before: () async {
      await tester.tap(find.widgetWithText(ChoiceChip, 'L, Blue'));
      await tester.pumpAndSettle();
      expect(find.text('Shirt (L)'), findsOneWidget);
    }), [const ItemAddedToCart(productId: 'l', quantity: 1)]);
  });

  testWidgets('the code on a box adds the box, and the piece can be chosen instead', (tester) async {
    expect(await scanAndAdd(tester, soap, 'BOX24', before: () async {
      expect(find.text('৳130.00'), findsOneWidget);
      expect(find.text('box (24 pcs)'), findsOneWidget);
    }), [const ItemAddedToCart(productId: 'p2', quantity: 1, packId: 'k1')]);

    expect(await scanAndAdd(tester, soap, 'BOX24', before: () async {
      await tester.tap(find.widgetWithText(ChoiceChip, 'pcs'));
      await tester.pumpAndSettle();
      expect(find.text('৳6.00'), findsOneWidget);
    }), [const ItemAddedToCart(productId: 'p2', quantity: 1)]);
  });

  testWidgets('weighed goods ask for a quantity, or for the money to spend', (tester) async {
    expect(await scanAndAdd(tester, loose, 'DAL', after: () async {
      await tester.tap(find.text('Taka'));
      await tester.pumpAndSettle();
      await tester.enterText(find.byKey(const Key('quantity-pad')), '৫০');
      await tester.pump();
      expect(find.text('0.559 kg = ৳50.03'), findsOneWidget);
      await tester.tap(find.text('Confirm'));
      await tester.pumpAndSettle();
    }), [const ItemAddedToCart(productId: 'p3', quantity: 0.559)]);
  });

  testWidgets('shows the product for a typed code, or says it is unknown', (tester) async {
    await tester.pumpWidget(MaterialApp(
      localizationsDelegates: AppLocalizations.localizationsDelegates,
      supportedLocales: AppLocalizations.supportedLocales,
      home: ScanScreen(camera: false, findProducts: (_) async => [_rice]),
    ));

    await tester.enterText(find.byType(TextField), 'STDRIC001');
    await tester.testTextInput.receiveAction(TextInputAction.search);
    await tester.pumpAndSettle();
    expect(find.text('Miniket rice'), findsOneWidget);
    expect(find.text('৳72.50'), findsOneWidget);
    expect(find.text('Chashi · Square Food & Beverage'), findsOneWidget);
    expect(find.text('Add to sale'), findsOneWidget);

    await tester.enterText(find.byType(TextField), 'NOPE');
    await tester.testTextInput.receiveAction(TextInputAction.search);
    await tester.pumpAndSettle();
    expect(find.text('Add to sale'), findsNothing);
    expect(find.textContaining('NOPE'), findsWidgets);
  });
}
