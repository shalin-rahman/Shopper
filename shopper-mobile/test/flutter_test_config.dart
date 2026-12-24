import 'dart:async';

import 'package:shopper_mobile/core/config/api_config.dart';

/// Flutter runs this before every test file. The app itself has no default address.
Future<void> testExecutable(FutureOr<void> Function() testMain) async {
  ApiConfig.urlTemplate = 'https://{tenant}.shop.example/api';
  await testMain();
}
