import 'dart:async';
import 'package:dartz/dartz.dart' hide Order;
import 'package:rxdart/rxdart.dart';
import '../../core/error/failures.dart';
import '../../domain/entities/user.dart';
import '../../domain/entities/auth_token.dart';
import '../../domain/repositories/auth_repository.dart';
import '../sources/local/database/app_database.dart';
import '../sources/local/preferences/app_preferences.dart';
import '../sources/remote/api_client.dart';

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

  Future<void> _checkAuthState() async {
    final loggedIn = await preferences.isLoggedIn();
    if (!_authStateController.isClosed) {
      _authStateController.add(loggedIn);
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
      final result = await apiClient.login(
        tenant: trimmedTenant,
        username: username,
        password: password,
      );

      return await result.fold(
        (failure) async => Left(failure),
        (authToken) async {
          final previousTenant = (await preferences.getLastTenantCode())?.trim();
          if (previousTenant != null &&
              previousTenant.isNotEmpty &&
              previousTenant != trimmedTenant) {
            await preferences.setBranchId(null);
            await database?.clearTenantData();
          }
          await preferences.setLastTenantCode(trimmedTenant);
          await preferences.saveAuthToken(authToken);
          await preferences.setUsername(username.trim());
          _authStateController.add(true);
          return Right(authToken);
        },
      );
    } catch (e) {
      return Left(ServerFailure('Login failed: ${e.toString()}'));
    }
  }

  @override
  Future<Either<Failure, void>> logout() async {
    try {
      await preferences.clearAuthToken(notify: false);
      await preferences.clearTenantContext();
      await preferences.setLastTenantCode(null);
      await database?.clearTenantData();
      _authStateController.add(false);
      return const Right(null);
    } catch (e) {
      return Left(CacheFailure('Logout failed: ${e.toString()}'));
    }
  }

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
  Future<Either<Failure, bool>> isLoggedIn() async {
    try {
      final loggedIn = await preferences.isLoggedIn();
      if (!_authStateController.isClosed) {
        _authStateController.add(loggedIn);
      }
      return Right(loggedIn);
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
