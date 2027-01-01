import 'package:bloc_test/bloc_test.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:shopper_mobile/core/bloc/auth/auth_bloc.dart';
import 'package:shopper_mobile/core/bloc/printer/printer_bloc.dart';
import 'package:shopper_mobile/core/bloc/settings/settings_bloc.dart';
import 'package:shopper_mobile/core/error/error_reporter.dart';
import 'package:shopper_mobile/core/theme_provider.dart';
import 'package:shopper_mobile/domain/entities/settings.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import 'package:shopper_mobile/screens/settings_screen.dart';

class _Auth extends MockBloc<AuthEvent, AuthState> implements AuthBloc {}

class _Printer extends MockBloc<PrinterEvent, PrinterState> implements PrinterBloc {}

class _Settings extends MockBloc<SettingsEvent, SettingsState> implements SettingsBloc {}

void main() {
  testWidgets('the paper width is chosen on the till, at 360 px in Bangla', (tester) async {
    tester.view.physicalSize = const Size(360, 1600);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    SharedPreferences.setMockInitialValues({});
    const saved = AppSettings(language: Language.bengali);
    final settings = _Settings();
    when(() => settings.state).thenReturn(const SettingsLoaded(saved));
    final auth = _Auth();
    when(() => auth.state).thenReturn(AuthAuthenticated());
    final printer = _Printer();
    when(() => printer.state).thenReturn(PrinterInitial());

    await tester.pumpWidget(MultiBlocProvider(
      providers: [
        ChangeNotifierProvider<ThemeProvider>(create: (_) => ThemeProvider()),
        BlocProvider<AuthBloc>.value(value: auth),
        BlocProvider<PrinterBloc>.value(value: printer),
        BlocProvider<SettingsBloc>.value(value: settings),
      ],
      child: const MaterialApp(
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        locale: Locale('bn'),
        home: SettingsScreen(),
      ),
    ));
    await tester.pump();

    expect(find.text(kAppVersion), findsOneWidget);
    expect(find.text('কাগজের মাপ', findRichText: true), findsOneWidget);
    await tester.tap(find.byKey(const Key('paper-width')));
    await tester.pumpAndSettle();
    await tester.tap(find.text('৮০ মিমি').last);
    await tester.pumpAndSettle();
    verify(() => settings.add(SettingsUpdated(saved.copyWith(paperWidthMm: 80)))).called(1);
    expect(tester.takeException(), isNull);
  });
}
