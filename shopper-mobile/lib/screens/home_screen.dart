import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import '../core/bloc/orders/orders_bloc.dart';
import '../core/bloc/products/products_bloc.dart';
import '../core/design_system.dart';
import '../domain/entities/order.dart';
import '../widgets/index.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  @override
  void initState() {
    super.initState();
    final ordersBloc = context.read<OrdersBloc>();
    if (ordersBloc.state is OrdersInitial) {
      ordersBloc.add(const OrdersLoaded());
    }
    final productsBloc = context.read<ProductsBloc>();
    if (productsBloc.state is ProductsInitial) {
      productsBloc.add(const ProductsLoaded());
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;

    return ShopperScreen(
      title: l10n.appTitle,
      actions: [
        IconButton(
          icon: const Icon(Icons.refresh),
          tooltip: l10n.refresh,
          onPressed: () {
            context.read<OrdersBloc>().add(OrdersRefreshed());
            context.read<ProductsBloc>().add(ProductsRefreshed());
          },
        ),
      ],
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(kSpacing16),
        child: ShopperColumn(
          spacing: kSpacing24,
          children: [
            _buildHero(context, l10n),
            _buildMetricsGrid(context, l10n),
            _buildShortcuts(context, l10n),
            _buildLocalizationSummary(context),
          ],
        ),
      ),
    );
  }

  Widget _buildHero(BuildContext context, AppLocalizations l10n) {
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
            l10n.welcomeMessage,
            style: const TextStyle(
              color: Colors.white70,
              fontSize: 14,
              fontWeight: FontWeight.bold,
            ),
          ),
          const SizedBox(height: 8),
          Text(
            l10n.appTitle,
            style: kHeadline3.copyWith(color: Colors.white, fontWeight: FontWeight.w900),
          ),
          const SizedBox(height: 16),
          BlocBuilder<OrdersBloc, OrdersState>(
            builder: (context, ordersState) {
              final unsyncedCount = ordersState is OrdersLoadSuccess
                  ? ordersState.orders.where((o) => !o.isSynced).length
                  : 0;
              final statusLabel = unsyncedCount > 0
                  ? '$unsyncedCount OFFLINE QUEUED'
                  : l10n.syncComplete.toUpperCase();
              return Container(
                padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
                decoration: BoxDecoration(
                  color: Colors.white.withValues(alpha: 0.2),
                  borderRadius: BorderRadius.circular(20),
                ),
                child: Text(
                  statusLabel,
                  style: const TextStyle(
                    color: Colors.white,
                    fontSize: 10,
                    fontWeight: FontWeight.w900,
                    letterSpacing: 1,
                  ),
                ),
              );
            },
          ),
        ],
      ),
    );
  }

  Widget _buildMetricsGrid(BuildContext context, AppLocalizations l10n) {
    return BlocBuilder<OrdersBloc, OrdersState>(
      builder: (context, ordersState) {
        return BlocBuilder<ProductsBloc, ProductsState>(
          builder: (context, productsState) {
            final orders = ordersState is OrdersLoadSuccess ? ordersState.orders : const <Order>[];
            final activeOrders = orders.where(
              (o) => o.status != OrderStatus.cancelled && o.status != OrderStatus.refunded,
            );
            final totalSales = activeOrders.fold<double>(0.0, (sum, o) => sum + o.total);
            final unsyncedCount = orders.where((o) => !o.isSynced).length;

            final products = productsState is ProductsLoadSuccess ? productsState.products : const [];
            final lowStockCount = products.where((p) {
              if (p.minStockLevel != null) return p.isLowStock;
              return p.stockQuantity < 5;
            }).length;

            final salesValue = ordersState is OrdersLoading && orders.isEmpty
                ? l10n.loading
                : '৳${totalSales.toStringAsFixed(2)}';
            final invoiceValue = ordersState is OrdersLoading && orders.isEmpty
                ? '...'
                : '${orders.length}';
            final lowStockValue = productsState is ProductsLoading && products.isEmpty
                ? '...'
                : '$lowStockCount items';
            final syncValue = unsyncedCount == 0 ? l10n.syncComplete : '$unsyncedCount pending';

            return GridView.count(
              crossAxisCount: 2,
              shrinkWrap: true,
              physics: const NeverScrollableScrollPhysics(),
              crossAxisSpacing: kSpacing16,
              mainAxisSpacing: kSpacing16,
              childAspectRatio: 1.4,
              children: [
                _buildMetricCard(
                  'Total Sales',
                  salesValue,
                  Icons.trending_up,
                  Colors.green,
                  onTap: () => Navigator.pushNamed(context, '/sales-register'),
                ),
                _buildMetricCard(
                  'Invoices',
                  invoiceValue,
                  Icons.description_outlined,
                  kPrimaryColor,
                  onTap: () => Navigator.pushNamed(context, '/sales-register'),
                ),
                _buildMetricCard(
                  'Low Stock',
                  lowStockValue,
                  Icons.inventory_2_outlined,
                  Colors.orange,
                  onTap: () => Navigator.pushNamed(context, '/inventory-summary'),
                ),
                _buildMetricCard(
                  'Sync Queue',
                  syncValue,
                  Icons.sync,
                  unsyncedCount > 0 ? Colors.orange : Colors.blue,
                  onTap: () => Navigator.pushNamed(context, '/sales-register'),
                ),
              ],
            );
          },
        );
      },
    );
  }

  Widget _buildMetricCard(
    String label,
    String value,
    IconData icon,
    Color color, {
    VoidCallback? onTap,
  }) {
    return GestureDetector(
      onTap: onTap,
      child: ShopperCard(
        padding: const EdgeInsets.all(kSpacing16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          mainAxisAlignment: MainAxisAlignment.spaceBetween,
          children: [
            Icon(icon, color: color, size: 24),
            Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Text(label, style: kBodySmall.copyWith(color: Colors.grey, fontWeight: FontWeight.bold)),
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
      ),
    );
  }

  Widget _buildShortcuts(BuildContext context, AppLocalizations l10n) {
    return ShopperColumn(
      spacing: kSpacing12,
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text(
          'QUICK ACTIONS',
          style: TextStyle(fontSize: 12, fontWeight: FontWeight.w900, color: Colors.grey, letterSpacing: 1),
        ),
        Row(
          children: [
            Expanded(
              child: _buildActionChip(
                context,
                'New Sale',
                Icons.add_shopping_cart,
                kPrimaryColor,
                onTap: () => Navigator.pushNamed(context, '/products'),
              ),
            ),
            const SizedBox(width: kSpacing12),
            Expanded(
              child: _buildActionChip(
                context,
                l10n.reports,
                Icons.bar_chart,
                Colors.indigo,
                onTap: () => Navigator.pushNamed(context, '/reports'),
              ),
            ),
          ],
        ),
        const SizedBox(height: kSpacing12),
        Row(
          children: [
            Expanded(
              child: _buildActionChip(
                context,
                'Stock Adjustment',
                Icons.inventory_2_outlined,
                Colors.orange,
                onTap: () => Navigator.pushNamed(context, '/inventory'),
              ),
            ),
            const SizedBox(width: kSpacing12),
            Expanded(
              child: _buildActionChip(
                context,
                'Sales Register',
                Icons.receipt_long,
                Colors.teal,
                onTap: () => Navigator.pushNamed(context, '/sales-register'),
              ),
            ),
          ],
        ),
      ],
    );
  }

  Widget _buildActionChip(
    BuildContext context,
    String label,
    IconData icon,
    Color color, {
    VoidCallback? onTap,
  }) {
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
            Expanded(
              child: Text(
                label,
                maxLines: 1,
                overflow: TextOverflow.ellipsis,
                style: kBodyMedium.copyWith(fontWeight: FontWeight.bold, color: color),
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildLocalizationSummary(BuildContext context) {
    final isBengali = Localizations.localeOf(context).languageCode == 'bn';
    return ShopperCard(
      padding: const EdgeInsets.all(kSpacing16),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          ShopperColumn(
            spacing: 4,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text('Bilingual POS', style: TextStyle(fontWeight: FontWeight.bold)),
              Text(
                'Active locale: ${isBengali ? 'বাংলা' : 'English'}',
                style: const TextStyle(fontSize: 12, color: Colors.grey),
              ),
            ],
          ),
          TextButton(
            onPressed: () => Navigator.pushNamed(context, '/settings'),
            child: Text(isBengali ? 'বাংলা / EN' : 'EN / বাংলা'),
          ),
        ],
      ),
    );
  }
}
