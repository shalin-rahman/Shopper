import 'package:dartz/dartz.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shopper_mobile/core/error/failures.dart';
import 'package:shopper_mobile/data/repositories/order_repository_impl.dart';
import 'package:shopper_mobile/data/repositories/till_shifts.dart';
import 'package:shopper_mobile/data/sources/local/database/app_database.dart' hide CartItem;
import 'package:shopper_mobile/data/sources/local/preferences/app_preferences.dart';
import 'package:shopper_mobile/domain/entities/auth_token.dart';
import 'package:shopper_mobile/domain/entities/cart.dart';

import '../helpers/demo_data.dart';
import '../helpers/mocks.dart';
import '../helpers/test_database.dart';

class _SignedIn extends Mock implements AppPreferences {}

void main() {
  late AppDatabase database;
  late MockApiClient api;
  late OrderRepositoryImpl repository;
  late ShiftDesk shifts;
  late List<String> calls;

  Future<void> sell() async {
    final now = DateTime.now();
    final result = await repository.createOrder(
      cart: Cart(
        id: 'c',
        items: [
          CartItem(id: 'i', product: DemoData.sampleProduct2, quantity: 1, unitPrice: 100, addedAt: now),
        ],
        createdAt: now,
        updatedAt: now,
      ),
    );
    expect(result.isRight(), isTrue);
    // Drift keeps times to the second: keep the sales and shifts apart.
    await Future<void>.delayed(const Duration(milliseconds: 1100));
  }

  setUp(() {
    database = createTestDatabase();
    api = MockApiClient();
    final preferences = _SignedIn();
    // Header.{"uid":"s1"}.signature
    when(preferences.getAuthToken).thenAnswer((_) async => const AuthToken(accessToken: 'a.eyJ1aWQiOiJzMSJ9.c'));
    repository = OrderRepositoryImpl(database, api, preferences);
    shifts = ShiftDesk(database, api);
    calls = [];
    when(() => api.offlinePunchOrders(any(), keepSession: any(named: 'keepSession'))).thenAnswer((i) async {
      final orders = i.positionalArguments.first as List<Map<String, dynamic>>;
      calls.add('sales ${orders.map((o) => o['shiftId']).join(',')}');
      return Right({'synced_local_ids': [for (final o in orders) o['id']]});
    });
  });

  tearDown(() => database.close());

  void acceptShifts({String? serverId}) {
    when(() => api.openShift(any(), keepSession: any(named: 'keepSession'))).thenAnswer((i) async {
      calls.add('open');
      return Right({'id': serverId ?? (i.positionalArguments.first as Map)['id']});
    });
    when(() => api.closeShift(any(), any(), keepSession: any(named: 'keepSession'))).thenAnswer((i) async {
      calls.add('close ${i.positionalArguments.first}');
      return const Right({'expected_cash': '600.00', 'difference': '-10.00'});
    });
  }

  test('an offline shift is sent before its sales and closed after them', () async {
    await sell();
    await shifts.open('s1', 500);
    final id = (await database.openShiftOf('s1'))!.id;
    await sell();
    await shifts.close(id, 590, ' ');
    expect(await database.hasUnsyncedTenantData(), isTrue);
    acceptShifts();

    await repository.syncOrders();

    expect(calls, ['sales null', 'open', 'sales $id', 'close $id']);
    final closed = (await database.lastClosedShift('s1'))!;
    expect((closed.closeSynced, closed.expectedCash, closed.difference), (true, 600.0, -10.0));
    expect(await database.hasUnsyncedTenantData(), isFalse);
  });

  test('sales follow the shift the server already had open', () async {
    await shifts.open('s1', 500);
    await sell();
    acceptShifts(serverId: 'web-shift');

    await repository.syncOrders();

    expect(calls, ['open', 'sales web-shift']);
    expect((await database.openShiftOf('s1'))!.id, 'web-shift');
  });

  test('nothing of a shift goes when the server cannot be reached', () async {
    await shifts.open('s1', 500);
    await sell();
    when(() => api.openShift(any(), keepSession: any(named: 'keepSession')))
        .thenAnswer((_) async => const Left(NetworkFailure('no connection')));

    final result = await repository.syncOrders();

    expect(result.isLeft(), isTrue);
    expect(calls, isEmpty);
    expect((await database.openShiftOf('s1'))!.openSynced, isFalse);
  });
}
