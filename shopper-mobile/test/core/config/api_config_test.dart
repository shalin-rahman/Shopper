import 'dart:convert';
import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:shopper_mobile/core/config/api_config.dart';
import 'package:shopper_mobile/data/sources/local/preferences/app_preferences.dart';
import 'package:shopper_mobile/data/sources/remote/api_client.dart';

class _MockSecureStorage extends Mock implements FlutterSecureStorage {}

class _MockConnectivity extends Mock implements Connectivity {}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  group('ApiConfig', () {
    test('baseFor substitutes {tenant} and strips trailing slashes', () {
      expect(ApiConfig.baseFor('acme'), 'https://acme.shop.example/api');
    });

    test('a release build takes only an https address', () {
      final before = ApiConfig.urlTemplate;
      addTearDown(() => ApiConfig.urlTemplate = before);

      ApiConfig.urlTemplate = 'http://192.168.1.20:8000';
      expect(() => ApiConfig.requireAddress(release: true), throwsStateError);
      ApiConfig.requireAddress(release: false);

      ApiConfig.urlTemplate = 'https://{tenant}.shop.example/api';
      ApiConfig.requireAddress(release: true);
    });

    test('an app built without an address refuses to start', () {
      final address = ApiConfig.urlTemplate;
      addTearDown(() => ApiConfig.urlTemplate = address);
      expect(ApiConfig.requireAddress, returnsNormally);
      ApiConfig.urlTemplate = '';
      expect(ApiConfig.requireAddress, throwsStateError);
    });

    test('accepts shop codes that are one DNS label', () {
      for (final code in ['acme', 'a', 'shop-1', 'Acme9']) {
        expect(ApiConfig.isValidTenantCode(code), isTrue, reason: code);
      }
    });

    test('rejects shop codes that would change the host', () {
      for (final code in ['', 'evil.com/#', 'a.b', 'acme/x', 'a@b', '-acme', 'acme-', 'a' * 64]) {
        expect(ApiConfig.isValidTenantCode(code), isFalse, reason: code);
        expect(() => ApiConfig.baseFor(code), throwsArgumentError, reason: code);
      }
    });

    test('platformBaseFor drops the shop subdomain and refuses other {tenant} places', () {
      expect(ApiConfig.platformBaseFor('https://{tenant}.shop.example/api/'), 'https://shop.example/api');
      expect(ApiConfig.platformBaseFor('http://127.0.0.1:8000'), 'http://127.0.0.1:8000');
      expect(() => ApiConfig.platformBaseFor('http://host/{tenant}/api'), throwsStateError);
    });
  });

  group('ApiClient headers and tenant context', () {
    late AppPreferences preferences;
    late _MockSecureStorage secureStorage;
    late _MockConnectivity connectivity;

    setUp(() async {
      SharedPreferences.setMockInitialValues({});
      final sp = await SharedPreferences.getInstance();
      secureStorage = _MockSecureStorage();
      when(() => secureStorage.read(key: any(named: 'key')))
          .thenAnswer((_) async => null);
      when(() => secureStorage.write(
            key: any(named: 'key'),
            value: any(named: 'value'),
          )).thenAnswer((_) async {});
      when(() => secureStorage.delete(key: any(named: 'key')))
          .thenAnswer((_) async {});

      connectivity = _MockConnectivity();
      when(() => connectivity.checkConnectivity())
          .thenAnswer((_) async => ConnectivityResult.wifi);

      preferences = AppPreferences(sp, secureStorage);
    });

    test('includes X-Shopper-Tenant and X-Shopper-Branch when configured', () async {
      await preferences.setTenantCode('acme');
      await preferences.setBranchId('branch-42');

      late http.Request captured;
      final client = MockClient((request) async {
        captured = request;
        return http.Response(
          json.encode({
            'branch_id': 'branch-42',
            'categories': [],
            'products': [],
          }),
          200,
        );
      });

      final apiClient = ApiClient(
        client: client,
        preferences: preferences,
        connectivity: connectivity,
      );

      final headers = await apiClient.buildHeaders();
      expect(headers['X-Shopper-Tenant'], 'acme');
      expect(headers['X-Shopper-Branch'], 'branch-42');

      await apiClient.fetchPosCatalog();
      expect(captured.url.toString(), 'https://acme.shop.example/api/v1/tenant/pos/sync');
      expect(captured.headers['X-Shopper-Tenant'], 'acme');
      expect(captured.headers['X-Shopper-Branch'], 'branch-42');
    });

    test('omits X-Shopper-Branch when not set', () async {
      await preferences.setTenantCode('acme');
      await preferences.setBranchId(null);

      final apiClient = ApiClient(
        client: MockClient((_) async => http.Response('{}', 200)),
        preferences: preferences,
        connectivity: connectivity,
      );

      final headers = await apiClient.buildHeaders();
      expect(headers['X-Shopper-Tenant'], 'acme');
      expect(headers.containsKey('X-Shopper-Branch'), isFalse);
    });
  });
}
