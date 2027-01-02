import 'package:equatable/equatable.dart';

import 'cart.dart';

/// What was typed at the checkout for a sale that is not finished.
class CartDraft extends Equatable {
  const CartDraft({
    this.customerId,
    this.name = '',
    this.phone = '',
    this.discount = '',
    this.percent = false,
    this.notes = '',
    this.serials = const {},
  });

  factory CartDraft.fromJson(Map<String, dynamic> json) => CartDraft(
        customerId: json['customer_id'] as String?,
        name: json['name'] as String? ?? '',
        phone: json['phone'] as String? ?? '',
        discount: json['discount'] as String? ?? '',
        percent: json['percent'] == true,
        notes: json['notes'] as String? ?? '',
        serials: (json['serials'] as Map?)?.map((id, typed) => MapEntry('$id', '$typed')) ?? const {},
      );

  final String? customerId;
  final String name;
  final String phone;

  /// As typed: an amount, or a percentage when [percent] is set.
  final String discount;
  final bool percent;
  final String notes;

  /// Serial numbers as typed, by cart line.
  final Map<String, String> serials;

  bool get isEmpty =>
      customerId == null && serials.isEmpty && '$name$phone$discount$notes'.trim().isEmpty;

  Map<String, dynamic> toJson() => {
        if (customerId != null) 'customer_id': customerId,
        'name': name,
        'phone': phone,
        'discount': discount,
        'percent': percent,
        'notes': notes,
        if (serials.isNotEmpty) 'serials': serials,
      };

  @override
  List<Object?> get props => [customerId, name, phone, discount, percent, notes, serials];
}

/// A cart set aside on this phone. It takes no stock.
class HeldSale extends Equatable {
  const HeldSale({
    required this.id,
    required this.heldAt,
    required this.total,
    required this.items,
    this.note = '',
    this.customerName = '',
  });

  final String id;
  final DateTime heldAt;
  final String note;
  final String customerName;
  final double total;

  /// The number of lines.
  final int items;

  @override
  List<Object?> get props => [id, heldAt, note, customerName, total, items];
}

class PriceChange extends Equatable {
  const PriceChange({required this.nameEn, this.nameBn, required this.from, required this.to});

  final String nameEn;
  final String? nameBn;
  final double from;
  final double to;

  @override
  List<Object?> get props => [nameEn, nameBn, from, to];
}

/// A held sale that is the cart again, and what is different since it was held.
class RestoredSale extends Equatable {
  const RestoredSale({
    required this.cart,
    this.priceChanges = const [],
    this.missing = const [],
    this.heldCurrent = false,
  });

  final Cart cart;
  final List<PriceChange> priceChanges;

  /// Products that are no longer sold, so they are not in the cart.
  final List<({String nameEn, String? nameBn})> missing;

  /// The cart that was open was held in its turn.
  final bool heldCurrent;

  @override
  List<Object?> get props => [cart, priceChanges, missing, heldCurrent];
}
