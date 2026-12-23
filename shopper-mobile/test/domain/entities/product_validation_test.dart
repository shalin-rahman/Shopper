import 'package:flutter_test/flutter_test.dart';
import 'package:shopper_mobile/domain/entities/product.dart';

Product productWithBarcode(String barcode) => Product(
      id: 'p1',
      nameEn: 'Bath Soap',
      price: 55,
      sku: 'SOAP-1',
      barcode: barcode,
      stockQuantity: 10,
      isActive: true,
      isTaxable: true,
      createdAt: DateTime(2026),
      updatedAt: DateTime(2026),
    );

void main() {
  test('accepts the barcodes the API builds from a SKU', () {
    for (final code in ['SOAP1', 'SK000123456789', '8901234567890', '']) {
      expect(productWithBarcode(code).validate().isValid, isTrue, reason: code);
    }
  });

  test('rejects a barcode no scanner could carry', () {
    expect(productWithBarcode('সাবান').validate().isValid, isFalse);
  });
}
