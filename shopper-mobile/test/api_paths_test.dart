import 'dart:convert';
import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

String _normalizePath(String path) {
  final replacedVars = path.replaceAll(RegExp(r'\$\{[^}]+\}|\$[A-Za-z0-9_]+'), '{x}');
  return replacedVars.replaceAll(RegExp(r'\{[^}]+\}'), '{}');
}

void main() {
  test('every mobile ApiClient path exists in docs/openapi.json', () {
    final openapiFile = File('../docs/openapi.json');
    expect(openapiFile.existsSync(), isTrue, reason: 'Missing ../docs/openapi.json');
    final spec = json.decode(openapiFile.readAsStringSync()) as Map<String, dynamic>;
    final rawPaths = (spec['paths'] as Map<String, dynamic>).keys.toSet();
    final normalizedSpecPaths = rawPaths.map(_normalizePath).toSet();

    final apiClientSource = File('lib/data/sources/remote/api_client.dart').readAsStringSync();
    final regex = RegExp(r'\$\{await _base\([^)]*\)\}(/[a-z0-9/_{}$-]+)');
    final matches = regex.allMatches(apiClientSource).toList();
    expect(matches, isNotEmpty, reason: 'No _base()-prefixed API calls found in api_client.dart');

    for (final match in matches) {
      final path = match.group(1)!;
      // The reachability check: meant to be no route, any answer proves the API is up.
      if (path == '/ping') continue;
      final fullPath = '/v1$path';
      expect(
        normalizedSpecPaths.contains(_normalizePath(fullPath)),
        isTrue,
        reason: 'Mobile path $fullPath was not found in docs/openapi.json',
      );
    }
  });
}
