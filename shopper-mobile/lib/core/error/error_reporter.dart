import 'dart:convert';

import 'package:flutter/widgets.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../../data/sources/local/preferences/app_preferences.dart';
import '../../data/sources/remote/api_client.dart';

/// The version in pubspec.yaml (a test compares them).
const kAppVersion = '1.0.0';

/// Sends the till's own crashes to the server (D23). While they cannot be sent it keeps the
/// latest 20 and sends them after the next sales sync. A report that fails is dropped, and never
/// reports itself.
class ErrorReporter {
  ErrorReporter(this._api, this._preferences) {
    _api.afterSync = flush;
  }

  static const _key = 'error_reports';
  static const _keep = 20;

  final ApiClient _api;
  final SharedPreferences _preferences;
  final _seen = <String>{};
  String _screen = '/';
  Future<void> _last = Future.value();

  /// Remembers the screen on top, for the report's place.
  late final NavigatorObserver observer = _ScreenObserver((name) => _screen = name);

  Future<void> report(Object error, StackTrace? stack) => _inTurn(() async {
        final type = '${error.runtimeType}';
        final message = '$error';
        if (_seen.length >= _keep * 5 || !_seen.add('$_screen|$type|$message')) return;
        final trace = '${stack ?? ''}';
        final entry = {
          'source': 'mobile',
          'app_version': kAppVersion,
          'place': _screen,
          'error_type': _cut(type, 200),
          'message': _cut(message, 4000),
          'stack': _cut(trace, 20000),
        };
        if (await _api.sendError(entry)) return;
        final kept = [
          ...?_preferences.getStringList(_key),
          json.encode({...entry, 'shop': _shop}),
        ];
        await _preferences.setStringList(
            _key, kept.length > _keep ? kept.sublist(kept.length - _keep) : kept);
      });

  Future<void> flush() => _inTurn(() async {
        final kept = [...?_preferences.getStringList(_key)];
        while (kept.isNotEmpty) {
          final entry = json.decode(kept.first) as Map<String, dynamic>;
          final shop = entry.remove('shop');
          // No shop: kept before one was set. Another shop's report is dropped.
          if ((shop == null || shop == _shop) && !await _api.sendError(entry)) return;
          kept.removeAt(0);
          await _preferences.setStringList(_key, kept);
        }
      });

  String? get _shop => _preferences.getString(AppPreferences.tenantCodeKey);

  // One at a time, so a kept report is never sent twice. Nothing here may throw.
  Future<void> _inTurn(Future<void> Function() work) =>
      _last = _last.then((_) => work()).catchError((Object _) {});

  static String _cut(String text, int length) =>
      text.length > length ? text.substring(0, length) : text;
}

class _ScreenObserver extends NavigatorObserver {
  _ScreenObserver(this._onScreen);

  final void Function(String) _onScreen;

  void _set(Route<dynamic>? route) {
    final name = route?.settings.name;
    if (name != null) _onScreen(name);
  }

  @override
  void didPush(Route<dynamic> route, Route<dynamic>? previousRoute) => _set(route);

  @override
  void didPop(Route<dynamic> route, Route<dynamic>? previousRoute) => _set(previousRoute);

  @override
  void didReplace({Route<dynamic>? newRoute, Route<dynamic>? oldRoute}) => _set(newRoute);
}
