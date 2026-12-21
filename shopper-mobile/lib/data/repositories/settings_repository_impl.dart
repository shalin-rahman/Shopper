import 'dart:async';
import 'package:dartz/dartz.dart' hide Order;
import '../../core/error/failures.dart';
import '../../domain/entities/settings.dart';
import '../../domain/repositories/settings_repository.dart';
import '../../data/sources/local/preferences/app_preferences.dart';

import '../sources/remote/api_client.dart';

class SettingsRepositoryImpl implements SettingsRepository {
  final AppPreferences preferences;
  final ApiClient? apiClient;
  final StreamController<AppSettings> _controller =
      StreamController<AppSettings>.broadcast();

  SettingsRepositoryImpl(this.preferences, [this.apiClient]);

  @override
  Future<Either<Failure, AppSettings>> getSettings() async {
    try {
      if (apiClient != null && await preferences.isLoggedIn()) {
        await apiClient!.fetchTenantSettings();
      }
      final settings = await preferences.getSettings();
      return Right(settings);
    } catch (e) {
      return Left(CacheFailure('Failed to load settings: ${e.toString()}'));
    }
  }

  @override
  Future<Either<Failure, void>> updateSettings(AppSettings settings) async {
    try {
      await preferences.saveSettings(settings);
      if (!_controller.isClosed) {
        _controller.add(settings);
      }
      return const Right(null);
    } catch (e) {
      return Left(CacheFailure('Failed to save settings: ${e.toString()}'));
    }
  }

  @override
  Future<Either<Failure, void>> resetSettings() async {
    const defaults = AppSettings();
    return updateSettings(defaults);
  }

  @override
  Stream<AppSettings> watchSettings() => _controller.stream;

  void dispose() {
    _controller.close();
  }
}
