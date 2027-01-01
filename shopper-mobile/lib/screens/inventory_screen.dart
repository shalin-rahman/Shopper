import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';

import '../core/bloc/products/products_bloc.dart';
import '../core/design_system.dart';
import '../core/di/injection.dart';
import '../core/localized_text.dart';
import '../core/money.dart';
import '../data/repositories/auth_repository.dart';
import '../data/sources/local/preferences/app_preferences.dart';
import '../domain/entities/product.dart';
import '../widgets/index.dart';
import 'home_screen.dart' show RefusedAdjustmentsNotice;

class InventoryScreen extends StatefulWidget {
  const InventoryScreen({super.key, this.loadRole});

  // Tests pass this; the app reads the token.
  final Future<String?> Function()? loadRole;

  @override
  State<InventoryScreen> createState() => _InventoryScreenState();
}

class _InventoryScreenState extends State<InventoryScreen> {
  final TextEditingController _searchController = TextEditingController();
  bool _mayAdjust = false;

  Future<void> _loadRole() async {
    final role = await (widget.loadRole ?? () => signedInRole(getIt<AppPreferences>()))();
    if (mounted) setState(() => _mayAdjust = mayAdjustStock(role));
  }

  @override
  void initState() {
    super.initState();
    _loadRole();
    context.read<ProductsBloc>().add(const ProductsLoaded());
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  void _onSearchChanged(String query) {
    context.read<ProductsBloc>().add(ProductsSearched(query));
  }

  void _showAdjustmentDialog(BuildContext context, Product product, AppLocalizations l10n) {
    double quantity = 1.0;
    String type = 'damage';
    String notes = '';
    final productsBloc = context.read<ProductsBloc>();
    final scaffoldMessenger = ScaffoldMessenger.of(context);

    final types = [
      {'value': 'damage', 'label': l10n.reasonDamaged},
      {'value': 'gift_out', 'label': l10n.reasonGiftOut},
      {'value': 'expired', 'label': l10n.reasonExpired},
      {'value': 'return_out', 'label': l10n.reasonReturnOut},
      {'value': 'out', 'label': l10n.reasonAuditOut},
    ];

    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.transparent,
      builder: (modalContext) => StatefulBuilder(
        builder: (modalContext, setState) => Container(
          padding: EdgeInsets.only(
            bottom: MediaQuery.of(modalContext).viewInsets.bottom,
          ),
          decoration: const BoxDecoration(
            color: Colors.white,
            borderRadius: BorderRadius.vertical(top: Radius.circular(kBorderRadiusLarge * 2)),
          ),
          child: SingleChildScrollView(
            padding: const EdgeInsets.all(kSpacing16),
            child: ShopperColumn(
              spacing: kSpacing12,
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                Row(
                  mainAxisAlignment: MainAxisAlignment.spaceBetween,
                  children: [
                    Text(l10n.adjustStock, style: kHeadline6.copyWith(fontWeight: FontWeight.w900)),
                    IconButton(
                      icon: const Icon(Icons.close),
                      tooltip: l10n.close,
                      onPressed: () => Navigator.pop(modalContext),
                    ),
                  ],
                ),
                Text(
                  productName(l10n, product),
                  style: kBodyMedium.copyWith(color: kPrimaryColor, fontWeight: FontWeight.bold),
                ),
                const ShopperDivider(),

                // Adjustment Type
                Text(
                  l10n.adjustmentReason,
                  style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w900, color: Colors.grey),
                ),
                Wrap(
                  spacing: 8,
                  runSpacing: 8,
                  children: types.map((t) {
                    final isSelected = type == t['value'];
                    return FilterChip(
                      selected: isSelected,
                      label: Text(
                        t['label']!,
                        style: TextStyle(
                          fontSize: 12,
                          color: isSelected ? Colors.white : Colors.black87,
                          fontWeight: isSelected ? FontWeight.bold : FontWeight.normal,
                        ),
                      ),
                      selectedColor: kPrimaryColor,
                      checkmarkColor: Colors.white,
                      onSelected: (val) => setState(() => type = t['value']!),
                    );
                  }).toList(),
                ),

                // Quantity
                Row(
                  children: [
                    Expanded(
                      child: Text(
                        l10n.quantityToDeduct,
                        style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w900, color: Colors.grey),
                      ),
                    ),
                    Row(
                      children: [
                        IconButton(
                          icon: const Icon(Icons.remove_circle_outline, color: Colors.red),
                          tooltip: l10n.decreaseQuantity,
                          onPressed: quantity > 1 ? () => setState(() => quantity = roundQty(quantity - 1)) : null,
                        ),
                        InkWell(
                          onTap: product.allowDecimal
                              ? () async {
                                  final given =
                                      await askQuantity(modalContext, product, initial: quantity, byMoney: false);
                                  if (given != null && modalContext.mounted) setState(() => quantity = given);
                                }
                              : null,
                          child: Container(
                            padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 8),
                            decoration: BoxDecoration(
                              border: Border.all(color: Colors.grey.withValues(alpha: 0.3)),
                              borderRadius: BorderRadius.circular(8),
                            ),
                            child: Text(
                              product.allowDecimal
                                  ? '${formatQty(quantity)} ${product.unit ?? ''}'
                                  : formatQty(quantity),
                              style: kHeadline6,
                            ),
                          ),
                        ),
                        IconButton(
                          icon: const Icon(Icons.add_circle_outline, color: Colors.green),
                          tooltip: l10n.increaseQuantity,
                          onPressed: () => setState(() => quantity = roundQty(quantity + 1)),
                        ),
                      ],
                    ),
                  ],
                ),

                // Notes
                ShopperInputField(
                  label: l10n.notesOptional,
                  onChanged: (val) => notes = val,
                ),

                const SizedBox(height: kSpacing12),

                ShopperPrimaryButton(
                  text: l10n.confirmAdjustment,
                  onPressed: () {
                    final sku = product.sku?.trim() ?? '';
                    if (sku.isEmpty) {
                      Navigator.pop(modalContext);
                      return;
                    }
                    productsBloc.add(AdjustStockRequested(
                      sku: sku,
                      quantity: quantity,
                      type: type,
                      notes: notes,
                      reasonCode: type.toUpperCase(),
                      onDone: (error) => scaffoldMessenger.showSnackBar(
                        SnackBar(
                          content: Text(error == null ? l10n.adjustmentRecordedSyncing : errorText(l10n, error)),
                        ),
                      ),
                    ));
                    Navigator.pop(modalContext);
                  },
                ),
              ],
            ),
          ),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;

    return ShopperScreen(
      title: l10n.inventoryAudit,
      body: ShopperColumn(
        spacing: kSpacing16,
        children: [
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: kSpacing16),
            child: ShopperSearchBar(
              controller: _searchController,
              hintText: l10n.searchSkuOrName,
              onChanged: _onSearchChanged,
            ),
          ),

          const RefusedAdjustmentsNotice(),

          Expanded(
            child: BlocBuilder<ProductsBloc, ProductsState>(
              builder: (context, state) {
                if (state is ProductsLoading) {
                  return const Center(child: ShopperLoadingIndicator());
                } else if (state is ProductsLoadSuccess) {
                  if (state.products.isEmpty) {
                    return ShopperEmptyState(
                      title: l10n.inventoryAudit,
                      icon: Icons.inventory_2_outlined,
                      message: l10n.noMatchingItems,
                      action: const SizedBox.shrink(),
                    );
                  }

                  return ListView.separated(
                    padding: const EdgeInsets.all(kSpacing16),
                    itemCount: state.products.length,
                    separatorBuilder: (context, index) => const SizedBox(height: kSpacing12),
                    itemBuilder: (context, index) {
                      final product = state.products[index];
                      return ShopperCard(
                        padding: const EdgeInsets.all(kSpacing16),
                        child: Row(
                          children: [
                            Container(
                              width: 50,
                              height: 50,
                              decoration: BoxDecoration(
                                color: kPrimaryColor.withValues(alpha: 0.05),
                                borderRadius: BorderRadius.circular(12),
                              ),
                              child: const Icon(Icons.inventory_2, color: kPrimaryColor),
                            ),
                            const SizedBox(width: 16),
                            Expanded(
                              child: Column(
                                crossAxisAlignment: CrossAxisAlignment.start,
                                children: [
                                  Text(productName(l10n, product), style: kBodyLarge.copyWith(fontWeight: FontWeight.bold)),
                                  Text('SKU: ${product.sku}', style: kBodySmall.copyWith(color: Colors.grey)),
                                  const SizedBox(height: 4),
                                  Text(
                                    '${l10n.stockLabel}: ${formatQty(product.stockQuantity)}',
                                    style: TextStyle(
                                      color: product.isOutOfStock ||
                                              (product.minStockLevel != null
                                                  ? product.isLowStock
                                                  : product.stockQuantity < 5)
                                          ? Colors.red
                                          : Colors.green,
                                      fontWeight: FontWeight.bold,
                                      fontSize: 12,
                                    ),
                                  ),
                                ],
                              ),
                            ),
                            if (_mayAdjust)
                              ShopperSecondaryButton(
                                text: l10n.adjustLabel,
                                onPressed: (product.sku != null && product.sku!.trim().isNotEmpty)
                                    ? () => _showAdjustmentDialog(context, product, l10n)
                                    : null,
                              ),
                          ],
                        ),
                      );
                    },
                  );
                } else if (state is ProductsError) {
                  return Center(child: ShopperErrorText(error: errorText(l10n, state.message)));
                }
                return const SizedBox.shrink();
              },
            ),
          ),
        ],
      ),
    );
  }
}
