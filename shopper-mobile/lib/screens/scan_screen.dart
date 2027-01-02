import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:mobile_scanner/mobile_scanner.dart' show BarcodeCapture;
import 'package:shopper_mobile/l10n/app_localizations.dart';

import '../core/bloc/cart/cart_bloc.dart';
import '../core/design_system.dart';
import '../core/localized_text.dart';
import '../core/money.dart';
import '../core/di/injection.dart';
import '../domain/entities/product.dart';
import '../domain/repositories/product_repository.dart';
import '../navigation/app_router.dart';
import '../widgets/index.dart';

/// The product whose barcode or SKU is exactly [code], and its pack when the code is on the box.
({Product product, ProductPack? pack})? productForCode(Iterable<Product> products, String code) {
  final wanted = code.trim().toLowerCase();
  if (wanted.isEmpty) return null;
  for (final p in products) {
    if (p.barcode?.toLowerCase() == wanted || p.sku?.toLowerCase() == wanted) return (product: p, pack: null);
    for (final pack in p.packs) {
      if (pack.barcode?.toLowerCase() == wanted) return (product: p, pack: pack);
    }
  }
  return null;
}

/// Holds back a code the camera keeps reading, until it has not been seen for 2 seconds.
class CameraGate {
  final _seen = <String, DateTime>{};

  /// Whether this read of [code] counts. With [take] false nothing new is taken, but a code already
  /// taken is still being seen.
  bool allows(String code, DateTime at, {bool take = true}) {
    final last = _seen[code];
    if (take || last != null) _seen[code] = at;
    return take && (last == null || at.difference(last) >= const Duration(seconds: 2));
  }
}

/// Reads a price tag and adds the product to the sale; one with variants waits for a choice.
class ScanScreen extends StatefulWidget {
  const ScanScreen({super.key, this.findProducts, this.findVariants, this.camera = true});

  // Tests pass these; the app searches the local catalog and opens the camera.
  final Future<List<Product>> Function(String code)? findProducts;
  final Future<List<Product>> Function(String group)? findVariants;
  final bool camera;

  @override
  State<ScanScreen> createState() => _ScanScreenState();
}

class _ScanScreenState extends State<ScanScreen> {
  final _code = TextEditingController();
  Product? _product;
  ProductPack? _pack;
  List<Product> _variants = const [];
  String? _missing;
  final _gate = CameraGate();
  final _focus = FocusNode();
  bool _busy = false; // nothing else is looked up while a read is handled

  @override
  void dispose() {
    _code.dispose();
    _focus.dispose();
    super.dispose();
  }

  Future<List<Product>> _search(String code) async {
    final result = await getIt<ProductRepository>().searchProducts(code);
    return result.fold((_) => <Product>[], (found) => found);
  }

  Future<List<Product>> _variantsOf(String group) async {
    final result = await getIt<ProductRepository>().getVariants(group);
    return result.fold((_) => <Product>[], (found) => found);
  }

  Future<void> _lookUp(String code) async {
    // A USB scanner types its next code into an empty field, even while this one is still handled.
    _code.clear();
    if (_busy) return;
    _busy = true;
    try {
      await _show(code);
    } finally {
      _busy = false;
      if (mounted) _focus.requestFocus();
    }
  }

  Future<void> _show(String code) async {
    final found = productForCode(await (widget.findProducts ?? _search)(code.trim()), code);
    final group = found?.product.variantGroup;
    final variants = group == null ? const <Product>[] : await (widget.findVariants ?? _variantsOf)(group);
    if (!mounted) return;
    setState(() {
      _variants = variants;
      _product = found?.product;
      _pack = found?.pack;
      _missing = found == null ? code.trim() : null;
    });
    if (found != null && variants.length <= 1) await _add(AppLocalizations.of(context)!, found.product);
  }

  String _variantLabel(AppLocalizations l10n, Product p) {
    final sizeAndColor = [p.size, p.color].whereType<String>().join(', ');
    return sizeAndColor.isEmpty ? productName(l10n, p) : sizeAndColor;
  }

  Future<void> _onDetect(BarcodeCapture capture) async {
    final value = capture.barcodes.isEmpty ? null : capture.barcodes.first.rawValue;
    // The camera keeps reading while the cart or checkout lies on top of this page.
    if (value == null || !(ModalRoute.of(context)?.isCurrent ?? true)) return;
    if (!_gate.allows(value, DateTime.now(), take: !_busy)) return;
    await _lookUp(value);
  }

  Future<void> _add(AppLocalizations l10n, Product product) async {
    final pack = _pack;
    final weighed = pack == null && product.allowDecimal;
    final quantity = weighed ? await askQuantity(context, product) : 1.0;
    if (quantity == null || !mounted) return;
    final bloc = context.read<CartBloc>();
    final result = bloc.stream.firstWhere((s) => s is CartLoadSuccess || s is CartError, orElse: () => CartInitial());
    bloc.add(ItemAddedToCart(productId: product.id, quantity: quantity, packId: pack?.id));
    final answer = await result;
    if (!mounted) return;
    // A product looked up meanwhile stays on screen.
    if (identical(_product, product)) setState(() => _product = null);
    final text = answer is CartError ? errorText(l10n, answer.message) : l10n.scanAdded(productName(l10n, product));
    ScaffoldMessenger.of(context).showSnackBar(
      SnackBar(content: Text(text), duration: const Duration(seconds: 2)),
    );
  }

  /// The Add button: one add at a time, and no lookup while it runs.
  Future<void> _addTapped(AppLocalizations l10n, Product product) async {
    if (_busy) return;
    _busy = true;
    try {
      await _add(l10n, product);
    } finally {
      _busy = false;
    }
  }

  /// The cart's total, to open the cart with; nothing while the cart is empty.
  Widget _cartButton(AppLocalizations l10n) => BlocBuilder<CartBloc, CartState>(
        builder: (context, state) => state is CartLoadSuccess && state.cart.items.isNotEmpty
            ? SafeArea(
                child: Padding(
                  padding: const EdgeInsets.all(kSpacing12),
                  child: FilledButton.icon(
                    key: const Key('scan-cart'),
                    onPressed: () => Navigator.pushNamed(context, AppRouter.cart),
                    icon: Icon(Icons.shopping_cart, semanticLabel: l10n.cart),
                    label: Text('৳${state.cart.total.toStringAsFixed(2)}'),
                  ),
                ),
              )
            : const SizedBox.shrink(),
      );

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final product = _product;
    final otherName = (l10n.localeName == 'bn' ? product?.nameEn : product?.nameBn) ?? '';
    final maker = [product?.brand, product?.manufacturer].whereType<String>().join(' · ');
    final sizeAndColor = [product?.size, product?.color].whereType<String>().join(', ');
    return ShopperScreen(
      title: l10n.scanProduct,
      bottomNavigationBar: _cartButton(l10n),
      body: ListView(
        padding: const EdgeInsets.all(kSpacing16),
        children: [
          const CatalogAgeNotice(),
          Text(l10n.scanHint, style: kBodySmall),
          const SizedBox(height: kSpacing12),
          if (widget.camera) ...[
            SizedBox(height: 240, child: ScanCamera(onDetect: _onDetect)),
            const SizedBox(height: kSpacing12),
          ],
          // A USB or Bluetooth scanner types into this field and presses Enter.
          TextField(
            controller: _code,
            focusNode: _focus,
            decoration: InputDecoration(labelText: l10n.scanCode, prefixIcon: const Icon(Icons.qr_code)),
            textInputAction: TextInputAction.search,
            onSubmitted: _lookUp,
          ),
          const SizedBox(height: kSpacing12),
          if (_missing != null) ShopperErrorText(error: l10n.scanNotFound(_missing!)),
          if (product != null)
            ShopperCard(
              padding: const EdgeInsets.all(kSpacing16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  Text(productName(l10n, product), style: kHeadline6),
                  if (otherName.isNotEmpty && otherName != productName(l10n, product)) Text(otherName),
                  if (maker.isNotEmpty) Text(maker, style: kBodySmall),
                  if (sizeAndColor.isNotEmpty) Text(sizeAndColor, style: kHeadline6),
                  Text('${product.sku ?? ''}  ${product.category ?? ''}', style: kBodySmall),
                  const SizedBox(height: kSpacing8),
                  Text(
                    '৳${(_pack?.pricedFor(product).sellPrice ?? product.effectivePrice).toStringAsFixed(2)}',
                    style: kHeadline3,
                  ),
                  Text(l10n.scanStock('${formatQty(product.stockQuantity)} ${product.unit ?? ''}'.trim())),
                  if (_variants.length > 1) ...[
                    const SizedBox(height: kSpacing8),
                    Wrap(
                      spacing: kSpacing8,
                      children: [
                        for (final variant in _variants)
                          ChoiceChip(
                            label: Text(_variantLabel(l10n, variant)),
                            selected: variant.id == product.id,
                            onSelected: (_) => setState(() {
                              _product = variant;
                              _pack = null;
                            }),
                          ),
                      ],
                    ),
                  ],
                  if (product.packs.isNotEmpty) ...[
                    const SizedBox(height: kSpacing8),
                    Wrap(
                      spacing: kSpacing8,
                      children: [
                        for (final pack in [null, ...product.packs])
                          ChoiceChip(
                            label: Text(pack == null
                                ? product.unit ?? l10n.unitPiece
                                : packLabel(l10n, pack, product.unit)),
                            selected: _pack?.id == pack?.id,
                            onSelected: (_) => setState(() => _pack = pack),
                          ),
                      ],
                    ),
                  ],
                  const SizedBox(height: kSpacing12),
                  ShopperPrimaryButton(text: l10n.scanAdd, onPressed: () => _addTapped(l10n, product)),
                ],
              ),
            ),
        ],
      ),
    );
  }
}
