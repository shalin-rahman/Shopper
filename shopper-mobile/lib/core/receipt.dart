import 'dart:math' as math;
import 'dart:typed_data';
import 'dart:ui' as ui;

import 'package:flutter/painting.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';

import '../domain/entities/order.dart';
import '../domain/entities/product.dart';
import 'localized_text.dart';
import 'money.dart';

/// One row of a receipt, before it is known how it will be printed.
class ReceiptRow {
  final String left;
  final String? right;
  final bool centre;
  final bool bold;
  final bool isRule;

  const ReceiptRow.text(this.left)
      : right = null, centre = false, bold = false, isRule = false;
  const ReceiptRow.centre(this.left, {this.bold = false})
      : right = null, centre = true, isRule = false;
  const ReceiptRow.pair(this.left, String this.right, {this.bold = false})
      : centre = false, isRule = false;
  const ReceiptRow.rule()
      : left = '', right = null, centre = false, bold = false, isRule = true;
}

/// Above this a Mushak 6.3 names the buyer's address and BIN (s. 51), which a till sale does not have.
const _buyerParticularsOver = 25000;

/// The receipt of [order], for a new sale and for a reprint.
///
/// [shop] is what `/pos/sync` sent for one language: with `header_63` the receipt is the Mushak 6.3 (D47),
/// unless the sale is too large for one without the buyer's particulars. [received] is the cash of a sale just made; without
/// it (credit, or a [copy]) the receipt says what was paid.
List<ReceiptRow> buildReceipt({
  required Order order,
  required AppLocalizations l10n,
  Map<String, dynamic>? shop,
  String? cashier,
  double? received,
  bool copy = false,
  Map<String, Product> products = const {},
}) {
  String money(double value) => value.toStringAsFixed(2);
  final footer = _text(shop?['footer']);
  final payment = _lines(shop?['payment']);
  final customer = _text(order.customerName);
  final date = order.createdAt.toLocal().toIso8601String().substring(0, 16).replaceFirst('T', ' ');

  final subtotal = order.items.isEmpty
      ? order.subtotal
      : roundMoney(order.items.fold(0.0, (sum, item) => sum + item.amount));
  final vat = order.taxAmount ?? 0;
  final inclusive = order.pricesIncludeVat;
  // With the VAT inside the prices it is not added to them.
  final discount = roundMoney(subtotal + (inclusive ? 0 : vat) + order.rounding - order.total);
  final balance = roundMoney((received ?? order.amountPaid) - order.total);

  final header63 = _lines(shop?['header_63']);
  final mushak = header63.isNotEmpty && order.total <= _buyerParticularsOver;
  // A 6.3 states prices and values without VAT.
  double net(OrderItem item, double value) =>
      inclusive ? roundMoney(value - vatOf(value, item.vatRatePct, true)) : value;
  final netSubtotal =
      mushak && inclusive ? roundMoney(order.items.fold(0.0, (sum, item) => sum + net(item, item.amount))) : subtotal;
  final netDiscount =
      mushak && inclusive ? roundMoney(netSubtotal + vat + order.rounding - order.total) : discount;
  // Each line's part of the bill discount, where VAT was worked out on what is left (D44).
  final shares = mushak && order.vatAfterDiscount
      ? vatAfterDiscount(
          [for (final i in order.items) (value: i.amount, vatRatePct: i.vatRatePct)], discount, inclusive)
      : null;

  return [
    ...receiptHeader(mushak ? {...?shop, 'header': header63} : shop),
    if (mushak) ReceiptRow.centre(l10n.receiptMushak, bold: true),
    if (copy) ReceiptRow.centre(l10n.receiptCopy, bold: true),
    const ReceiptRow.rule(),
    ReceiptRow.text('${l10n.receiptInvoice}: ${order.orderNumber}'),
    ReceiptRow.text('${l10n.receiptDate}: $date'),
    if (_text(cashier).isNotEmpty) ReceiptRow.text('${l10n.receiptCashier}: ${_text(cashier)}'),
    if (customer.isNotEmpty) ReceiptRow.text('${l10n.receiptCustomer}: $customer'),
    const ReceiptRow.rule(),
    for (final (i, item) in order.items.indexed) ...[
      ReceiptRow.text(_itemName(l10n, item, products[item.productId])),
      ReceiptRow.pair(
        '  ${_quantity(l10n, item, products[item.productId])} x ${money(mushak ? net(item, item.countPrice) : item.countPrice)}',
        money(mushak ? net(item, item.amount) : item.amount),
      ),
      if (mushak) _vatRow(l10n, item, item.amount - (shares?[i].share ?? 0) - (inclusive ? item.vatAmount : 0)),
      if ((item.warrantyMonths ?? 0) > 0) _warrantyRow(l10n, item.warrantyMonths!, order.createdAt),
      for (final number in item.serials) ReceiptRow.text('  ${l10n.receiptSerial(number)}'),
    ],
    const ReceiptRow.rule(),
    ReceiptRow.pair(l10n.subtotal, money(netSubtotal)),
    if (netDiscount > 0) ReceiptRow.pair(l10n.receiptDiscount, money(-netDiscount)),
    ReceiptRow.pair(inclusive && !mushak ? l10n.vatIncluded : l10n.receiptVat, money(vat)),
    if (order.rounding != 0) ReceiptRow.pair(l10n.rounding, money(order.rounding)),
    ReceiptRow.pair(l10n.total, money(order.total), bold: true),
    const ReceiptRow.rule(),
    if (received != null) ...[
      ReceiptRow.pair(l10n.receiptReceived, money(received)),
      ReceiptRow.pair(l10n.receiptChange, money(math.max(balance, 0))),
    ] else
      ReceiptRow.pair(l10n.receiptPaid, money(order.amountPaid)),
    if (balance < 0) ReceiptRow.pair(l10n.receiptDue, money(-balance), bold: true),
    const ReceiptRow.rule(),
    if (payment.isNotEmpty) ...[
      for (final line in payment) ReceiptRow.centre(line),
      const ReceiptRow.rule(),
    ],
    ReceiptRow.centre(footer.isEmpty ? l10n.receiptThanks : footer),
  ];
}

/// The shop's name, then its address, phone and BIN.
List<ReceiptRow> receiptHeader(Map<String, dynamic>? shop) {
  final name = _text(shop?['name']);
  return [
    if (name.isNotEmpty) ReceiptRow.centre(name, bold: true),
    for (final line in _lines(shop?['header'])) ReceiptRow.centre(line),
  ];
}

/// Many printers have no Bangla letters, and none can be asked. Anything but plain English is drawn.
bool needsImage(List<ReceiptRow> rows) =>
    rows.any((row) => _notPlain.hasMatch(_clean('${row.left}${row.right ?? ''}')));

final _notPlain = RegExp(r'[^\x20-\x7e]');

// Control characters would be commands to the printer.
String _clean(String text) => text.replaceAll(RegExp(r'[\x00-\x1f\x7f-\x9f]+'), ' ');

String _text(Object? value) => value == null ? '' : _clean('$value').trim();

List<String> _lines(Object? value) =>
    value is List ? value.map(_text).where((line) => line.isNotEmpty).toList() : const [];

/// Under a line of a 6.3: the value without VAT, the rate, the VAT, and their sum at the right.
ReceiptRow _vatRow(AppLocalizations l10n, OrderItem item, double value) => ReceiptRow.pair(
      '  ${l10n.receiptVatOn(formatQty(item.vatRatePct), value.toStringAsFixed(2), item.vatAmount.toStringAsFixed(2))}',
      (value + item.vatAmount).toStringAsFixed(2),
    );

/// The months sold with the line and the last day they cover, as the server prints it.
ReceiptRow _warrantyRow(AppLocalizations l10n, int months, DateTime soldAt) {
  final sold = soldAt.toLocal();
  final monthEnd = DateTime(sold.year, sold.month + months + 1, 0);
  final last = DateTime(monthEnd.year, monthEnd.month, math.min(sold.day, monthEnd.day));
  return ReceiptRow.text('  ${l10n.receiptWarranty(months, last.toIso8601String().substring(0, 10))}');
}

String _itemName(AppLocalizations l10n, OrderItem item, Product? product) =>
    // In English the name it was sold under, also after the product is renamed.
    l10n.localeName == 'bn' && product != null ? productName(l10n, product) : item.productName;

String _quantity(AppLocalizations l10n, OrderItem item, Product? product) {
  final pack = item.pack;
  if (pack == null) return '${formatQty(item.quantity)} ${product?.unit ?? l10n.unitPiece}';
  final bangla = pack.nameBn?.trim() ?? '';
  final name = l10n.localeName == 'bn' && bangla.isNotEmpty ? bangla : pack.nameEn;
  final unit = pack.unit ?? product?.unit ?? l10n.unitPiece;
  return '${formatQty(item.count)} $name (${formatQty(item.quantity)} $unit)';
}

// ---- As text ----

/// For paper of [paperMm]: 32 characters a line at 58 mm, 48 at 80 mm.
String receiptText(List<ReceiptRow> rows, int paperMm) {
  final width = paperMm >= 80 ? 48 : 32;
  final out = <String>[];
  for (final row in rows) {
    final right = _clean(row.right ?? '');
    final left = _wrap(_clean(row.left), width);
    if (row.isRule) {
      out.add('-' * width);
    } else if (row.centre) {
      out.addAll(left.map((line) => ' ' * ((width - line.length) ~/ 2) + line));
    } else if (right.isEmpty) {
      out.addAll(left);
    } else if (left.last.length + 1 + right.length <= width) {
      out.addAll(left.take(left.length - 1));
      out.add(left.last + right.padLeft(width - left.last.length));
    } else {
      out.addAll(left);
      out.add(right.padLeft(width));
    }
  }
  return '${out.join('\n')}\n\n\n\n';
}

List<String> _wrap(String text, int width) {
  final lines = <String>[];
  var rest = text.trimRight();
  while (rest.length > width) {
    final indent = rest.length - rest.trimLeft().length;
    var cut = rest.lastIndexOf(' ', width);
    if (cut <= indent) cut = width;
    lines.add(rest.substring(0, cut).trimRight());
    rest = rest.substring(cut).trimLeft();
  }
  return lines..add(rest);
}

// ---- As images ----

/// Cheap printers lose data when one image is too tall for their memory.
const _sliceHeight = 360;
const _rowGap = 4.0;
const _black = Color(0xff000000);

/// PNG pieces to print one after the other: 384 dots wide at 58 mm, 576 at 80 mm.
Future<List<Uint8List>> receiptImages(List<ReceiptRow> rows, int paperMm) async {
  final width = paperMm >= 80 ? 576.0 : 384.0;
  final recorder = ui.PictureRecorder();
  final canvas = Canvas(recorder);
  final rowEnds = <int>[];
  var y = 0.0;

  for (final row in rows) {
    if (row.isRule) {
      canvas.drawRect(Rect.fromLTWH(0, y + 6, width, 2), Paint()..color = _black);
      y += 14;
    } else {
      final left = _painter(row.left, row, width);
      final right = row.right == null ? null : _painter(row.right!, row, width);
      left.paint(canvas, Offset(row.centre ? (width - left.width) / 2 : 0, y));
      if (right != null) {
        // A long left side pushes the amount to a line of its own.
        final ownLine = left.width + 12 + right.width > width;
        if (ownLine) y += left.height;
        right.paint(canvas, Offset(width - right.width, y));
        y += ownLine ? right.height : math.max(left.height, right.height);
      } else {
        y += left.height;
      }
      y += _rowGap;
      left.dispose();
      right?.dispose();
    }
    rowEnds.add(y.ceil());
  }
  final picture = recorder.endRecording();

  final pages = <Uint8List>[];
  final height = y.ceil();
  for (var from = 0; from < height;) {
    final to = rowEnds.lastWhere(
      (end) => end > from && end <= from + _sliceHeight,
      orElse: () => math.min(from + _sliceHeight, height),
    );
    pages.add(await _png(picture, width.toInt(), from, to));
    from = to;
  }
  picture.dispose();
  return pages;
}

TextPainter _painter(String text, ReceiptRow row, double width) => TextPainter(
      text: TextSpan(
        text: _clean(text),
        style: TextStyle(
          color: _black,
          fontSize: row.bold ? 26 : 23,
          fontWeight: row.bold ? FontWeight.w700 : FontWeight.w500,
        ),
      ),
      textAlign: row.centre ? TextAlign.center : TextAlign.left,
      textDirection: TextDirection.ltr,
    )..layout(maxWidth: width);

Future<Uint8List> _png(ui.Picture picture, int width, int from, int to) async {
  final recorder = ui.PictureRecorder();
  Canvas(recorder)
    // The printer plugin takes a transparent pixel for a black one.
    ..drawColor(const Color(0xffffffff), BlendMode.src)
    ..translate(0, -from.toDouble())
    ..drawPicture(picture);
  final slice = recorder.endRecording();
  final image = await slice.toImage(width, to - from);
  final data = await image.toByteData(format: ui.ImageByteFormat.png);
  image.dispose();
  slice.dispose();
  return data!.buffer.asUint8List();
}
