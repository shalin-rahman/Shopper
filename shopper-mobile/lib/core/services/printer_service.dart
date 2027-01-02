import 'package:blue_thermal_printer/blue_thermal_printer.dart';
import 'package:flutter/services.dart';

import '../receipt.dart';

const kBluetoothRefusedMessage = 'Bluetooth permission refused';
const kBluetoothOffMessage = 'Bluetooth is off';

/// Why a scan could not look for printers. [message] is one of the two above.
class PrinterScanException implements Exception {
  final String message;
  const PrinterScanException(this.message);
}

class PrinterService {
  final BlueThermalPrinter _printer = BlueThermalPrinter.instance;

  /// The paired printers. Throws [PrinterScanException] when the app may not look, or Bluetooth is off.
  Future<List<BluetoothDevice>> getDevices() async {
    try {
      final devices = await _printer.getBondedDevices();
      // With Bluetooth off the phone answers with an empty list.
      if (devices.isEmpty && await _printer.isOn == false) throw const PrinterScanException(kBluetoothOffMessage);
      return devices;
    } on PlatformException catch (e) {
      if (e.code == 'no_permissions') throw const PrinterScanException(kBluetoothRefusedMessage);
      return [];
    }
  }

  Future<bool> connect(BluetoothDevice device) async {
    try {
      final isConnected = await _printer.isConnected;
      if (isConnected == true) return true;
      
      await _printer.connect(device);
      return true;
    } catch (e) {
      return false;
    }
  }

  Future<void> disconnect() async {
    await _printer.disconnect();
  }

  Future<bool> _last = Future.value(true);

  /// False when it did not go out. Receipts asked for together print one after the other.
  Future<bool> printReceipt(List<ReceiptRow> rows, int paperMm) =>
      _last = _last.then((_) => _print(rows, paperMm));

  Future<bool> _print(List<ReceiptRow> rows, int paperMm) async {
    try {
      if (!await isConnected) return false;
      if (needsImage(rows)) {
        for (final image in await receiptImages(rows, paperMm)) {
          await _printer.printImageBytes(image);
        }
        // The plugin leaves the printer centred after an image.
        await _printer.writeBytes(Uint8List.fromList([0x1b, 0x61, 0x00]));
        await _printer.write('\n\n\n');
      } else {
        await _printer.write(receiptText(rows, paperMm));
      }
      await _printer.paperCut();
      return true;
    } catch (e) {
      return false;
    }
  }

  Future<bool> get isConnected async => (await _printer.isConnected) ?? false;
}
