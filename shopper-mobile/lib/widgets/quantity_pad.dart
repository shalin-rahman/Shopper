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
/// [vatRatePct] is looked up when not given. With [byMoney] false only a quantity can be given; with [whole] only a whole number,
/// counted in [unit] (a pack's name) where that is given.
Future<double?> askQuantity(
  BuildContext context,
  Product product, {
  double? initial,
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
  if (!context.mounted) return null;
  return showDialog<double>(
    context: context,
    builder: (_) => _QuantityPad(
      product: product,
      initial: initial,
      vatRatePct: rate ?? 0,
      lineDecimals: lineDecimals,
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
    required this.vatRatePct,
    required this.lineDecimals,
    required this.byMoney,
    this.whole = false,
    this.unit,
  });

  final Product product;
  final double? initial;
  final double vatRatePct;
  final int lineDecimals;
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
  void dispose() {
    _text.dispose();
    super.dispose();
  }

  double get _price => widget.product.effectivePrice;

  double get _quantity {
    final value = parseNumber(_text.text) ?? 0;
    if (widget.whole) return value == value.roundToDouble() && value <= 9999 ? value : 0;
    return _money ? qtyForMoney(value, _price, widget.vatRatePct) : roundQty(value);
  }

  void _done() {
    if (_quantity > 0) Navigator.pop(context, _quantity);
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    final unit = widget.unit ?? widget.product.unit ?? '';
    final amount = lineMoney(_quantity, _price, widget.lineDecimals);
    final total = amount + vatOf(amount, widget.vatRatePct);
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
            const SizedBox(height: kSpacing16),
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
          const SizedBox(height: kSpacing12),
          Text(
            widget.byMoney
                ? '${formatQty(_quantity)} $unit = ৳${total.toStringAsFixed(2)}'
                : '${formatQty(_quantity)} $unit',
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
