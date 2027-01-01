import 'dart:async';

import 'package:bloc_test/bloc_test.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mobile_scanner/mobile_scanner.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shopper_mobile/core/bloc/cart/cart_bloc.dart';
import 'package:shopper_mobile/domain/entities/cart.dart';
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

  _MockCartBloc cartBloc({double? total}) {
    final bloc = _MockCartBloc();
    final now = DateTime(2026);
    when(() => bloc.state).thenReturn(total == null
        ? CartInitial()
        : CartLoadSuccess(Cart(
            id: 'c', createdAt: now, updatedAt: now,
            items: [CartItem(id: 'i', product: _rice, quantity: 1, unitPrice: total, addedAt: now)],
          )));
    return bloc;
  }

  Future<void> pumpScan(WidgetTester tester, CartBloc bloc, Product product) => tester.pumpWidget(
        BlocProvider<CartBloc>.value(
          value: bloc,
          child: MaterialApp(
            localizationsDelegates: AppLocalizations.localizationsDelegates,
            supportedLocales: AppLocalizations.supportedLocales,
            routes: {'/cart': (_) => const Text('the cart')},
            home: ScanScreen(
              camera: false,
              findProducts: (code) async => code == 'NOPE' ? <Product>[] : [product],
              findVariants: (_) async => [shirt('s', 'M'), shirt('l', 'L')],
            ),
          ),
        ),
      );

  Future<void> typeCode(WidgetTester tester, String code) async {
    await tester.enterText(find.byType(TextField), code);
    await tester.testTextInput.receiveAction(TextInputAction.search);
    await tester.pumpAndSettle();
  }

  List<ItemAddedToCart> added(_MockCartBloc bloc) =>
      verify(() => bloc.add(captureAny())).captured.cast<ItemAddedToCart>();

  testWidgets('a found product is added at once, and typed again is added again', (tester) async {
    final bloc = cartBloc();
    await pumpScan(tester, bloc, _rice);
    await typeCode(tester, 'STDRIC001');
    await typeCode(tester, 'STDRIC001');
    expect(added(bloc), List.filled(2, const ItemAddedToCart(productId: 'p1', quantity: 1)));
    expect(find.text('Add to sale'), findsNothing);
  });

  testWidgets('the code on a box adds the box', (tester) async {
    final bloc = cartBloc();
    await pumpScan(tester, bloc, soap);
    await typeCode(tester, 'BOX24');
    expect(added(bloc), [const ItemAddedToCart(productId: 'p2', quantity: 1, packId: 'k1')]);
  });

  testWidgets('a product with variants waits for a choice', (tester) async {
    final bloc = cartBloc();
    await pumpScan(tester, bloc, shirt('s', 'M'));
    await typeCode(tester, 'SHIRT-M');
    verifyNever(() => bloc.add(any()));
    await tester.tap(find.widgetWithText(ChoiceChip, 'L, Blue'));
    await tester.pumpAndSettle();
    expect(find.text('Shirt (L)'), findsOneWidget);
    await tester.tap(find.text('Add to sale'));
    await tester.pumpAndSettle();
    expect(added(bloc), [const ItemAddedToCart(productId: 'l', quantity: 1)]);
  });

  testWidgets('a code typed while the Add button is still adding is ignored', (tester) async {
    final bloc = cartBloc();
    final answers = StreamController<CartState>.broadcast();
    addTearDown(answers.close);
    whenListen(bloc, answers.stream, initialState: CartInitial());
    await pumpScan(tester, bloc, shirt('s', 'M'));
    await typeCode(tester, 'SHIRT-M');
    await tester.tap(find.text('Add to sale'));
    await tester.pump();
    await typeCode(tester, 'SHIRT-M');
    await tester.tap(find.text('Add to sale'));
    await tester.pump();
    expect(added(bloc), hasLength(1));
  });

  testWidgets('weighed goods open the pad, for a quantity or the money to spend', (tester) async {
    final bloc = cartBloc();
    await pumpScan(tester, bloc, loose);
    await typeCode(tester, 'DAL');
    await tester.tap(find.text('Taka'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byKey(const Key('quantity-pad')), '৫০');
    await tester.pump();
    expect(find.text('0.559 kg = ৳50.03'), findsOneWidget);
    await tester.tap(find.text('Confirm'));
    await tester.pumpAndSettle();
    expect(added(bloc), [const ItemAddedToCart(productId: 'p3', quantity: 0.559)]);
  });

  test('the camera takes a code again only after it was not seen for 2 seconds', () {
    final gate = CameraGate();
    final start = DateTime(2026);
    bool see(String code, int ms) => gate.allows(code, start.add(Duration(milliseconds: ms)));

    expect(see('A', 0), isTrue);
    expect(see('A', 1500), isFalse);
    expect(see('B', 1600), isTrue);
    expect(see('A', 3000), isFalse);
    expect(see('A', 5100), isTrue);
  });

  testWidgets('the camera adds nothing while another page is on top', (tester) async {
    final bloc = cartBloc(total: 130);
    await tester.pumpWidget(BlocProvider<CartBloc>.value(
      value: bloc,
      child: MaterialApp(
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        routes: {'/cart': (_) => const Text('the cart')},
        home: ScanScreen(findProducts: (_) async => [_rice]),
      ),
    ));
    await tester.pump();
    final detect = tester.widget<MobileScanner>(find.byType(MobileScanner)).onDetect;
    await tester.tap(find.byKey(const Key('scan-cart')));
    await tester.pumpAndSettle();
    detect(BarcodeCapture(barcodes: const [Barcode(rawValue: 'STDRIC001')]));
    await tester.pumpAndSettle();
    verifyNever(() => bloc.add(any()));
  });

  testWidgets('a scan while the quantity pad is open is ignored', (tester) async {
    final bloc = cartBloc();
    await pumpScan(tester, bloc, loose);
    final submit = tester.widget<TextField>(find.byType(TextField)).onSubmitted!;
    await typeCode(tester, 'DAL');
    submit('DAL');
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('quantity-pad')), findsOneWidget);
  });

  testWidgets('the code field is empty and focused after every lookup', (tester) async {
    await pumpScan(tester, cartBloc(), shirt('s', 'M'));
    for (final code in ['NOPE', 'SHIRT-M']) {
      await typeCode(tester, code);
      final field = tester.widget<EditableText>(find.byType(EditableText));
      expect(field.controller.text, isEmpty, reason: code);
      expect(field.focusNode.hasFocus, isTrue, reason: code);
    }
  });

  testWidgets('a refused add does not say added', (tester) async {
    final bloc = cartBloc();
    when(() => bloc.stream).thenAnswer((_) => Stream.value(const CartError('Not in the catalog')));
    await pumpScan(tester, bloc, _rice);
    await typeCode(tester, 'STDRIC001');
    expect(find.textContaining('Miniket rice added'), findsNothing);
  });

  testWidgets('a button with the cart total opens the cart', (tester) async {
    await pumpScan(tester, cartBloc(total: 130), _rice);
    expect(find.text('৳130.00'), findsOneWidget);
    await tester.tap(find.byKey(const Key('scan-cart')));
    await tester.pumpAndSettle();
    expect(find.text('the cart'), findsOneWidget);
  });

  testWidgets('shows the product for a typed code, or says it is unknown', (tester) async {
    await pumpScan(tester, cartBloc(), shirt('s', 'M'));
    await typeCode(tester, 'SHIRT-M');
    expect(find.text('Shirt (M)'), findsOneWidget);
    expect(find.text('৳500.00'), findsOneWidget);
    expect(find.text('Add to sale'), findsOneWidget);

    await typeCode(tester, 'NOPE');
    expect(find.text('Add to sale'), findsNothing);
    expect(find.textContaining('NOPE'), findsWidgets);
  });
}
