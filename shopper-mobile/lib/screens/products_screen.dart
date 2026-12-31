import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import '../core/bloc/cart/cart_bloc.dart';
import '../core/bloc/products/products_bloc.dart';
import '../domain/entities/product.dart';
import '../navigation/app_router.dart';
import '../widgets/index.dart';
import '../core/design_system.dart';
import '../core/localized_text.dart';
import 'home_screen.dart' show RefusedAdjustmentsNotice;

class ProductsScreen extends StatefulWidget {
  const ProductsScreen({super.key});

  @override
  State<ProductsScreen> createState() => _ProductsScreenState();
}

class _ProductsScreenState extends State<ProductsScreen> {
  final TextEditingController _searchController = TextEditingController();

  @override
  void initState() {
    super.initState();
    // Load initial products
    context.read<ProductsBloc>().add(const ProductsLoaded());
  }

  bool _hidden = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    // A kept tab shown again reads what changed meanwhile, for the same search.
    final shown = TickerMode.valuesOf(context).enabled;
    if (shown && _hidden) context.read<ProductsBloc>().add(ProductsRefreshed(query: _searchController.text));
    _hidden = !shown;
  }

  @override
  void dispose() {
    _searchController.dispose();
    super.dispose();
  }

  void _onSearchChanged(String query) {
    context.read<ProductsBloc>().add(ProductsSearched(query));
  }

  Future<void> _addToCart(BuildContext context, AppLocalizations l10n, Product product) async {
    final quantity = product.allowDecimal ? await askQuantity(context, product) : 1.0;
    if (quantity == null || !context.mounted) return;
    context.read<CartBloc>().add(
          ItemAddedToCart(productId: product.id, quantity: quantity),
        );
    // Added from a search: the next one is searched for from empty.
    if (_searchController.text.isNotEmpty) {
      _searchController.clear();
      _onSearchChanged('');
      setState(() {}); // takes the clear button off the search bar
    }
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(
        content: Text('${productName(l10n, product)} — ${l10n.cart}'),
        duration: const Duration(seconds: 2),
        // A bar with an action stays until dismissed unless told otherwise, and it covers the buttons below.
        persist: false,
        action: SnackBarAction(
          label: l10n.cart,
          onPressed: () => Navigator.pushNamed(context, AppRouter.cart),
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;

    return ShopperScreen(
      title: l10n.products,
      actions: [
        IconButton(
          icon: const Icon(Icons.cloud_sync_outlined),
          tooltip: l10n.refreshAll,
          onPressed: () =>
              context.read<ProductsBloc>().add(ProductsRefreshed(query: _searchController.text, all: true)),
        ),
      ],
      body: ShopperColumn(
        spacing: kSpacing16,
        children: [
          // Search Bar
          Padding(
            padding: const EdgeInsets.symmetric(horizontal: kSpacing16),
            child: Row(
              children: [
                Expanded(
                  child: ShopperSearchBar(
                    controller: _searchController,
                    hintText: l10n.searchProducts,
                    onChanged: _onSearchChanged,
                  ),
                ),
                IconButton(
                  key: const Key('products-scan'),
                  icon: const Icon(Icons.qr_code_scanner),
                  tooltip: l10n.scanProduct,
                  onPressed: () => Navigator.pushNamed(context, AppRouter.scan),
                ),
              ],
            ),
          ),

          const RefusedAdjustmentsNotice(),
          const CatalogAgeNotice(),

          // Product List/Grid
          Expanded(
            child: BlocBuilder<ProductsBloc, ProductsState>(
              builder: (context, state) {
                if (state is ProductsLoading) {
                  return const Center(child: ShopperLoadingIndicator());
                } else if (state is ProductsLoadSuccess) {
                  if (state.products.isEmpty) {
                    return ShopperEmptyState(
                      title: l10n.noProductsFound,
                      icon: Icons.inventory_2_outlined,
                      message: l10n.noProductsFound,
                      action: ShopperPrimaryButton(
                        text: l10n.refresh,
                        onPressed: () => context.read<ProductsBloc>().add(const ProductsLoaded()),
                      ),
                    );
                  }

                  return RefreshIndicator(
                    onRefresh: () async {
                      context.read<ProductsBloc>().add(ProductsRefreshed(query: _searchController.text));
                    },
                    child: Padding(
                      padding: const EdgeInsets.all(kSpacing16),
                      child: ShopperResponsiveGrid(
                        scrolls: true,
                        // Room for a two-line name and the maker on a 360 px phone.
                        childAspectRatio: 0.62,
                        children: state.products.map((product) {
                          return ShopperProductCard(
                            name: productName(l10n, product),
                            description: product.manufacturer,
                            price: '৳${product.effectivePrice.toStringAsFixed(2)}',
                            imageUrl: product.imageUrl,
                            isOutOfStock: product.isOutOfStock,
                            onTap: () => _addToCart(context, l10n, product),
                          );
                        }).toList(),
                      ),
                    ),
                  );
                } else if (state is ProductsError) {
                  return Center(
                    child: ShopperColumn(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        ShopperErrorText(error: errorText(l10n, state.message)),
                        const SizedBox(height: kSpacing16),
                        ShopperPrimaryButton(
                          text: l10n.retry,
                          onPressed: () => context.read<ProductsBloc>().add(const ProductsLoaded()),
                        ),
                      ],
                    ),
                  );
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
