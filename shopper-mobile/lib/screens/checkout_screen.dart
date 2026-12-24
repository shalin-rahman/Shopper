import 'dart:math' as math;

import 'package:shopper_mobile/l10n/app_localizations.dart';
import '../core/design_system.dart';
import '../core/localized_text.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import '../core/bloc/cart/cart_bloc.dart';
import '../core/bloc/orders/orders_bloc.dart';
import '../core/bloc/printer/printer_bloc.dart';
import '../domain/entities/order.dart';
import '../widgets/index.dart';

// From this total on, Mushak 6.10 needs the buyer's BIN, NID or TIN.
const _buyerNumberFrom = 200000;

class CheckoutScreen extends StatefulWidget {
  const CheckoutScreen({super.key});

  @override
  State<CheckoutScreen> createState() => _CheckoutScreenState();
}

class _CheckoutScreenState extends State<CheckoutScreen> {
  final TextEditingController _nameController = TextEditingController();
  final TextEditingController _phoneController = TextEditingController();
  final TextEditingController _notesController = TextEditingController();
  final TextEditingController _amountPaidController = TextEditingController();

  String _paymentMethod = 'cash';
  double _total = 0;
  // Blocks a second tap: the cart on screen still holds the items while the sale is saved.
  bool _placing = false;

  @override
  void initState() {
    super.initState();
    final cartState = context.read<CartBloc>().state;
    if (cartState is CartLoadSuccess) {
      _total = cartState.cart.total;
      _amountPaidController.text = _total.toStringAsFixed(2);
    }
  }

  @override
  void dispose() {
    _nameController.dispose();
    _phoneController.dispose();
    _notesController.dispose();
    _amountPaidController.dispose();
    super.dispose();
  }

  bool get _onCredit => _paymentMethod == 'credit';

  // Null when the text is not an amount. Bangla digits count.
  double? get _amount {
    final text = _amountPaidController.text
        .trim()
        .replaceAllMapped(RegExp('[০-৯]'), (m) => '${m[0]!.codeUnitAt(0) - 0x09E6}');
    final value = double.tryParse(text);
    return value != null && value.isFinite && value >= 0 ? value : null;
  }

  double get _received => _onCredit ? 0 : _amount ?? 0;

  // Rounded to paisa, so float noise is neither change nor due.
  double get _change => math.max(0, ((_received - _total) * 100).round() / 100);
  double get _due => math.max(0, ((_total - _received) * 100).round() / 100);

  Future<bool> _confirm(String title, String body) async {
    final l10n = AppLocalizations.of(context)!;
    final confirmed = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: Text(title),
        content: Text(body),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(dialogContext, false),
            child: Text(l10n.cancel),
          ),
          TextButton(
            onPressed: () => Navigator.pop(dialogContext, true),
            child: Text(l10n.confirm),
          ),
        ],
      ),
    );
    return confirmed ?? false;
  }

  Future<void> _onPlaceOrder() async {
    if (!_onCredit && _amount == null) {
      ScaffoldMessenger.of(context).showSnackBar(
        SnackBar(content: Text(AppLocalizations.of(context)!.amountInvalid)),
      );
      return;
    }
    final loaded = context.read<CartBloc>().state;
    if (loaded is CartLoadSuccess) _total = loaded.cart.total;
    final l10n = AppLocalizations.of(context)!;
    if (!_onCredit && _due > 0) {
      final due = '৳${_due.toStringAsFixed(2)}';
      if (!await _confirm(l10n.dueConfirmTitle(due), l10n.dueConfirmBody)) return;
    }
    if (_total >= _buyerNumberFrom) {
      if (!mounted || !await _confirm(l10n.buyerNumberTitle, l10n.buyerNumberBody)) return;
    }
    if (!mounted || _placing) return;
    final cartState = context.read<CartBloc>().state;
    if (cartState is CartLoadSuccess) {
      setState(() => _placing = true);
      context.read<OrdersBloc>().add(OrderCreated(
        cart: cartState.cart,
        customerName: _nameController.text.isNotEmpty ? _nameController.text : null,
        customerPhone: _phoneController.text.isNotEmpty ? _phoneController.text : null,
        notes: _notesController.text.isNotEmpty ? _notesController.text : null,
        paymentMethod: _paymentMethod,
        amountPaid: math.min(_received, _total),
      ));
    }
  }

  String _formatOrderReceipt(Order order) {
    final buffer = StringBuffer();
    buffer.writeln('SHOPPER POS');
    buffer.writeln('Order: ${order.orderNumber}');
    if (order.customerName != null && order.customerName!.isNotEmpty) {
      buffer.writeln('Customer: ${order.customerName}');
    }
    buffer.writeln('--------------------------------');
    for (final item in order.items) {
      buffer.writeln(item.productName);
      buffer.writeln(
        '  ${item.quantity} x ${item.unitPrice.toStringAsFixed(2)} = ${item.total.toStringAsFixed(2)}',
      );
    }
    buffer.writeln('--------------------------------');
    buffer.writeln('Subtotal: ${order.subtotal.toStringAsFixed(2)}');
    buffer.writeln('VAT: ${(order.taxAmount ?? 0).toStringAsFixed(2)}');
    buffer.writeln('Total: ${order.total.toStringAsFixed(2)}');
    if (!_onCredit) {
      buffer.writeln('Received: ${_received.toStringAsFixed(2)}');
      buffer.writeln('Change: ${_change.toStringAsFixed(2)}');
    }
    buffer.writeln('');
    buffer.writeln('');
    return buffer.toString();
  }

  Widget _buildCustomerCard(AppLocalizations l10n) {
    return ShopperCard(
      child: ShopperColumn(
        spacing: kSpacing16,
        children: [
          ShopperSectionHeader(title: l10n.customerInfo),
          ShopperInputField(
            label: l10n.customerName,
            controller: _nameController,
            hint: l10n.enterCustomerName,
          ),
          ShopperInputField(
            label: l10n.phoneNumber,
            controller: _phoneController,
            keyboardType: TextInputType.phone,
            hint: l10n.enterPhoneNumber,
          ),
        ],
      ),
    );
  }

  Widget _buildPaymentCard(AppLocalizations l10n) {
    final methods = [
      {'id': 'cash', 'label': l10n.payCash, 'icon': Icons.payments_outlined},
      {'id': 'bkash', 'label': l10n.payBkash, 'icon': Icons.smartphone_outlined},
      {'id': 'nagad', 'label': l10n.payNagad, 'icon': Icons.smartphone_outlined},
      {'id': 'rocket', 'label': l10n.payRocket, 'icon': Icons.smartphone_outlined},
      {'id': 'card', 'label': l10n.payCard, 'icon': Icons.credit_card_outlined},
      {'id': 'credit', 'label': l10n.payCredit, 'icon': Icons.history_edu_outlined},
    ];

    return ShopperCard(
      child: ShopperColumn(
        spacing: kSpacing16,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          ShopperSectionHeader(title: l10n.paymentDetails),
          Text(
            l10n.paymentMethod,
            style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w900, color: Colors.grey),
          ),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: methods.map((m) {
              final isSelected = _paymentMethod == m['id'];
              return ChoiceChip(
                label: Text(m['label']! as String),
                selected: isSelected,
                avatar: Icon(m['icon']! as IconData, size: 16, color: isSelected ? Colors.white : kPrimaryColor),
                onSelected: (_) => setState(() {
                  if (_onCredit && m['id'] != 'credit') {
                    _amountPaidController.text = _total.toStringAsFixed(2);
                  }
                  _paymentMethod = m['id']! as String;
                }),
                selectedColor: kPrimaryColor,
                labelStyle: TextStyle(
                  color: isSelected ? Colors.white : Colors.black87,
                  fontWeight: isSelected ? FontWeight.bold : FontWeight.normal,
                ),
              );
            }).toList(),
          ),
          if (!_onCredit) ...[
            const SizedBox(height: kSpacing8),
            ShopperInputField(
              key: const Key('money-received'),
              label: l10n.amountReceived,
              controller: _amountPaidController,
              keyboardType: const TextInputType.numberWithOptions(decimal: true),
              hint: '0.00',
              onChanged: (_) => setState(() {}),
            ),
            if (_change > 0)
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Text(l10n.changeDue, style: kBodyMedium),
                  Text(
                    '৳${_change.toStringAsFixed(2)}',
                    style: kHeadline6.copyWith(color: kPrimaryColor, fontWeight: FontWeight.w900),
                  ),
                ],
              ),
          ],
        ],
      ),
    );
  }

  Widget _buildNotesCard(AppLocalizations l10n) {
    return ShopperCard(
      child: ShopperColumn(
        spacing: kSpacing16,
        children: [
          ShopperSectionHeader(title: l10n.orderNotes),
          ShopperInputField(
            label: l10n.notes,
            controller: _notesController,
            hint: l10n.specialInstructions,
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return BlocListener<OrdersBloc, OrdersState>(
      listener: (context, state) {
        if (state is OrderCreatedSuccess) {
          context.read<PrinterBloc>().add(
            PrinterReceiptRequested(_formatOrderReceipt(state.order)),
          );
          context.read<CartBloc>().add(CartCleared());
          ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(l10n.orderPlacedSuccess)));
          Navigator.of(context).popUntil((route) => route.isFirst);
        } else if (state is OrdersError && state is! OrdersSyncFailure) {
          setState(() => _placing = false);
          ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(errorText(l10n, state.message))));
        }
      },
      child: Scaffold(
        appBar: AppBar(
          title: Text(l10n.checkout),
        ),
        body: SingleChildScrollView(
          padding: const EdgeInsets.all(kSpacing16),
          child: Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              _buildCustomerCard(l10n),
              const SizedBox(height: kSpacing16),
              _buildPaymentCard(l10n),
              const SizedBox(height: kSpacing16),
              _buildNotesCard(l10n),
              const SizedBox(height: kSpacing16),
              BlocBuilder<CartBloc, CartState>(
                builder: (context, cartState) {
                  if (cartState is CartLoadSuccess) {
                    return ShopperPrimaryButton(
                      text: l10n.placeOrder,
                      isLoading: _placing,
                      onPressed: _onPlaceOrder,
                    );
                  }
                  return const SizedBox.shrink();
                },
              ),
            ],
          ),
        ),
      ),
    );
  }
}
