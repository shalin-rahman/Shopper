import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import 'package:shopper_mobile/widgets/scan_camera.dart';

void main() {
  testWidgets('says what to do when the phone refuses the camera', (tester) async {
    const methods = MethodChannel('dev.steenbakker.mobile_scanner/scanner/method');
    const events = MethodChannel('dev.steenbakker.mobile_scanner/scanner/event');
    final messenger = tester.binding.defaultBinaryMessenger;
    // State 2 is "denied".
    messenger.setMockMethodCallHandler(methods, (call) async => call.method == 'state' ? 2 : null);
    messenger.setMockMethodCallHandler(events, (_) async => null);
    addTearDown(() {
      messenger.setMockMethodCallHandler(methods, null);
      messenger.setMockMethodCallHandler(events, null);
    });

    await tester.pumpWidget(MaterialApp(
      locale: const Locale('bn'),
      localizationsDelegates: AppLocalizations.localizationsDelegates,
      supportedLocales: AppLocalizations.supportedLocales,
      home: Scaffold(body: SizedBox(width: 232, height: 240, child: ScanCamera(onDetect: (_) {}))),
    ));
    await tester.pumpAndSettle();

    final l10n = AppLocalizations.of(tester.element(find.byType(ScanCamera)))!;
    expect(find.text(l10n.cameraRefused), findsOneWidget);
  });
}
