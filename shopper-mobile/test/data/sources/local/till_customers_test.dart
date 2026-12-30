import 'dart:convert';

import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:shopper_mobile/data/repositories/auth_repository.dart';
import 'package:shopper_mobile/data/sources/local/database/app_database.dart';
import 'package:shopper_mobile/data/sources/local/preferences/app_preferences.dart';
import 'package:shopper_mobile/data/sources/remote/api_client.dart';

import '../../../helpers/test_database.dart';

class _MockSecureStorage extends Mock implements FlutterSecureStorage {}

class _MockConnectivity extends Mock implements Connectivity {}

const _rahim = {'id': 'c1', 'code': 'C-1', 'name_en': 'Rahim', 'name_bn': 'রহিম', 'phone': '017', 'due': '120.50'};

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  late SharedPreferences stored;
  late AppPreferences preferences;
  late AppDatabase database;

  setUp(() async {
    SharedPreferences.setMockInitialValues({'till_customers': json.encode([_rahim])});
    stored = await SharedPreferences.getInstance();
    final secure = _MockSecureStorage();
    when(() => secure.read(key: any(named: 'key'))).thenAnswer((_) async => null);
    when(() => secure.delete(key: any(named: 'key'))).thenAnswer((_) async {});
    preferences = AppPreferences(stored, secure);
    database = createTestDatabase();
    addTearDown(database.close);
  });

  test('customers move from the preferences to the database once', () async {
    await preferences.moveTillCustomers(database);

    final row = (await database.customers()).single;
    expect([row.id, row.code, row.nameEn, row.nameBn, row.phone, row.due], ['c1', 'C-1', 'Rahim', 'রহিম', '017', 120.5]);
    expect(stored.containsKey('till_customers'), isFalse);

    // A later start must not put old customers over newer ones.
    await database.replaceCustomers([{..._rahim, 'name_en': 'Karim'}]);
    await preferences.moveTillCustomers(database);
    expect((await database.customers()).single.nameEn, 'Karim');
  });

  test('sign-out empties the customers, and a sign-out refused for unsent sales keeps both', () async {
    await preferences.moveTillCustomers(database);
    final now = DateTime(2026, 12, 30);
    await database.into(database.orders).insert(OrdersCompanion.insert(
        id: 'o1', orderNumber: 'T-1', subtotal: 10, total: 10, status: 'completed', paymentStatus: 'paid',
        createdAt: now, updatedAt: now));
    final repository = AuthRepositoryImpl(
      apiClient: ApiClient(
          client: MockClient((_) async => http.Response('{}', 200)),
          preferences: preferences,
          connectivity: _MockConnectivity()),
      preferences: preferences,
      database: database,
    );

    expect((await repository.logout()).isLeft(), isTrue);
    expect(await database.select(database.orders).get(), hasLength(1));
    expect(await database.customers(), hasLength(1));

    await database.delete(database.orders).go();
    expect((await repository.logout()).isRight(), isTrue);
    expect(await database.customers(), isEmpty);
  });
}
