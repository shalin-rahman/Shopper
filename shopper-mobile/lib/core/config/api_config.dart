class ApiConfig {
  static const urlTemplate = String.fromEnvironment(
    'SHOPPER_API_URL',
    defaultValue: 'https://{tenant}.shopper.com/api',
  );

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
      throw StateError('API_URL_TEMPLATE must start the host with {tenant}., as https://{tenant}.example.com/api');
    }
    return template.replaceAll('{tenant}.', '').replaceAll(RegExp(r'/+$'), '');
  }
}
