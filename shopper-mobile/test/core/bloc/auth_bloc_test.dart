import 'dart:async';

import 'package:bloc_test/bloc_test.dart';
import 'package:dartz/dartz.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shopper_mobile/core/bloc/auth/auth_bloc.dart';
import 'package:shopper_mobile/core/error/failures.dart';
import 'package:shopper_mobile/domain/entities/auth_token.dart';
import 'package:shopper_mobile/domain/entities/owner_shop.dart';
import 'package:shopper_mobile/domain/repositories/auth_repository.dart';
import 'package:shopper_mobile/domain/usecases/auth/login_usecase.dart';
import 'package:shopper_mobile/domain/usecases/auth/logout_usecase.dart';

class _MockLoginUseCase extends Mock implements LoginUseCase {}

class _MockLogoutUseCase extends Mock implements LogoutUseCase {}

class _MockAuthRepository extends Mock implements AuthRepository {}

class _FakeLoginParams extends Fake implements LoginParams {}

void main() {
  late _MockLoginUseCase loginUseCase;
  late _MockLogoutUseCase logoutUseCase;
  late _MockAuthRepository authRepository;
  late StreamController<bool> authStream;

  setUpAll(() {
    registerFallbackValue(_FakeLoginParams());
    registerFallbackValue(const LogoutParams());
  });

  setUp(() {
    loginUseCase = _MockLoginUseCase();
    logoutUseCase = _MockLogoutUseCase();
    authRepository = _MockAuthRepository();
    authStream = StreamController<bool>.broadcast();
    when(() => authRepository.authStateChanges).thenAnswer((_) => authStream.stream);
  });

  tearDown(() async {
    await authStream.close();
  });

  AuthBloc buildBloc() => AuthBloc(
        loginUseCase: loginUseCase,
        logoutUseCase: logoutUseCase,
        authRepository: authRepository,
      );

  group('AuthBloc', () {
    blocTest<AuthBloc, AuthState>(
      'emits AuthAuthenticated when AuthStatusChecked finds valid session',
      build: () {
        when(() => authRepository.sessionStatus())
            .thenAnswer((_) async => const Right(SessionStatus.active));
        return buildBloc();
      },
      act: (bloc) => bloc.add(AuthStatusChecked()),
      expect: () => [AuthAuthenticated()],
    );

    blocTest<AuthBloc, AuthState>(
      'emits AuthUnauthenticated when AuthStatusChecked finds no session',
      build: () {
        when(() => authRepository.sessionStatus())
            .thenAnswer((_) async => const Right(SessionStatus.none));
        return buildBloc();
      },
      act: (bloc) => bloc.add(AuthStatusChecked()),
      expect: () => [const AuthUnauthenticated()],
    );

    blocTest<AuthBloc, AuthState>(
      'emits AuthOfflineOnly when the token expired and there is no network',
      build: () {
        when(() => authRepository.sessionStatus())
            .thenAnswer((_) async => const Right(SessionStatus.offlineOnly));
        return buildBloc();
      },
      act: (bloc) => bloc.add(AuthStatusChecked()),
      expect: () => [isA<AuthOfflineOnly>()],
    );

    blocTest<AuthBloc, AuthState>(
      'offline-only session ends with sessionExpired once an online call drops auth',
      build: () {
        when(() => authRepository.sessionStatus())
            .thenAnswer((_) async => const Right(SessionStatus.offlineOnly));
        return buildBloc();
      },
      act: (bloc) async {
        bloc.add(AuthStatusChecked());
        await Future<void>.delayed(Duration.zero);
        authStream.add(false);
      },
      expect: () => [
        isA<AuthOfflineOnly>(),
        const AuthUnauthenticated(sessionExpired: true),
      ],
    );

    blocTest<AuthBloc, AuthState>(
      'emits AuthUnauthenticated(sessionExpired: true) when authStateChanges drops to false',
      build: () {
        when(() => loginUseCase(any())).thenAnswer(
          (_) async => Right(
            AuthToken(
              accessToken: 'a.b.c',
              expiresAt: DateTime.now().add(const Duration(hours: 1)),
            ),
          ),
        );
        return buildBloc();
      },
      act: (bloc) async {
        bloc.add(const LoginRequested(tenant: 'demo', username: 'u', password: 'p'));
        await Future<void>.delayed(Duration.zero);
        authStream.add(false);
      },
      expect: () => [
        AuthLoading(),
        AuthAuthenticated(),
        const AuthUnauthenticated(sessionExpired: true),
      ],
    );

    blocTest<AuthBloc, AuthState>(
      'a user logout ends in AuthUnauthenticated, not a session expiry',
      build: () {
        when(() => logoutUseCase(any())).thenAnswer((_) async {
          authStream.add(false);
          await Future<void>.delayed(Duration.zero);
          return const Right(null);
        });
        return buildBloc();
      },
      seed: () => AuthAuthenticated(),
      act: (bloc) => bloc.add(const LogoutRequested()),
      expect: () => [AuthLoading(), const AuthUnauthenticated()],
    );

    blocTest<AuthBloc, AuthState>(
      'a refused logout keeps the user signed in each time',
      build: () {
        when(() => logoutUseCase(any())).thenAnswer(
          (_) async => const Left(BusinessLogicFailure('Not synced')),
        );
        return buildBloc();
      },
      seed: () => AuthAuthenticated(),
      act: (bloc) async {
        bloc.add(const LogoutRequested());
        await Future<void>.delayed(Duration.zero);
        bloc.add(const LogoutRequested());
      },
      expect: () => [
        AuthLoading(),
        AuthLogoutBlocked('Not synced'),
        AuthLoading(),
        AuthLogoutBlocked('Not synced'),
      ],
    );

    blocTest<AuthBloc, AuthState>(
      'a confirmed discard passes discardUnsynced to the use case',
      build: () {
        when(() => logoutUseCase(any())).thenAnswer((_) async => const Right(null));
        return buildBloc();
      },
      seed: () => AuthLogoutBlocked('Not synced'),
      act: (bloc) => bloc.add(const LogoutRequested(discardUnsynced: true)),
      expect: () => [AuthLoading(), const AuthUnauthenticated()],
      verify: (_) {
        verify(() => logoutUseCase(const LogoutParams(discardUnsynced: true))).called(1);
      },
    );

    blocTest<AuthBloc, AuthState>(
      'an empty shop code lists only open shops for the owner',
      build: () {
        when(() => authRepository.ownerShops(
              username: any(named: 'username'),
              password: any(named: 'password'),
            )).thenAnswer((_) async => const Right([
              OwnerShop(code: 'demo', name: 'Demo', status: 'active'),
              OwnerShop(code: 'gone', name: 'Gone', status: 'deleted'),
              OwnerShop(code: 'held', name: 'Held', status: 'suspended'),
              OwnerShop(code: 'late', name: 'Late', status: 'past_due'),
            ]));
        return buildBloc();
      },
      act: (bloc) => bloc.add(const LoginRequested(tenant: '  ', username: 'shalin', password: 'p')),
      expect: () => [
        AuthLoading(),
        const AuthShopChoice([
          OwnerShop(code: 'demo', name: 'Demo', status: 'active'),
          OwnerShop(code: 'late', name: 'Late', status: 'past_due'),
        ]),
      ],
      verify: (_) => verifyNever(() => loginUseCase(any())),
    );

    blocTest<AuthBloc, AuthState>(
      'a failed owner sign-in shows the error',
      build: () {
        when(() => authRepository.ownerShops(
              username: any(named: 'username'),
              password: any(named: 'password'),
            )).thenAnswer((_) async => const Left(AuthFailure('Authentication failed')));
        return buildBloc();
      },
      act: (bloc) => bloc.add(const LoginRequested(tenant: '', username: 'x', password: 'p')),
      expect: () => [
        AuthLoading(),
        const AuthError('Authentication failed', reason: AuthErrorReason.ownerLoginFailed),
      ],
    );

    blocTest<AuthBloc, AuthState>(
      'too many tries carry the minutes to wait',
      build: () {
        when(() => authRepository.ownerShops(
              username: any(named: 'username'),
              password: any(named: 'password'),
            )).thenAnswer((_) async => const Left(RateLimitFailure('Too many tries', minutes: 15)));
        return buildBloc();
      },
      act: (bloc) => bloc.add(const LoginRequested(tenant: '', username: 'x', password: 'p')),
      expect: () => [
        AuthLoading(),
        const AuthError('Too many tries', reason: AuthErrorReason.tooManyTries, waitMinutes: 15),
      ],
    );

    blocTest<AuthBloc, AuthState>(
      'owner sign-in with no network says so',
      build: () {
        when(() => authRepository.ownerShops(
              username: any(named: 'username'),
              password: any(named: 'password'),
            )).thenAnswer((_) async => const Left(NetworkFailure(kNoConnectionMessage)));
        return buildBloc();
      },
      act: (bloc) => bloc.add(const LoginRequested(tenant: '', username: 'x', password: 'p')),
      expect: () => [
        AuthLoading(),
        const AuthError(kNoConnectionMessage, reason: AuthErrorReason.noInternet),
      ],
    );

    blocTest<AuthBloc, AuthState>(
      'shop sign-in with no network says so',
      build: () {
        when(() => loginUseCase(any()))
            .thenAnswer((_) async => const Left(NetworkFailure(kNoConnectionMessage)));
        return buildBloc();
      },
      act: (bloc) => bloc.add(const LoginRequested(tenant: 'demo', username: 'x', password: 'p')),
      expect: () => [
        AuthLoading(),
        const AuthError(kNoConnectionMessage, reason: AuthErrorReason.noInternet),
      ],
    );
  });
}
