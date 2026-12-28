import 'dart:ui' as ui;

import 'package:flutter/services.dart';
import 'package:flutter/widgets.dart' show Locale;
import 'package:flutter_test/flutter_test.dart';
import 'package:shopper_mobile/core/receipt.dart';
import 'package:shopper_mobile/core/services/printer_service.dart';
import 'package:shopper_mobile/domain/entities/order.dart';
import 'package:shopper_mobile/domain/entities/product.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();
  final en = lookupAppLocalizations(const Locale('en'));
  final bn = lookupAppLocalizations(const Locale('bn'));
  final now = DateTime(2026, 12, 25, 9, 5);

  const shop = {
    'name': 'Rahim Store',
    'header': ['12 Sadar Road, Munshiganj', 'BIN: 001234567-0101'],
    'payment': ['bKash: 01700000000'],
    'footer': 'Come again',
  };
  const box = ProductPack(id: 'k1', nameEn: 'box', nameBn: 'বাক্স', factor: 24, sellPrice: 240);
  final rice = Product(
    id: 'p1', nameEn: 'Rice', nameBn: 'চাল', price: 60, stockQuantity: 9,
    isActive: true, isTaxable: true, unit: 'kg', createdAt: now, updatedAt: now,
  );

  // Rice with 15% VAT, and two boxes without. 90 + 480 = 570, VAT 13.50, rounded to 583.
  Order sale({
    double total = 583,
    double rounding = -0.5,
    double paid = 583,
    String name = 'Rice',
    String? customer = 'Karim',
  }) => Order(
        id: 'o1',
        orderNumber: 'ORD-261225-090500-AB12',
        items: [
          OrderItem(
            id: 'i1', productId: 'p1', productName: name, quantity: 1.5, unitPrice: 60,
            taxAmount: 13.5, vatRatePct: 15, vatAmount: 13.5,
          ),
          const OrderItem(id: 'i2', productId: 'p2', productName: 'Soap', quantity: 48, unitPrice: 10, pack: box),
        ],
        subtotal: 570,
        taxAmount: 13.5,
        total: total,
        rounding: rounding,
        status: OrderStatus.completed,
        paymentStatus: PaymentStatus.pending,
        customerName: customer,
        amountPaid: paid,
        createdAt: now,
        updatedAt: now,
      );

  String line(String left, String right) => left + right.padLeft(32 - left.length);

  test('a sale prints the shop, the sale, the lines without VAT, and the money', () {
    final text = receiptText(
      buildReceipt(
        order: sale(), l10n: en, shop: shop, cashier: 'salma', received: 1000, products: {'p1': rice},
      ),
      58,
    );
    final lines = text.trimRight().split('\n');
    expect(lines.first.trim(), 'Rahim Store');
    expect(lines[1].trim(), '12 Sadar Road, Munshiganj');
    expect(lines[2].trim(), 'BIN: 001234567-0101');
    expect(
      lines,
      containsAllInOrder([
        'Invoice: ORD-261225-090500-AB12',
        'Date: 2026-12-25 09:05',
        'Cashier: salma',
        'Customer: Karim',
        'Rice',
        line('  1.5 kg x 60.00', '90.00'),
        'Soap',
        line('  2 box (48 pcs) x 240.00', '480.00'),
        line('Subtotal', '570.00'),
        line('VAT', '13.50'),
        line('Rounding', '-0.50'),
        line('Total', '583.00'),
        line('Received', '1000.00'),
        line('Change', '417.00'),
      ]),
    );
    expect(text, allOf(contains('bKash: 01700000000'), contains('Come again')));
    expect(text, isNot(contains('SHOPPER')));
    expect(text, isNot(contains(en.receiptDue)));
    expect(text, isNot(contains(en.receiptDiscount)));
    expect(text, isNot(contains(en.receiptCopy)));
  });

  test('a discount is shown, so the receipt adds up', () {
    final text = receiptText(buildReceipt(order: sale(total: 563, paid: 563), l10n: en, received: 563), 58);
    expect(text, contains(line('Discount', '-20.00')));
  });

  test('money short and credit both print the due', () {
    final short = receiptText(buildReceipt(order: sale(paid: 500), l10n: en, received: 500), 58);
    expect(short, allOf(contains(line('Received', '500.00')), contains(line('Due', '83.00'))));
    final credit = receiptText(buildReceipt(order: sale(paid: 0), l10n: en), 58);
    expect(credit, allOf(contains(line('Paid', '0.00')), contains(line('Due', '583.00'))));
    expect(credit, isNot(contains('Change')));
  });

  test('a reprint says Copy and what was paid', () {
    final text = receiptText(buildReceipt(order: sale(paid: 500), l10n: en, copy: true), 58);
    expect(text.split('\n').map((l) => l.trim()), contains('Copy'));
    expect(text, allOf(contains(line('Paid', '500.00')), contains(line('Due', '83.00'))));
  });

  test('Bangla uses Bangla names and labels, and thanks without a footer', () {
    final text = receiptText(buildReceipt(order: sale(), l10n: bn, received: 583, products: {'p1': rice}), 80);
    expect(text, allOf(contains('চাল'), contains('2 বাক্স (48 '), contains(bn.receiptReceived), contains(bn.receiptThanks)));
  });

  test('no line is wider than the paper, and nothing is lost', () {
    const long = 'Extra long grain premium basmati rice from the northern mills 25kg';
    for (final (mm, columns) in [(58, 32), (80, 48)]) {
      final text = receiptText(
        buildReceipt(order: sale(name: long, customer: 'x' * 60), l10n: en, shop: shop, received: 583),
        mm,
      );
      expect(text.split('\n').every((l) => l.length <= columns), isTrue);
      expect(text.replaceAll(RegExp(r'\s+'), ' '), contains(long));
      expect('x'.allMatches(text.replaceAll(' x ', '')).length, greaterThanOrEqualTo(60));
    }
  });

  test('printer commands inside a name are not sent', () {
    final text = receiptText(buildReceipt(order: sale(name: 'Ri\x1b@ce\nX'), l10n: en), 58);
    expect(text, isNot(contains('\x1b')));
    expect(text, contains('Ri @ce X'));
  });

  test('images are as wide as the paper, opaque, and cut into short pieces', () async {
    final rows = buildReceipt(order: sale(), l10n: bn, shop: shop, received: 583, products: {'p1': rice});
    for (final (mm, dots) in [(58, 384), (80, 576)]) {
      final pages = await receiptImages(rows, mm);
      expect(pages.length, greaterThan(1));
      for (final png in pages) {
        final image = (await (await ui.instantiateImageCodec(png)).getNextFrame()).image;
        expect(image.width, dots);
        expect(image.height, lessThanOrEqualTo(360));
        final pixels = (await image.toByteData())!;
        expect(pixels.getUint32(0), 0xffffffff);
      }
    }
  });

  group('PrinterService', () {
    const channel = MethodChannel('blue_thermal_printer/methods');
    final calls = <MethodCall>[];
    var fail = false;

    setUp(() {
      calls.clear();
      fail = false;
      TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger.setMockMethodCallHandler(channel, (call) async {
        if (call.method == 'isConnected') return true;
        calls.add(call);
        if (fail) throw PlatformException(code: 'write_error');
        return true;
      });
    });
    tearDown(() => TestDefaultBinaryMessengerBinding.instance.defaultBinaryMessenger
        .setMockMethodCallHandler(channel, null));

    test('English goes out as text', () async {
      final ok = await PrinterService().printReceipt(buildReceipt(order: sale(), l10n: en, shop: shop), 58);
      expect(ok, isTrue);
      expect(calls.map((c) => c.method), ['write', 'paperCut']);
    });

    test('one Bangla word is enough to print the receipt as an image', () async {
      final ok = await PrinterService().printReceipt(buildReceipt(order: sale(customer: 'করিম'), l10n: en), 58);
      expect(ok, isTrue);
      final methods = calls.map((c) => c.method).toList();
      expect(methods, contains('printImageBytes'));
      expect(methods.last, 'paperCut');
      expect(calls.where((c) => c.method == 'write').map((c) => (c.arguments as Map)['message']), everyElement(matches(RegExp(r'^\s*$'))));
    });

    test('a write that fails is reported', () async {
      fail = true;
      expect(await PrinterService().printReceipt(buildReceipt(order: sale(), l10n: en), 58), isFalse);
    });
  });
}
