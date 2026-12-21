import 'package:shopper_mobile/l10n/app_localizations.dart';
import '../core/design_system.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import '../core/bloc/cart/cart_bloc.dart';
import '../core/bloc/orders/orders_bloc.dart';
import '../core/bloc/printer/printer_bloc.dart';
import '../domain/entities/order.dart';
import '../widgets/index.dart';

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

  @override
  void initState() {
    super.initState();
    final cartState = context.read<CartBloc>().state;
    if (cartState is CartLoadSuccess) {
      _amountPaidController.text = cartState.cart.total.toStringAsFixed(2);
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

  void _onPlaceOrder() {
    final cartState = context.read<CartBloc>().state;
    if (cartState is CartLoadSuccess) {
      final double amountPaid = double.tryParse(_amountPaidController.text) ?? 0;
      context.read<OrdersBloc>().add(OrderCreated(
        cart: cartState.cart,
        customerName: _nameController.text.isNotEmpty ? _nameController.text : null,
        customerPhone: _phoneController.text.isNotEmpty ? _phoneController.text : null,
        notes: _notesController.text.isNotEmpty ? _notesController.text : null,
        paymentMethod: _paymentMethod,
        amountPaid: amountPaid,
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
                  _paymentMethod = m['id']! as String;
                  if (_paymentMethod == 'credit') {
                    _amountPaidController.text = '0.00';
                  }
                }),
                selectedColor: kPrimaryColor,
                labelStyle: TextStyle(
                  color: isSelected ? Colors.white : Colors.black87,
                  fontWeight: isSelected ? FontWeight.bold : FontWeight.normal,
                ),
              );
            }).toList(),
          ),
          const SizedBox(height: kSpacing8),
          ShopperInputField(
            label: l10n.amountCollected,
            controller: _amountPaidController,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            hint: '0.00',
          ),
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
        } else if (state is OrdersError) {
          ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(state.message)));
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
              BlocBuilder<OrdersBloc, OrdersState>(
                builder: (context, orderState) {
                  final isLoading = orderState is OrdersLoading;
                  return BlocBuilder<CartBloc, CartState>(
                    builder: (context, cartState) {
                      if (cartState is CartLoadSuccess) {
                        return ShopperPrimaryButton(
                          text: l10n.placeOrder,
                          isLoading: isLoading,
                          onPressed: _onPlaceOrder,
                        );
                      }
                      return const SizedBox.shrink();
                    },
                  );
                },
              ),
            ],
          ),
        ),
      ),
    );
  }
}
