import 'dart:convert';

import '../../../domain/entities/product.dart';

/// Packs are kept in the phone's database as JSON text.
String? packToText(ProductPack? pack) => pack == null ? null : jsonEncode(pack.toJson());

ProductPack? packFromText(String? text) {
  final pack = text == null ? null : jsonDecode(text) as Map<String, dynamic>;
  return pack?['id'] == null ? null : ProductPack.fromJson(pack!);
}

/// The pack of a cart line whose price was changed on the till. Without a pack only the mark is
/// kept, which [packFromText] reads as no pack.
String editedPackToText(ProductPack? pack, double price) =>
    jsonEncode({if (pack != null) ...pack.toJson(), if (pack != null) 'sell_price': price, 'edited': true});

/// Whether the price of this cart line was changed on the till.
bool isEditedPrice(String? text) => text != null && (jsonDecode(text) as Map<String, dynamic>)['edited'] == true;

String? packsToText(List<ProductPack> packs) =>
    packs.isEmpty ? null : jsonEncode([for (final p in packs) p.toJson()]);

List<ProductPack> packsFromText(String? text) => text == null
    ? const []
    : [for (final p in jsonDecode(text) as List) ProductPack.fromJson(p as Map<String, dynamic>)];
