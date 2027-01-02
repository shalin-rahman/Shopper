import 'package:flutter/services.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shopper_mobile/core/bloc/printer/printer_bloc.dart';
import 'package:shopper_mobile/core/localized_text.dart';
import 'package:shopper_mobile/core/services/printer_service.dart';
import 'package:shopper_mobile/data/sources/local/preferences/app_preferences.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';

import '../helpers/mocks.dart';

class _Preferences extends Mock implements AppPreferences {}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  const channel = MethodChannel('blue_thermal_printer/methods');
  final messenger = TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger;
  tearDown(() => messenger.setMockMethodCallHandler(channel, null));

  Future<PrinterState> scan({required bool on, bool refused = false, List<Map<String, Object>> paired = const []}) async {
    messenger.setMockMethodCallHandler(channel, (call) async {
      if (call.method == 'isOn') return on;
      if (call.method != 'getBondedDevices') return null;
      if (refused) throw PlatformException(code: 'no_permissions');
      return paired;
    });
    final bloc = PrinterBloc(PrinterService(), _Preferences(), MockProductRepository());
    final state = bloc.stream.firstWhere((s) => s is! PrinterScanning);
    bloc.add(PrinterScanRequested());
    final result = await state;
    await bloc.close();
    return result;
  }

  test('a scan without permission says so, in both languages', () async {
    final state = await scan(on: false, refused: true) as PrinterError;
    for (final language in ['en', 'bn']) {
      final l10n = lookupAppLocalizations(Locale(language));
      expect(errorText(l10n, state.message), l10n.bluetoothRefused);
    }
  });

  test('a scan with Bluetooth off says so, in both languages', () async {
    final state = await scan(on: false) as PrinterError;
    for (final language in ['en', 'bn']) {
      final l10n = lookupAppLocalizations(Locale(language));
      expect(errorText(l10n, state.message), l10n.bluetoothOff);
    }
  });

  test('a scan with Bluetooth on lists the paired printers, or none', () async {
    expect((await scan(on: true) as PrinterScanSuccess).devices, isEmpty);
    final found = await scan(on: true, paired: [
      {'name': 'POS-58', 'address': '00:11:22:33:44:55', 'type': 1, 'connected': false},
    ]) as PrinterScanSuccess;
    expect(found.devices.single.name, 'POS-58');
  });
}
