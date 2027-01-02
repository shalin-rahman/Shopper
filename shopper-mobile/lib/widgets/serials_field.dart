import 'package:flutter/material.dart';
import 'package:mobile_scanner/mobile_scanner.dart' show BarcodeCapture;
import 'package:shopper_mobile/l10n/app_localizations.dart';

import '../core/serials.dart';
import 'scan_camera.dart';

/// The serial numbers of one sale line: typed, from a hand scanner (its Enter starts the next line),
/// or read with the camera.
class SerialsField extends StatelessWidget {
  const SerialsField({super.key, required this.name, required this.pieces, required this.controller});

  final String name;
  final int pieces;
  final TextEditingController controller;

  Future<void> _scan(BuildContext context) async {
    final code = await showDialog<String>(context: context, builder: (_) => const _CameraDialog());
    if (code == null) return;
    controller.text = {...readSerials(controller.text), ...readSerials(code)}.join('\n');
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return ValueListenableBuilder(
      valueListenable: controller,
      builder: (context, value, _) {
        final count = readSerials(value.text).length;
        return TextField(
          controller: controller,
          minLines: 1,
          maxLines: 5,
          keyboardType: TextInputType.multiline,
          textCapitalization: TextCapitalization.characters,
          autocorrect: false,
          enableSuggestions: false,
          decoration: InputDecoration(
            labelText: name,
            helperText: l10n.serialsCount(count, pieces),
            errorText: count > pieces ? l10n.serialsTooMany(name) : null,
            errorMaxLines: 3,
            suffixIcon: IconButton(
              icon: const Icon(Icons.qr_code_scanner),
              tooltip: l10n.serialsScan,
              onPressed: () => _scan(context),
            ),
          ),
        );
      },
    );
  }
}

class _CameraDialog extends StatefulWidget {
  const _CameraDialog();

  @override
  State<_CameraDialog> createState() => _CameraDialogState();
}

class _CameraDialogState extends State<_CameraDialog> {
  // The camera can report the same code twice before the dialog is gone.
  bool _done = false;

  void _onDetect(BarcodeCapture capture) {
    final code = capture.barcodes.isEmpty ? null : capture.barcodes.first.rawValue;
    if (_done || code == null || code.trim().isEmpty) return;
    _done = true;
    Navigator.of(context).pop(code);
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return AlertDialog(
      title: Text(l10n.serialsScan),
      content: SizedBox(width: 320, height: 240, child: ScanCamera(onDetect: _onDetect)),
      actions: [TextButton(onPressed: () => Navigator.of(context).pop(), child: Text(l10n.cancel))],
    );
  }
}
