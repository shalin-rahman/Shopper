import 'dart:async';

import 'package:bloc_test/bloc_test.dart';
import 'package:dartz/dartz.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shopper_mobile/core/bloc/auth/auth_bloc.dart';
import 'package:shopper_mobile/core/usecase/usecase.dart';
import 'package:shopper_mobile/domain/entities/auth_token.dart';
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
    registerFallbackValue(NoParams());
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
        when(() => authRepository.isLoggedIn()).thenAnswer((_) async => const Right(true));
        return buildBloc();
      },
      act: (bloc) => bloc.add(AuthStatusChecked()),
      expect: () => [AuthAuthenticated()],
    );

    blocTest<AuthBloc, AuthState>(
      'emits AuthUnauthenticated when AuthStatusChecked finds no session',
      build: () {
        when(() => authRepository.isLoggedIn()).thenAnswer((_) async => const Right(false));
        return buildBloc();
      },
      act: (bloc) => bloc.add(AuthStatusChecked()),
      expect: () => [const AuthUnauthenticated()],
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
  });
}
