import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import '../core/bloc/auth/auth_bloc.dart';
import '../screens/components_demo.dart';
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
  static const String componentsDemo = '/components-demo';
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
      case componentsDemo:
        return MaterialPageRoute(builder: (_) => const ComponentsDemoScreen());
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
  const MainNavigation({super.key});

  @override
  State<MainNavigation> createState() => _MainNavigationState();
}

class _MainNavigationState extends State<MainNavigation> {
  int _selectedIndex = 0;

  static const List<Widget> _screens = [
    HomeScreen(),
    ProductsScreen(),
    CartScreen(),
    ReportsScreen(),
    SettingsScreen(),
  ];

  void _onItemTapped(int index) {
    setState(() {
      _selectedIndex = index;
    });
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;

    return Scaffold(
      body: Column(
        children: [
          BlocBuilder<AuthBloc, AuthState>(
            builder: (context, state) => state is AuthOfflineOnly
                ? const _OfflineOnlyBanner()
                : const SizedBox.shrink(),
          ),
          Expanded(child: _screens[_selectedIndex]),
        ],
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
      child: SafeArea(
        bottom: false,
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
      ),
    );
  }
}
