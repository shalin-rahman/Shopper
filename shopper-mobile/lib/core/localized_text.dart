import 'package:shopper_mobile/l10n/app_localizations.dart';

import '../domain/entities/product.dart';
import 'error/failures.dart';
import 'money.dart';
import 'services/printer_service.dart';

/// The product's name in the app's language.
String productName(AppLocalizations l10n, Product product) => nameOf(l10n, product.nameEn, product.nameBn);

String nameOf(AppLocalizations l10n, String english, String? bangla) =>
    l10n.localeName == 'bn' && (bangla?.trim() ?? '').isNotEmpty ? bangla!.trim() : english;

/// `box (24 pcs)`, in the app's language.
String packLabel(AppLocalizations l10n, ProductPack pack, String? unit) {
  final bangla = pack.nameBn?.trim() ?? '';
  final name = l10n.localeName == 'bn' && bangla.isNotEmpty ? bangla : pack.nameEn;
  return '$name (${formatQty(pack.factor)} ${unit ?? l10n.unitPiece})';
}

// "Failed to load cart: <exception>" and the like. The exception is no use to a shopkeeper.
final _internal = RegExp(r'^(Failed to |(Login|Logout|Checkout|Sync|Sync adjustments) failed: |Search failed )');

final _unsyncedShop = RegExp(r'^Shop (\S+) has sales or stock changes');

/// What to show for a failure message. The messages themselves stay English, since code compares them.
String errorText(AppLocalizations l10n, String message) {
  final known = switch (message) {
    kNoConnectionMessage => l10n.noInternet,
    'Session expired' || 'Authentication failed' || 'Not authenticated' => l10n.sessionExpired,
    'Quantity must be greater than 0' => l10n.errorQuantity,
    'Cannot create order with empty cart' ||
    'Cart is required' ||
    'Cart must contain at least one item' =>
      l10n.errorCartEmpty,
    'Customer phone must be a valid phone number' => l10n.errorPhone,
    'Product not found in local catalog' || 'Product not found locally' => l10n.errorProductMissing,
    'Offline punch failed' => l10n.errorSync,
    'Adjustment failed' => l10n.errorAdjustment,
    'Failed to connect to printer' => l10n.errorPrinterConnect,
    'Failed to print receipt' => l10n.errorPrint,
    kBluetoothRefusedMessage => l10n.bluetoothRefused,
    kBluetoothOffMessage => l10n.bluetoothOff,
    'Shop code is required' ||
    'Shop code may use only letters, digits and hyphens' =>
      l10n.errorShopCode,
    'Unknown or inactive tenant' || 'Tenant not found' => l10n.errorShopUnknown,
    'Held sale not found' => l10n.errorHeldGone,
    'Nothing in this held sale can be sold now' => l10n.errorHeldNothing,
    _ => null,
  };
  if (known != null) return known;
  final unsynced = _unsyncedShop.firstMatch(message);
  if (unsynced != null) return l10n.errorShopUnsynced(unsynced.group(1)!);
  if (message.startsWith('Network error: ')) return l10n.errorServer;
  if (message.contains('Insufficient stock')) return l10n.syncNoStock;
  if (_internal.hasMatch(message) || message == 'Unexpected response format') return l10n.errorGeneric;
  // A reason from the server that has no translation: keep it, so the shop can report it.
  return l10n.localeName == 'bn' ? '${l10n.errorGeneric} ($message)' : message;
}
