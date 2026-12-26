import 'dart:async';
import 'dart:convert';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import '../../../../domain/entities/auth_token.dart';
import '../../../../domain/entities/settings.dart';

class AppPreferences {
  static const String _authTokenKey = 'auth_token';
  static const String _tenantCodeKey = 'tenant_code';
  static const String _lastTenantCodeKey = 'last_tenant_code';
  static const String _branchIdKey = 'branch_id';
  static const String _defaultVatRateKey = 'default_vat_rate_pct';
  static const String _saleLineDecimalsKey = 'sale_line_decimals';
  static const String _billTotalDecimalsKey = 'bill_total_decimals';
  static const String _shopPapersKey = 'shop_papers';
  static const String _usernameKey = 'username';
  static const String _tillCustomersKey = 'till_customers';
  static const String _discountLimitKey = 'cashier_discount_limit_pct';

  static const String _themeModeKey = 'theme_mode';
  static const String _languageKey = 'language';
  static const String _biometricEnabledKey = 'biometric_enabled';
  static const String _notificationsEnabledKey = 'notifications_enabled';
  static const String _soundEnabledKey = 'sound_enabled';
  static const String _vibrationEnabledKey = 'vibration_enabled';
  static const String _autoSyncEnabledKey = 'auto_sync_enabled';
  static const String _syncIntervalKey = 'sync_interval_minutes';
  static const String _paperWidthKey = 'paper_width_mm';

  final SharedPreferences _sharedPreferences;
  final FlutterSecureStorage _secureStorage;
  final StreamController<void> _sessionInvalidatedController =
      StreamController<void>.broadcast();

  AppPreferences(this._sharedPreferences, this._secureStorage);

  Stream<void> get sessionInvalidated => _sessionInvalidatedController.stream;

  // Tenant & Branch Context
  Future<String?> getTenantCode() async =>
      _sharedPreferences.getString(_tenantCodeKey);

  Future<void> setTenantCode(String tenant) async {
    final trimmed = tenant.trim();
    if (trimmed.isEmpty) {
      await _sharedPreferences.remove(_tenantCodeKey);
    } else {
      await _sharedPreferences.setString(_tenantCodeKey, trimmed);
    }
  }

  Future<String?> getLastTenantCode() async =>
      _sharedPreferences.getString(_lastTenantCodeKey);

  Future<void> setLastTenantCode(String? tenant) async {
    final trimmed = tenant?.trim() ?? '';
    if (trimmed.isEmpty) {
      await _sharedPreferences.remove(_lastTenantCodeKey);
    } else {
      await _sharedPreferences.setString(_lastTenantCodeKey, trimmed);
    }
  }

  Future<String?> getBranchId() async =>
      _sharedPreferences.getString(_branchIdKey);

  Future<void> setBranchId(String? branchId) async {
    if (branchId == null || branchId.isEmpty) {
      await _sharedPreferences.remove(_branchIdKey);
    } else {
      await _sharedPreferences.setString(_branchIdKey, branchId);
    }
  }

  Future<double> getDefaultVatRate() async =>
      _sharedPreferences.getDouble(_defaultVatRateKey) ?? 0.0;

  Future<void> setDefaultVatRate(double rate) async {
    await _sharedPreferences.setDouble(_defaultVatRateKey, rate);
  }

  /// The decimals this shop rounds a sale line to: 0, 1 or 2.
  Future<int> getSaleLineDecimals() async => _sharedPreferences.getInt(_saleLineDecimalsKey) ?? 2;

  Future<void> setSaleLineDecimals(int decimals) async {
    await _sharedPreferences.setInt(_saleLineDecimalsKey, decimals);
  }

  /// The decimals this shop rounds the total of a bill to: 0, 1 or 2.
  Future<int> getBillTotalDecimals() async => _sharedPreferences.getInt(_billTotalDecimalsKey) ?? 2;

  Future<void> setBillTotalDecimals(int decimals) async {
    await _sharedPreferences.setInt(_billTotalDecimalsKey, decimals);
  }

  /// What the shop prints on a receipt, by language: name, header, payment and footer.
  Future<Map<String, dynamic>?> getShopPapers() async {
    final text = _sharedPreferences.getString(_shopPapersKey);
    return text == null ? null : json.decode(text) as Map<String, dynamic>;
  }

  Future<void> setShopPapers(Map<String, dynamic> papers) async {
    await _sharedPreferences.setString(_shopPapersKey, json.encode(papers));
  }

  Future<List<Map<String, dynamic>>?> getTillCustomers() async {
    final text = _sharedPreferences.getString(_tillCustomersKey);
    return text == null ? null : (json.decode(text) as List).cast<Map<String, dynamic>>();
  }

  Future<void> setTillCustomers(List<dynamic> customers) async {
    await _sharedPreferences.setString(_tillCustomersKey, json.encode(customers));
  }

  Future<double?> getDiscountLimit() async => _sharedPreferences.getDouble(_discountLimitKey);

  Future<void> setDiscountLimit(double percent) async {
    await _sharedPreferences.setDouble(_discountLimitKey, percent);
  }

  Future<void> clearTenantContext() async {
    await _sharedPreferences.remove(_tenantCodeKey);
    await _sharedPreferences.remove(_branchIdKey);
    await _sharedPreferences.remove(_defaultVatRateKey);
    await _sharedPreferences.remove(_saleLineDecimalsKey);
    await _sharedPreferences.remove(_billTotalDecimalsKey);
    await _sharedPreferences.remove(_shopPapersKey);
    await _sharedPreferences.remove(_tillCustomersKey);
    await _sharedPreferences.remove(_discountLimitKey);
  }

  Future<String?> getUsername() async =>
      _sharedPreferences.getString(_usernameKey);

  Future<void> setUsername(String username) async {
    await _sharedPreferences.setString(_usernameKey, username);
  }

  // Auth Token Management
  Future<void> saveAuthToken(AuthToken token) async {
    final tokenJson = json.encode({
      'access_token': token.accessToken,
      'refresh_token': token.refreshToken,
      'expires_at': token.expiresAt?.toIso8601String(),
      'token_type': token.tokenType,
    });

    await _secureStorage.write(key: _authTokenKey, value: tokenJson);
  }

  Future<AuthToken?> getAuthToken() async {
    final tokenJson = await _secureStorage.read(key: _authTokenKey);
    if (tokenJson == null) return null;

    try {
      final tokenData = json.decode(tokenJson);
      return AuthToken(
        accessToken: tokenData['access_token'],
        refreshToken: tokenData['refresh_token'],
        expiresAt: tokenData['expires_at'] != null
            ? DateTime.parse(tokenData['expires_at'])
            : null,
        tokenType: tokenData['token_type'] ?? 'Bearer',
      );
    } catch (e) {
      return null;
    }
  }

  Future<void> clearAuthToken({bool notify = true}) async {
    await _secureStorage.delete(key: _authTokenKey);
    await _sharedPreferences.remove(_usernameKey);
    if (notify && !_sessionInvalidatedController.isClosed) {
      _sessionInvalidatedController.add(null);
    }
  }

  Future<bool> isLoggedIn() async {
    final token = await getAuthToken();
    if (token == null) return false;
    if (token.isExpired) {
      await clearAuthToken(notify: false);
      return false;
    }
    return true;
  }

  // Settings Management
  Future<void> saveSettings(AppSettings settings) async {
    await _sharedPreferences.setString(_themeModeKey, settings.themeMode.value);
    await _sharedPreferences.setString(_languageKey, settings.language.value);
    await _sharedPreferences.setBool(_biometricEnabledKey, settings.enableBiometric);
    await _sharedPreferences.setBool(_notificationsEnabledKey, settings.enableNotifications);
    await _sharedPreferences.setBool(_soundEnabledKey, settings.enableSound);
    await _sharedPreferences.setBool(_vibrationEnabledKey, settings.enableVibration);
    await _sharedPreferences.setBool(_autoSyncEnabledKey, settings.autoSync);
    await _sharedPreferences.setInt(_syncIntervalKey, settings.syncIntervalMinutes);
    await _sharedPreferences.setInt(_paperWidthKey, settings.paperWidthMm);
  }

  Future<AppSettings> getSettings() async {
    return AppSettings(
      themeMode: ThemeMode.fromString(
        _sharedPreferences.getString(_themeModeKey) ?? ThemeMode.system.value,
      ),
      language: Language.fromString(
        _sharedPreferences.getString(_languageKey) ?? Language.english.value,
      ),
      enableBiometric: _sharedPreferences.getBool(_biometricEnabledKey) ?? false,
      enableNotifications: _sharedPreferences.getBool(_notificationsEnabledKey) ?? true,
      enableSound: _sharedPreferences.getBool(_soundEnabledKey) ?? true,
      enableVibration: _sharedPreferences.getBool(_vibrationEnabledKey) ?? true,
      autoSync: _sharedPreferences.getBool(_autoSyncEnabledKey) ?? true,
      syncIntervalMinutes: _sharedPreferences.getInt(_syncIntervalKey) ?? 15,
      paperWidthMm: _sharedPreferences.getInt(_paperWidthKey) ?? 58,
    );
  }

  // Clear all data
  Future<void> clearAll() async {
    await _sharedPreferences.clear();
    await _secureStorage.deleteAll();
  }
}
