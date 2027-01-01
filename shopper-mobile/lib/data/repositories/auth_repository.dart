import 'dart:async';
import 'package:dartz/dartz.dart' hide Order;
import 'package:rxdart/rxdart.dart';
import '../../core/error/failures.dart';
import '../../domain/entities/user.dart';
import '../../domain/entities/auth_token.dart';
import '../../domain/entities/owner_shop.dart';
import '../../domain/repositories/auth_repository.dart';
import '../sources/local/database/app_database.dart';
import '../sources/local/preferences/app_preferences.dart';
import '../sources/remote/api_client.dart';

/// The signed-in person's role, read from the token. It leaves an expired token alone,
/// because offline mode still needs it. The server checks the role on every request anyway.
Future<String?> signedInRole(AppPreferences preferences) async {
  final token = await preferences.getAuthToken();
  if (token == null) return null;
  try {
    return ApiClient.decodeJwtPayload(token.accessToken)['role']?.toString();
  } on FormatException {
    return null;
  }
}

bool mayAdjustStock(String? role) => role == 'manager' || role == 'admin';

class AuthRepositoryImpl implements AuthRepository {
  final ApiClient apiClient;
  final AppPreferences preferences;
  final AppDatabase? database;

  final BehaviorSubject<bool> _authStateController = BehaviorSubject<bool>.seeded(false);
  late final StreamSubscription<void> _sessionInvalidatedSub;

  AuthRepositoryImpl({
    required this.apiClient,
    required this.preferences,
    this.database,
  }) {
    _sessionInvalidatedSub = preferences.sessionInvalidated.listen((_) {
      if (!_authStateController.isClosed) {
        _authStateController.add(false);
      }
    });
    _checkAuthState();
  }

  // Read only: an expired token must survive until sessionStatus decides on offline mode.
  Future<void> _checkAuthState() async {
    final token = await preferences.getAuthToken();
    if (!_authStateController.isClosed) {
      _authStateController.add(token != null && !token.isExpired);
    }
  }

  @override
  Future<Either<Failure, AuthToken>> login({
    required String tenant,
    required String username,
    required String password,
  }) async {
    try {
      final trimmedTenant = tenant.trim();
      final previousTenant = (await preferences.getLastTenantCode())?.trim();
      final switchingTenant = previousTenant != null &&
          previousTenant.isNotEmpty &&
          previousTenant != trimmedTenant;
      if (switchingTenant && await _hasUnsyncedData()) {
        return Left(BusinessLogicFailure(
          'Shop $previousTenant has sales or stock changes that are not synced. '
          'Log in to $previousTenant and sync first.',
        ));
      }
      final result = await apiClient.login(
        tenant: trimmedTenant,
        username: username,
        password: password,
      );

      return await result.fold(
        (failure) async => Left(failure),
        (authToken) async {
          if (switchingTenant) {
            await preferences.setBranchId(null);
            await database?.clearTenantData();
          }
          await preferences.setLastTenantCode(trimmedTenant);
          await preferences.saveAuthToken(authToken);
          await preferences.setUsername(username.trim());
          // This person may be a manager, so refused stock changes get another try.
          database?.refusedAdjustments.value = const {};
          database?.rejectedAdjustments.value = const {};
          _authStateController.add(true);
          return Right(authToken);
        },
      );
    } catch (e) {
      return Left(ServerFailure('Login failed: ${e.toString()}'));
    }
  }

  @override
  Future<Either<Failure, List<OwnerShop>>> ownerShops({
    required String username,
    required String password,
  }) =>
      apiClient.ownerShops(username: username, password: password);

  @override
  Future<Either<Failure, void>> logout({bool discardUnsynced = false}) async {
    try {
      if (!discardUnsynced && await _hasUnsyncedData(ignoreRefused: true)) {
        return const Left(BusinessLogicFailure(
          'Some sales or stock changes are not synced yet. Sync before logging out.',
        ));
      }
      // Only stock changes that wait for a manager can be left here. The shop code stays with
      // them, so that signing in to another shop is still refused.
      final keep = !discardUnsynced && await _hasUnsyncedData();
      await preferences.clearAuthToken(notify: false);
      await preferences.clearTenantContext();
      if (!keep) await preferences.setLastTenantCode(null);
      await database?.clearTenantData(keepUnsyncedAdjustments: keep);
      _authStateController.add(false);
      return const Right(null);
    } catch (e) {
      return Left(CacheFailure('Logout failed: ${e.toString()}'));
    }
  }

  Future<bool> _hasUnsyncedData({bool ignoreRefused = false}) async =>
      await database?.hasUnsyncedTenantData(ignoreRefused: ignoreRefused) ?? false;

  @override
  Future<Either<Failure, User>> getCurrentUser() async {
    try {
      final token = await preferences.getAuthToken();
      if (token == null || token.isExpired) {
        await preferences.clearAuthToken();
        return const Left(AuthFailure('Not authenticated'));
      }
      final claims = ApiClient.decodeJwtPayload(token.accessToken);
      final username = await preferences.getUsername() ?? '';
      final now = DateTime.now();
      return Right(
        User(
          id: claims['uid']?.toString() ?? '',
          email: '',
          name: username.isNotEmpty ? username : (claims['uid']?.toString() ?? ''),
          role: claims['role']?.toString() ?? 'cashier',
          isActive: true,
          createdAt: now,
          updatedAt: now,
        ),
      );
    } catch (e) {
      return Left(AuthFailure('Failed to read user claims: ${e.toString()}'));
    }
  }

  @override
  Future<Either<Failure, AuthToken>> refreshToken(String refreshToken) async {
    await preferences.clearAuthToken();
    return const Left(AuthFailure('Session expired'));
  }

  @override
  Future<Either<Failure, SessionStatus>> sessionStatus() async {
    try {
      final token = await preferences.getAuthToken();
      var status = SessionStatus.none;
      if (token != null && !token.isExpired) {
        status = SessionStatus.active;
      } else if (token != null) {
        if (await apiClient.isOnline()) {
          await preferences.clearAuthToken(notify: false);
        } else {
          status = SessionStatus.offlineOnly;
        }
      }
      if (!_authStateController.isClosed) {
        _authStateController.add(status != SessionStatus.none);
      }
      return Right(status);
    } catch (e) {
      return Left(CacheFailure('Failed to check login status: ${e.toString()}'));
    }
  }

  @override
  Stream<bool> get authStateChanges => _authStateController.stream;

  void dispose() {
    _sessionInvalidatedSub.cancel();
    _authStateController.close();
  }
}
