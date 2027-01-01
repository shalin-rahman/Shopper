import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shopper_mobile/domain/entities/product.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import 'package:shopper_mobile/widgets/quantity_pad.dart';

Product _goods(String unit) => Product(
      id: 'p', nameEn: 'Lentils', price: 100, taxRate: 0, isTaxable: false, stockQuantity: 9, isActive: true,
      unit: unit, allowDecimal: true, createdAt: DateTime(2026), updatedAt: DateTime(2026),
    );

void main() {
  Future<List<double?>> open(WidgetTester tester, String unit, {double? initial}) async {
    final answers = <double?>[];
    await tester.pumpWidget(MaterialApp(
      key: ValueKey('$unit $initial'),
      localizationsDelegates: AppLocalizations.localizationsDelegates,
      supportedLocales: AppLocalizations.supportedLocales,
      home: Builder(
        builder: (context) => TextButton(
          onPressed: () async => answers.add(await askQuantity(context, _goods(unit), initial: initial)),
          child: const Text('open'),
        ),
      ),
    ));
    await tester.tap(find.text('open'));
    await tester.pumpAndSettle();
    return answers;
  }

  TextEditingController field(WidgetTester tester) =>
      tester.widget<TextField>(find.byKey(const Key('quantity-pad'))).controller!;

  testWidgets('a barcode scanned into the pad is not taken as a quantity', (tester) async {
    final answers = await open(tester, 'kg');
    await tester.enterText(find.byKey(const Key('quantity-pad')), '8901234567890');
    await tester.pump();
    await tester.tap(find.text('Confirm'));
    await tester.pumpAndSettle();
    expect(answers, isEmpty);
  });

  testWidgets('an existing quantity is selected', (tester) async {
    await open(tester, 'kg', initial: 1.25);
    expect(field(tester).selection, const TextSelection(baseOffset: 0, extentOffset: 4));
  });

  testWidgets('weights have quick buttons, in the unit of the product and for quantity only', (tester) async {
    final answers = await open(tester, 'kg');
    await tester.tap(find.text('250 g'));
    await tester.pump();
    expect(field(tester).text, '0.25');
    await tester.tap(find.text('Taka'));
    await tester.pumpAndSettle();
    expect(find.text('250 g'), findsNothing);
    await tester.tap(find.text('Cancel'));
    await tester.pumpAndSettle();
    expect(answers, [null]);

    final grams = await open(tester, 'gm');
    await tester.tap(find.text('1 kg'));
    await tester.pump();
    await tester.tap(find.text('Confirm'));
    await tester.pumpAndSettle();
    expect(grams, [1000]);

    await open(tester, 'litre');
    expect(find.text('250 g'), findsNothing);
  });
}
