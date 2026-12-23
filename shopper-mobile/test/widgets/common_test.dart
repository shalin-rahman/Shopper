import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:shopper_mobile/core/theme_provider.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import 'package:shopper_mobile/widgets/index.dart';

Widget bangla(Widget child) => MaterialApp(
      localizationsDelegates: AppLocalizations.localizationsDelegates,
      supportedLocales: AppLocalizations.supportedLocales,
      locale: const Locale('bn'),
      home: Scaffold(body: SingleChildScrollView(child: child)),
    );

void main() {
  testWidgets('theme card is in Bangla', (tester) async {
    SharedPreferences.setMockInitialValues({});
    await tester.pumpWidget(ChangeNotifierProvider(
      create: (_) => ThemeProvider(),
      child: bangla(const ShopperThemeSwitcher()),
    ));
    await tester.pumpAndSettle();

    expect(find.text('থিম'), findsOneWidget);
    expect(find.text('হালকা'), findsOneWidget);
    expect(find.text('গাঢ়'), findsOneWidget);
    expect(find.text('সিস্টেম'), findsOneWidget);
    for (final english in ['Theme', 'Choose your preferred theme', 'Light', 'Dark', 'System']) {
      expect(find.text(english), findsNothing);
    }
  });

  testWidgets('out of stock is in Bangla', (tester) async {
    await tester.pumpWidget(bangla(
      const SizedBox(width: 300, child: ShopperProductCard(name: 'চাল', price: '৳60', isOutOfStock: true)),
    ));
    await tester.pumpAndSettle();

    expect(find.text('স্টকে নেই'), findsOneWidget);
    expect(find.text('Out of Stock'), findsNothing);
  });
}
