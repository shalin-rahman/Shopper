import 'package:dartz/dartz.dart';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shopper_mobile/core/di/injection.dart';
import 'package:shopper_mobile/core/error/failures.dart';
import 'package:shopper_mobile/data/sources/local/database/app_database.dart';
import 'package:shopper_mobile/data/sources/local/preferences/app_preferences.dart';
import 'package:shopper_mobile/data/sources/remote/api_client.dart';
import 'package:shopper_mobile/domain/entities/auth_token.dart';
import 'package:shopper_mobile/domain/repositories/order_repository.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import 'package:shopper_mobile/screens/shift_screen.dart';

import '../helpers/mocks.dart';
import '../helpers/test_database.dart';

class _SignedIn extends Mock implements AppPreferences {}

class _Orders extends Mock implements OrderRepository {}

void main() {
  testWidgets('a shift opens and closes offline, in Bangla on a small phone', (tester) async {
    tester.view.physicalSize = const Size(360, 640);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    final database = createTestDatabase();
    final api = MockApiClient();
    final preferences = _SignedIn();
    final orders = _Orders();
    when(preferences.getAuthToken).thenAnswer((_) async => const AuthToken(accessToken: 'a.eyJ1aWQiOiJzMSJ9.c'));
    when(api.currentShift).thenAnswer((_) async => const Left(NetworkFailure('no connection')));
    when(() => orders.syncOrders(automatic: true))
        .thenAnswer((_) async => const Left(NetworkFailure('no connection')));
    getIt
      ..registerSingleton<AppDatabase>(database)
      ..registerSingleton<ApiClient>(api)
      ..registerSingleton<AppPreferences>(preferences)
      ..registerSingleton<OrderRepository>(orders);
    addTearDown(getIt.reset);

    await tester.pumpWidget(const MaterialApp(
      locale: Locale('bn'),
      localizationsDelegates: AppLocalizations.localizationsDelegates,
      supportedLocales: AppLocalizations.supportedLocales,
      home: ShiftScreen(),
    ));
    await tester.pumpAndSettle();
    final l10n = AppLocalizations.of(tester.element(find.byType(ShiftScreen)))!;

    await tester.enterText(find.byType(TextField), '৫০০');
    await tester.tap(find.text(l10n.shiftOpen));
    await tester.pumpAndSettle();
    expect((await database.openShiftOf('s1'))!.openingCash, 500);

    await tester.enterText(find.byType(TextField).first, '450');
    await tester.tap(find.text(l10n.shiftClose));
    await tester.pumpAndSettle();
    expect((await database.lastClosedShift('s1'))!.countedCash, 450);
    expect(find.text(l10n.shiftWaiting), findsOneWidget);
    expect(tester.takeException(), isNull);

    await tester.pumpWidget(const SizedBox());
    await database.close();
  });
}
