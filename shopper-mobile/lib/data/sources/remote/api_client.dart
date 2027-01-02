import 'dart:async';
import 'dart:convert';
import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:dartz/dartz.dart' hide Order;
import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import '../../../core/config/api_config.dart';
import '../../../core/error/failures.dart';
import '../../../core/validation/validation.dart';
import '../../../domain/entities/auth_token.dart';
import '../../../domain/entities/owner_shop.dart';
import '../../../domain/entities/product.dart';
import '../local/database/app_database.dart' show AppDatabase;
import 'pos_catalog.dart';
import '../local/preferences/app_preferences.dart';

// Fixed here, but set with the gateway's 100 seconds in mind (infra/render/nginx.conf): change them together.

/// A request without an answer fails after this long, so no screen waits forever.
const kRequestTimeout = Duration(seconds: 20);

/// For sign-in, the catalog and what this phone sends: a sleeping server needs about a minute
/// to wake, and giving up on a save that still goes through would send it twice.
const kSlowRequestTimeout = Duration(seconds: 75);

class ApiClient {
  final http.Client client;
  final AppPreferences preferences;
  final Connectivity connectivity;
  final AppDatabase? database;

  /// Run after sales have reached the server.
  Future<void> Function()? afterSync;

  ApiClient({
    required this.client,
    required this.preferences,
    required this.connectivity,
    this.database,
  });

  static double toDouble(dynamic v) =>
      v is num ? v.toDouble() : double.tryParse('$v') ?? 0;

  static Map<String, dynamic> decodeJwtPayload(String token) {
    final parts = token.split('.');
    if (parts.length != 3) {
      throw const FormatException('Invalid JWT format');
    }
    final normalized = base64Url.normalize(parts[1]);
    final decoded = utf8.decode(base64Url.decode(normalized));
    final payload = json.decode(decoded);
    if (payload is! Map<String, dynamic>) {
      throw const FormatException('Invalid JWT payload');
    }
    return payload;
  }

  Future<String> _base([String? tenantOverride]) async {
    final tenant = (tenantOverride ?? await preferences.getTenantCode())?.trim() ?? '';
    return '${ApiConfig.baseFor(tenant)}/v1';
  }

  Future<bool> _isConnected() async {
    final result = await connectivity.checkConnectivity();
    return result != ConnectivityResult.none;
  }

  Future<bool> isOnline() => _isConnected();

  Future<Map<String, String>> _getHeaders({
    String? tenantOverride,
    bool includeAuth = true,
  }) async {
    final token = includeAuth ? await preferences.getAuthToken() : null;
    final tenant = (tenantOverride ?? await preferences.getTenantCode())?.trim();
    final branchId = includeAuth ? (await preferences.getBranchId())?.trim() : null;
    return {
      'Content-Type': 'application/json',
      'Accept': 'application/json',
      if (token != null) 'Authorization': 'Bearer ${token.accessToken}',
      if (tenant != null && tenant.isNotEmpty) 'X-Shopper-Tenant': tenant,
      if (branchId != null && branchId.isNotEmpty) 'X-Shopper-Branch': branchId,
    };
  }

  Future<bool> _hasExpiredStoredToken({bool clear = true}) async {
    final token = await preferences.getAuthToken();
    if (token != null && token.isExpired) {
      if (clear) await preferences.clearAuthToken();
      return true;
    }
    return false;
  }

  @visibleForTesting
  Future<Map<String, String>> buildHeaders() => _getHeaders();

  Future<Either<Failure, T>> _handleResponse<T>(
    http.Response response,
    T Function(Map<String, dynamic>) fromJson, {
    bool validateResponse = true,
    bool hadAuthToken = false,
  }) async {
    try {
      final rawBody = utf8.decode(response.bodyBytes);
      if (response.statusCode >= 200 && response.statusCode < 300) {
        final data = json.decode(rawBody);
        if (data is! Map<String, dynamic>) {
          return const Left(ServerFailure('Unexpected response format'));
        }

        if (validateResponse) {
          final validationResult = _validateApiResponse(data, T.toString());
          if (!validationResult.isValid) {
            return Left(ValidationFailure(validationResult.errors));
          }
        }

        final result = fromJson(data);
        return Right(result);
      } else if (response.statusCode == 401) {
        if (hadAuthToken) {
          await preferences.clearAuthToken();
        }
        return const Left(AuthFailure('Authentication failed'));
      } else if (response.statusCode == 429) {
        // The gateway's own limit answers with a web page and no time.
        final seconds = int.tryParse(response.headers['retry-after'] ?? '');
        return Left(RateLimitFailure('Too many tries. Wait a little, then try again.',
            minutes: seconds == null ? null : (seconds / 60).ceil()));
      } else {
        final error = json.decode(rawBody);
        final message = (error is Map<String, dynamic>)
            ? (error['detail'] ?? error['message'] ?? 'Unknown error occurred').toString()
            : 'Unknown error occurred';
        return Left(ServerFailure(message, code: response.statusCode.toString()));
      }
    } catch (e) {
      return Left(ServerFailure('Failed to parse response: ${e.toString()}'));
    }
  }

  ValidationResult _validateApiResponse(Map<String, dynamic> data, String type) {
    final List<ValidationResult> validations = [
      ValidationUtils.validateRequired(data.toString(), 'API response data'),
    ];

    if (type == 'AuthToken') {
      final token = data['access_token'];
      validations.add(ValidationUtils.validateRequired(token?.toString(), 'access_token'));
      if (token is String) {
        final tokenRegex = RegExp(r'^[A-Za-z0-9-_]+\.[A-Za-z0-9-_]+\.[A-Za-z0-9-_]*$');
        if (!tokenRegex.hasMatch(token)) {
          validations.add(ValidationResult.invalid(['Invalid access token format']));
        }
      }
    }

    ValidationResult result = ValidationResult.valid();
    for (final validation in validations) {
      result = result.merge(validation);
    }
    return result;
  }

  // Auth endpoints
  Future<Either<Failure, AuthToken>> login({
    required String tenant,
    required String username,
    required String password,
  }) async {
    if (!await _isConnected()) {
      return const Left(NetworkFailure(kNoConnectionMessage));
    }

    final trimmedTenant = tenant.trim();
    if (trimmedTenant.isEmpty) {
      return Left(ValidationFailure(const ['Shop code is required']));
    }

    try {
      final headers = await _getHeaders(
        tenantOverride: trimmedTenant,
        includeAuth: false,
      );
      final response = await client.post(
        Uri.parse('${await _base(trimmedTenant)}/tenant/auth/login'),
        headers: headers,
        body: json.encode({
          'username': username.trim(),
          'password': password,
        }),
      ).timeout(kSlowRequestTimeout);

      final parsed = await _handleResponse(
        response,
        (data) {
          final accessToken = data['access_token'] as String;
          final payload = decodeJwtPayload(accessToken);
          final exp = payload['exp'];
          final expiresAt = exp is num
              ? DateTime.fromMillisecondsSinceEpoch(exp.toInt() * 1000, isUtc: true).toLocal()
              : DateTime.now().add(const Duration(minutes: 60));
          return AuthToken(
            accessToken: accessToken,
            refreshToken: null,
            expiresAt: expiresAt,
            tokenType: data['token_type']?.toString() ?? 'Bearer',
          );
        },
        hadAuthToken: false,
      );

      return await parsed.fold(
        (failure) async => Left(failure),
        (token) async {
          await preferences.setTenantCode(trimmedTenant);
          return Right(token);
        },
      );
    } catch (e) {
      return Left(NetworkFailure('Network error: ${e.toString()}'));
    }
  }

  // Platform owner: the owner token stays in memory and is never stored.
  Future<Either<Failure, List<OwnerShop>>> ownerShops({
    required String username,
    required String password,
  }) async {
    if (!await _isConnected()) {
      return const Left(NetworkFailure(kNoConnectionMessage));
    }
    const jsonHeaders = {'Content-Type': 'application/json', 'Accept': 'application/json'};
    final base = '${ApiConfig.platformBase()}/v1/admin';
    try {
      final login = await client.post(
        Uri.parse('$base/login'),
        headers: jsonHeaders,
        body: json.encode({'username': username.trim(), 'password': password}),
      ).timeout(kSlowRequestTimeout);
      final token = await _handleResponse(
        login,
        (data) => data['access_token'] as String,
        validateResponse: false,
      );
      return await token.fold(
        (failure) async => Left(failure),
        (accessToken) async {
          final list = await client.get(
            Uri.parse('$base/tenants'),
            headers: {...jsonHeaders, 'Authorization': 'Bearer $accessToken'},
          ).timeout(kRequestTimeout);
          return _handleResponse(
            list,
            (data) => [
              for (final row in (data['items'] as List? ?? const []))
                if (row is Map<String, dynamic>)
                  OwnerShop(
                    code: row['subdomain']?.toString() ?? '',
                    name: (row['display_name_en'] ?? row['subdomain'] ?? '').toString(),
                    status: row['status']?.toString() ?? '',
                  ),
            ],
            validateResponse: false,
          );
        },
      );
    } catch (e) {
      return Left(NetworkFailure('Network error: ${e.toString()}'));
    }
  }

  /// Settings and the catalog sync both carry the shop's rounding and how long sales stay on the phone.
  Future<void> _keepRounding(Map data) async {
    final line = data['sale_line_decimals'];
    final total = data['bill_total_decimals'];
    if (line != null) await preferences.setSaleLineDecimals(toDouble(line).toInt());
    if (total != null) await preferences.setBillTotalDecimals(toDouble(total).toInt());
    final inclusive = data['prices_include_vat'];
    if (inclusive is bool) await preferences.setPricesIncludeVat(inclusive);
    final days = int.tryParse('${data['phone_sale_days']}');
    if (days != null) await preferences.setPhoneSaleDays(days);
  }

  /// Whether the API answers. Any answer of its own does: `/v1/ping` is not a route, so the
  /// database behind it is not woken. A gateway error means the API is down.
  Future<bool> isServerReachable() async {
    if (!await _isConnected()) return false;
    try {
      final response = await client
          .get(Uri.parse('${await _base()}/ping'))
          .timeout(const Duration(seconds: 10));
      return response.statusCode < 502 || response.statusCode > 504;
    } catch (_) {
      return false;
    }
  }

  // POS Catalog Sync
  Future<Either<Failure, PosCatalog>> fetchPosCatalog({String? since}) async {
    if (!await _isConnected()) {
      return const Left(NetworkFailure(kNoConnectionMessage));
    }
    if (await _hasExpiredStoredToken()) {
      return const Left(AuthFailure('Session expired'));
    }

    try {
      final session = preferences.shopSession;
      final headers = await _getHeaders();
      final url = Uri.parse('${await _base()}/tenant/pos/sync');
      final response = await client.get(
        since == null ? url : url.replace(queryParameters: {'since': since}),
        headers: headers,
      ).timeout(kSlowRequestTimeout);

      final parsed = await _handleResponse<Map<String, dynamic>>(
        response,
        (data) => data,
        validateResponse: false,
        hadAuthToken: headers.containsKey('Authorization'),
      );

      return await parsed.fold(
        (failure) async => Left(failure),
        (data) async {
          // A logout can land between any two writes, so each one asks first.
          bool here() => preferences.shopSession == session;
          const signedOut = AuthFailure('Signed out during the download');
          if (!here()) return const Left(signedOut);
          final branchId = data['branch_id']?.toString();
          if (here() && branchId != null && branchId.isNotEmpty) {
            await preferences.setBranchId(branchId);
          }

          if (here() && data['default_vat_rate_pct'] != null) {
            await preferences.setDefaultVatRate(toDouble(data['default_vat_rate_pct']));
          }
          if (here()) await _keepRounding(data);
          // An older server does not send it: keep what is there.
          final shop = data['shop'];
          if (here() && shop is Map<String, dynamic>) await preferences.setShopPapers(shop);
          final qr = data['bangla_qr'];
          if (here() && qr is String) await preferences.setBanglaQr(qr);
          // An older server sends neither: keep what is there.
          // An older server answers `since` with everything and no `removed`.
          final removed = data['removed'];
          final full = since == null || removed is! Map;
          final customers = data['customers'];
          if (here() && customers is List) await database?.replaceCustomers(customers, whole: full);
          final cancelled = data['cancelled_invoices'];
          if (here() && cancelled is List) await database?.cancelSales([for (final id in cancelled) id.toString()]);
          final limit = double.tryParse(data['cashier_discount_limit_pct']?.toString() ?? '');
          if (here() && limit != null) await preferences.setDiscountLimit(limit);
          final note = int.tryParse(data['catalog_note_hours']?.toString() ?? '');
          final warn = int.tryParse(data['catalog_warn_hours']?.toString() ?? '');
          if (here() && note != null && warn != null) await preferences.setCatalogHours(note, warn);
          final numberFrom = double.tryParse(data['buyer_number_from']?.toString() ?? '');
          if (here() && numberFrom != null) await preferences.setBuyerNumberFrom(numberFrom);
          if (!here()) return const Left(signedOut);

          final categoryMap = <String, String>{};
          final rawCategories = data['categories'];
          if (rawCategories is List) {
            for (final c in rawCategories) {
              if (c is Map<String, dynamic> && c['id'] != null) {
                final name = c['name_en']?.toString() ?? c['name_bn']?.toString();
                if (name != null && name.isNotEmpty) {
                  categoryMap[c['id'].toString()] = name;
                }
              }
            }
          }

          final categoryIds = <String, String>{};
          final now = DateTime.now();
          final rawProducts = (data['products'] as List?) ?? const [];
          final products = rawProducts.whereType<Map<String, dynamic>>().map((p) {
            final price = toDouble(p['sell_price']);
            // No product rate: leave it null so the cart uses the shop's default VAT rate.
            final taxRate = p['vat_rate_pct'] != null ? toDouble(p['vat_rate_pct']) : null;
            final categoryId = p['category_id']?.toString();
            if (categoryId != null) categoryIds[p['id'].toString()] = categoryId;
            return Product(
              id: p['id'].toString(),
              sku: p['sku']?.toString(),
              nameEn: p['name_en']?.toString() ?? cFallbackName(p),
              nameBn: p['name_bn']?.toString(),
              barcode: p['barcode']?.toString(),
              price: price,
              sellPrice: price,
              taxRate: taxRate,
              isTaxable: (taxRate ?? 0) > 0,
              stockQuantity: toDouble(p['stock_quantity']),
              minStockLevel: p['reorder_level'] == null ? null : toDouble(p['reorder_level']),
              // An older server does not send it.
              warrantyMonths: p.containsKey('warranty_months') ? (p['warranty_months'] as int? ?? 0) : null,
              hasSerials: p['has_serials'] == true,
              unit: p['unit']?.toString(),
              allowDecimal: p['allow_decimal'] == true,
              packs: [
                for (final pack in ((p['packs'] as List?) ?? const []).whereType<Map<String, dynamic>>())
                  ProductPack.fromJson(pack),
              ],
              category: categoryId != null ? categoryMap[categoryId] : null,
              brand: p['brand']?.toString(),
              manufacturer: p['manufacturer']?.toString(),
              size: p['size']?.toString(),
              color: p['color']?.toString(),
              variantGroup: p['variant_group']?.toString(),
              isActive: (p['is_active'] as bool?) ?? true,
              createdAt: now,
              updatedAt: now,
            );
          }).toList();

          List<String> removedIds(String key) => [
                if (!full)
                  for (final id in (removed[key] as List?) ?? const []) id.toString(),
              ];
          return Right(PosCatalog(
            full: full,
            products: products,
            categoryIds: categoryIds,
            categories: categoryMap,
            removedProducts: removedIds('products'),
            removedCategories: removedIds('categories'),
            serverTime: data['server_time']?.toString(),
            branchId: branchId,
          ));
        },
      );
    } catch (e) {
      return Left(NetworkFailure('Network error: ${e.toString()}'));
    }
  }

  Future<Either<Failure, Map<String, dynamic>>> fetchTenantSettings() async {
    if (!await _isConnected()) {
      return const Left(NetworkFailure('No internet connection'));
    }
    try {
      final headers = await _getHeaders();
      final response = await client.get(
        Uri.parse('${await _base()}/tenant/settings'),
        headers: headers,
      ).timeout(kRequestTimeout);
      final parsed = await _handleResponse<Map<String, dynamic>>(
        response,
        (data) => data,
        validateResponse: false,
        hadAuthToken: headers.containsKey('Authorization'),
      );
      return await parsed.fold(
        (failure) async => Left(failure),
        (data) async {
          if (data['default_vat_rate_pct'] != null) {
            await preferences.setDefaultVatRate(toDouble(data['default_vat_rate_pct']));
          }
          await _keepRounding(data);
          return Right(data);
        },
      );
    } catch (e) {
      return Left(NetworkFailure('Network error: ${e.toString()}'));
    }
  }

  static String cFallbackName(Map<String, dynamic> p) =>
      p['name']?.toString() ?? '';

  Future<Either<Failure, Map<String, dynamic>>> offlinePunchOrders(
    List<Map<String, dynamic>> orders, {
    // Keeps an expired token, so a sync the user did not ask for never signs them out.
    bool keepSession = false,
  }) async {
    if (!await _isConnected()) {
      return const Left(NetworkFailure(kNoConnectionMessage));
    }
    if (await _hasExpiredStoredToken(clear: !keepSession)) {
      return const Left(AuthFailure('Session expired'));
    }

    try {
      final headers = await _getHeaders();
      final response = await client.post(
        Uri.parse('${await _base()}/tenant/pos/offline-punch'),
        headers: headers,
        body: json.encode(orders),
      ).timeout(kSlowRequestTimeout);

      if (response.statusCode >= 200 && response.statusCode < 300) {
        final body = json.decode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>;
        unawaited(afterSync?.call());
        return Right(body);
      } else if (response.statusCode == 401) {
        if (!keepSession && headers.containsKey('Authorization')) {
          await preferences.clearAuthToken();
        }
        return const Left(AuthFailure('Authentication failed'));
      } else {
        return Left(ServerFailure('Offline punch failed', code: response.statusCode.toString()));
      }
    } catch (e) {
      return Left(NetworkFailure('Network error: ${e.toString()}'));
    }
  }

  /// Sends one error report. False means it was not tried (offline or signed out), so keep it.
  /// A failed try is dropped, and a refusal never signs anyone out.
  Future<bool> sendError(Map<String, dynamic> report) async {
    try {
      if (!await _isConnected() || await _hasExpiredStoredToken(clear: false)) return false;
      final headers = await _getHeaders();
      if (!headers.containsKey('Authorization')) return false;
      await client
          .post(Uri.parse('${await _base()}/tenant/errors'), headers: headers, body: json.encode(report))
          .timeout(kRequestTimeout);
    } catch (_) {}
    return true;
  }

  /// Sends a shift call. The failure's code is the HTTP status.
  Future<Either<Failure, Map<String, dynamic>>> _shiftCall(
    String address, {
    Map<String, dynamic>? body,
    required bool keepSession,
  }) async {
    if (!await _isConnected()) {
      return const Left(NetworkFailure(kNoConnectionMessage));
    }
    if (await _hasExpiredStoredToken(clear: !keepSession)) {
      return const Left(AuthFailure('Session expired'));
    }
    try {
      final headers = await _getHeaders();
      final url = Uri.parse(address);
      final response = await (body == null
              ? client.get(url, headers: headers)
              : client.post(url, headers: headers, body: json.encode(body)))
          .timeout(kSlowRequestTimeout);
      if (response.statusCode >= 200 && response.statusCode < 300) {
        return Right(json.decode(utf8.decode(response.bodyBytes)) as Map<String, dynamic>);
      }
      if (response.statusCode == 401) {
        if (!keepSession && headers.containsKey('Authorization')) {
          await preferences.clearAuthToken();
        }
        return const Left(AuthFailure('Authentication failed'));
      }
      return Left(ServerFailure('Shift not saved', code: response.statusCode.toString()));
    } catch (e) {
      return Left(NetworkFailure('Network error: ${e.toString()}'));
    }
  }

  Future<Either<Failure, Map<String, dynamic>>> currentShift() async =>
      _shiftCall('${await _base()}/tenant/shifts/current', keepSession: true);

  Future<Either<Failure, Map<String, dynamic>>> openShift(Map<String, dynamic> shift, {bool keepSession = false}) async =>
      _shiftCall('${await _base()}/tenant/shifts', body: shift, keepSession: keepSession);

  Future<Either<Failure, Map<String, dynamic>>> closeShift(String id, Map<String, dynamic> close,
          {bool keepSession = false}) async =>
      _shiftCall('${await _base()}/tenant/shifts/$id/close', body: close, keepSession: keepSession);

  Future<Either<Failure, void>> adjustStock({
    required Map<String, dynamic> adjustmentData,
  }) async {
    if (!await _isConnected()) {
      return const Left(NetworkFailure(kNoConnectionMessage));
    }
    if (await _hasExpiredStoredToken()) {
      return const Left(AuthFailure('Session expired'));
    }

    try {
      final headers = await _getHeaders();
      final response = await client.post(
        Uri.parse('${await _base()}/tenant/inventory/adjust'),
        headers: headers,
        body: json.encode(adjustmentData),
      ).timeout(kSlowRequestTimeout);

      if (response.statusCode >= 200 && response.statusCode < 300) {
        return const Right(null);
      } else if (response.statusCode == 401) {
        if (headers.containsKey('Authorization')) {
          await preferences.clearAuthToken();
        }
        return const Left(AuthFailure('Authentication failed'));
      } else {
        return Left(ServerFailure('Adjustment failed', code: response.statusCode.toString()));
      }
    } catch (e) {
      return Left(NetworkFailure('Network error: ${e.toString()}'));
    }
  }
}
