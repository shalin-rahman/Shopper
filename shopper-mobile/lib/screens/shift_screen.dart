import 'package:flutter/material.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';

import '../core/design_system.dart';
import '../core/di/injection.dart';
import '../core/localized_text.dart';
import '../core/money.dart';
import '../data/repositories/till_shifts.dart';
import '../data/sources/local/database/app_database.dart';
import '../data/sources/local/preferences/app_preferences.dart';
import '../data/sources/remote/api_client.dart';
import '../domain/repositories/order_repository.dart';
import '../widgets/index.dart';

/// Opens and closes the cashier's shift, with or without a connection.
class ShiftScreen extends StatefulWidget {
  const ShiftScreen({super.key});

  @override
  State<ShiftScreen> createState() => _ShiftScreenState();
}

class _ShiftScreenState extends State<ShiftScreen> {
  final _database = getIt<AppDatabase>();
  late final _shifts = ShiftDesk(_database, getIt<ApiClient>());
  final _cash = TextEditingController();
  final _note = TextEditingController();

  String? _staff;
  TillShift? _open;
  TillShift? _last;
  String? _error;
  bool _busy = true;

  @override
  void initState() {
    super.initState();
    _start();
  }

  @override
  void dispose() {
    _cash.dispose();
    _note.dispose();
    super.dispose();
  }

  Future<void> _start() async {
    _staff = await signedInStaff(getIt<AppPreferences>());
    await _load();
    if (_staff == null) return;
    await _shifts.refresh(_staff!);
    await _load();
  }

  Future<void> _load() async {
    final staff = _staff;
    final open = staff == null ? null : await _database.openShiftOf(staff);
    final last = staff == null ? null : await _database.lastClosedShift(staff);
    if (!mounted) return;
    setState(() {
      _open = open;
      _last = last;
      _busy = false;
    });
  }

  // What cannot be sent now goes with the next sync.
  Future<void> _sync() => getIt<OrderRepository>().syncOrders(automatic: true);

  double? _amount() {
    final value = parseNumber(_cash.text);
    final ok = value != null && value >= 0;
    setState(() => _error = ok ? null : AppLocalizations.of(context)!.shiftBadAmount);
    return ok ? value : null;
  }

  Future<void> _run(Future<void> Function() action) async {
    setState(() => _busy = true);
    await action();
    await _sync();
    _cash.clear();
    _note.clear();
    await _load();
  }

  Future<void> _openShift() async {
    final amount = _amount();
    final staff = _staff;
    if (amount == null || staff == null) return;
    await _run(() => _shifts.open(staff, amount));
  }

  Future<void> _closeShift(TillShift shift) async {
    final amount = _amount();
    if (amount == null) return;
    final unsent = await _database.unsentSales();
    if (unsent > 0) {
      if (!mounted) return;
      final l10n = AppLocalizations.of(context)!;
      final sendFirst = await showDialog<bool>(
        context: context,
        builder: (context) => AlertDialog(
          content: Text(l10n.shiftUnsent(unsent)),
          actions: [
            TextButton(onPressed: () => Navigator.pop(context, false), child: Text(l10n.shiftCloseAnyway)),
            FilledButton(onPressed: () => Navigator.pop(context, true), child: Text(l10n.shiftSyncNow)),
          ],
        ),
      );
      if (sendFirst == null) return;
      if (sendFirst) {
        setState(() => _busy = true);
        await _sync();
        await _load();
        return;
      }
    }
    await _run(() => _shifts.close(shift.id, amount, _note.text));
  }

  String _money(double value) => AppLocalizations.of(context)!.taka(value);

  String _time(DateTime at) {
    final material = MaterialLocalizations.of(context);
    return '${material.formatShortDate(at)} ${material.formatTimeOfDay(TimeOfDay.fromDateTime(at))}';
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final open = _open;
    final last = _last;
    return ShopperScreen(
      title: l10n.shift,
      body: _busy
          ? const Center(child: CircularProgressIndicator())
          : ListView(
              padding: const EdgeInsets.all(kSpacing16),
              children: [
                ShopperCard(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.stretch,
                    children: [
                      if (open != null) ...[
                        Text(l10n.shiftOpenedAt(_time(open.openedAt)), style: kHeadline6),
                        Text(l10n.shiftStartedWith(_money(open.openingCash))),
                        const SizedBox(height: kSpacing12),
                      ],
                      ShopperInputField(
                        controller: _cash,
                        label: open == null ? l10n.shiftOpeningCash : l10n.shiftCounted,
                        error: _error,
                        keyboardType: const TextInputType.numberWithOptions(decimal: true),
                      ),
                      if (open != null) ...[
                        const SizedBox(height: kSpacing12),
                        ShopperInputField(controller: _note, label: l10n.shiftNote),
                      ],
                      const SizedBox(height: kSpacing12),
                      ShopperPrimaryButton(
                        text: open == null ? l10n.shiftOpen : l10n.shiftClose,
                        onPressed: open == null ? _openShift : () => _closeShift(open),
                      ),
                    ],
                  ),
                ),
                if (open == null && last?.countedCash != null) ...[
                  const SizedBox(height: kSpacing12),
                  ShopperCard(
                    child: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        Text(l10n.shiftLast, style: kHeadline6),
                        Text(_time(last!.closedAt!)),
                        Text(l10n.shiftCountedAmount(_money(last.countedCash!))),
                        if (last.expectedCash != null) Text(l10n.shiftExpectedAmount(_money(last.expectedCash!))),
                        if (last.difference != null) Text(l10n.shiftDifferenceAmount(_money(last.difference!))),
                        if (!last.closeSynced) Text(l10n.shiftWaiting),
                      ],
                    ),
                  ),
                ],
              ],
            ),
    );
  }
}
