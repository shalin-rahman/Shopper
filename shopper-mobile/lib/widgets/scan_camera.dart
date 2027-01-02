import 'package:flutter/material.dart';
import 'package:mobile_scanner/mobile_scanner.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';

/// The camera that reads codes. When the phone refuses it, this says so instead of staying black.
class ScanCamera extends StatelessWidget {
  const ScanCamera({super.key, required this.onDetect});

  final void Function(BarcodeCapture) onDetect;

  @override
  Widget build(BuildContext context) {
    return MobileScanner(
      onDetect: onDetect,
      errorBuilder: (context, error, child) => ColoredBox(
        color: Theme.of(context).colorScheme.surfaceContainerHighest,
        child: Center(
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(16),
            child: Text(AppLocalizations.of(context)!.cameraRefused, textAlign: TextAlign.center),
          ),
        ),
      ),
    );
  }
}
