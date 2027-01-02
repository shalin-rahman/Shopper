import 'package:flutter/material.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';

import '../core/design_system.dart';
import '../core/di/injection.dart';
import '../core/localized_text.dart';
import '../core/money.dart';
import '../data/sources/local/preferences/app_preferences.dart';
import '../domain/entities/product.dart';

/// Asks how much of a weighed product: a quantity, or an amount of money that the customer wants to
/// spend, VAT included. Null when closed without an answer.
///
/// [price] is the price of a unit on this sale, where it differs from the product's.
/// [vatRatePct] is looked up when not given. With [byMoney] false only a quantity can be given; with [whole] only a whole number,
/// counted in [unit] (a pack's name) where that is given.
Future<double?> askQuantity(
  BuildContext context,
  Product product, {
  double? initial,
  double? price,
  double? vatRatePct,
  bool byMoney = true,
  bool whole = false,
  String? unit,
}) async {
  var rate = vatRatePct ?? product.taxRate;
  if (rate == null && getIt.isRegistered<AppPreferences>()) {
    rate = await getIt<AppPreferences>().getDefaultVatRate();
  }
  final lineDecimals =
      getIt.isRegistered<AppPreferences>() ? await getIt<AppPreferences>().getSaleLineDecimals() : 2;
  final inclusive =
      getIt.isRegistered<AppPreferences>() && await getIt<AppPreferences>().getPricesIncludeVat();
  if (!context.mounted) return null;
  return showDialog<double>(
    context: context,
    builder: (_) => _QuantityPad(
      product: product,
      initial: initial,
      price: price,
      vatRatePct: rate ?? 0,
      lineDecimals: lineDecimals,
      pricesIncludeVat: inclusive,
      byMoney: byMoney && !whole,
      whole: whole,
      unit: unit,
    ),
  );
}

class _QuantityPad extends StatefulWidget {
  const _QuantityPad({
    required this.product,
    this.initial,
    this.price,
    required this.vatRatePct,
    required this.lineDecimals,
    required this.pricesIncludeVat,
    required this.byMoney,
    this.whole = false,
    this.unit,
  });

  final Product product;
  final double? initial;
  final double? price;
  final double vatRatePct;
  final int lineDecimals;
  final bool pricesIncludeVat;
  final bool byMoney;
  final bool whole;
  final String? unit;

  @override
  State<_QuantityPad> createState() => _QuantityPadState();
}

class _QuantityPadState extends State<_QuantityPad> {
  late final _text = TextEditingController(text: widget.initial == null ? '' : formatQty(widget.initial!));
  bool _money = false;

  @override
  void initState() {
    super.initState();
    _text.selection = TextSelection(baseOffset: 0, extentOffset: _text.text.length);
  }

  @override
  void dispose() {
    _text.dispose();
    super.dispose();
  }

  double get _price => widget.price ?? widget.product.effectivePrice;

  double get _quantity {
    final value = parseNumber(_text.text) ?? 0;
    if (widget.whole) return value == value.roundToDouble() && value <= 9999 ? value : 0;
    final quantity = _money ? qtyForMoney(value, _price, widget.vatRatePct, widget.pricesIncludeVat) : roundQty(value);
    // More than a line can hold: a barcode scanned into the pad, not a quantity.
    return quantity <= 999999 ? quantity : 0;
  }

  void _done() {
    if (_quantity > 0) Navigator.pop(context, _quantity);
  }

  /// 250 g, 500 g and 1 kg as quantities of [unit]; none for a unit that is not a weight.
  List<(String, double)> _weights(AppLocalizations l10n, String unit) {
    final perKg = switch (unit.trim().toLowerCase()) {
      'kg' || 'কেজি' || 'কে.জি.' || 'কিলো' || 'কিলোগ্রাম' => 1,
      'g' || 'gm' || 'gram' || 'গ্রাম' => 1000,
      _ => 0,
    };
    if (perKg == 0) return const [];
    return [(l10n.weight250g, 0.25 * perKg), (l10n.weight500g, 0.5 * perKg), (l10n.weight1kg, 1.0 * perKg)];
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final ownUnit = widget.unit ?? widget.product.unit ?? '';
    final unit = ownUnit.isEmpty ? '' : l10n.unitName(ownUnit);
    final amount = lineMoney(_quantity, _price, widget.lineDecimals);
    final total = widget.pricesIncludeVat ? amount : amount + vatOf(amount, widget.vatRatePct);
    return AlertDialog(
      title: Text(productName(l10n, widget.product)),
      scrollable: true,
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          if (widget.byMoney) ...[
            SegmentedButton<bool>(
              segments: [
                ButtonSegment(value: false, label: Text(l10n.quantityIn(unit))),
                ButtonSegment(value: true, label: Text(l10n.quantityByMoney)),
              ],
              selected: {_money},
              showSelectedIcon: false,
              onSelectionChanged: (choice) => setState(() {
                _money = choice.single;
                _text.clear();
              }),
            ),
            const SizedBox(height: kSpacing12),
          ],
          TextField(
            key: const Key('quantity-pad'),
            controller: _text,
            autofocus: true,
            keyboardType: TextInputType.numberWithOptions(decimal: !widget.whole),
            decoration: InputDecoration(
              labelText: _money ? l10n.quantityMoneyLabel : l10n.quantityIn(unit),
            ),
            onChanged: (_) => setState(() {}),
            onSubmitted: (_) => _done(),
          ),
          if (!_money && !widget.whole && _weights(l10n, unit).isNotEmpty)
            Wrap(
              spacing: kSpacing8,
              children: [
                for (final (label, quantity) in _weights(l10n, unit))
                  ActionChip(
                    label: Text(label),
                    onPressed: () => setState(() => _text.text = formatQty(quantity)),
                  ),
              ],
            ),
          const SizedBox(height: kSpacing12),
          Text(
            widget.byMoney
                ? '${l10n.qtyOf(_quantity, unit)} = ${l10n.taka(total)}'
                : l10n.qtyOf(_quantity, unit),
            style: kHeadline6,
          ),
        ],
      ),
      actions: [
        TextButton(onPressed: () => Navigator.pop(context), child: Text(l10n.cancel)),
        TextButton(onPressed: _quantity > 0 ? _done : null, child: Text(l10n.confirm)),
      ],
    );
  }
}

/// Asks for a new price of a sale line: any price above 0. [unit] is what the price is for.
/// Null when closed without an answer.
Future<double?> askPrice(BuildContext context, {required String title, required String unit, required double initial}) =>
    showDialog<double>(context: context, builder: (_) => _PricePad(title: title, unit: unit, initial: initial));

class _PricePad extends StatefulWidget {
  const _PricePad({required this.title, required this.unit, required this.initial});

  final String title;
  final String unit;
  final double initial;

  @override
  State<_PricePad> createState() => _PricePadState();
}

class _PricePadState extends State<_PricePad> {
  late final _text = TextEditingController(text: widget.initial.toStringAsFixed(2));

  @override
  void initState() {
    super.initState();
    // The first digit typed replaces the old price.
    _text.selection = TextSelection(baseOffset: 0, extentOffset: _text.text.length);
  }

  @override
  void dispose() {
    _text.dispose();
    super.dispose();
  }

  double get _price => roundMoney(parseNumber(_text.text) ?? 0);

  bool get _valid => _price > 0 && _price <= 999999.99;

  void _done() {
    if (_valid) Navigator.pop(context, _price);
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return AlertDialog(
      title: Text(widget.title),
      scrollable: true,
      content: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          TextField(
            key: const Key('price-pad'),
            controller: _text,
            autofocus: true,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            decoration: InputDecoration(labelText: l10n.priceOf(widget.unit), prefixText: '৳ '),
            onChanged: (_) => setState(() {}),
            onSubmitted: (_) => _done(),
          ),
          const SizedBox(height: kSpacing12),
          Text(l10n.priceThisSaleOnly, style: kBodySmall),
        ],
      ),
      actions: [
        TextButton(onPressed: () => Navigator.pop(context), child: Text(l10n.cancel)),
        TextButton(onPressed: _valid ? _done : null, child: Text(l10n.confirm)),
      ],
    );
  }
}
