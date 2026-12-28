import 'package:dartz/dartz.dart' hide Order;
import 'package:equatable/equatable.dart';
import '../../../core/error/failures.dart';
import '../../../core/usecase/usecase.dart';
import '../../repositories/auth_repository.dart';

class LogoutParams extends Equatable {
  final bool discardUnsynced;

  const LogoutParams({this.discardUnsynced = false});

  @override
  List<Object?> get props => [discardUnsynced];
}

class LogoutUseCase implements UseCase<void, LogoutParams> {
  final AuthRepository repository;

  LogoutUseCase(this.repository);

  @override
  Future<Either<Failure, void>> call(LogoutParams params) async {
    return await repository.logout(discardUnsynced: params.discardUnsynced);
  }
}
