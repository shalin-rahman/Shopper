import 'package:drift/drift.dart';

import '../sources/local/database/app_database.dart';
import '../sources/local/preferences/app_preferences.dart';
import '../sources/remote/api_client.dart';
import 'till_desk.dart' show newCustomerId;

/// The signed-in staff member's id, from the token.
Future<String?> signedInStaff(AppPreferences? preferences) async {
  try {
    final token = await preferences?.getAuthToken();
    return token == null ? null : ApiClient.decodeJwtPayload(token.accessToken)['uid']?.toString();
  } catch (_) {
    return null;
  }
}

/// The cashier's shift on this phone. Sending it is part of the sales sync.
class ShiftDesk {
  ShiftDesk(this.database, this.api);

  final AppDatabase database;
  final ApiClient api;

  Future<void> open(String staffId, double openingCash) => database.transaction(() async {
        if (await database.openShiftOf(staffId) != null) return;
        await database.into(database.tillShifts).insert(TillShiftsCompanion.insert(
              id: newCustomerId(), // any UUID
              staffId: staffId,
              openedAt: DateTime.now(),
              openingCash: openingCash,
            ));
      });

  Future<void> close(String id, double countedCash, String? note) => database.updateShift(
        id,
        TillShiftsCompanion(
          closedAt: Value(DateTime.now()),
          countedCash: Value(countedCash),
          note: Value(note == null || note.trim().isEmpty ? null : note.trim()),
        ),
      );

  /// Takes over what happened to the shift elsewhere, such as on the web. Does nothing offline.
  Future<void> refresh(String staffId) async {
    final answer = await api.currentShift();
    await answer.fold((_) async {}, (body) async {
      final server = body['shift'] as Map<String, dynamic>?;
      final local = await database.openShiftOf(staffId);
      // A shift this phone has not sent yet is not the server's to change.
      if (local != null && !local.openSynced) return;
      if (local != null && local.id != server?['id']) {
        await database.updateShift(
            local.id, TillShiftsCompanion(closedAt: Value(DateTime.now()), closeSynced: const Value(true)));
      }
      if (server == null) return;
      await database.into(database.tillShifts).insert(
            TillShiftsCompanion.insert(
              id: server['id'].toString(),
              staffId: staffId,
              openedAt: DateTime.parse(server['opened_at'].toString()).toLocal(),
              openingCash: double.tryParse('${server['opening_cash']}') ?? 0,
              openSynced: const Value(true),
            ),
            mode: InsertMode.insertOrIgnore,
          );
    });
  }
}
