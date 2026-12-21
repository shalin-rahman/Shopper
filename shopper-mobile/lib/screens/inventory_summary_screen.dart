import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';

import '../core/bloc/products/products_bloc.dart';
import '../core/design_system.dart';
import '../domain/entities/product.dart';
import '../widgets/index.dart';

class InventorySummaryScreen extends StatefulWidget {
  const InventorySummaryScreen({super.key});

  @override
  State<InventorySummaryScreen> createState() => _InventorySummaryScreenState();
}

class _InventorySummaryScreenState extends State<InventorySummaryScreen> {
  @override
  void initState() {
    super.initState();
    final bloc = context.read<ProductsBloc>();
    if (bloc.state is ProductsInitial) {
      bloc.add(const ProductsLoaded());
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;

    return ShopperScreen(
      title: 'Inventory Summary',
      actions: [
        IconButton(
          icon: const Icon(Icons.refresh),
          tooltip: l10n.refresh,
          onPressed: () => context.read<ProductsBloc>().add(ProductsRefreshed()),
        ),
      ],
      body: BlocBuilder<ProductsBloc, ProductsState>(
        builder: (context, state) {
          if (state is ProductsLoading) {
            return const Center(child: ShopperLoadingIndicator());
          }
          if (state is ProductsError) {
            return Center(child: ShopperErrorText(error: state.message));
          }
          if (state is ProductsLoadSuccess) {
            final products = state.products;
            if (products.isEmpty) {
              return ShopperEmptyState(
                title: l10n.noData,
                icon: Icons.inventory_2_outlined,
                message: l10n.noProductsFound,
              );
            }

            final totalUnits = products.fold<int>(0, (sum, p) => sum + p.stockQuantity);
            final retailValuation = products.fold<double>(
              0.0,
              (sum, p) => sum + (p.stockQuantity * p.effectivePrice),
            );
            final costValuation = products.fold<double>(
              0.0,
              (sum, p) => sum + (p.stockQuantity * (p.costPrice ?? p.effectivePrice)),
            );
            final lowOrOutCount = products.where((p) {
              if (p.isOutOfStock) return true;
              if (p.minStockLevel != null) return p.isLowStock;
              return p.stockQuantity < 5;
            }).length;

            final sorted = List<Product>.from(products)
              ..sort((a, b) => (b.stockQuantity * b.effectivePrice)
                  .compareTo(a.stockQuantity * a.effectivePrice));

            return ListView(
              padding: const EdgeInsets.all(kSpacing16),
              children: [
                GridView.count(
                  crossAxisCount: 2,
                  shrinkWrap: true,
                  physics: const NeverScrollableScrollPhysics(),
                  crossAxisSpacing: kSpacing12,
                  mainAxisSpacing: kSpacing12,
                  childAspectRatio: 1.6,
                  children: [
                    _summaryTile('Cost Valuation', '৳${costValuation.toStringAsFixed(2)}', Colors.indigo),
                    _summaryTile('Retail Value', '৳${retailValuation.toStringAsFixed(2)}', Colors.green),
                    _summaryTile('Units on Hand', '$totalUnits (${products.length} SKUs)', kPrimaryColor),
                    _summaryTile('Low / Out Stock', '$lowOrOutCount items', lowOrOutCount > 0 ? Colors.orange : Colors.teal),
                  ],
                ),
                const SizedBox(height: kSpacing16),
                ...sorted.map((product) {
                  final unitValue = product.costPrice ?? product.effectivePrice;
                  final lineValuation = product.stockQuantity * unitValue;
                  final isOut = product.isOutOfStock;
                  final isLow = !isOut &&
                      ((product.minStockLevel != null && product.isLowStock) ||
                          (product.minStockLevel == null && product.stockQuantity < 5));
                  final badgeColor = isOut
                      ? Colors.red
                      : (isLow ? Colors.orange : Colors.green);
                  final badgeText = isOut ? 'OUT' : (isLow ? 'LOW' : 'OK');

                  return Padding(
                    padding: const EdgeInsets.only(bottom: kSpacing12),
                    child: ShopperCard(
                      padding: const EdgeInsets.all(kSpacing16),
                      child: Row(
                        children: [
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  product.nameEn,
                                  style: kHeadline6.copyWith(fontSize: 15, fontWeight: FontWeight.bold),
                                ),
                                const SizedBox(height: 4),
                                Text(
                                  '${product.sku ?? 'NO-SKU'} • Qty: ${product.stockQuantity} ${product.unit ?? 'pcs'}',
                                  style: kBodySmall.copyWith(color: Colors.grey),
                                ),
                                Text(
                                  'Unit ${product.costPrice != null ? 'cost' : 'price'}: ৳${unitValue.toStringAsFixed(2)}',
                                  style: kBodySmall.copyWith(color: Colors.grey),
                                ),
                              ],
                            ),
                          ),
                          Column(
                            crossAxisAlignment: CrossAxisAlignment.end,
                            children: [
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 3),
                                decoration: BoxDecoration(
                                  color: badgeColor.withValues(alpha: 0.12),
                                  borderRadius: BorderRadius.circular(4),
                                ),
                                child: Text(
                                  badgeText,
                                  style: TextStyle(
                                    color: badgeColor,
                                    fontSize: 10,
                                    fontWeight: FontWeight.bold,
                                  ),
                                ),
                              ),
                              const SizedBox(height: 6),
                              Text(
                                '৳${lineValuation.toStringAsFixed(2)}',
                                style: kBodyMedium.copyWith(
                                  fontWeight: FontWeight.w900,
                                  color: kPrimaryColor,
                                ),
                              ),
                            ],
                          ),
                        ],
                      ),
                    ),
                  );
                }),
              ],
            );
          }
          return const SizedBox.shrink();
        },
      ),
    );
  }

  Widget _summaryTile(String label, String value, Color color) {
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
