import 'package:bloc_test/bloc_test.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shopper_mobile/core/bloc/auth/auth_bloc.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import 'package:shopper_mobile/screens/login_screen.dart';

class _Auth extends MockBloc<AuthEvent, AuthState> implements AuthBloc {}

void main() {
  setUpAll(() => registerFallbackValue(const LoginRequested(tenant: '', username: '', password: '')));

  testWidgets('Enter goes to the next field and signs in from the last; the password can be shown', (tester) async {
    final auth = _Auth();
    when(() => auth.state).thenReturn(AuthInitial());
    await tester.pumpWidget(BlocProvider<AuthBloc>.value(
      value: auth,
      child: const MaterialApp(
        localizationsDelegates: AppLocalizations.localizationsDelegates,
        supportedLocales: AppLocalizations.supportedLocales,
        home: LoginScreen(),
      ),
    ));
    final fields = find.byType(EditableText);
    EditableText at(int i) => tester.widget<EditableText>(fields.at(i));

    for (final (i, text) in [(0, 'demo'), (1, 'boss'), (2, 'secret')]) {
      if (i == 0) {
        await tester.enterText(fields.at(0), text);
      } else {
        expect(at(i).focusNode.hasFocus, isTrue, reason: 'field $i');
        tester.testTextInput.enterText(text);
      }
      if (i < 2) {
        await tester.testTextInput.receiveAction(TextInputAction.next);
        await tester.pump();
      }
    }

    expect(at(2).obscureText, isTrue);
    await tester.tap(find.byTooltip('Show password'));
    await tester.pump();
    expect(at(2).obscureText, isFalse);

    await tester.showKeyboard(fields.at(2));
    await tester.testTextInput.receiveAction(TextInputAction.done);
    await tester.pump();
    final sent = verify(() => auth.add(captureAny())).captured.single as LoginRequested;
    expect((sent.tenant, sent.username, sent.password), ('demo', 'boss', 'secret'));
  });
}
