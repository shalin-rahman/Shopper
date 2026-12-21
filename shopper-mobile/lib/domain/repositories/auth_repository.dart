import 'package:dartz/dartz.dart' hide Order;
import '../../core/error/failures.dart';
import '../entities/owner_shop.dart';
import '../entities/user.dart';
import 'package:shopper_mobile/domain/entities/auth_token.dart';

// offlineOnly: the token has expired and there is no network, so the POS
// keeps selling and queues sales until the user signs in again.
enum SessionStatus { active, offlineOnly, none }

abstract class AuthRepository {
  Future<Either<Failure, AuthToken>> login({
    required String tenant,
    required String username,
    required String password,
  });

  // Platform owner sign-in with no shop: lists the shops the owner can open.
  Future<Either<Failure, List<OwnerShop>>> ownerShops({
    required String username,
    required String password,
  });

  // discardUnsynced deletes sales and stock changes that never reached the server.
  Future<Either<Failure, void>> logout({bool discardUnsynced = false});

  Future<Either<Failure, User>> getCurrentUser();

  Future<Either<Failure, AuthToken>> refreshToken(String refreshToken);

  Future<Either<Failure, SessionStatus>> sessionStatus();

  Stream<bool> get authStateChanges;
}
