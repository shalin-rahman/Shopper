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
    double riceVat = 13.5,
    bool vatAfterDiscount = false,
    bool pricesIncludeVat = false,
  }) => Order(
        id: 'o1',
        orderNumber: 'ORD-261225-090500-AB12',
        items: [
          OrderItem(
            id: 'i1', productId: 'p1', productName: name, quantity: 1.5, unitPrice: 60,
            taxAmount: riceVat, vatRatePct: 15, vatAmount: riceVat,
          ),
          const OrderItem(id: 'i2', productId: 'p2', productName: 'Soap', quantity: 48, unitPrice: 10, pack: box),
        ],
        subtotal: 570,
        taxAmount: riceVat,
        vatAfterDiscount: vatAfterDiscount,
        pricesIncludeVat: pricesIncludeVat,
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

  test('a line sold with a warranty says until when it covers, to the end of a shorter month', () {
    Order sold(int? months, DateTime at) => Order(
          id: 'o1', orderNumber: 'ORD-1', subtotal: 900, total: 900, amountPaid: 900,
          items: [
            OrderItem(
                id: 'i1', productId: 'p9', productName: 'Fan', quantity: 1, unitPrice: 900, warrantyMonths: months),
          ],
          status: OrderStatus.completed, paymentStatus: PaymentStatus.pending, createdAt: at, updatedAt: at,
        );
    String rows(AppLocalizations l10n, int? months, DateTime at) =>
        buildReceipt(order: sold(months, at), l10n: l10n).map((row) => row.left).join('\n');

    expect(rows(en, 12, DateTime(2026, 12, 1, 9)), contains('  Warranty: 12 months, until 2027-12-01'));
    expect(rows(en, 1, DateTime(2027, 1, 31, 23)), contains('  Warranty: 1 month, until 2027-02-28'));
    expect(rows(bn, 6, DateTime(2026, 8, 31, 9)), contains('  ওয়ারেন্টি: 6 মাস, 2027-02-28 পর্যন্ত'));
    for (final none in [0, null]) {
      expect(rows(en, none, now), isNot(contains('Warranty')));
    }
  });

  test('the serial numbers sold are printed under their line', () {
    final order = Order(
      id: 'o1', orderNumber: 'ORD-1', subtotal: 900, total: 900, amountPaid: 900,
      items: const [
        OrderItem(
            id: 'i1', productId: 'p9', productName: 'Phone', quantity: 2, unitPrice: 450, serials: ['SN1', 'SN2']),
      ],
      status: OrderStatus.completed, paymentStatus: PaymentStatus.pending, createdAt: now, updatedAt: now,
    );
    expect(buildReceipt(order: order, l10n: en).map((row) => row.left), containsAllInOrder(['  No. SN1', '  No. SN2']));
  });

  test('with VAT inside the prices it is shown, not added, and a 6.3 states values before VAT', () {
    // 90 of rice with 11.74 VAT inside, and 480 of soap: 570, no discount.
    final order = sale(total: 570, rounding: 0, paid: 570, riceVat: 11.74, pricesIncludeVat: true);
    final plain = receiptText(buildReceipt(order: order, l10n: en, products: {'p1': rice}), 58);
    expect(plain, contains(line('VAT (included)', '11.74')));
    expect(plain, contains(line('Subtotal', '570.00')));
    expect(plain, isNot(contains('Discount')));

    final mushak = receiptText(
      buildReceipt(order: order, l10n: en, shop: {...shop, 'header_63': ['BIN']}, products: {'p1': rice}), 58);
    expect(mushak, contains('78.26'));
    expect(mushak, contains(line('Subtotal', '558.26')));
    expect(mushak, isNot(contains('Discount')));
  });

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

  // The server sends `header_63` only when the shop's receipt is to be the Mushak 6.3 (D47).
  const shop63 = {
    ...shop,
    'header_63': ['Rahim Traders', '12 Sadar Road, Munshiganj', 'BIN: 001234567-0101'],
  };

  test('with header_63 the receipt is a Mushak 6.3: its header, title and the VAT of each line', () {
    final text = receiptText(
      buildReceipt(order: sale(), l10n: en, shop: shop63, received: 583, products: {'p1': rice}), 58);
    final lines = text.trimRight().split('\n').map((l) => l.trim()).toList();
    expect(lines, containsAllInOrder(['Rahim Store', 'Rahim Traders', 'BIN: 001234567-0101', 'Mushak 6.3']));
    expect(
      text.split('\n'),
      containsAllInOrder([
        line('  1.5 kg x 60.00', '90.00'),
        line('  VAT 15% on 90.00: 13.50', '103.50'),
        line('  VAT 0% on 480.00: 0.00', '480.00'),
      ]),
    );
    final wide = receiptText(buildReceipt(order: sale(), l10n: bn, shop: shop63, received: 583), 80);
    expect(wide, contains('মূসক ৬.৩'));
  });

  test('a 6.3 after a discount takes the VAT on the value left (D44)', () {
    // 20 off 570: rice bears 3.16 and soap 16.84. VAT on 86.84 is 13.03.
    final order = sale(total: 563, paid: 563, rounding: -0.03, riceVat: 13.03, vatAfterDiscount: true);
    final text = receiptText(buildReceipt(order: order, l10n: en, shop: shop63, received: 563), 80);
    expect(text, allOf(contains('VAT 15% on 86.84: 13.03'), contains('VAT 0% on 463.16: 0.00')));
  });

  test('without header_63, or over Tk 25,000 with no buyer address and BIN, the receipt is plain', () {
    for (final (order, paper) in [(sale(), shop), (sale(total: 25000.5, paid: 25000.5), shop63)]) {
      final text = receiptText(buildReceipt(order: order, l10n: en, shop: paper), 58);
      expect(text, isNot(anyOf(contains('Mushak'), contains('VAT 15%'), contains('Rahim Traders'))));
    }
    final at = receiptText(buildReceipt(order: sale(total: 25000, paid: 25000), l10n: en, shop: shop63), 58);
    expect(at, contains('Mushak 6.3'));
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
