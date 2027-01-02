import 'dart:async';

import 'package:bloc_test/bloc_test.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shopper_mobile/core/bloc/cart/cart_bloc.dart';
import 'package:shopper_mobile/data/repositories/till_desk.dart';
import 'package:shopper_mobile/domain/entities/cart.dart';
import 'package:shopper_mobile/domain/entities/held_sale.dart';
import 'package:shopper_mobile/domain/entities/product.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import 'package:shopper_mobile/screens/cart_screen.dart';

class _MockCartBloc extends MockBloc<CartEvent, CartState> implements CartBloc {}

class _Desk extends TillDesk {
  final List<String> deleted = [];

  @override
  Stream<List<HeldSale>> held() => Stream.value([
        HeldSale(id: 'h1', heldAt: DateTime.utc(2027, 1, 2, 6), total: 180, items: 2, note: 'নীল শার্ট', customerName: 'Karim'),
      ]);

  @override
  Future<void> deleteHeld(String id) async => deleted.add(id);
}

void main() {
  testWidgets('hold with a note, delete after a question, bring back and hear what changed, at 360 px in Bangla',
      (tester) async {
    tester.view.physicalSize = const Size(360, 800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    final now = DateTime(2026);
    final product = Product(
        id: 'p1', nameEn: 'Tea', price: 90, stockQuantity: 9, isActive: true, isTaxable: false, createdAt: now, updatedAt: now);
    final cart = Cart(
        id: 'c',
        items: [CartItem(id: 'i', product: product, quantity: 1, unitPrice: 90, vatRatePct: 0, addedAt: now)],
        createdAt: now,
        updatedAt: now);
    final bloc = _MockCartBloc();
    final states = StreamController<CartState>.broadcast();
    addTearDown(states.close);
    whenListen(bloc, states.stream, initialState: CartLoadSuccess(cart));
    final desk = _Desk();
    await tester.pumpWidget(BlocProvider<CartBloc>.value(
      value: bloc,
      child: MaterialApp(
        locale: const Locale('bn'),
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: CartScreen(desk: desk),
      ),
    ));
    await tester.pumpAndSettle();

    await tester.tap(find.text('বিক্রি স্থগিত রাখুন'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byKey(const Key('holdNote')), ' লাল ব্যাগ ');
    await tester.tap(find.text('স্থগিত রাখুন'));
    await tester.pumpAndSettle();
    verify(() => bloc.add(const CartHeld('লাল ব্যাগ'))).called(1);

    await tester.tap(find.textContaining('স্থগিত বিক্রি ('));
    await tester.pumpAndSettle();
    expect(find.textContaining('Karim · নীল শার্ট'), findsOneWidget);
    await tester.tap(find.byIcon(Icons.delete_outline).last);
    await tester.pumpAndSettle();
    expect(desk.deleted, isEmpty);
    await tester.tap(find.text('মুছুন'));
    await tester.pumpAndSettle();
    expect(desk.deleted, ['h1']);
    await tester.tap(find.text('৳180.00'));
    await tester.pumpAndSettle();
    verify(() => bloc.add(const HeldSaleRestored('h1'))).called(1);

    states.add(CartRestored(RestoredSale(
      cart: cart,
      priceChanges: const [PriceChange(nameEn: 'Tea', nameBn: 'চা', from: 90, to: 95)],
      missing: const [(nameEn: 'Soap', nameBn: null)],
      heldCurrent: true,
    )));
    await tester.pumpAndSettle();
    expect(find.textContaining('চা: দাম ছিল ৳90.00, এখন ৳95.00'), findsOneWidget);
    expect(find.textContaining('Soap এখন আর'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('kilos, pieces and boxes fit at 360 px in Bangla, and each is changed its own way', (tester) async {
    tester.view.physicalSize = const Size(360, 1400);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);

    final now = DateTime(2026);
    const box = ProductPack(id: 'k1', nameEn: 'box', nameBn: 'বক্স', factor: 24, sellPrice: 130, unit: 'pcs');
    Product product(String id, String name, {bool weighed = false, List<ProductPack> packs = const []}) => Product(
          id: id, nameEn: name, nameBn: 'অতিরিক্ত লম্বা নামের পণ্য $id', price: 89.5, stockQuantity: 9, isActive: true,
          isTaxable: false, unit: weighed ? 'kg' : 'pcs', allowDecimal: weighed, packs: packs,
          createdAt: now, updatedAt: now,
        );
    CartItem line(String id, Product p, double quantity, [ProductPack? pack]) =>
        CartItem(id: id, product: p, quantity: quantity, unitPrice: 89.5, pack: pack, vatRatePct: 0, addedAt: now);
    final bloc = _MockCartBloc();
    when(() => bloc.state).thenReturn(CartLoadSuccess(Cart(
      id: 'c',
      items: [
        line('kg', product('p1', 'Lentils', weighed: true), 0.333),
        line('box', product('p2', 'Soap', packs: const [box]), 48, box),
      ],
      createdAt: now,
      updatedAt: now,
    )));
    await tester.pumpWidget(BlocProvider<CartBloc>.value(
      value: bloc,
      child: const MaterialApp(
        locale: Locale('bn'),
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: CartScreen(),
      ),
    ));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
    expect(find.text('= ৳29.80'), findsOneWidget);
    expect(find.text('= ৳260.00'), findsOneWidget);
    expect(find.text('2'), findsOneWidget);
    expect(find.text('রাউন্ডিং'), findsNothing);

    await tester.tap(find.byIcon(Icons.add));
    await tester.tap(find.text('0.333 kg'));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
    await tester.enterText(find.byKey(const Key('quantity-pad')), '১.২৫৫');
    await tester.pump();
    await tester.tap(find.text('নিশ্চিত করুন'));
    await tester.pumpAndSettle();

    await tester.ensureVisible(find.text('বক্স (24 pcs)'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('বক্স (24 pcs)'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('pcs').last);
    await tester.pumpAndSettle();
    verify(() => bloc.add(const CartItemUpdated(cartItemId: 'box', quantity: 3))).called(1);
    verify(() => bloc.add(const CartItemUpdated(cartItemId: 'kg', quantity: 1.255))).called(1);
    verify(() => bloc.add(const CartItemPackChanged(cartItemId: 'box'))).called(1);
  });

  testWidgets('a tap on the count takes a typed whole number past 99', (tester) async {
    final now = DateTime(2026);
    final bloc = _MockCartBloc();
    when(() => bloc.state).thenReturn(CartLoadSuccess(Cart(
      id: 'c',
      items: [
        CartItem(
          id: 'soap',
          product: Product(
              id: 'p1', nameEn: 'Soap', price: 10, stockQuantity: 999, isActive: true, isTaxable: false,
              unit: 'pcs', createdAt: now, updatedAt: now),
          quantity: 99,
          unitPrice: 10,
          vatRatePct: 0,
          addedAt: now,
        ),
      ],
      createdAt: now,
      updatedAt: now,
    )));
    await tester.pumpWidget(BlocProvider<CartBloc>.value(
      value: bloc,
      child: const MaterialApp(
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: CartScreen(),
      ),
    ));
    await tester.pumpAndSettle();

    // 99 is no longer where the plus button stops.
    await tester.tap(find.byIcon(Icons.add));
    verify(() => bloc.add(const CartItemUpdated(cartItemId: 'soap', quantity: 100))).called(1);

    await tester.tap(find.text('99'));
    await tester.pumpAndSettle();
    await tester.enterText(find.byKey(const Key('quantity-pad')), '2.5');
    await tester.pump();
    await tester.tap(find.text('Confirm'));
    await tester.pumpAndSettle();
    expect(find.byKey(const Key('quantity-pad')), findsOneWidget); // a fraction is not taken
    await tester.enterText(find.byKey(const Key('quantity-pad')), '২৫০');
    await tester.pump();
    await tester.tap(find.text('Confirm'));
    await tester.pumpAndSettle();
    verify(() => bloc.add(const CartItemUpdated(cartItemId: 'soap', quantity: 250))).called(1);
  });

  testWidgets('the rounding of the bill is shown when there is some', (tester) async {
    tester.view.physicalSize = const Size(360, 1400);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    final now = DateTime(2026);
    final bloc = _MockCartBloc();
    when(() => bloc.state).thenReturn(CartLoadSuccess(Cart(
      id: 'c',
      items: [
        CartItem(
          id: 'i1',
          product: Product(
            id: 'p1', nameEn: 'Biscuit', price: 34.27, stockQuantity: 9, isActive: true, isTaxable: false,
            createdAt: now, updatedAt: now,
          ),
          quantity: 1,
          unitPrice: 34.27,
          addedAt: now,
        ),
      ],
      totalDecimals: 0,
      createdAt: now,
      updatedAt: now,
    )));
    await tester.pumpWidget(BlocProvider<CartBloc>.value(
      value: bloc,
      child: const MaterialApp(
        locale: Locale('bn'),
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: CartScreen(),
      ),
    ));
    await tester.pumpAndSettle();
    expect(find.text('রাউন্ডিং'), findsOneWidget);
    expect(find.text('-0.27'), findsOneWidget);
    expect(find.text('34.00'), findsOneWidget);
    expect(tester.takeException(), isNull);
  });

  testWidgets('a tap on the price takes a new one, but not 0', (tester) async {
    tester.view.physicalSize = const Size(360, 900);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    final now = DateTime(2026);
    final soap = Product(
      id: 'p', nameEn: 'Soap', nameBn: 'সাবান', price: 89.5, stockQuantity: 9, isActive: true, isTaxable: false,
      unit: 'pcs', createdAt: now, updatedAt: now,
    );
    final bloc = _MockCartBloc();
    when(() => bloc.state).thenReturn(CartLoadSuccess(Cart(
      id: 'c',
      items: [CartItem(id: 'soap', product: soap, quantity: 1, unitPrice: 89.5, vatRatePct: 0, addedAt: now)],
      createdAt: now,
      updatedAt: now,
    )));
    await tester.pumpWidget(BlocProvider<CartBloc>.value(
      value: bloc,
      child: const MaterialApp(
        locale: Locale('bn'),
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: CartScreen(),
      ),
    ));
    await tester.pumpAndSettle();
    await tester.tap(find.byKey(const Key('line-price')));
    await tester.pumpAndSettle();
    TextButton confirm() => tester.widget(find.widgetWithText(TextButton, 'নিশ্চিত করুন'));
    await tester.enterText(find.byKey(const Key('price-pad')), '0');
    await tester.pump();
    expect(confirm().onPressed, isNull);
    await tester.enterText(find.byKey(const Key('price-pad')), '৮৫.৫০');
    await tester.pump();
    expect(tester.takeException(), isNull);
    await tester.tap(find.text('নিশ্চিত করুন'));
    await tester.pumpAndSettle();
    verify(() => bloc.add(const CartItemUpdated(cartItemId: 'soap', price: 85.5))).called(1);
  });

  testWidgets('a failed change is said, and the cart stays', (tester) async {
    final now = DateTime(2026);
    final cart = CartLoadSuccess(Cart(
      id: 'c',
      items: [
        CartItem(
          id: 'soap',
          product: Product(
              id: 'p1', nameEn: 'Soap', price: 10, stockQuantity: 9, isActive: true, isTaxable: false,
              createdAt: now, updatedAt: now),
          quantity: 1,
          unitPrice: 10,
          addedAt: now,
        ),
      ],
      createdAt: now,
      updatedAt: now,
    ));
    final bloc = _MockCartBloc();
    whenListen(bloc, Stream<CartState>.fromIterable([const CartError('Not saved'), cart]), initialState: cart);
    await tester.pumpWidget(BlocProvider<CartBloc>.value(
      value: bloc,
      child: const MaterialApp(
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: CartScreen(),
      ),
    ));
    await tester.pumpAndSettle();
    expect(find.byType(SnackBar), findsOneWidget);
    expect(find.text('Soap'), findsOneWidget);
  });
}
