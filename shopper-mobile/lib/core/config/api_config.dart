class ApiConfig {
  static const urlTemplate = String.fromEnvironment(
    'SHOPPER_API_URL',
    defaultValue: 'https://{tenant}.shopper.com/api',
  );

  static String baseFor(String tenant) =>
      urlTemplate.replaceAll('{tenant}', tenant).replaceAll(RegExp(r'/+$'), '');
}
