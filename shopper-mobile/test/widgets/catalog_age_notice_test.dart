import 'package:bloc_test/bloc_test.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:shopper_mobile/core/bloc/products/products_bloc.dart';
import 'package:shopper_mobile/data/sources/local/preferences/app_preferences.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import 'package:shopper_mobile/widgets/catalog_age_notice.dart';

class _Products extends MockBloc<ProductsEvent, ProductsState> implements ProductsBloc {
  @override
  String get query => 'tea';
}

void main() {
  // 3:05 in the afternoon in Bangladesh.
  final now = DateTime.utc(2026, 12, 29, 9, 5);
  late AppPreferences preferences;
  late _Products bloc;

  setUpAll(() => registerFallbackValue(const ProductsLoaded()));

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    FlutterSecureStorage.setMockInitialValues({});
    preferences = AppPreferences(await SharedPreferences.getInstance(), const FlutterSecureStorage());
    bloc = _Products();
  });

  Future<void> pump(
    WidgetTester tester, {
    String language = 'en',
    ProductsState state = const ProductsLoadSuccess(products: []),
  }) async {
    tester.view.physicalSize = const Size(360, 700);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    whenListen(bloc, const Stream<ProductsState>.empty(), initialState: state);
    await tester.pumpWidget(BlocProvider<ProductsBloc>.value(
      value: bloc,
      child: MaterialApp(
        locale: Locale(language),
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: Scaffold(body: CatalogAgeNotice(preferences: preferences, clock: () => now)),
      ),
    ));
    await tester.pump();
    await tester.pump();
    expect(tester.takeException(), isNull);
  }

  testWidgets('fresh prices say nothing', (tester) async {
    await preferences.setCatalogTime(now.subtract(const Duration(minutes: 59)));
    await pump(tester);
    expect(find.byType(Text), findsNothing);
  });

  testWidgets('after 2 hours a quiet line gives the time in Bangladesh', (tester) async {
    await preferences.setCatalogTime(now.subtract(const Duration(hours: 2)));
    await pump(tester);
    expect(find.text('Prices from 29 Dec, 1:05 PM'), findsOneWidget);
    expect(find.byType(TextButton), findsNothing);
  });

  testWidgets('after 2 days it warns, and the button asks the server and keeps the search', (tester) async {
    await preferences.setCatalogTime(now.subtract(const Duration(days: 2)));
    await pump(tester);
    expect(find.textContaining('27 Dec, 3:05 PM'), findsOneWidget);
    await tester.tap(find.byType(TextButton));
    verify(() => bloc.add(const ProductsRefreshed(query: 'tea'))).called(1);
  });

  testWidgets('it warns when the prices never came', (tester) async {
    await pump(tester);
    expect(find.text('Prices were never downloaded to this phone.'), findsOneWidget);
    expect(find.byType(TextButton), findsOneWidget);
  });

  testWidgets('the times of the shop decide', (tester) async {
    await preferences.setCatalogHours(3, 5);
    await preferences.setCatalogTime(now.subtract(const Duration(hours: 2)));
    await pump(tester);
    expect(find.byType(Text), findsNothing);
    await preferences.setCatalogTime(now.subtract(const Duration(hours: 6)));
    await tester.pumpWidget(const SizedBox());
    await pump(tester);
    expect(find.byType(TextButton), findsOneWidget);
  });

  testWidgets('it shows the progress and a failure', (tester) async {
    await preferences.setCatalogTime(now);
    await pump(tester, state: const ProductsLoadSuccess(products: [], refreshing: true));
    expect(find.byType(LinearProgressIndicator), findsOneWidget);
    expect(find.byType(TextButton), findsNothing);
    await tester.pumpWidget(const SizedBox());
    await pump(tester, state: const ProductsLoadSuccess(products: [], refreshFailed: true));
    expect(find.textContaining('Could not get new prices'), findsOneWidget);
    expect(find.byType(LinearProgressIndicator), findsNothing);
  });

  testWidgets('Bangla digits, and it fits at 360 px', (tester) async {
    await preferences.setCatalogTime(now.subtract(const Duration(days: 2)));
    await pump(tester, language: 'bn', state: const ProductsLoadSuccess(products: [], refreshFailed: true));
    final text = tester.widgetList<Text>(find.byType(Text)).map((t) => t.data ?? '').join(' ');
    expect(text, contains('২৭'));
    expect(text, contains('৩:০৫'));
    expect(text, isNot(matches(RegExp('[0-9]'))));
  });
}
