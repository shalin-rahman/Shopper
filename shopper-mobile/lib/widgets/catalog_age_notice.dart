import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:intl/intl.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';

import '../core/bloc/products/products_bloc.dart';
import '../core/design_system.dart';
import '../core/di/injection.dart';
import '../data/sources/local/preferences/app_preferences.dart';

/// Says how old the prices on this phone are: nothing while they are fresh, then a quiet line, then
/// a warning with a button that asks the server. It never stops a sale.
class CatalogAgeNotice extends StatefulWidget {
  const CatalogAgeNotice({super.key, this.preferences, this.clock = DateTime.now});

  // Tests pass these; the app uses the shared preferences and the phone's clock.
  final AppPreferences? preferences;
  final DateTime Function() clock;

  @override
  State<CatalogAgeNotice> createState() => _CatalogAgeNoticeState();
}

class _CatalogAgeNoticeState extends State<CatalogAgeNotice> {
  late final AppPreferences? _preferences =
      widget.preferences ?? (getIt.isRegistered<AppPreferences>() ? getIt<AppPreferences>() : null);
  StreamSubscription<ProductsState>? _states;
  Timer? _minute;
  DateTime? _time;
  Duration _note = Duration.zero;
  Duration _warn = Duration.zero;
  bool _read = false;

  ProductsBloc? get _bloc => context.read<ProductsBloc?>();

  @override
  void initState() {
    super.initState();
    if (_preferences == null) return;
    _load();
    _states = _bloc?.stream.listen((_) => _load());
    _minute = Timer.periodic(const Duration(minutes: 1), (_) => _load());
  }

  @override
  void dispose() {
    _states?.cancel();
    _minute?.cancel();
    super.dispose();
  }

  Future<void> _load() async {
    final preferences = _preferences!;
    final time = await preferences.getCatalogTime();
    final note = await preferences.getCatalogNoteHours();
    final warn = await preferences.getCatalogWarnHours();
    if (!mounted) return;
    setState(() {
      _time = time;
      _note = Duration(hours: note);
      _warn = Duration(hours: warn);
      _read = true;
    });
  }

  @override
  Widget build(BuildContext context) {
    if (!_read) return const SizedBox.shrink();
    final l10n = AppLocalizations.of(context)!;
    final time = _time;
    final pricesFrom = time == null ? l10n.pricesNever : l10n.pricesFrom(_inBangladesh(time, l10n.localeName));
    final state = _bloc?.state;

    if (state is ProductsLoading || state is ProductsLoadSuccess && state.refreshing) {
      return _Line(children: [
        const LinearProgressIndicator(minHeight: 2),
        const SizedBox(height: kSpacing4),
        Text(l10n.pricesRefreshing, style: kBodySmall),
      ]);
    }

    final failed = state is ProductsLoadSuccess && state.refreshFailed;
    final age = time == null ? null : widget.clock().difference(time);
    final old = age == null || age >= _warn;
    if (!old && !failed) {
      return age < _note ? const SizedBox.shrink() : _Line(children: [Text(pricesFrom, style: kBodySmall)]);
    }
    return Container(
      width: double.infinity,
      margin: const EdgeInsets.symmetric(horizontal: kSpacing16, vertical: kSpacing4),
      padding: const EdgeInsets.all(kSpacing12),
      decoration: BoxDecoration(
        color: Colors.orange.withValues(alpha: 0.12),
        borderRadius: BorderRadius.circular(kBorderRadiusLarge),
      ),
      child: Row(
        children: [
          Expanded(
            child: Text(
              [
                if (failed) l10n.pricesRefreshFailed,
                pricesFrom,
                if (old && time != null) l10n.pricesMayBeOld,
              ].join(' '),
              style: old ? kBodyMedium.copyWith(fontWeight: FontWeight.bold) : kBodySmall,
            ),
          ),
          if (_bloc != null)
            TextButton(
              onPressed: () => _bloc!.add(ProductsRefreshed(query: _bloc!.query)),
              child: Text(l10n.refresh),
            ),
        ],
      ),
    );
  }
}

class _Line extends StatelessWidget {
  const _Line({required this.children});

  final List<Widget> children;

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.symmetric(horizontal: kSpacing16, vertical: kSpacing4),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: children),
      );
}

String _inBangladesh(DateTime time, String locale) =>
    DateFormat('d MMM, h:mm a', locale).format(time.toUtc().add(const Duration(hours: 6)));
