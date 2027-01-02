import 'dart:async';

import 'package:drift/drift.dart' show TableUpdateQuery;
import 'package:flutter/material.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import '../core/design_system.dart';
import '../core/di/injection.dart';
import '../core/localized_text.dart';
import '../data/repositories/auth_repository.dart';
import '../domain/repositories/product_repository.dart';
import '../data/sources/local/database/app_database.dart';
import '../data/sources/local/preferences/app_preferences.dart';
import '../widgets/index.dart';

/// Says that stock changes on this phone wait for a manager, or that the server would not take
/// them. Takes no space when there are none.
class RefusedAdjustmentsNotice extends StatelessWidget {
  const RefusedAdjustmentsNotice({super.key, this.database});

  // Tests pass this; the app uses the shared database.
  final AppDatabase? database;

  @override
  Widget build(BuildContext context) {
    final db = database ?? (getIt.isRegistered<AppDatabase>() ? getIt<AppDatabase>() : null);
    if (db == null) return const SizedBox.shrink();
    final l10n = AppLocalizations.of(context)!;
    return Column(
      children: [
        _notice(db.refusedAdjustments, l10n.adjustmentsNeedManager),
        _notice(db.rejectedAdjustments, l10n.adjustmentsRejected),
      ],
    );
  }

  Widget _notice(ValueNotifier<Set<String>> waiting, String Function(int) text) =>
      ValueListenableBuilder<Set<String>>(
        valueListenable: waiting,
        builder: (context, ids, _) {
          if (ids.isEmpty) return const SizedBox.shrink();
          return Container(
            width: double.infinity,
            margin: const EdgeInsets.symmetric(horizontal: kSpacing16),
            padding: const EdgeInsets.all(kSpacing12),
            decoration: BoxDecoration(
              color: Colors.orange.withValues(alpha: 0.12),
              borderRadius: BorderRadius.circular(kBorderRadiusLarge),
            ),
            child: Text(text(ids.length), style: kBodyMedium.copyWith(fontWeight: FontWeight.bold)),
          );
        },
      );
}

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key, this.loadStats, this.loadShopCode, this.loadRole, this.download, this.changes, this.onNewSale});

  // Tests pass these; the app reads the local database and preferences.
  final Future<HomeStats> Function()? loadStats;
  final Future<String?> Function()? loadShopCode;
  final Future<String?> Function()? loadRole;

  /// Gets what changed on the server; false when it could not.
  final Future<bool> Function()? download;

  /// Fires when the saved sales or products change.
  final Stream<void>? changes;

  /// Opens the Products tab of the screen this one is on.
  final VoidCallback? onNewSale;

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> with WidgetsBindingObserver {
  HomeStats? _stats;
  String? _shopCode;
  bool _mayAdjust = false;
  StreamSubscription<void>? _changes;
  Timer? _midnight;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
    _load();
    _countAtMidnight();
    var changes = widget.changes;
    if (changes == null && widget.loadStats == null) {
      final database = getIt<AppDatabase>();
      changes = database.tableUpdates(TableUpdateQuery.onAllTables([database.orders, database.products]));
    }
    _changes = changes?.listen((_) => _load());
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    _midnight?.cancel();
    _changes?.cancel();
    super.dispose();
  }

  // "Today" moves on with nothing saved: the app left open over midnight, or brought back.
  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state != AppLifecycleState.resumed) return;
    _load();
    _countAtMidnight();
  }

  void _countAtMidnight() {
    final now = DateTime.now();
    _midnight?.cancel();
    _midnight = Timer(DateTime(now.year, now.month, now.day + 1, 0, 0, 1).difference(now), () {
      _load();
      _countAtMidnight();
    });
  }

  Future<void> _load() async {
    final stats = await (widget.loadStats ?? () => getIt<AppDatabase>().homeStats(DateTime.now()))();
    final code = await (widget.loadShopCode ?? () => getIt<AppPreferences>().getTenantCode())();
    final role = await (widget.loadRole ?? () => signedInRole(getIt<AppPreferences>()))();
    if (!mounted) return;
    setState(() {
      _stats = stats;
      _shopCode = code;
      _mayAdjust = mayAdjustStock(role);
    });
  }

  static Future<bool> _downloadCatalog() async {
    final preferences = getIt<AppPreferences>();
    final before = await preferences.getCatalogTime();
    await getIt<ProductRepository>().getProducts();
    return await preferences.getCatalogTime() != before;
  }

  /// Pull to refresh: new products and prices, and sales cancelled on the web, then the counts again.
  Future<void> _refresh() async {
    final done = await (widget.download ?? _downloadCatalog)();
    if (!mounted) return;
    if (!done) {
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(AppLocalizations.of(context)!.pricesRefreshFailed)));
    }
    await _load();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return ShopperScreen(
      title: l10n.appTitle,
      body: RefreshIndicator(
        onRefresh: _refresh,
        child: SingleChildScrollView(
          physics: const AlwaysScrollableScrollPhysics(),
          padding: const EdgeInsets.all(kSpacing16),
          child: ShopperColumn(
            spacing: kSpacing24,
            children: [
              const RefusedAdjustmentsNotice(),
              _buildHero(l10n),
              _buildMetricsGrid(l10n),
              _buildShortcuts(context, l10n),
            ],
          ),
        ),
      ),
    );
  }

  Widget _buildHero(AppLocalizations l10n) {
    final code = _shopCode?.trim() ?? '';
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(kSpacing24),
      decoration: BoxDecoration(
        gradient: LinearGradient(
          colors: [kPrimaryColor, kPrimaryColor.withValues(alpha: 0.8)],
          begin: Alignment.topLeft,
          end: Alignment.bottomRight,
        ),
        borderRadius: BorderRadius.circular(kBorderRadiusLarge * 2),
        boxShadow: [
          BoxShadow(
            color: kPrimaryColor.withValues(alpha: 0.3),
            blurRadius: 20,
            offset: const Offset(0, 10),
          ),
        ],
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            l10n.homeYourShop,
            style: const TextStyle(color: Colors.white70, fontSize: 16, fontWeight: FontWeight.bold),
          ),
          const SizedBox(height: 8),
          Text(
            code.isEmpty ? l10n.appTitle : code,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: kHeadline3.copyWith(color: Colors.white, fontWeight: FontWeight.w900),
          ),
        ],
      ),
    );
  }

  Widget _buildMetricsGrid(AppLocalizations l10n) {
    final stats = _stats;
    String show(Object? value) => value == null ? '—' : l10n.digits('$value');
    return GridView.count(
      crossAxisCount: 2,
      shrinkWrap: true,
      physics: const NeverScrollableScrollPhysics(),
      crossAxisSpacing: kSpacing16,
      mainAxisSpacing: kSpacing16,
      childAspectRatio: 1.1,
      children: [
        _buildMetricCard(
          l10n.homeTodaySales,
          stats == null ? '—' : l10n.taka(stats.salesTotal),
          Icons.trending_up,
          Colors.green,
        ),
        _buildMetricCard(l10n.homeTodayCount, show(stats?.salesCount), Icons.receipt_long_outlined, kPrimaryColor),
        _buildMetricCard(l10n.homeUnsynced, show(stats?.unsyncedSales), Icons.cloud_off_outlined, Colors.blue),
        _buildMetricCard(l10n.homeLowStock, show(stats?.lowStock), Icons.inventory_2_outlined, Colors.orange),
      ],
    );
  }

  Widget _buildMetricCard(String label, String value, IconData icon, Color color) {
    return ShopperCard(
      padding: const EdgeInsets.all(kSpacing16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Icon(icon, color: color, size: 24),
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              Text(
                label,
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: kBodySmall.copyWith(color: Colors.grey, fontWeight: FontWeight.bold),
              ),
              Text(
                value,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: kHeadline6.copyWith(fontWeight: FontWeight.w900),
              ),
            ],
          ),
        ],
      ),
    );
  }

  Widget _buildShortcuts(BuildContext context, AppLocalizations l10n) {
    return ShopperColumn(
      spacing: kSpacing12,
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        Text(
          l10n.homeQuickActions,
          style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w900, color: Colors.grey),
        ),
        Row(
          children: [
            Expanded(child: _buildActionChip(l10n.homeNewSale, Icons.add_shopping_cart, kPrimaryColor, onTap: widget.onNewSale)),
            const SizedBox(width: kSpacing12),
            Expanded(
              child: _buildActionChip(
                l10n.reports,
                Icons.bar_chart,
                Colors.indigo,
                onTap: () => Navigator.pushNamed(context, '/reports'),
              ),
            ),
          ],
        ),
        Row(
          children: [
            if (_mayAdjust) ...[
              Expanded(
                child: _buildActionChip(
                  l10n.homeStockAdjustment,
                  Icons.inventory_2_outlined,
                  Colors.orange,
                  onTap: () => Navigator.pushNamed(context, '/inventory'),
                ),
              ),
              const SizedBox(width: kSpacing12),
            ],
            Expanded(
              child: _buildActionChip(
                l10n.scanProduct,
                Icons.qr_code_scanner,
                Colors.teal,
                onTap: () => Navigator.pushNamed(context, '/scan'),
              ),
            ),
          ],
        ),
        Row(
          children: [
            Expanded(
              child: _buildActionChip(
                l10n.shift,
                Icons.point_of_sale,
                Colors.brown,
                onTap: () => Navigator.pushNamed(context, '/shift'),
              ),
            ),
          ],
        ),
      ],
    );
  }

  Widget _buildActionChip(String label, IconData icon, Color color, {VoidCallback? onTap}) {
    return GestureDetector(
      onTap: onTap,
      child: Container(
        decoration: BoxDecoration(
          color: color.withValues(alpha: 0.05),
          borderRadius: BorderRadius.circular(kBorderRadiusLarge),
          border: Border.all(color: color.withValues(alpha: 0.15)),
        ),
        padding: const EdgeInsets.all(kSpacing16),
        child: Row(
          children: [
            Icon(icon, color: color, size: 20),
            const SizedBox(width: 12),
            Flexible(
              child: Text(
                label,
                maxLines: 2,
                overflow: TextOverflow.ellipsis,
                style: kBodyMedium.copyWith(fontWeight: FontWeight.bold, color: color),
              ),
            ),
          ],
        ),
      ),
    );
  }
}
