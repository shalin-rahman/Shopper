import 'package:bloc_test/bloc_test.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:shopper_mobile/core/bloc/auth/auth_bloc.dart';
import 'package:shopper_mobile/core/design_system.dart';
import 'package:shopper_mobile/core/theme_provider.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import 'package:shopper_mobile/screens/login_screen.dart';
import 'package:shopper_mobile/widgets/buttons.dart';

class _Auth extends MockBloc<AuthEvent, AuthState> implements AuthBloc {}

void main() {
  for (final scale in [1.0, 2.0]) {
    testWidgets('form fields are 12 apart and at least 48 high at 360 px in Bangla, text x$scale', (tester) async {
      SharedPreferences.setMockInitialValues({});
      tester.view.physicalSize = const Size(360, 1600);
      tester.view.devicePixelRatio = 1;
      addTearDown(tester.view.reset);
      final auth = _Auth();
      when(() => auth.state).thenReturn(AuthInitial());
      await tester.pumpWidget(BlocProvider<AuthBloc>.value(
        value: auth,
        child: MaterialApp(
          theme: ThemeProvider().themeData,
          localizationsDelegates: AppLocalizations.localizationsDelegates,
          supportedLocales: AppLocalizations.supportedLocales,
          locale: const Locale('bn'),
          builder: (context, child) => MediaQuery(
            data: MediaQuery.of(context).copyWith(textScaler: TextScaler.linear(scale)),
            child: child!,
          ),
          home: const LoginScreen(),
        ),
      ));
      await tester.pump();

      final fields = find.byType(ShopperInputField);
      expect(fields, findsNWidgets(3));
      for (var i = 0; i < 3; i++) {
        final box = find.descendant(of: fields.at(i), matching: find.byType(InputDecorator));
        expect(tester.getSize(box).height, greaterThanOrEqualTo(kMinTouchTarget));
        if (i > 0) {
          expect(tester.getTopLeft(fields.at(i)).dy - tester.getBottomLeft(fields.at(i - 1)).dy, kSpacing12);
        }
      }
      expect(tester.takeException(), isNull);
    });
  }
}
