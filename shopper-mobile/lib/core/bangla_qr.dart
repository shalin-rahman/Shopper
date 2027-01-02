import 'dart:convert';

/// CRC-16/CCITT-FALSE as 4 capital hex digits.
String _crc(String text) {
  var crc = 0xFFFF;
  for (final byte in utf8.encode(text)) {
    crc ^= byte << 8;
    for (var i = 0; i < 8; i++) {
      crc = (crc & 0x8000 != 0 ? (crc << 1) ^ 0x1021 : crc << 1) & 0xFFFF;
    }
  }
  return crc.toRadixString(16).toUpperCase().padLeft(4, '0');
}

/// The shop's Bangla QR (EMVCo merchant-presented) for one payment of [amount]; null when [source] is not
/// such a text or nothing is to be paid. The API has the same code in `services/bangla_qr.py`, and both are
/// tested with `bangla_qr.json`. Lengths count characters, not UTF-16 units.
String? banglaQrWithAmount(String source, double amount) {
  final money = amount.toStringAsFixed(2);
  if (!(amount > 0) || !amount.isFinite || money == '0.00') return null;
  final text = source.trim().runes.toList();
  final fields = <String, String>{};
  final digits = RegExp(r'^[0-9]{4}$');
  for (var at = 0; at < text.length;) {
    if (at + 4 > text.length) return null;
    final head = String.fromCharCodes(text, at, at + 4);
    if (!digits.hasMatch(head)) return null;
    final end = at + 4 + int.parse(head.substring(2));
    final tag = head.substring(0, 2);
    if (end == at + 4 || end > text.length || fields.containsKey(tag)) return null;
    fields[tag] = String.fromCharCodes(text, at + 4, end);
    at = end;
  }
  if (fields.isEmpty || fields.keys.first != '00' || fields['00'] != '01' || fields.keys.last != '63') return null;
  final crc = fields.remove('63')!;
  if (crc.length != 4 || _crc(String.fromCharCodes(text, 0, text.length - 4)) != crc.toUpperCase()) return null;
  if (fields['53'] != '050' || fields['58'] != 'BD') return null;
  if (!fields.keys.any((tag) => tag.compareTo('02') >= 0 && tag.compareTo('51') <= 0)) return null;

  final out = StringBuffer();
  fields.forEach((tag, value) {
    if (tag == '01' || tag == '54') return;
    out.write('$tag${value.runes.length.toString().padLeft(2, '0')}$value');
    if (tag == '00') out.write('010212');
    if (tag == '53') out.write('54${money.length.toString().padLeft(2, '0')}$money');
  });
  out.write('6304');
  return '$out${_crc(out.toString())}';
}
