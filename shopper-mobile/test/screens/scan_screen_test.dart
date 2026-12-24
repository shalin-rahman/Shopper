import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shopper_mobile/domain/entities/product.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import 'package:shopper_mobile/screens/scan_screen.dart';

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
  test('matches the whole barcode or SKU, not part of it', () {
    expect(productForCode([_rice], 'stdric001'), _rice);
    expect(productForCode([_rice], ' STD-RIC-001 '), _rice);
    expect(productForCode([_rice], 'STDRIC'), isNull);
    expect(productForCode([_rice], ''), isNull);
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
