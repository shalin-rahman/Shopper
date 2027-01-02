import 'package:equatable/equatable.dart';
import '../../core/money.dart';
import '../../core/validation/validation.dart';
import 'product.dart';

enum OrderStatus {
  pending('pending'),
  confirmed('confirmed'),
  preparing('preparing'),
  ready('ready'),
  completed('completed'),
  cancelled('cancelled'),
  refunded('refunded');

  const OrderStatus(this.value);
  final String value;

  static OrderStatus fromString(String value) {
    return OrderStatus.values.firstWhere(
      (status) => status.value == value,
      orElse: () => OrderStatus.pending,
    );
  }
}

enum PaymentStatus {
  pending('pending'),
  paid('paid'),
  failed('failed'),
  refunded('refunded');

  const PaymentStatus(this.value);
  final String value;

  static PaymentStatus fromString(String value) {
    return PaymentStatus.values.firstWhere(
      (status) => status.value == value,
      orElse: () => PaymentStatus.pending,
    );
  }
}

class OrderItem extends Equatable with SaleLine {
  final String id;
  final String productId;
  final String productName;
  final String? nameBn;
  @override
  final double quantity;
  @override
  final double unitPrice;
  @override
  final ProductPack? pack;
  final double? discount;
  final double? taxAmount;
  final double vatRatePct;
  final double vatAmount;
  final String? notes;

  /// The warranty it was sold with.
  final int? warrantyMonths;

  /// The serial numbers of the pieces sold. Fewer than the quantity when some were not entered.
  final List<String> serials;
  @override
  final int lineDecimals;

  const OrderItem({
    required this.id,
    required this.productId,
    required this.productName,
    this.nameBn,
    required this.quantity,
    required this.unitPrice,
    this.pack,
    this.discount,
    this.taxAmount,
    this.vatRatePct = 0.0,
    this.vatAmount = 0.0,
    this.notes,
    this.warrantyMonths,
    this.serials = const [],
    this.lineDecimals = 2,
  });

  double get subtotal => amount - (discount ?? 0);

  double get totalDiscount => (discount ?? 0) * quantity;

  double get total => subtotal + (taxAmount ?? 0);

  @override
  List<Object?> get props => [
        id,
        productId,
        productName,
        quantity,
        unitPrice,
        pack,
        discount,
        taxAmount,
        notes,
        warrantyMonths,
        serials,
        lineDecimals,
      ];
}

class Order extends Equatable {
  final String id;
  final String orderNumber;
  final List<OrderItem> items;
  final double subtotal;
  final double? discount;
  final double? taxAmount;
  final double total;

  /// The shop's rounding when it was sold. A later change of the settings does not alter it.
  final int lineDecimals;
  final int totalDecimals;
  final double rounding;

  /// VAT was worked out after the bill discount (D44): the server is told when the sale is sent.
  final bool vatAfterDiscount;

  /// Sold at prices with the VAT inside: [subtotal] has the VAT in it.
  final bool pricesIncludeVat;
  final OrderStatus status;
  final PaymentStatus paymentStatus;
  final String? customerName;
  final String? customerPhone;
  final String? notes;
  final bool isSynced;
  final String? serverInvoiceId;

  /// Kept for the bill when it was sold, without the change given back.
  final double amountPaid;

  /// The staff id of the seller.
  final String? soldBy;
  final DateTime createdAt;
  final DateTime updatedAt;

  const Order({
    required this.id,
    required this.orderNumber,
    required this.items,
    required this.subtotal,
    this.discount,
    this.taxAmount,
    required this.total,
    this.lineDecimals = 2,
    this.totalDecimals = 2,
    this.rounding = 0.0,
    this.vatAfterDiscount = false,
    this.pricesIncludeVat = false,
    required this.status,
    required this.paymentStatus,
    this.customerName,
    this.customerPhone,
    this.notes,
    this.isSynced = false,
    this.serverInvoiceId,
    this.amountPaid = 0,
    this.soldBy,
    required this.createdAt,
    required this.updatedAt,
  });

  bool get isCompleted => status == OrderStatus.completed;

  bool get isPaid => paymentStatus == PaymentStatus.paid;

  @override
  List<Object?> get props => [
        id,
        orderNumber,
        items,
        subtotal,
        discount,
        taxAmount,
        total,
        lineDecimals,
        totalDecimals,
        rounding,
        vatAfterDiscount,
        pricesIncludeVat,
        status,
        paymentStatus,
        customerName,
        customerPhone,
        notes,
        amountPaid,
        soldBy,
        createdAt,
        updatedAt,
        isSynced,
        serverInvoiceId,
      ];
}

class OrderSummary extends Equatable {
  final int totalOrders;
  final double totalRevenue;
  final int pendingOrders;
  final int completedOrders;
  final DateTime date;

  const OrderSummary({
    required this.totalOrders,
    required this.totalRevenue,
    required this.pendingOrders,
    required this.completedOrders,
    required this.date,
  });

  /// Validates the order summary data
  ValidationResult validate() {
    final List<ValidationResult> validations = [];

    // Required field validations
    // Fields are non-nullable and validated below

    // Count validations
    if (totalOrders < 0) {
      validations.add(ValidationResult.invalid(['Total orders cannot be negative']));
    }
    if (pendingOrders < 0) {
      validations.add(ValidationResult.invalid(['Pending orders cannot be negative']));
    }
    if (completedOrders < 0) {
      validations.add(ValidationResult.invalid(['Completed orders cannot be negative']));
    }

    // Revenue validation
    if (totalRevenue < 0) {
      validations.add(ValidationResult.invalid(['Total revenue cannot be negative']));
    }
    if (totalRevenue > 999999999.99) {
      validations.add(ValidationResult.invalid(['Total revenue cannot exceed 999,999,999.99']));
    }

    // Date validation
    validations.add(ValidationUtils.validateDateNotInFuture(date, 'Summary date'));

    // Business logic validations
    if (pendingOrders + completedOrders > totalOrders) {
      validations.add(ValidationResult.invalid(['Pending + completed orders cannot exceed total orders']));
    }

    // Combine all validations
    ValidationResult result = ValidationResult.valid();
    for (final validation in validations) {
      result = result.merge(validation);
    }

    return result;
  }

  @override
  List<Object?> get props => [totalOrders, totalRevenue, pendingOrders, completedOrders, date];
}
