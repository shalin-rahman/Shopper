import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';

import '../core/bloc/orders/orders_bloc.dart';
import '../core/bloc/products/products_bloc.dart';
import '../core/design_system.dart';
import '../domain/entities/order.dart';
import '../domain/entities/product.dart';
import '../widgets/index.dart';

class BusinessAnalyticsScreen extends StatefulWidget {
  const BusinessAnalyticsScreen({super.key});

  @override
  State<BusinessAnalyticsScreen> createState() => _BusinessAnalyticsScreenState();
}

class _BusinessAnalyticsScreenState extends State<BusinessAnalyticsScreen> {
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
      title: 'Business Analytics',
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
      body: BlocBuilder<OrdersBloc, OrdersState>(
        builder: (context, ordersState) {
          return BlocBuilder<ProductsBloc, ProductsState>(
            builder: (context, productsState) {
              if ((ordersState is OrdersLoading || productsState is ProductsLoading) &&
                  ordersState is! OrdersLoadSuccess &&
                  productsState is! ProductsLoadSuccess) {
                return const Center(child: ShopperLoadingIndicator());
              }
              if (ordersState is OrdersError) {
                return Center(child: ShopperErrorText(error: ordersState.message));
              }
              if (productsState is ProductsError) {
                return Center(child: ShopperErrorText(error: productsState.message));
              }

              final orders = ordersState is OrdersLoadSuccess
                  ? ordersState.orders
                      .where((o) => o.status != OrderStatus.cancelled && o.status != OrderStatus.refunded)
                      .toList()
                  : const <Order>[];
              final products = productsState is ProductsLoadSuccess
                  ? productsState.products
                  : const <Product>[];

              if (orders.isEmpty && products.isEmpty) {
                return ShopperEmptyState(
                  title: l10n.noData,
                  icon: Icons.insights_outlined,
                  message: 'Record sales or load products to compute analytics',
                );
              }

              final productCostById = <String, double>{
                for (final p in products)
                  if (p.costPrice != null) p.id: p.costPrice!,
              };

              final soldUnitsByName = <String, int>{};
              var estimatedCogs = 0.0;
              for (final order in orders) {
                for (final item in order.items) {
                  soldUnitsByName.update(
                    item.productName,
                    (prev) => prev + item.quantity,
                    ifAbsent: () => item.quantity,
                  );
                  final unitCost = productCostById[item.productId];
                  if (unitCost != null) {
                    estimatedCogs += item.quantity * unitCost;
                  }
                }
              }

              final totalRevenue = orders.fold<double>(0.0, (sum, o) => sum + o.total);
              final avgOrderValue = orders.isEmpty ? 0.0 : totalRevenue / orders.length;
              final inventoryCostValue = products.fold<double>(
                0.0,
                (sum, p) => sum + (p.stockQuantity * (p.costPrice ?? p.effectivePrice)),
              );
              final itr = inventoryCostValue > 0 ? estimatedCogs / inventoryCostValue : 0.0;

              final topProducts = soldUnitsByName.entries.toList()
                ..sort((a, b) => b.value.compareTo(a.value));
              final reorderCandidates = products.where((p) {
                if (p.isOutOfStock) return true;
                if (p.minStockLevel != null) return p.isLowStock;
                return p.stockQuantity < 5;
              }).toList();

              return ListView(
                padding: const EdgeInsets.all(kSpacing16),
                children: [
                  GridView.count(
                    crossAxisCount: 2,
                    shrinkWrap: true,
                    physics: const NeverScrollableScrollPhysics(),
                    crossAxisSpacing: kSpacing12,
                    mainAxisSpacing: kSpacing12,
                    childAspectRatio: 1.55,
                    children: [
                      _metricTile('Avg Order Value', '৳${avgOrderValue.toStringAsFixed(2)}', Colors.indigo),
                      _metricTile('Inventory Value', '৳${inventoryCostValue.toStringAsFixed(2)}', Colors.green),
                      _metricTile('Estimated COGS', '৳${estimatedCogs.toStringAsFixed(2)}', kPrimaryColor),
                      _metricTile('Turnover Ratio', '${itr.toStringAsFixed(2)}x', Colors.teal),
                    ],
                  ),
                  const SizedBox(height: kSpacing24),
                  const Text(
                    'TOP MOVING PRODUCTS',
                    style: TextStyle(fontSize: 12, fontWeight: FontWeight.w900, color: Colors.grey, letterSpacing: 1),
                  ),
                  const SizedBox(height: kSpacing12),
                  if (topProducts.isEmpty)
                    ShopperCard(
                      padding: const EdgeInsets.all(kSpacing16),
                      child: Text(l10n.noData, style: kBodyMedium.copyWith(color: Colors.grey)),
                    )
                  else
                    ...topProducts.take(5).map(
                          (entry) => Padding(
                            padding: const EdgeInsets.only(bottom: kSpacing12),
                            child: ShopperCard(
                              padding: const EdgeInsets.all(kSpacing16),
                              child: Row(
                                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                children: [
                                  Expanded(
                                    child: Text(
                                      entry.key,
                                      style: kBodyMedium.copyWith(fontWeight: FontWeight.bold),
                                    ),
                                  ),
                                  Text(
                                    '${entry.value} sold',
                                    style: kBodyMedium.copyWith(
                                      fontWeight: FontWeight.w900,
                                      color: kPrimaryColor,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                        ),
                  const SizedBox(height: kSpacing12),
                  const Text(
                    'REORDER ALERTS',
                    style: TextStyle(fontSize: 12, fontWeight: FontWeight.w900, color: Colors.grey, letterSpacing: 1),
                  ),
                  const SizedBox(height: kSpacing12),
                  if (reorderCandidates.isEmpty)
                    ShopperCard(
                      padding: const EdgeInsets.all(kSpacing16),
                      child: const Text('All stocked items are above threshold'),
                    )
                  else
                    ...reorderCandidates.take(5).map(
                          (product) => Padding(
                            padding: const EdgeInsets.only(bottom: kSpacing12),
                            child: ShopperCard(
                              padding: const EdgeInsets.all(kSpacing16),
                              child: Row(
                                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                                children: [
                                  Expanded(
                                    child: Text(
                                      product.nameEn,
                                      style: kBodyMedium.copyWith(fontWeight: FontWeight.bold),
                                    ),
                                  ),
                                  Text(
                                    '${product.stockQuantity} left',
                                    style: kBodyMedium.copyWith(
                                      fontWeight: FontWeight.w900,
                                      color: Colors.orange,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                          ),
                        ),
                ],
              );
            },
          );
        },
      ),
    );
  }

  Widget _metricTile(String label, String value, Color color) {
    return ShopperCard(
      padding: const EdgeInsets.all(kSpacing12),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(label, style: kBodySmall.copyWith(color: Colors.grey, fontWeight: FontWeight.bold)),
          Text(
            value,
            maxLines: 1,
            overflow: TextOverflow.ellipsis,
            style: kHeadline6.copyWith(fontSize: 16, fontWeight: FontWeight.w900, color: color),
          ),
        ],
      ),
    );
  }
}
