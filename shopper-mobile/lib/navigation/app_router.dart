import 'dart:async';

import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:drift/drift.dart' show TableUpdateQuery;
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import '../core/bloc/auth/auth_bloc.dart';
import '../core/bloc/orders/orders_bloc.dart';
import '../core/di/injection.dart';
import '../core/localized_text.dart';
import '../data/sources/local/database/app_database.dart';
import '../screens/products_screen.dart';
import '../screens/cart_screen.dart';
import '../screens/checkout_screen.dart';

import '../screens/home_screen.dart';
import '../screens/reports_screen.dart';
import '../screens/inventory_summary_screen.dart';
import '../screens/vat_report_screen.dart';
import '../screens/business_analytics_screen.dart';
import '../screens/settings_screen.dart';
import '../screens/inventory_screen.dart';
import '../screens/daily_sales_register_screen.dart';
import '../screens/login_screen.dart';
import '../screens/scan_screen.dart';
import '../screens/shift_screen.dart';

class AppRouter {
  static const String login = '/login';
  static const String home = '/';
  static const String products = '/products';
  static const String cart = '/cart';
  static const String checkout = '/checkout';
  static const String reports = '/reports';
  static const String inventorySummary = '/inventory-summary';
  static const String salesRegister = '/sales-register';
  static const String vatReport = '/vat-report';
  static const String businessAnalytics = '/business-analytics';
  static const String settings = '/settings';
  static const String inventory = '/inventory';
  static const String scan = '/scan';
  static const String shift = '/shift';

  static Route<dynamic> generateRoute(RouteSettings routeSettings) {
    switch (routeSettings.name) {
      case login:
        return MaterialPageRoute(builder: (_) => const LoginScreen());
      case home:
        return MaterialPageRoute(builder: (_) => const AuthGate());
      case products:
        return MaterialPageRoute(builder: (_) => const ProductsScreen());
      case cart:
        return MaterialPageRoute(builder: (_) => const CartScreen());
      case checkout:
        return MaterialPageRoute(builder: (_) => const CheckoutScreen());
      case reports:
        return MaterialPageRoute(builder: (_) => const ReportsScreen());
      case inventorySummary:
        return MaterialPageRoute(builder: (_) => const InventorySummaryScreen());
      case salesRegister:
        return MaterialPageRoute(builder: (_) => const DailySalesRegisterScreen());
      case vatReport:
        return MaterialPageRoute(builder: (_) => const VatReportScreen());
      case businessAnalytics:
        return MaterialPageRoute(builder: (_) => const BusinessAnalyticsScreen());
      case settings:
        return MaterialPageRoute(builder: (_) => const SettingsScreen());
      case inventory:
        return MaterialPageRoute(builder: (_) => const InventoryScreen());
      case scan:
        return MaterialPageRoute(builder: (_) => const ScanScreen());
      case shift:
        return MaterialPageRoute(builder: (_) => const ShiftScreen());
      default:
        return MaterialPageRoute(
          builder: (_) => Scaffold(
            body: Center(
              child: Text('No route defined for ${routeSettings.name}'),
            ),
          ),
        );
    }
  }
}

class AuthGate extends StatelessWidget {
  const AuthGate({super.key});

  @override
  Widget build(BuildContext context) {
    return BlocBuilder<AuthBloc, AuthState>(
      buildWhen: (_, current) => current is! AuthLoading,
      builder: (context, state) {
        if (state is AuthInitial) {
          return const Scaffold(
            body: Center(child: CircularProgressIndicator()),
          );
        }
        if (state is AuthAuthenticated) {
          return const MainNavigation();
        }
        return const LoginScreen();
      },
    );
  }
}

class MainNavigation extends StatefulWidget {
  const MainNavigation({
    super.key,
    this.home = _home,
    this.unsentSales,
    this.salesChanges,
    this.connectivity,
  });

  // Tests pass these; the app reads the local database and the phone's network.
  final Widget Function(VoidCallback onNewSale) home;

  static Widget _home(VoidCallback onNewSale) => HomeScreen(onNewSale: onNewSale);
  final Future<int> Function()? unsentSales;
  final Stream<void>? salesChanges;
  final Connectivity? connectivity;

  @override
  State<MainNavigation> createState() => _MainNavigationState();
}

class _MainNavigationState extends State<MainNavigation> {
  int _selectedIndex = 0;

  // A tab is built at its first visit and then kept.
  final Set<int> _visited = {0};

  late final List<Widget> _screens = [
    widget.home(() => _onItemTapped(1)),
    const ProductsScreen(),
    const CartScreen(),
    const ReportsScreen(),
    const SettingsScreen(),
  ];

  int _waiting = 0;
  bool _noNetwork = false;
  StreamSubscription<void>? _sales;
  StreamSubscription<ConnectivityResult>? _network;
  late final ValueNotifier<bool> _unreachable;

  @override
  void initState() {
    super.initState();
    _unreachable = context.read<OrdersBloc>().serverUnreachable;
    var changes = widget.salesChanges;
    if (changes == null && widget.unsentSales == null && getIt.isRegistered<AppDatabase>()) {
      final database = getIt<AppDatabase>();
      changes = database.tableUpdates(TableUpdateQuery.onTable(database.orders));
    }
    _sales = changes?.listen((_) => _count());
    _count();

    final connectivity =
        widget.connectivity ?? (getIt.isRegistered<Connectivity>() ? getIt<Connectivity>() : null);
    if (connectivity == null) return;
    connectivity.checkConnectivity().then(_onNetwork);
    _network = connectivity.onConnectivityChanged.listen(_onNetwork);
  }

  @override
  void dispose() {
    _sales?.cancel();
    _network?.cancel();
    // The bloc outlives these screens: the next user must not start with this banner.
    _unreachable.value = false;
    super.dispose();
  }

  Future<void> _count() async {
    final count = widget.unsentSales ??
        (getIt.isRegistered<AppDatabase>() ? getIt<AppDatabase>().unsentSales : null);
    if (count == null) return;
    final waiting = await count();
    if (mounted && waiting != _waiting) setState(() => _waiting = waiting);
  }

  void _onNetwork(ConnectivityResult result) {
    final none = result == ConnectivityResult.none;
    if (mounted && none != _noNetwork) setState(() => _noNetwork = none);
  }

  void _onItemTapped(int index) {
    // A kept tab would keep the keyboard open.
    FocusManager.instance.primaryFocus?.unfocus();
    setState(() {
      _selectedIndex = index;
      _visited.add(index);
    });
  }

  /// The banner was tapped: its sync says how it went, whichever tab is open.
  bool _asked = false;

  void _syncNow() {
    _asked = true;
    context.read<OrdersBloc>().add(const OrdersSyncRequested());
  }

  void _onOrders(BuildContext context, OrdersState state) {
    if (!_asked) return;
    // The app asks for a sign-in itself; a later sync must not answer this tap.
    if (state is OrdersSyncSignInNeeded) _asked = false;
    final l10n = AppLocalizations.of(context)!;
    final message = switch (state) {
      OrdersSyncSuccess() => l10n.syncComplete,
      OrdersSyncPartial(:final result) => l10n.syncRejected(result.rejected.length),
      OrdersSyncFailure(:final message) => context.read<OrdersBloc>().serverUnreachable.value
          ? l10n.serverUnreachable
          : errorText(l10n, message),
      _ => null,
    };
    if (message == null) return;
    _asked = false;
    final messenger = ScaffoldMessenger.of(context);
    // After the open screen's own listener, so that only one message shows.
    WidgetsBinding.instance.addPostFrameCallback((_) => messenger
      ..clearSnackBars()
      ..showSnackBar(SnackBar(content: Text(message))));
    WidgetsBinding.instance.scheduleFrame();
  }

  @override
  Widget build(BuildContext context) {
    return BlocListener<OrdersBloc, OrdersState>(listener: _onOrders, child: _scaffold(context));
  }

  Widget _scaffold(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final signInToSync = context.watch<AuthBloc>().state is AuthOfflineOnly;

    return Scaffold(
      body: ValueListenableBuilder<bool>(
        valueListenable: context.read<OrdersBloc>().serverUnreachable,
        builder: (context, unreachable, _) {
          final offline = unreachable || _noNetwork;
          final banners = signInToSync || offline || _waiting > 0;
          final colors = Theme.of(context).colorScheme;
          final top = signInToSync || offline ? colors.errorContainer : colors.secondaryContainer;
          return Column(
            children: [
              if (banners)
                // The status bar takes the colour of the first banner, with icons that show on it.
                AnnotatedRegion<SystemUiOverlayStyle>(
                  value: ThemeData.estimateBrightnessForColor(top) == Brightness.dark
                      ? SystemUiOverlayStyle.light
                      : SystemUiOverlayStyle.dark,
                  child: ColoredBox(
                    key: const Key('banner-area'),
                    color: top,
                    child: SafeArea(
                      bottom: false,
                      child: Column(
                        children: [
                          if (signInToSync) const _OfflineOnlyBanner(),
                          if (offline || _waiting > 0)
                            _SyncBanner(offline: offline, waiting: _waiting, onTap: _syncNow),
                        ],
                      ),
                    ),
                  ),
                ),
              Expanded(
                // The banners already cover the status bar.
                child: MediaQuery.removePadding(
                  context: context,
                  removeTop: banners,
                  child: IndexedStack(
                    index: _selectedIndex,
                    children: [
                      for (final (i, screen) in _screens.indexed)
                        _visited.contains(i)
                            ? TickerMode(enabled: i == _selectedIndex, child: screen)
                            : const SizedBox.shrink(),
                    ],
                  ),
                ),
              ),
            ],
          );
        },
      ),
      bottomNavigationBar: BottomNavigationBar(
        items: [
          BottomNavigationBarItem(
            icon: const Icon(Icons.home),
            label: l10n.navHome,
          ),
          BottomNavigationBarItem(
            icon: const Icon(Icons.inventory),
            label: l10n.products,
          ),
          BottomNavigationBarItem(
            icon: const Icon(Icons.shopping_cart),
            label: l10n.cart,
          ),
          BottomNavigationBarItem(
            icon: const Icon(Icons.bar_chart),
            label: l10n.reports,
          ),
          BottomNavigationBarItem(
            icon: const Icon(Icons.settings),
            label: l10n.settings,
          ),
        ],
        currentIndex: _selectedIndex,
        onTap: _onItemTapped,
        type: BottomNavigationBarType.fixed,
      ),
    );
  }
}

class _OfflineOnlyBanner extends StatelessWidget {
  const _OfflineOnlyBanner();

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    return Material(
      color: colors.errorContainer,
      child: Padding(
        padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
        child: Row(
          children: [
            Icon(Icons.cloud_off, color: colors.onErrorContainer),
            const SizedBox(width: 8),
            Expanded(
              child: Text(
                AppLocalizations.of(context)!.offlineSignInToSync,
                style: TextStyle(color: colors.onErrorContainer),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

/// Whether the server is out of reach and how many sales wait; a tap starts a sync.
class _SyncBanner extends StatelessWidget {
  const _SyncBanner({required this.offline, required this.waiting, required this.onTap});

  final bool offline;
  final int waiting;
  final VoidCallback onTap;

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final colors = Theme.of(context).colorScheme;
    final color = offline ? colors.onErrorContainer : colors.onSecondaryContainer;
    final style = TextStyle(color: color);
    return Material(
      key: const Key('sync-banner'),
      color: offline ? colors.errorContainer : colors.secondaryContainer,
      child: InkWell(
        onTap: onTap,
        child: Padding(
          padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 12),
          child: Row(
            children: [
              Icon(offline ? Icons.cloud_off : Icons.cloud_upload_outlined, color: color),
              const SizedBox(width: 8),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    if (offline) Text(l10n.serverUnreachable, style: style),
                    if (waiting > 0) Text(l10n.salesWaiting(waiting), style: style),
                  ],
                ),
              ),
              Icon(Icons.sync, color: color),
            ],
          ),
        ),
      ),
    );
  }
}
