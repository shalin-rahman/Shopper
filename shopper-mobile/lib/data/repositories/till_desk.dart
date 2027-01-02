import 'dart:convert';
import 'dart:math';

import 'package:drift/drift.dart' show Value;
import 'package:equatable/equatable.dart';

import '../../core/di/injection.dart';
import '../../core/error/failures.dart';
import '../../core/money.dart';
import '../../domain/entities/held_sale.dart';
import '../sources/local/database/app_database.dart';
import '../sources/local/preferences/app_preferences.dart';
import '../sources/remote/api_client.dart';
import 'auth_repository.dart';

/// A customer as the last sync sent them.
class TillCustomer extends Equatable {
  const TillCustomer({
    required this.id,
    required this.code,
    required this.name,
    this.nameBn = '',
    this.phone = '',
    this.due = 0,
  });

  final String id;
  final String code;
  final String name;
  final String nameBn;
  final String phone;
  final double due;

  String nameIn(String language) => (language == 'bn' && nameBn.isNotEmpty) || name.isEmpty ? nameBn : name;

  @override
  List<Object?> get props => [id, code, name, nameBn, phone, due];
}

enum Approval { approved, refused, offline }

/// The server takes a till's new customer under an id of this form.
String newCustomerId() {
  final random = Random.secure();
  final bytes = List<int>.generate(16, (_) => random.nextInt(256));
  bytes[6] = (bytes[6] & 0x0f) | 0x40;
  bytes[8] = (bytes[8] & 0x3f) | 0x80;
  final hex = bytes.map((b) => b.toRadixString(16).padLeft(2, '0')).join();
  return '${hex.substring(0, 8)}-${hex.substring(8, 12)}-${hex.substring(12, 16)}-${hex.substring(16, 20)}-${hex.substring(20)}';
}

/// What the checkout needs beside the cart.
class TillDesk {
  const TillDesk();

  AppPreferences? get _preferences => getIt.isRegistered<AppPreferences>() ? getIt<AppPreferences>() : null;

  Future<List<TillCustomer>> customers() async {
    if (!getIt.isRegistered<AppDatabase>()) return const [];
    final database = getIt<AppDatabase>();
    final unsent = await database.unsentDues();
    return [
      for (final row in await database.customers())
        TillCustomer(
          id: row.id,
          code: row.code,
          name: row.nameEn,
          nameBn: row.nameBn,
          phone: row.phone,
          due: roundMoney(row.due + (unsent[row.id] ?? 0)),
        ),
    ];
  }

  AppDatabase? get _database => getIt.isRegistered<AppDatabase>() ? getIt<AppDatabase>() : null;

  /// The sales this user set aside in this branch.
  Stream<List<HeldSale>> held() async* {
    final database = _database;
    if (database == null) {
      yield const [];
      return;
    }
    yield* database
        .watchHeld(
          tenant: await _preferences?.getTenantCode() ?? '',
          branch: await _preferences?.getBranchId() ?? '',
          username: await _preferences?.getUsername() ?? '',
        )
        .map((rows) => [
              for (final row in rows)
                HeldSale(
                  id: row.id,
                  heldAt: row.heldAt,
                  note: row.note,
                  customerName: _draft(row.draft)?.name ?? '',
                  total: row.total,
                  items: row.items,
                ),
            ]);
  }

  Future<void> deleteHeld(String id) async => _database?.deleteHeld(id);

  CartDraft? _draft(String? text) =>
      text == null ? null : CartDraft.fromJson(jsonDecode(text) as Map<String, dynamic>);

  /// What was typed at the checkout for the open cart, if it was left without selling.
  Future<CartDraft?> draft() async => _draft((await _database?.heldById(AppDatabase.currentCart))?.draft);

  Future<void> saveDraft(CartDraft draft) async {
    final database = _database;
    if (database == null) return;
    await database.transaction(() async {
      if (draft.isEmpty || (await database.getAllCartItems()).isEmpty) {
        await database.deleteHeld(AppDatabase.currentCart);
      } else {
        await database.saveHeld(HeldSalesCompanion.insert(
          id: AppDatabase.currentCart,
          heldAt: DateTime.now(),
          draft: Value(jsonEncode(draft.toJson())),
        ));
      }
    });
  }

  /// The discount, in percent, a cashier may give without a manager.
  Future<double> discountLimit() async => await _preferences?.getDiscountLimit() ?? 5;

  /// From this total on, Mushak 6.10 needs the buyer's BIN, NID or TIN. The law's amount until the server gave one.
  Future<double> buyerNumberFrom() async => await _preferences?.getBuyerNumberFrom() ?? 200000;

  Future<String> banglaQr() async => await _preferences?.getBanglaQr() ?? '';

  Future<bool> isManager() async {
    final preferences = _preferences;
    return preferences != null && mayAdjustStock(await signedInRole(preferences));
  }

  /// A manager's login, checked by the server. It does not replace the cashier's session.
  Future<Approval> approve(String username, String password) async {
    final tenant = await _preferences?.getTenantCode();
    if (tenant == null) return Approval.offline;
    final result = await getIt<ApiClient>().login(tenant: tenant, username: username, password: password);
    return result.fold(
      (failure) => failure is NetworkFailure ? Approval.offline : Approval.refused,
      (token) => mayAdjustStock(ApiClient.decodeJwtPayload(token.accessToken)['role']?.toString())
          ? Approval.approved
          : Approval.refused,
    );
  }
}
