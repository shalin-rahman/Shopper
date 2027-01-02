import 'dart:async';
import 'dart:convert';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import '../../../../domain/entities/auth_token.dart';
import '../../../../domain/entities/settings.dart';
import '../database/app_database.dart';

class AppPreferences {
  static const String _authTokenKey = 'auth_token';
  static const String tenantCodeKey = 'tenant_code';
  static const String _lastTenantCodeKey = 'last_tenant_code';
  static const String _branchIdKey = 'branch_id';
  static const String _defaultVatRateKey = 'default_vat_rate_pct';
  static const String _saleLineDecimalsKey = 'sale_line_decimals';
  static const String _pricesIncludeVatKey = 'prices_include_vat';
  static const String _billTotalDecimalsKey = 'bill_total_decimals';
  static const String _shopPapersKey = 'shop_papers';
  static const String _usernameKey = 'username';
  static const String _tillCustomersKey = 'till_customers';
  static const String _discountLimitKey = 'cashier_discount_limit_pct';
  static const String _buyerNumberFromKey = 'buyer_number_from';
  static const String _banglaQrKey = 'bangla_qr';
  static const String _catalogTimeKey = 'catalog_time';
  // A new name makes the next download a whole one: needed when products get a field (4: serial numbers).
  static const String _catalogSinceKey = 'catalog_since_4';
  static const String _catalogSinceBranchKey = 'catalog_since_branch';
  static const String _catalogNoteHoursKey = 'catalog_note_hours';
  static const String _catalogWarnHoursKey = 'catalog_warn_hours';
  static const String _phoneSaleDaysKey = 'phone_sale_days';
  static const String _saleCleanupDayKey = 'sale_cleanup_day';
  static const String _salesRemovedBeforeKey = 'sales_removed_before';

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

  int _shopSession = 0;

  /// Changes at logout and on a change of shop: a download begun before that must not be kept.
  int get shopSession => _shopSession;

  // Tenant & Branch Context
  Future<String?> getTenantCode() async =>
      _sharedPreferences.getString(tenantCodeKey);

  Future<void> setTenantCode(String tenant) async {
    final trimmed = tenant.trim();
    // Another shop: its products were never downloaded here.
    if (trimmed != _sharedPreferences.getString(tenantCodeKey)) {
      _shopSession++;
      await _sharedPreferences.remove(_catalogTimeKey);
      await setCatalogSince(null, null);
      await _clearPhoneSales();
    }
    if (trimmed.isEmpty) {
      await _sharedPreferences.remove(tenantCodeKey);
    } else {
      await _sharedPreferences.setString(tenantCodeKey, trimmed);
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

  /// Whether this shop's prices have their VAT inside.
  Future<bool> getPricesIncludeVat() async => _sharedPreferences.getBool(_pricesIncludeVatKey) ?? false;

  Future<void> setPricesIncludeVat(bool value) async {
    await _sharedPreferences.setBool(_pricesIncludeVatKey, value);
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

  /// Older versions kept the customers here. Moves them to [database]; once, as the key then goes.
  Future<void> moveTillCustomers(AppDatabase database) async {
    final text = _sharedPreferences.getString(_tillCustomersKey);
    if (text == null) return;
    await database.replaceCustomers(json.decode(text) as List<dynamic>);
    await _sharedPreferences.remove(_tillCustomersKey);
  }

  Future<double?> getDiscountLimit() async => _sharedPreferences.getDouble(_discountLimitKey);

  Future<void> setDiscountLimit(double percent) async {
    await _sharedPreferences.setDouble(_discountLimitKey, percent);
  }

  /// The text inside the shop's own Bangla QR; empty when it has none.
  Future<String> getBanglaQr() async => _sharedPreferences.getString(_banglaQrKey) ?? '';

  Future<void> setBanglaQr(String text) async {
    await _sharedPreferences.setString(_banglaQrKey, text);
  }

  Future<double?> getBuyerNumberFrom() async => _sharedPreferences.getDouble(_buyerNumberFromKey);

  Future<void> setBuyerNumberFrom(double total) async {
    await _sharedPreferences.setDouble(_buyerNumberFromKey, total);
  }

  /// When all products of this shop were last downloaded and saved; null when they never were.
  Future<DateTime?> getCatalogTime() async => DateTime.tryParse(_sharedPreferences.getString(_catalogTimeKey) ?? '');

  Future<void> setCatalogTime(DateTime time) async {
    await _sharedPreferences.setString(_catalogTimeKey, time.toUtc().toIso8601String());
  }

  /// The server's time of the last download of the catalog and the branch it was for;
  /// null when the next download must be a full one.
  ({String since, String? branch})? get catalogSince {
    final since = _sharedPreferences.getString(_catalogSinceKey);
    if (since == null) return null;
    return (since: since, branch: _sharedPreferences.getString(_catalogSinceBranchKey));
  }

  Future<void> setCatalogSince(String? since, String? branch) async {
    if (since == null) {
      await _sharedPreferences.remove(_catalogSinceKey);
    } else {
      await _sharedPreferences.setString(_catalogSinceKey, since);
    }
    if (branch == null) {
      await _sharedPreferences.remove(_catalogSinceBranchKey);
    } else {
      await _sharedPreferences.setString(_catalogSinceBranchKey, branch);
    }
  }

  /// After this many hours the till shows how old its prices are.
  Future<int> getCatalogNoteHours() async => _sharedPreferences.getInt(_catalogNoteHoursKey) ?? 1;

  /// After this many hours the till warns about them.
  Future<int> getCatalogWarnHours() async => _sharedPreferences.getInt(_catalogWarnHoursKey) ?? 24;

  Future<void> setCatalogHours(int note, int warn) async {
    await _sharedPreferences.setInt(_catalogNoteHoursKey, note);
    await _sharedPreferences.setInt(_catalogWarnHoursKey, warn);
  }

  /// Days a sent sale stays on this phone; 0 is always, null when the shop's setting was never read.
  int? get phoneSaleDays => _sharedPreferences.getInt(_phoneSaleDaysKey);

  Future<void> setPhoneSaleDays(int days) async {
    await _sharedPreferences.setInt(_phoneSaleDaysKey, days);
  }

  /// The day old sales were last removed, `yyyy-MM-dd`.
  String? get saleCleanupDay => _sharedPreferences.getString(_saleCleanupDayKey);

  Future<void> setSaleCleanupDay(String day) async {
    await _sharedPreferences.setString(_saleCleanupDayKey, day);
  }

  /// Sent sales from before this moment are gone from this phone; null when none were removed.
  DateTime? get salesRemovedBefore => DateTime.tryParse(_sharedPreferences.getString(_salesRemovedBeforeKey) ?? '');

  Future<void> setSalesRemovedBefore(DateTime time) async {
    await _sharedPreferences.setString(_salesRemovedBeforeKey, time.toUtc().toIso8601String());
  }

  Future<void> _clearPhoneSales() async {
    await _sharedPreferences.remove(_phoneSaleDaysKey);
    await _sharedPreferences.remove(_saleCleanupDayKey);
    await _sharedPreferences.remove(_salesRemovedBeforeKey);
  }

  Future<void> clearTenantContext() async {
    _shopSession++;
    await setCatalogSince(null, null);
    await _sharedPreferences.remove(tenantCodeKey);
    await _sharedPreferences.remove(_branchIdKey);
    await _sharedPreferences.remove(_defaultVatRateKey);
    await _sharedPreferences.remove(_saleLineDecimalsKey);
    await _sharedPreferences.remove(_pricesIncludeVatKey);
    await _sharedPreferences.remove(_billTotalDecimalsKey);
    await _sharedPreferences.remove(_shopPapersKey);
    await _sharedPreferences.remove(_tillCustomersKey);
    await _sharedPreferences.remove(_discountLimitKey);
    await _sharedPreferences.remove(_buyerNumberFromKey);
    await _sharedPreferences.remove(_banglaQrKey);
    await _sharedPreferences.remove(_catalogTimeKey);
    await _sharedPreferences.remove(_catalogNoteHoursKey);
    await _sharedPreferences.remove(_catalogWarnHoursKey);
    await _clearPhoneSales();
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
