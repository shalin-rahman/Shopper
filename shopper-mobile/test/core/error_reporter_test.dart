import 'dart:convert';
import 'dart:io';

import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:shopper_mobile/core/error/error_reporter.dart';
import 'package:shopper_mobile/data/sources/local/preferences/app_preferences.dart';
import 'package:shopper_mobile/data/sources/remote/api_client.dart';
import 'package:shopper_mobile/domain/entities/auth_token.dart';

class _MockSecureStorage extends Mock implements FlutterSecureStorage {}

class _MockConnectivity extends Mock implements Connectivity {}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  late List<Map<String, dynamic>> sent;
  late bool online;
  late bool serverFails;
  late ApiClient api;
  late ErrorReporter reporter;
  late AppPreferences preferences;

  setUp(() async {
    sent = [];
    online = true;
    serverFails = false;
    SharedPreferences.setMockInitialValues({});
    final storage = <String, String>{};
    final secure = _MockSecureStorage();
    when(() => secure.read(key: any(named: 'key')))
        .thenAnswer((i) async => storage[i.namedArguments[#key] as String]);
    when(() => secure.write(key: any(named: 'key'), value: any(named: 'value'))).thenAnswer((i) async {
      storage[i.namedArguments[#key] as String] = i.namedArguments[#value] as String;
    });
    final connectivity = _MockConnectivity();
    when(() => connectivity.checkConnectivity())
        .thenAnswer((_) async => online ? ConnectivityResult.wifi : ConnectivityResult.none);
    final shared = await SharedPreferences.getInstance();
    preferences = AppPreferences(shared, secure);
    await preferences.setTenantCode('demo');
    await preferences.saveAuthToken(AuthToken(
      accessToken: 'token',
      expiresAt: DateTime.now().add(const Duration(hours: 1)),
    ));
    api = ApiClient(
      client: MockClient((request) async {
        if (request.url.path.endsWith('/tenant/errors')) {
          sent.add(json.decode(request.body) as Map<String, dynamic>);
          if (serverFails) throw const SocketException('gone');
          return http.Response('', 204);
        }
        return http.Response('{"synced_local_ids": []}', 200);
      }),
      preferences: preferences,
      connectivity: connectivity,
    );
    reporter = ErrorReporter(api, shared);
  });

  test('sends the same error once', () async {
    await reporter.report(StateError('broken'), StackTrace.current);
    await reporter.report(StateError('broken'), StackTrace.current);
    expect(sent, hasLength(1));
    expect(sent.single['source'], 'mobile');
    expect(sent.single['error_type'], 'StateError');
  });

  test('a report that fails is dropped and does not report itself', () async {
    serverFails = true;
    await reporter.report(StateError('broken'), null);
    await reporter.flush();
    expect(sent, hasLength(1));
  });

  test('keeps up to 20 while offline and sends them after the next sales sync', () async {
    online = false;
    for (var i = 0; i < 25; i++) {
      await reporter.report(StateError('broken $i'), null);
    }
    expect(sent, isEmpty);
    online = true;
    await api.offlinePunchOrders(const []);
    await pumpEventQueue();
    expect(sent, hasLength(20));
    await api.offlinePunchOrders(const []);
    await pumpEventQueue();
    expect(sent, hasLength(20));
  });

  test('a kept report is not sent under the next shop', () async {
    online = false;
    await reporter.report(StateError('broken in demo'), null);
    online = true;
    await preferences.setTenantCode('other');
    await reporter.flush();
    expect(sent, isEmpty);
  });

  test('a report kept before any shop was set is sent', () async {
    await preferences.clearTenantContext();
    await preferences.setLastTenantCode(null);
    final shared = await SharedPreferences.getInstance();
    await shared.setStringList('error_reports', [json.encode({'message': 'old'})]);
    await preferences.setTenantCode('demo');
    await preferences.saveAuthToken(AuthToken(accessToken: 'token', expiresAt: DateTime.now().add(const Duration(hours: 1))));
    await reporter.flush();
    expect(sent.single['message'], 'old');
  });

  test('reports the version in pubspec.yaml', () {
    expect(File('pubspec.yaml').readAsStringSync(), contains('version: $kAppVersion+'));
  });
}
