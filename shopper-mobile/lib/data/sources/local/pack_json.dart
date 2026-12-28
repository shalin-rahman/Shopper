import 'dart:convert';

import '../../../domain/entities/product.dart';

/// Packs are kept in the phone's database as JSON text.
String? packToText(ProductPack? pack) => pack == null ? null : jsonEncode(pack.toJson());

ProductPack? packFromText(String? text) =>
    text == null ? null : ProductPack.fromJson(jsonDecode(text) as Map<String, dynamic>);

String? packsToText(List<ProductPack> packs) =>
    packs.isEmpty ? null : jsonEncode([for (final p in packs) p.toJson()]);

List<ProductPack> packsFromText(String? text) => text == null
    ? const []
    : [for (final p in jsonDecode(text) as List) ProductPack.fromJson(p as Map<String, dynamic>)];
