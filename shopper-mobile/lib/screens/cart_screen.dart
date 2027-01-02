import 'dart:async';

import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import '../core/design_system.dart';
import '../core/localized_text.dart';
import '../core/bloc/cart/cart_bloc.dart';
import '../core/money.dart';
import '../data/repositories/till_desk.dart';
import '../domain/entities/cart.dart';
import '../domain/entities/held_sale.dart';
import '../navigation/app_router.dart';
import '../widgets/index.dart';
import 'held_sales_screen.dart';

class CartScreen extends StatefulWidget {
  const CartScreen({super.key, this.desk = const TillDesk()});

  final TillDesk desk;

  @override
  State<CartScreen> createState() => _CartScreenState();
}

class _CartScreenState extends State<CartScreen> {
  int _heldCount = 0;
  StreamSubscription<List<HeldSale>>? _heldSub;

  @override
  void initState() {
    super.initState();
    context.read<CartBloc>().add(CartLoaded());
    _heldSub = widget.desk.held().listen((held) {
      if (mounted) setState(() => _heldCount = held.length);
    });
  }

  @override
  void dispose() {
    _heldSub?.cancel();
    super.dispose();
  }

  Future<void> _hold(AppLocalizations l10n) async {
    final bloc = context.read<CartBloc>();
    var note = '';
    final sure = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(l10n.holdSale),
        content: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Text(l10n.holdSaleBody),
            TextField(
              key: const Key('holdNote'),
              maxLength: 60,
              decoration: InputDecoration(labelText: l10n.notesOptional),
              onChanged: (text) => note = text,
            ),
          ],
        ),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: Text(l10n.cancel)),
          TextButton(onPressed: () => Navigator.pop(context, true), child: Text(l10n.hold)),
        ],
      ),
    );
    if (sure == true) bloc.add(CartHeld(note.trim()));
  }

  Future<void> _openHeld() async {
    final bloc = context.read<CartBloc>();
    final id = await Navigator.push<String>(
      context,
      MaterialPageRoute(builder: (_) => HeldSalesScreen(desk: widget.desk)),
    );
    if (id != null) bloc.add(HeldSaleRestored(id));
  }

  /// Says what is different in a sale that was brought back.
  void _tellRestored(AppLocalizations l10n, RestoredSale restored) {
    final lines = [
      if (restored.heldCurrent) l10n.heldCurrentToo,
      for (final c in restored.priceChanges)
        l10n.heldPriceChanged(
            nameOf(l10n, c.nameEn, c.nameBn), c.from.toStringAsFixed(2), c.to.toStringAsFixed(2)),
      for (final m in restored.missing) l10n.heldMissing(nameOf(l10n, m.nameEn, m.nameBn)),
    ];
    if (lines.isEmpty) return;
    showDialog<void>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(l10n.heldBack),
        content: SingleChildScrollView(child: Text(lines.join('\n\n'))),
        actions: [TextButton(onPressed: () => Navigator.pop(context), child: Text(l10n.close))],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return ShopperScreen(
      title: l10n.cart,
      body: BlocConsumer<CartBloc, CartState>(
        listener: (context, state) {
          if (state is CartRestored) _tellRestored(l10n, state.restored);
          if (state is CartError) {
            ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(errorText(l10n, state.message))));
          }
        },
        builder: (context, state) {
          if (state is CartLoading) {
            return const Center(child: ShopperLoadingIndicator());
          } else if (state is CartLoadSuccess) {
            final cart = state.cart;
            if (cart.items.isEmpty) {
              return ShopperEmptyState(
                title: l10n.cart,
                icon: Icons.shopping_cart_outlined,
                message: l10n.cartEmpty,
                action: Column(
                  mainAxisSize: MainAxisSize.min,
                  children: [
                    ShopperPrimaryButton(
                      text: l10n.goToProducts,
                      onPressed: () => Navigator.pushNamed(context, AppRouter.products),
                    ),
                    if (_heldCount > 0) ...[
                      const SizedBox(height: kSpacing12),
                      ShopperSecondaryButton(text: l10n.heldSalesCount(_heldCount), onPressed: _openHeld),
                    ],
                  ],
                ),
              );
            }
            return Column(
              children: [
                Expanded(
                  child: ListView.builder(
                    padding: const EdgeInsets.all(kSpacing16),
                    itemCount: cart.items.length + 1,
                    itemBuilder: (context, index) {
                      // After the last line, not in the footer, which must leave room for the lines on a small phone.
                      if (index == cart.items.length) {
                        return Wrap(
                          alignment: WrapAlignment.spaceBetween,
                          children: [
                            TextButton.icon(
                              icon: const Icon(Icons.pause_circle_outline),
                              label: Text(l10n.holdSale),
                              onPressed: () => _hold(l10n),
                            ),
                            if (_heldCount > 0)
                              TextButton(onPressed: _openHeld, child: Text(l10n.heldSalesCount(_heldCount))),
                          ],
                        );
                      }
                      final item = cart.items[index];
                      return Padding(
                        padding: const EdgeInsets.only(bottom: kSpacing16),
                        child: ShopperCard(
                          child: Padding(
                            padding: const EdgeInsets.all(kSpacing12),
                            child: _CartLine(item: item),
                          ),
                        ),
                      );
                    },
                  ),
                ),
                // Footer Total
                ShopperCard(
                  child: Padding(
                    padding: const EdgeInsets.all(kSpacing24),
                    child: Column(
                      children: [
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text(l10n.subtotal, style: kBodyMedium),
                            Text(cart.subtotal.toStringAsFixed(2), style: kBodyMedium),
                          ],
                        ),
                        const SizedBox(height: kSpacing8),
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Expanded(child: Text(cart.pricesIncludeVat ? l10n.vatIncluded : l10n.taxVat, style: kBodyMedium)),
                            Text(cart.taxAmount.toStringAsFixed(2), style: kBodyMedium),
                          ],
                        ),
                        if (cart.rounding != 0) ...[
                          const SizedBox(height: kSpacing8),
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Expanded(child: Text(l10n.rounding, style: kBodyMedium)),
                              Text(cart.rounding.toStringAsFixed(2), style: kBodyMedium),
                            ],
                          ),
                        ],
                        const Divider(height: kSpacing32),
                        Row(
                          mainAxisAlignment: MainAxisAlignment.spaceBetween,
                          children: [
                            Text(l10n.total, style: kHeadline3),
                            Text(cart.total.toStringAsFixed(2),
                                style: kHeadline3.copyWith(color: kPrimaryColor)),
                          ],
                        ),
                        const SizedBox(height: kSpacing24),
                        ShopperPrimaryButton(
                          text: l10n.checkout,
                          onPressed: () => Navigator.pushNamed(context, AppRouter.checkout),
                        ),
                      ],
                    ),
                  ),
                ),
              ],
            );
          } else if (state is CartError) {
            return Center(child: ShopperErrorText(error: errorText(l10n, state.message)));
          }
          return const SizedBox.shrink();
        },
      ),
    );
  }
}

class _CartLine extends StatelessWidget {
  const _CartLine({required this.item});

  final CartItem item;

  void _setCount(BuildContext context, double count) =>
      context.read<CartBloc>().add(CartItemUpdated(cartItemId: item.id, quantity: count));

  Future<void> _askQuantity(BuildContext context) async {
    final quantity =
        await askQuantity(context, item.product,
            initial: item.quantity, price: item.unitPrice, vatRatePct: item.vatRatePct);
    if (quantity != null && context.mounted) _setCount(context, quantity);
  }

  Future<void> _askCount(BuildContext context) async {
    final count = await askQuantity(context, item.product,
        initial: item.count,
        vatRatePct: item.vatRatePct,
        whole: true,
        unit: item.pack == null ? null : packLabel(AppLocalizations.of(context)!, item.pack!, item.product.unit));
    if (count != null && context.mounted) _setCount(context, count);
  }

  Future<void> _askPrice(BuildContext context) async {
    final l10n = AppLocalizations.of(context)!;
    final price = await askPrice(
      context,
      title: productName(l10n, item.product),
      unit: item.pack == null
          ? item.product.unit ?? l10n.unitPiece
          : packLabel(l10n, item.pack!, item.product.unit),
      initial: item.countPrice,
    );
    if (price != null && context.mounted) {
      context.read<CartBloc>().add(CartItemUpdated(cartItemId: item.id, price: price));
    }
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final bloc = context.read<CartBloc>();
    final product = item.product;
    final pack = item.pack;
    final weighed = pack == null && product.allowDecimal;
    // A pack that the shop has switched off since stays on this line.
    final packs = [
      ...product.packs,
      if (pack != null && !product.packs.any((p) => p.id == pack.id)) pack,
    ];
    return Column(
      crossAxisAlignment: CrossAxisAlignment.stretch,
      children: [
        Row(
          children: [
            Expanded(
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(productName(l10n, product), style: kBodyLarge.copyWith(fontWeight: FontWeight.bold)),
                  InkWell(
                    key: const Key('line-price'),
                    onTap: () => _askPrice(context),
                    child: Padding(
                      padding: const EdgeInsets.symmetric(vertical: kSpacing12),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          Flexible(
                            child: Text('${l10n.pricePrefix} ${item.countPrice.toStringAsFixed(2)}', style: kBodySmall),
                          ),
                          const SizedBox(width: kSpacing4),
                          Icon(Icons.edit_outlined, size: 14, semanticLabel: l10n.changePrice),
                        ],
                      ),
                    ),
                  ),
                  Text('= ৳${item.amount.toStringAsFixed(2)}', style: kBodySmall),
                ],
              ),
            ),
            if (weighed) ...[
              OutlinedButton(
                onPressed: () => _askQuantity(context),
                child: Text('${formatQty(item.quantity)} ${product.unit ?? ''}'),
              ),
              IconButton(
                icon: const Icon(Icons.delete_outline),
                tooltip: l10n.removeLine,
                onPressed: () => bloc.add(ItemRemovedFromCart(item.id)),
              ),
            ] else
              ShopperQuantitySelector(
                quantity: item.count.round(),
                minQuantity: 0,
                maxQuantity: 9999,
                onTapCount: () => _askCount(context),
                onChanged: (val) =>
                    val == 0 ? bloc.add(ItemRemovedFromCart(item.id)) : _setCount(context, val.toDouble()),
              ),
          ],
        ),
        if (packs.isNotEmpty)
          DropdownButton<String>(
            isExpanded: true,
            value: pack?.id ?? '',
            items: [
              DropdownMenuItem(value: '', child: Text(product.unit ?? l10n.unitPiece)),
              for (final p in packs)
                DropdownMenuItem(value: p.id, child: Text(packLabel(l10n, p, product.unit))),
            ],
            onChanged: (id) =>
                bloc.add(CartItemPackChanged(cartItemId: item.id, packId: id == null || id.isEmpty ? null : id)),
          ),
      ],
    );
  }
}
