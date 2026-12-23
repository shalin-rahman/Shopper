import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shopper_mobile/data/sources/local/database/app_database.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import 'package:shopper_mobile/screens/home_screen.dart';

void main() {
  testWidgets('home shows local numbers and the shop code at 360 px in Bangla', (tester) async {
    tester.view.physicalSize = const Size(360, 800);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);

    await tester.pumpWidget(MaterialApp(
      localizationsDelegates: AppLocalizations.localizationsDelegates,
      supportedLocales: AppLocalizations.supportedLocales,
      locale: const Locale('bn'),
      home: HomeScreen(
        loadStats: () async =>
            const HomeStats(salesTotal: 1250.5, salesCount: 3, unsyncedSales: 2, lowStock: 4),
        loadShopCode: () async => 'demo',
      ),
    ));
    await tester.pumpAndSettle();

    expect(find.text('demo'), findsOneWidget);
    expect(find.text('৳1250.50'), findsOneWidget);
    expect(find.text('3'), findsOneWidget);
    expect(find.text('2'), findsOneWidget);
    expect(find.text('4'), findsOneWidget);
    expect(find.text('মজুদ সমন্বয়'), findsOneWidget);
    // The test font is wider than any Bangla font, so check that the label may wrap.
    expect(tester.widget<Text>(find.text('মজুদ সমন্বয়')).maxLines, 2);
    expect(find.text('PRO PLAN • ACTIVE'), findsNothing);
    expect(tester.takeException(), isNull);
  });
}
