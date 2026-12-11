import 'package:dartz/dartz.dart' hide Order;
import 'package:equatable/equatable.dart';
import 'package:shopper_mobile/domain/entities/auth_token.dart';
import '../../../core/config/api_config.dart';
import '../../../core/error/failures.dart';
import '../../../core/usecase/usecase.dart';
import '../../../core/validation/validation.dart';
import '../../repositories/auth_repository.dart';

class LoginParams extends Equatable {
  final String tenant;
  final String username;
  final String password;

  const LoginParams({
    required this.tenant,
    required this.username,
    required this.password,
  });

  /// Validates the login parameters
  ValidationResult validate() {
    final List<ValidationResult> validations = [
      ValidationUtils.validateRequired(tenant, 'Shop code'),
      if (tenant.trim().isNotEmpty && !ApiConfig.isValidTenantCode(tenant.trim()))
        ValidationResult.invalid(['Shop code may use only letters, digits and hyphens']),
      ValidationUtils.validateRequired(username, 'Username'),
      ValidationUtils.validateRequired(password, 'Password'),
      ValidationUtils.validateMaxLength(password, 128, 'Password'),
    ];

    ValidationResult result = ValidationResult.valid();
    for (final validation in validations) {
      result = result.merge(validation);
    }

    return result;
  }

  @override
  List<Object?> get props => [tenant, username, password];
}

class LoginUseCase implements UseCase<AuthToken, LoginParams> {
  final AuthRepository repository;

  LoginUseCase(this.repository);

  @override
  Future<Either<Failure, AuthToken>> call(LoginParams params) async {
    final validation = params.validate();
    if (!validation.isValid) {
      return Left(ValidationFailure(validation.errors));
    }

    return await repository.login(
      tenant: params.tenant.trim(),
      username: params.username.trim(),
      password: params.password,
    );
  }
}
