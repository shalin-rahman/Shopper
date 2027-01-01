import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shopper_mobile/data/sources/local/database/app_database.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import 'package:shopper_mobile/screens/home_screen.dart';

import '../helpers/test_database.dart';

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
        loadRole: () async => 'manager',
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

  testWidgets('stock adjustment is hidden from a cashier and an accountant', (tester) async {
    for (final role in ['cashier', 'accountant', null]) {
      await tester.pumpWidget(MaterialApp(
        key: ValueKey(role),
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: HomeScreen(
          loadStats: () async => const HomeStats(salesTotal: 0, salesCount: 0, unsyncedSales: 0, lowStock: 0),
          loadShopCode: () async => 'demo',
          loadRole: () async => role,
        ),
      ));
      await tester.pumpAndSettle();
      expect(find.text('Stock adjustment'), findsNothing, reason: '$role');
      expect(find.byIcon(Icons.qr_code_scanner), findsOneWidget);
    }
  });

  testWidgets('the notice asks for a manager only while stock changes are refused', (tester) async {
    final database = createTestDatabase();
    addTearDown(database.close);
    await tester.pumpWidget(MaterialApp(
      localizationsDelegates: AppLocalizations.localizationsDelegates,
      supportedLocales: AppLocalizations.supportedLocales,
      home: Scaffold(body: RefusedAdjustmentsNotice(database: database)),
    ));
    expect(find.byType(Text), findsNothing);

    database.refusedAdjustments.value = {'a', 'b'};
    await tester.pump();
    expect(find.textContaining('waiting on this phone: 2. A manager must sign in'), findsOneWidget);
  });

  testWidgets('a stock change the server did not accept is told of', (tester) async {
    final database = createTestDatabase();
    addTearDown(database.close);
    await tester.pumpWidget(MaterialApp(
      localizationsDelegates: AppLocalizations.localizationsDelegates,
      supportedLocales: AppLocalizations.supportedLocales,
      home: Scaffold(body: RefusedAdjustmentsNotice(database: database)),
    ));
    database.rejectedAdjustments.value = {'a'};
    await tester.pump();
    expect(find.textContaining('did not accept these stock changes: 1'), findsOneWidget);
  });

  testWidgets('pull to refresh downloads, then counts again', (tester) async {
    var downloads = 0;
    await tester.pumpWidget(MaterialApp(
      localizationsDelegates: AppLocalizations.localizationsDelegates,
      supportedLocales: AppLocalizations.supportedLocales,
      home: HomeScreen(
        loadStats: () async =>
            HomeStats(salesTotal: downloads == 0 ? 100 : 40, salesCount: 1, unsyncedSales: 0, lowStock: 0),
        loadShopCode: () async => 'demo',
        loadRole: () async => 'manager',
        download: () async {
          downloads++;
          return true;
        },
      ),
    ));
    await tester.pumpAndSettle();

    await tester.fling(find.text('demo'), const Offset(0, 400), 1000);
    await tester.pumpAndSettle();

    expect(downloads, 1);
    expect(find.text('৳40.00'), findsOneWidget);
  });

  testWidgets('the numbers are counted again when the data changes', (tester) async {
    final changes = StreamController<void>();
    addTearDown(changes.close);
    var low = 0;
    await tester.pumpWidget(MaterialApp(
      localizationsDelegates: AppLocalizations.localizationsDelegates,
      supportedLocales: AppLocalizations.supportedLocales,
      home: HomeScreen(
        changes: changes.stream,
        loadStats: () async => HomeStats(salesTotal: 0, salesCount: 0, unsyncedSales: 0, lowStock: low),
        loadShopCode: () async => 'demo',
        loadRole: () async => 'manager',
      ),
    ));
    await tester.pumpAndSettle();

    low = 7;
    changes.add(null);
    await tester.pumpAndSettle();
    expect(find.text('7'), findsOneWidget);
  });

  testWidgets('today is counted again at midnight and on coming back to the app', (tester) async {
    var loads = 0;
    await tester.pumpWidget(MaterialApp(
      localizationsDelegates: AppLocalizations.localizationsDelegates,
      supportedLocales: AppLocalizations.supportedLocales,
      home: HomeScreen(
        loadStats: () async {
          loads++;
          return const HomeStats(salesTotal: 0, salesCount: 0, unsyncedSales: 0, lowStock: 0);
        },
        loadShopCode: () async => 'demo',
        loadRole: () async => 'cashier',
      ),
    ));
    await tester.pumpAndSettle();
    expect(loads, 1);

    // The clock of the test moves the timer but not DateTime.now(), so it may fire more than once.
    await tester.pump(const Duration(hours: 25));
    expect(loads, greaterThan(1));
    final counted = loads;

    tester.binding.handleAppLifecycleStateChanged(AppLifecycleState.resumed);
    await tester.pumpAndSettle();
    expect(loads, counted + 1);
  });

  testWidgets('New sale starts a sale', (tester) async {
    var started = 0;
    await tester.pumpWidget(MaterialApp(
      localizationsDelegates: AppLocalizations.localizationsDelegates,
      supportedLocales: AppLocalizations.supportedLocales,
      home: HomeScreen(
        loadStats: () async => const HomeStats(salesTotal: 0, salesCount: 0, unsyncedSales: 0, lowStock: 0),
        loadShopCode: () async => 'demo',
        loadRole: () async => 'cashier',
        onNewSale: () => started++,
      ),
    ));
    await tester.pumpAndSettle();
    await tester.ensureVisible(find.text('New sale'));
    await tester.tap(find.text('New sale'));
    expect(started, 1);
  });
}
