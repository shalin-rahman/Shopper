import 'package:flutter/foundation.dart';

class ApiConfig {
  // The server's address, given when the app is built. Only tests change it.
  static String urlTemplate = const String.fromEnvironment('SHOPPER_API_URL');

  // Called at the start, so an app built without an address stops there and not at the first sign-in.
  /// A release build sends sign-ins and sales only over https.
  static void requireAddress({bool release = kReleaseMode}) {
    if (release && urlTemplate.isNotEmpty && !urlTemplate.startsWith('https://')) {
      throw StateError('A release build needs an https:// API address');
    }
    if (urlTemplate.isEmpty) {
      throw StateError("Build with --dart-define=SHOPPER_API_URL='https://{tenant}.your-domain/api'");
    }
  }

  // One DNS label, so a shop code cannot change the host the request goes to.
  static final _tenantCode =
      RegExp(r'^[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?$', caseSensitive: false);

  static bool isValidTenantCode(String tenant) => _tenantCode.hasMatch(tenant);

  static String baseFor(String tenant) {
    if (!isValidTenantCode(tenant)) {
      throw ArgumentError.value(tenant, 'tenant', 'Invalid shop code');
    }
    return urlTemplate.replaceAll('{tenant}', tenant).replaceAll(RegExp(r'/+$'), '');
  }

  // Platform owner calls use the root domain, with no shop subdomain.
  static String platformBase() => platformBaseFor(urlTemplate);

  static String platformBaseFor(String template) {
    if (template.contains('{tenant}') && !template.contains('://{tenant}.')) {
      throw StateError('SHOPPER_API_URL must start the host with {tenant}., as https://{tenant}.example.com/api');
    }
    return template.replaceAll('{tenant}.', '').replaceAll(RegExp(r'/+$'), '');
  }
}
