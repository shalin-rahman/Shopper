import 'dart:async';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:equatable/equatable.dart';
import '../../../domain/repositories/auth_repository.dart';
import '../../../domain/usecases/auth/login_usecase.dart';
import '../../../domain/usecases/auth/logout_usecase.dart';
import '../../../core/error/failures.dart';

// Events
abstract class AuthEvent extends Equatable {
  const AuthEvent();

  @override
  List<Object?> get props => [];
}

class LoginRequested extends AuthEvent {
  final String tenant;
  final String username;
  final String password;

  const LoginRequested({
    required this.tenant,
    required this.username,
    required this.password,
  });

  @override
  List<Object?> get props => [tenant, username, password];
}

class LogoutRequested extends AuthEvent {
  final bool discardUnsynced;

  const LogoutRequested({this.discardUnsynced = false});

  @override
  List<Object?> get props => [discardUnsynced];
}

class AuthStatusChecked extends AuthEvent {}

class _AuthSessionExpired extends AuthEvent {}

// States
abstract class AuthState extends Equatable {
  const AuthState();

  @override
  List<Object?> get props => [];
}

class AuthInitial extends AuthState {}

class AuthLoading extends AuthState {}

class AuthAuthenticated extends AuthState {}

// Token expired with no network at start-up: sales queue locally; the first
// online call ends the session and asks the user to sign in to sync.
class AuthOfflineOnly extends AuthAuthenticated {}

// Still signed in: logout was refused, for example because sales are not synced.
class AuthLogoutBlocked extends AuthAuthenticated {
  final String message;

  AuthLogoutBlocked(this.message);

  @override
  List<Object?> get props => [message];
}

class AuthUnauthenticated extends AuthState {
  final bool sessionExpired;

  const AuthUnauthenticated({this.sessionExpired = false});

  @override
  List<Object?> get props => [sessionExpired];
}

class AuthError extends AuthState {
  final String message;

  const AuthError(this.message);

  @override
  List<Object?> get props => [message];
}

// BLoC
class AuthBloc extends Bloc<AuthEvent, AuthState> {
  final LoginUseCase loginUseCase;
  final LogoutUseCase logoutUseCase;
  final AuthRepository authRepository;
  late final StreamSubscription<bool> _authSubscription;

  AuthBloc({
    required this.loginUseCase,
    required this.logoutUseCase,
    required this.authRepository,
  }) : super(AuthInitial()) {
    on<LoginRequested>(_onLoginRequested);
    on<LogoutRequested>(_onLogoutRequested);
    on<AuthStatusChecked>(_onAuthStatusChecked);
    on<_AuthSessionExpired>(_onAuthSessionExpired);

    _authSubscription = authRepository.authStateChanges.listen((loggedIn) {
      if (!loggedIn && state is AuthAuthenticated) {
        add(_AuthSessionExpired());
      }
    });
  }

  Future<void> _onLoginRequested(
    LoginRequested event,
    Emitter<AuthState> emit,
  ) async {
    emit(AuthLoading());

    final result = await loginUseCase(
      LoginParams(
        tenant: event.tenant,
        username: event.username,
        password: event.password,
      ),
    );

    result.fold(
      (failure) {
        if (failure is ValidationFailure) {
          emit(AuthError(failure.errors?.isNotEmpty == true
              ? failure.errors!.first
              : failure.message));
        } else {
          emit(AuthError(failure.message));
        }
      },
      (_) => emit(AuthAuthenticated()),
    );
  }

  Future<void> _onLogoutRequested(
    LogoutRequested event,
    Emitter<AuthState> emit,
  ) async {
    // Leaving AuthAuthenticated stops the session listener reading this logout as an expiry.
    emit(AuthLoading());

    final result = await logoutUseCase(
      LogoutParams(discardUnsynced: event.discardUnsynced),
    );

    result.fold(
      (failure) => emit(AuthLogoutBlocked(failure.message)),
      (_) => emit(const AuthUnauthenticated()),
    );
  }

  Future<void> _onAuthStatusChecked(
    AuthStatusChecked event,
    Emitter<AuthState> emit,
  ) async {
    final result = await authRepository.sessionStatus();
    result.fold(
      (_) => emit(const AuthUnauthenticated()),
      (status) => emit(switch (status) {
        SessionStatus.active => AuthAuthenticated(),
        SessionStatus.offlineOnly => AuthOfflineOnly(),
        SessionStatus.none => const AuthUnauthenticated(),
      }),
    );
  }

  void _onAuthSessionExpired(
    _AuthSessionExpired event,
    Emitter<AuthState> emit,
  ) {
    emit(const AuthUnauthenticated(sessionExpired: true));
  }

  @override
  Future<void> close() async {
    await _authSubscription.cancel();
    return super.close();
  }
}
