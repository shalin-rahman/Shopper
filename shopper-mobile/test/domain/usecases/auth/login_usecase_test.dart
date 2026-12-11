import 'package:flutter_test/flutter_test.dart';
import 'package:shopper_mobile/domain/usecases/auth/login_usecase.dart';

void main() {
  LoginParams params(String tenant) =>
      LoginParams(tenant: tenant, username: 'cashier', password: 'secret');

  test('valid shop code passes', () {
    expect(params('acme').validate().isValid, isTrue);
  });

  test('empty shop code reports only the required error', () {
    final result = params('  ').validate();
    expect(result.isValid, isFalse);
    expect(result.errors, ['Shop code is required']);
  });

  test('shop code with a host or path is rejected', () {
    final result = params('evil.com/#').validate();
    expect(result.isValid, isFalse);
    expect(result.errors.single, contains('Shop code'));
  });
}
