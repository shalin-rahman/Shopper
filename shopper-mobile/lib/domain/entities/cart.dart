import 'package:equatable/equatable.dart';
import 'product.dart';
import '../../core/money.dart';
import '../../core/validation/validation.dart';

class CartItem extends Equatable with SaleLine {
  final String id;
  final Product product;
  @override
  final double quantity;
  @override
  final double unitPrice;
  @override
  final ProductPack? pack;
  final double? discount;
  final String? notes;
  final DateTime addedAt;
  // New fields for tax and VAT
  final double? taxAmount;
  final double? vatRatePct;
  final double? vatAmount;
  @override
  final int lineDecimals;

  const CartItem({
    required this.id,
    required this.product,
    required this.quantity,
    required this.unitPrice,
    this.pack,
    this.discount,
    this.notes,
    required this.addedAt,
    this.taxAmount,
    this.vatRatePct,
    this.vatAmount,
    this.lineDecimals = 2,
  });

  double get subtotal => amount - totalDiscount;

  /// How many things this is: weighed goods are one, however much they weigh.
  int get pieces => pack == null && (product.allowDecimal || count != count.roundToDouble()) ? 1 : count.round();

  double get totalDiscount => (discount ?? 0) * quantity;

  // New getters for tax and VAT
  double get taxAmountValue => taxAmount ?? 0;
  double get vatRatePercent => vatRatePct ?? 0;
  double get vatAmountValue => vatAmount ?? 0;

  String get productId => product.id;

  CartItem copyWith({
    String? id,
    Product? product,
    double? quantity,
    double? unitPrice,
    ProductPack? pack,
    double? discount,
    String? notes,
    DateTime? addedAt,
    double? taxAmount,
    double? vatRatePct,
    double? vatAmount,
  }) {
    return CartItem(
      id: id ?? this.id,
      product: product ?? this.product,
      quantity: quantity ?? this.quantity,
      unitPrice: unitPrice ?? this.unitPrice,
      pack: pack ?? this.pack,
      discount: discount ?? this.discount,
      notes: notes ?? this.notes,
      addedAt: addedAt ?? this.addedAt,
      taxAmount: taxAmount ?? this.taxAmount,
      vatRatePct: vatRatePct ?? this.vatRatePct,
      vatAmount: vatAmount ?? this.vatAmount,
      lineDecimals: lineDecimals,
    );
  }

  /// Validates the cart item data
  ValidationResult validate() {
    final List<ValidationResult> validations = [];

    // Required field validations
    validations.add(ValidationUtils.validateRequired(id, 'Cart item ID'));
    // Other fields are non-nullable and validated below

    // Only what a sale needs of the product: stock and reorder level never stop a sale.
    validations.add(ValidationUtils.validateRequired(product.id, 'Product ID'));
    validations.add(ValidationUtils.validateRequired(product.nameEn, 'Product name'));

    // Quantity validation
    if (quantity <= 0) {
      validations.add(ValidationResult.invalid(['Quantity must be greater than 0']));
    }
    // Weighed goods may be counted in grams.
    final limit = pack == null && product.allowDecimal ? 999999 : 9999;
    if (count > limit) {
      validations.add(ValidationResult.invalid(['Quantity cannot exceed $limit']));
    }

    // Price validation
    if (unitPrice < 0) {
      validations.add(ValidationResult.invalid(['Unit price cannot be negative']));
    }
    if (unitPrice > 999999.99) {
      validations.add(ValidationResult.invalid(['Unit price cannot exceed 999,999.99']));
    }

    // Discount validation
    if (discount != null) {
      if (discount! < 0) {
        validations.add(ValidationResult.invalid(['Discount cannot be negative']));
      }
      if (discount! > unitPrice) {
        validations.add(ValidationResult.invalid(['Discount cannot exceed unit price']));
      }
    }

    // Notes validation
    if (notes != null) {
      validations.add(ValidationUtils.validateLengthRange(notes!, 0, 500, 'Notes'));
    }

    // Date validation
    validations.add(ValidationUtils.validateDateNotInFuture(addedAt, 'Added date'));

    // Business logic validations
    if (discount != null && discount! > 0 && quantity > 100) {
      validations.add(ValidationResult.invalid(['Bulk discounts require manager approval for quantities over 100']));
    }

    // Combine all validations
    ValidationResult result = ValidationResult.valid();
    for (final validation in validations) {
      result = result.merge(validation);
    }

    return result;
  }

  @override
  List<Object?> get props => [id, product, quantity, unitPrice, pack, discount, notes, addedAt, taxAmount, vatRatePct, vatAmount, lineDecimals];
  // Convenience getters
  String get productName => product.displayName;
  double get lineTotal => subtotal;
}

class Cart extends Equatable {
  final String id;
  final List<CartItem> items;

  /// The shop's settings when the cart was read.
  final int lineDecimals;
  final int totalDecimals;

  /// The shop's prices have their VAT inside: it is shown, not added.
  final bool pricesIncludeVat;

  /// The discount on the whole bill, in taka. Set at checkout.
  final double billDiscount;
  final DateTime createdAt;
  final DateTime updatedAt;

  const Cart({
    required this.id,
    required this.items,
    this.lineDecimals = 2,
    this.totalDecimals = 2,
    this.pricesIncludeVat = false,
    this.billDiscount = 0,
    required this.createdAt,
    required this.updatedAt,
  });

  factory Cart.empty() {
    final now = DateTime.now();
    return Cart(
      id: 'empty',
      items: const [],
      createdAt: now,
      updatedAt: now,
    );
  }

  /// Before any discount: the server takes the discount off itself.
  double get subtotal => roundMoney(items.fold(0, (sum, item) => sum + item.amount));

  double get totalDiscount => items.fold(0, (sum, item) => sum + item.totalDiscount);
  
  double get discount => roundMoney(totalDiscount + billDiscount);
  
  /// The lines with their VAT on what is left after the discount (D44).
  List<CartItem> get pricedItems {
    if (discount == 0) return items;
    final shared = vatAfterDiscount(
        [for (final item in items) (value: item.amount, vatRatePct: item.vatRatePercent)], discount, pricesIncludeVat);
    return [
      for (var i = 0; i < items.length; i++) items[i].copyWith(taxAmount: shared[i].vat, vatAmount: shared[i].vat),
    ];
  }

  double get taxAmount => roundMoney(pricedItems.fold(0, (sum, item) => sum + item.taxAmountValue));

  ({double total, double rounding}) get _bill => 
      roundBill(subtotal + (pricesIncludeVat ? 0 : taxAmount) - discount, totalDecimals);

  double get total => _bill.total;

  /// What the rounding of the bill added to it; less than 0 when it took off.
  double get rounding => _bill.rounding;

  int get totalItems => items.fold(0, (sum, item) => sum + item.pieces);

  bool get isEmpty => items.isEmpty;

  Cart copyWith({
    String? id,
    List<CartItem>? items,
    double? billDiscount,
    DateTime? createdAt,
    DateTime? updatedAt,
  }) {
    return Cart(
      id: id ?? this.id,
      items: items ?? this.items,
      lineDecimals: lineDecimals,
      totalDecimals: totalDecimals,
      pricesIncludeVat: pricesIncludeVat,
      billDiscount: billDiscount ?? this.billDiscount,
      createdAt: createdAt ?? this.createdAt,
      updatedAt: updatedAt ?? this.updatedAt,
    );
  }

  /// Validates the cart data
  ValidationResult validate() {
    final List<ValidationResult> validations = [];

    // Required field validations
    validations.add(ValidationUtils.validateRequired(id, 'Cart ID'));
    // Other fields are non-nullable and validated below

    // Items validation
    if (items.isEmpty) {
      validations.add(ValidationResult.invalid(['Cart must contain at least one item']));
    }

    // Validate each cart item
    for (int i = 0; i < items.length; i++) {
      final itemValidation = items[i].validate();
      if (!itemValidation.isValid) {
        validations.add(ValidationResult.invalid(
          itemValidation.errors.map((error) => 'Item ${i + 1}: $error').toList()
        ));
      }
    }

    // Date validations
    validations.add(ValidationUtils.validateDateNotInFuture(createdAt, 'Created date'));
    validations.add(ValidationUtils.validateDateNotInFuture(updatedAt, 'Updated date'));
    validations.add(ValidationUtils.validateDateNotTooOld(createdAt, 30, 'Created date'));
    validations.add(ValidationUtils.validateDateNotTooOld(updatedAt, 30, 'Updated date'));

    // Business logic validations
    if (total > 999999.99) {
      validations.add(ValidationResult.invalid(['Cart total cannot exceed 999,999.99']));
    }

    if (totalItems > 999) {
      validations.add(ValidationResult.invalid(['Cart cannot contain more than 999 total items']));
    }

    // Check for duplicate products. A box and loose pieces of one product are two lines.
    final lines = items.map((item) => (item.product.id, item.pack?.id)).toSet();
    if (lines.length != items.length) {
      validations.add(ValidationResult.invalid(['Cart cannot contain duplicate products']));
    }

    // Combine all validations
    ValidationResult result = ValidationResult.valid();
    for (final validation in validations) {
      result = result.merge(validation);
    }

    return result;
  }

  @override
  List<Object?> get props => [id, items, lineDecimals, totalDecimals, pricesIncludeVat, createdAt, updatedAt, billDiscount];
}
