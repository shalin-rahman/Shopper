import 'dart:math' as math;

import 'package:shopper_mobile/l10n/app_localizations.dart';
import '../core/bangla_qr.dart';
import '../core/design_system.dart';
import '../core/localized_text.dart';
import '../core/money.dart';
import '../core/serials.dart';
import '../data/repositories/till_desk.dart';
import '../domain/entities/cart.dart';
import '../domain/entities/held_sale.dart';
import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:qr_flutter/qr_flutter.dart';

import '../core/bloc/cart/cart_bloc.dart';
import '../core/bloc/orders/orders_bloc.dart';
import '../core/bloc/printer/printer_bloc.dart';
import '../widgets/index.dart';
import '../widgets/serials_field.dart';

class CheckoutScreen extends StatefulWidget {
  const CheckoutScreen({super.key, this.desk = const TillDesk()});

  final TillDesk desk;

  @override
  State<CheckoutScreen> createState() => _CheckoutScreenState();
}

class _CheckoutScreenState extends State<CheckoutScreen> {
  final TextEditingController _nameController = TextEditingController();
  final TextEditingController _phoneController = TextEditingController();
  final TextEditingController _notesController = TextEditingController();
  final TextEditingController _amountPaidController = TextEditingController();

  final TextEditingController _discountController = TextEditingController();

  // By the id of the cart item.
  final Map<String, TextEditingController> _serials = {};

  String _paymentMethod = 'cash';
  bool _percent = false;
  List<TillCustomer> _customers = const [];
  TillCustomer? _picked;
  double _total = 0;
  // Blocks a second tap: the cart on screen still holds the items while the sale is saved.
  bool _placing = false;
  // Customer and notes are folded until opened, or until the sale needs the customer.
  bool _customerOpen = false;
  bool _notesOpen = false;
  double? _numberFrom;
  String _shopQr = '';

  @override
  void initState() {
    super.initState();
    final cartState = context.read<CartBloc>().state;
    if (cartState is CartLoadSuccess) {
      _total = cartState.cart.total;
      _amountPaidController.text = _total.toStringAsFixed(2);
    }
    widget.desk.customers().then((customers) {
      if (!mounted) return;
      setState(() => _customers = customers);
      _fillDraft();
    });
    widget.desk.buyerNumberFrom().then((from) {
      if (mounted) setState(() => _numberFrom = from);
    });
    widget.desk.banglaQr().then((text) {
      if (mounted) setState(() => _shopQr = text);
    });
  }

  /// Puts back what was typed for this cart before. What the cashier typed by now stays.
  Future<void> _fillDraft() async {
    final draft = await widget.desk.draft();
    if (draft == null || !mounted) return;
    setState(() {
      if (_picked == null && _nameController.text.isEmpty && _phoneController.text.isEmpty) {
        final found = _customers.where((c) => c.id == draft.customerId);
        if (found.isNotEmpty) {
          _picked = found.first;
        } else {
          _nameController.text = draft.name;
          _phoneController.text = draft.phone;
        }
        if ('${draft.name}${draft.phone}'.isNotEmpty) _customerOpen = true;
      }
      if (_notesController.text.isEmpty && draft.notes.isNotEmpty) {
        _notesController.text = draft.notes;
        _notesOpen = true;
      }
      for (final MapEntry(key: id, value: typed) in draft.serials.entries) {
        final field = _serials.putIfAbsent(id, TextEditingController.new);
        if (field.text.isEmpty) field.text = typed;
      }
    });
    if (_discountController.text.isEmpty && draft.discount.isNotEmpty) {
      _percent = draft.percent;
      _discountController.text = draft.discount;
      _onDiscountChanged();
    }
  }

  CartDraft get _draft => CartDraft(
        customerId: _picked?.id,
        name: _picked?.name ?? _nameController.text.trim(),
        phone: _picked?.phone ?? _phoneController.text.trim(),
        discount: _discountController.text.trim(),
        percent: _percent,
        notes: _notesController.text.trim(),
        serials: {
          for (final MapEntry(key: id, value: field) in _serials.entries)
            if (field.text.trim().isNotEmpty) id: field.text.trim(),
        },
      );

  Cart? get _cart {
    final state = context.read<CartBloc>().state;
    return state is CartLoadSuccess ? state.cart : null;
  }

  // In taka. Null when the text is not a discount this bill can take.
  double? _discountOn(Cart cart) {
    if (_discountController.text.trim().isEmpty) return 0;
    final value = parseNumber(_discountController.text);
    if (value == null || value < 0) return null;
    final taka = _percent ? vatOf(cart.subtotal, value) : roundMoney(value);
    return taka > cart.subtotal ? null : taka;
  }

  Cart _discounted(Cart cart) => cart.copyWith(billDiscount: _discountOn(cart) ?? 0);

  // The amount received follows the total, unless the cashier entered another amount.
  void _onDiscountChanged() {
    final cart = _cart;
    if (cart == null) return;
    setState(() {
      final follows = _amount?.toStringAsFixed(2) == _total.toStringAsFixed(2);
      _total = _discounted(cart).total;
      if (follows) _amountPaidController.text = _total.toStringAsFixed(2);
    });
  }

  @override
  void dispose() {
    _nameController.dispose();
    _phoneController.dispose();
    _notesController.dispose();
    _amountPaidController.dispose();
    _discountController.dispose();
    for (final controller in _serials.values) {
      controller.dispose();
    }
    super.dispose();
  }

  bool get _onCredit => _paymentMethod == 'credit';

  // Null when the text is not an amount. Bangla digits count.
  double? get _amount => parseNumber(_amountPaidController.text);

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

  void _say(String text) {
    ScaffoldMessenger.of(context)
      ..clearSnackBars()
      ..showSnackBar(SnackBar(content: Text(text)));
  }

  Future<bool> _managerAllows() async {
    final l10n = AppLocalizations.of(context)!;
    final login = await showDialog<(String, String)>(
      context: context,
      builder: (_) => const _ManagerLogin(),
    );
    if (login == null) return false;
    final answer = await widget.desk.approve(login.$1, login.$2);
    if (!mounted) return false;
    if (answer == Approval.approved) return true;
    _say(answer == Approval.offline ? l10n.managerNeedsConnection : l10n.managerRefused);
    return false;
  }

  Future<void> _onPlaceOrder() async {
    final l10n = AppLocalizations.of(context)!;
    final loaded = _cart;
    if (loaded == null) return;
    final discount = _discountOn(loaded);
    if (discount == null) return _say(l10n.discountInvalid);
    if (!_onCredit && _amount == null) return _say(l10n.amountInvalid);
    final serials = {
      for (final item in _numbered(loaded)) item.id: readSerials(_serials[item.id]?.text ?? ''),
    };
    for (final item in _numbered(loaded)) {
      if (serials[item.id]!.length > item.quantity) {
        return _say(l10n.serialsTooMany(productName(l10n, item.product)));
      }
    }
    final seen = <String>{};
    for (final number in serials.values.expand((numbers) => numbers)) {
      if (!seen.add(number)) return _say(l10n.serialsTwice(number));
    }
    final cart = loaded.copyWith(billDiscount: discount);
    _total = cart.total;
    final name = _nameController.text.trim();
    final phone = _phoneController.text.trim();
    final owes = _onCredit || _due > 0;
    final adds = owes && _picked == null && name.isNotEmpty && phone.isNotEmpty;
    if (owes && _picked == null && !adds) return _say(l10n.creditNeedsCustomer);
    if (discount > 0 && discount > vatOf(cart.subtotal, await widget.desk.discountLimit())) {
      if (!await widget.desk.isManager()) {
        if (!mounted || !await _managerAllows()) return;
      }
    }
    if (!mounted) return;
    if (!_onCredit && _due > 0) {
      final due = '৳${_due.toStringAsFixed(2)}';
      if (!await _confirm(l10n.dueConfirmTitle(due), l10n.dueConfirmBody)) return;
    }
    final numberFrom = await widget.desk.buyerNumberFrom();
    if (_total >= numberFrom) {
      final body = l10n.buyerNumberBody(wholeTaka(numberFrom, l10n.localeName));
      if (!mounted || !await _confirm(l10n.buyerNumberTitle, body)) return;
    }
    if (!mounted || _placing) return;
    final picked = _picked;
    setState(() => _placing = true);
    context.read<OrdersBloc>().add(OrderCreated(
      cart: cart,
      customerId: picked?.id ?? (adds ? newCustomerId() : null),
      newCustomer: adds,
      customerName: name.isNotEmpty ? name : null,
      customerPhone: phone.isNotEmpty ? phone : null,
      notes: _notesController.text.isNotEmpty ? _notesController.text : null,
      paymentMethod: _paymentMethod,
      amountPaid: math.min(_received, _total),
      serials: serials,
    ));
  }

  void _pick(TillCustomer customer) => setState(() {
        _picked = customer;
        _nameController.text = customer.nameIn(Localizations.localeOf(context).languageCode);
        _phoneController.text = customer.phone;
      });

  void _unpick() => setState(() {
        _picked = null;
        _nameController.clear();
        _phoneController.clear();
      });

  // The customers that what is typed so far could mean.
  List<TillCustomer> get _matches {
    final name = _nameController.text.trim().toLowerCase();
    final phone = _phoneController.text.trim();
    if (_picked != null || (name.isEmpty && phone.isEmpty)) return const [];
    return _customers
        .where((c) =>
            (name.isEmpty || c.name.toLowerCase().contains(name) || c.nameBn.contains(name)) &&
            (phone.isEmpty || c.phone.contains(phone)))
        .take(5)
        .toList();
  }

  // Credit, a part left unpaid, a bill that needs the buyer's number, or a customer already given.
  bool get _showCustomer => _customerOpen || _customerNeeded;

  bool get _customerNeeded =>
      _onCredit ||
      (_amount != null && _due > 0) ||
      (_numberFrom != null && _total >= _numberFrom!) ||
      _picked != null ||
      _nameController.text.isNotEmpty ||
      _phoneController.text.isNotEmpty;

  Widget _foldHeader(String key, String title, bool open, VoidCallback? onTap) => InkWell(
        key: Key(key),
        onTap: onTap,
        child: ConstrainedBox(
          constraints: const BoxConstraints(minHeight: kMinTouchTarget),
          child: Row(
            children: [
              Expanded(child: ShopperSectionHeader(title: title)),
              if (onTap != null) Icon(open ? Icons.expand_less : Icons.expand_more),
            ],
          ),
        ),
      );

  Widget _buildCustomerCard(AppLocalizations l10n) {
    final language = Localizations.localeOf(context).languageCode;
    final picked = _picked;
    // Under the field being typed in, with room kept for them, or the keyboard hides them.
    final underName = _phoneController.text.trim().isEmpty;
    const scrollPadding = EdgeInsets.fromLTRB(20, 20, 20, 160);
    final matches = [
      for (final customer in _matches)
        ListTile(
          key: Key('customer-${customer.id}'),
          contentPadding: EdgeInsets.zero,
          leading: const Icon(Icons.person_outline),
          title: Text(customer.nameIn(language)),
          subtitle: Text(customer.phone),
          onTap: () => _pick(customer),
        ),
    ];
    return ShopperCard(
      child: ShopperColumn(
        spacing: kSpacing12,
        children: [
          _foldHeader('customer-fold', l10n.customerInfo, _showCustomer,
              _customerNeeded ? null : () => setState(() => _customerOpen = !_customerOpen)),
          if (!_showCustomer)
            const SizedBox.shrink()
          else if (picked != null)
            ListTile(
              contentPadding: EdgeInsets.zero,
              title: Text(picked.nameIn(language)),
              subtitle: Text('${picked.phone}\n${l10n.customerOwes('৳${picked.due.toStringAsFixed(2)}')}'),
              trailing: IconButton(
                key: const Key('customer-clear'),
                icon: const Icon(Icons.close),
                tooltip: l10n.cancel,
                onPressed: _unpick,
              ),
            )
          else ...[
            ShopperInputField(
              key: const Key('customer-name'),
              label: l10n.customerName,
              controller: _nameController,
              hint: l10n.enterCustomerName,
              scrollPadding: scrollPadding,
              onChanged: (_) => setState(() {}),
            ),
            if (underName) ...matches,
            ShopperInputField(
              key: const Key('customer-phone'),
              label: l10n.phoneNumber,
              controller: _phoneController,
              keyboardType: TextInputType.phone,
              hint: l10n.enterPhoneNumber,
              scrollPadding: scrollPadding,
              onChanged: (_) => setState(() {}),
            ),
            if (!underName) ...matches,
          ],
        ],
      ),
    );
  }

  List<CartItem> _numbered(Cart cart) => cart.items.where((item) => item.product.hasSerials).toList();

  // Only when something in the sale has serial numbers. It may be left empty: the shop is told later.
  Widget _buildSerialsCard(AppLocalizations l10n, List<CartItem> items) {
    return ShopperCard(
      child: ShopperColumn(
        spacing: kSpacing12,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          ShopperSectionHeader(title: l10n.serials),
          Text(l10n.serialsHint),
          for (final item in items)
            SerialsField(
              key: Key('serials-${item.id}'),
              name: productName(l10n, item.product),
              pieces: item.quantity.floor(),
              controller: _serials.putIfAbsent(item.id, TextEditingController.new),
            ),
        ],
      ),
    );
  }

  Widget _buildDiscountCard(AppLocalizations l10n) {
    final cart = _cart;
    return ShopperCard(
      child: ShopperColumn(
        spacing: kSpacing12,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          ShopperSectionHeader(title: l10n.discount),
          Wrap(
            spacing: 8,
            children: [
              for (final percent in const [false, true])
                ChoiceChip(
                  key: Key(percent ? 'discount-percent' : 'discount-taka'),
                  label: Text(percent ? '%' : '৳'),
                  selected: _percent == percent,
                  onSelected: (_) {
                    _percent = percent;
                    _onDiscountChanged();
                  },
                ),
            ],
          ),
          ShopperInputField(
            key: const Key('discount'),
            label: l10n.discount,
            controller: _discountController,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            hint: '0',
            onChanged: (_) => _onDiscountChanged(),
          ),
          if (cart != null)
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Expanded(child: Text(l10n.total, style: kBodyMedium)),
                Text('৳${_discounted(cart).total.toStringAsFixed(2)}', style: kHeadline6),
              ],
            ),
        ],
      ),
    );
  }

  void _setReceived(double amount) => setState(() => _amountPaidController.text = amount.toStringAsFixed(2));

  /// The shop's Bangla QR with what is being paid. A card goes through the shop's own machine.
  String? get _paymentQr => _paymentMethod == 'cash' || _paymentMethod == 'card' || _onCredit
      ? null
      : banglaQrWithAmount(_shopQr, math.min(_received, _total));

  Widget _buildPaymentCard(AppLocalizations l10n) {
    final qr = _paymentQr;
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
        spacing: kSpacing12,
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
            // Selected on focus, so that the first digit replaces the total.
            Focus(
              canRequestFocus: false,
              skipTraversal: true,
              onFocusChange: (focused) {
                if (!focused) return;
                // After the tap has placed its cursor.
                WidgetsBinding.instance.addPostFrameCallback((_) {
                  _amountPaidController.selection =
                      TextSelection(baseOffset: 0, extentOffset: _amountPaidController.text.length);
                });
              },
              child: ShopperInputField(
                key: const Key('money-received'),
                label: l10n.amountReceived,
                controller: _amountPaidController,
                keyboardType: const TextInputType.numberWithOptions(decimal: true),
                hint: '0.00',
                onChanged: (_) => setState(() {}),
              ),
            ),
            Wrap(
              spacing: 8,
              children: [
                ActionChip(
                  key: const Key('received-exact'),
                  label: Text(l10n.amountExact),
                  onPressed: () => _setReceived(_total),
                ),
                for (final note in const [500, 1000])
                  if (note >= _total)
                    ActionChip(
                      key: Key('received-$note'),
                      label: Text('৳$note'),
                      onPressed: () => _setReceived(note.toDouble()),
                    ),
              ],
            ),
            if (_change > 0)
              Row(
                mainAxisAlignment: MainAxisAlignment.spaceBetween,
                children: [
                  Expanded(child: Text(l10n.changeDue, style: kBodyMedium)),
                  Text(
                    '৳${_change.toStringAsFixed(2)}',
                    style: kHeadline6.copyWith(color: kPrimaryColor, fontWeight: FontWeight.w900),
                  ),
                ],
              ),
            if (qr != null) ...[
              Center(
                child: QrImageView(
                  key: const Key('bangla-qr'),
                  data: qr,
                  size: 240,
                  backgroundColor: Colors.white,
                  semanticsLabel: l10n.banglaQrLabel,
                ),
              ),
              Text(l10n.banglaQrHint, style: kBodyMedium),
            ],
          ],
        ],
      ),
    );
  }

  Widget _buildNotesCard(AppLocalizations l10n) {
    return ShopperCard(
      child: ShopperColumn(
        spacing: kSpacing12,
        children: [
          _foldHeader('notes-fold', l10n.orderNotes, _notesOpen, () => setState(() => _notesOpen = !_notesOpen)),
          if (_notesOpen) ShopperInputField(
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
    final cart = _cart;
    final numbered = cart == null ? const <CartItem>[] : _numbered(cart);
    return BlocListener<OrdersBloc, OrdersState>(
      listener: (context, state) {
        if (state is OrderCreatedSuccess) {
          context.read<PrinterBloc>().add(
            PrinterReceiptRequested(
              order: state.order,
              l10n: l10n,
              received: _onCredit ? null : _received,
            ),
          );
          context.read<CartBloc>().add(CartCleared());
          ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(l10n.orderPlacedSuccess)));
          Navigator.of(context).popUntil((route) => route.isFirst);
        } else if (state is OrdersError && state is! OrdersSyncFailure) {
          setState(() => _placing = false);
          ScaffoldMessenger.of(context).showSnackBar(SnackBar(content: Text(errorText(l10n, state.message))));
        }
      },
      child: PopScope(
        // Left without selling: the customer and the discount stay with the cart.
        onPopInvokedWithResult: (didPop, _) {
          if (didPop && !_placing) widget.desk.saveDraft(_draft);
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
              const CatalogAgeNotice(),
              if (numbered.isNotEmpty) ...[
                _buildSerialsCard(l10n, numbered),
                const SizedBox(height: kSpacing12),
              ],
              _buildPaymentCard(l10n),
              const SizedBox(height: kSpacing12),
              _buildDiscountCard(l10n),
              const SizedBox(height: kSpacing12),
              _buildCustomerCard(l10n),
              const SizedBox(height: kSpacing12),
              _buildNotesCard(l10n),
            ],
          ),
        ),
        // Always in view, above the keyboard too.
        bottomNavigationBar: BlocBuilder<CartBloc, CartState>(
          builder: (context, cartState) => cartState is CartLoadSuccess
              ? Padding(
                  padding: EdgeInsets.only(bottom: MediaQuery.viewInsetsOf(context).bottom),
                  child: SafeArea(
                    child: Padding(
                      padding: const EdgeInsets.fromLTRB(kSpacing16, kSpacing8, kSpacing16, kSpacing8),
                      child: ShopperPrimaryButton(
                        text: l10n.placeOrder,
                        isLoading: _placing,
                        onPressed: _onPlaceOrder,
                      ),
                    ),
                  ),
                )
              : const SizedBox.shrink(),
        ),
      ),
      ),
    );
  }
}

class _ManagerLogin extends StatefulWidget {
  const _ManagerLogin();

  @override
  State<_ManagerLogin> createState() => _ManagerLoginState();
}

class _ManagerLoginState extends State<_ManagerLogin> {
  final _user = TextEditingController();
  final _password = TextEditingController();

  @override
  void dispose() {
    _user.dispose();
    _password.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return AlertDialog(
      title: Text(l10n.managerApprovalTitle),
      content: SingleChildScrollView(
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Text(l10n.managerApprovalBody),
            TextField(
              key: const Key('manager-user'),
              controller: _user,
              autocorrect: false,
              decoration: InputDecoration(labelText: l10n.username),
            ),
            TextField(
              key: const Key('manager-password'),
              controller: _password,
              obscureText: true,
              decoration: InputDecoration(labelText: l10n.password),
            ),
          ],
        ),
      ),
      actions: [
        TextButton(onPressed: () => Navigator.pop(context), child: Text(l10n.cancel)),
        TextButton(
          onPressed: () => Navigator.pop(context, (_user.text, _password.text)),
          child: Text(l10n.confirm),
        ),
      ],
    );
  }
}
