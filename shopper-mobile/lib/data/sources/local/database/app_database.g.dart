// GENERATED CODE - DO NOT MODIFY BY HAND

part of 'app_database.dart';

// ignore_for_file: type=lint
class $ProductsTable extends Products with TableInfo<$ProductsTable, Product> {
  @override
  final GeneratedDatabase attachedDatabase;
  final String? _alias;
  $ProductsTable(this.attachedDatabase, [this._alias]);
  static const VerificationMeta _idMeta = const VerificationMeta('id');
  @override
  late final GeneratedColumn<String> id = GeneratedColumn<String>(
      'id', aliasedName, false,
      type: DriftSqlType.string, requiredDuringInsert: true);
  static const VerificationMeta _nameEnMeta = const VerificationMeta('nameEn');
  @override
  late final GeneratedColumn<String> nameEn = GeneratedColumn<String>(
      'name_en', aliasedName, false,
      type: DriftSqlType.string, requiredDuringInsert: true);
  static const VerificationMeta _nameBnMeta = const VerificationMeta('nameBn');
  @override
  late final GeneratedColumn<String> nameBn = GeneratedColumn<String>(
      'name_bn', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _descriptionEnMeta =
      const VerificationMeta('descriptionEn');
  @override
  late final GeneratedColumn<String> descriptionEn = GeneratedColumn<String>(
      'description_en', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _descriptionBnMeta =
      const VerificationMeta('descriptionBn');
  @override
  late final GeneratedColumn<String> descriptionBn = GeneratedColumn<String>(
      'description_bn', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _barcodeMeta =
      const VerificationMeta('barcode');
  @override
  late final GeneratedColumn<String> barcode = GeneratedColumn<String>(
      'barcode', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _skuMeta = const VerificationMeta('sku');
  @override
  late final GeneratedColumn<String> sku = GeneratedColumn<String>(
      'sku', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _priceMeta = const VerificationMeta('price');
  @override
  late final GeneratedColumn<double> price = GeneratedColumn<double>(
      'price', aliasedName, false,
      type: DriftSqlType.double, requiredDuringInsert: true);
  static const VerificationMeta _costPriceMeta =
      const VerificationMeta('costPrice');
  @override
  late final GeneratedColumn<double> costPrice = GeneratedColumn<double>(
      'cost_price', aliasedName, true,
      type: DriftSqlType.double, requiredDuringInsert: false);
  static const VerificationMeta _sellPriceMeta =
      const VerificationMeta('sellPrice');
  @override
  late final GeneratedColumn<double> sellPrice = GeneratedColumn<double>(
      'sell_price', aliasedName, true,
      type: DriftSqlType.double, requiredDuringInsert: false);
  static const VerificationMeta _categoryMeta =
      const VerificationMeta('category');
  @override
  late final GeneratedColumn<String> category = GeneratedColumn<String>(
      'category', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _categoryIdMeta =
      const VerificationMeta('categoryId');
  @override
  late final GeneratedColumn<String> categoryId = GeneratedColumn<String>(
      'category_id', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _brandMeta = const VerificationMeta('brand');
  @override
  late final GeneratedColumn<String> brand = GeneratedColumn<String>(
      'brand', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _manufacturerMeta =
      const VerificationMeta('manufacturer');
  @override
  late final GeneratedColumn<String> manufacturer = GeneratedColumn<String>(
      'manufacturer', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _imageUrlMeta =
      const VerificationMeta('imageUrl');
  @override
  late final GeneratedColumn<String> imageUrl = GeneratedColumn<String>(
      'image_url', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _imagesMeta = const VerificationMeta('images');
  @override
  late final GeneratedColumn<String> images = GeneratedColumn<String>(
      'images', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _stockQuantityMeta =
      const VerificationMeta('stockQuantity');
  @override
  late final GeneratedColumn<double> stockQuantity = GeneratedColumn<double>(
      'stock_quantity', aliasedName, false,
      type: DriftSqlType.double, requiredDuringInsert: true);
  static const VerificationMeta _minStockLevelMeta =
      const VerificationMeta('minStockLevel');
  @override
  late final GeneratedColumn<double> minStockLevel = GeneratedColumn<double>(
      'min_stock_level', aliasedName, true,
      type: DriftSqlType.double, requiredDuringInsert: false);
  static const VerificationMeta _warrantyMonthsMeta =
      const VerificationMeta('warrantyMonths');
  @override
  late final GeneratedColumn<int> warrantyMonths = GeneratedColumn<int>(
      'warranty_months', aliasedName, true,
      type: DriftSqlType.int, requiredDuringInsert: false);
  static const VerificationMeta _hasSerialsMeta =
      const VerificationMeta('hasSerials');
  @override
  late final GeneratedColumn<bool> hasSerials = GeneratedColumn<bool>(
      'has_serials', aliasedName, false,
      type: DriftSqlType.bool,
      requiredDuringInsert: false,
      defaultConstraints:
          GeneratedColumn.constraintIsAlways('CHECK ("has_serials" IN (0, 1))'),
      defaultValue: const Constant(false));
  static const VerificationMeta _isActiveMeta =
      const VerificationMeta('isActive');
  @override
  late final GeneratedColumn<bool> isActive = GeneratedColumn<bool>(
      'is_active', aliasedName, false,
      type: DriftSqlType.bool,
      requiredDuringInsert: false,
      defaultConstraints:
          GeneratedColumn.constraintIsAlways('CHECK ("is_active" IN (0, 1))'),
      defaultValue: const Constant(true));
  static const VerificationMeta _isTaxableMeta =
      const VerificationMeta('isTaxable');
  @override
  late final GeneratedColumn<bool> isTaxable = GeneratedColumn<bool>(
      'is_taxable', aliasedName, false,
      type: DriftSqlType.bool,
      requiredDuringInsert: false,
      defaultConstraints:
          GeneratedColumn.constraintIsAlways('CHECK ("is_taxable" IN (0, 1))'),
      defaultValue: const Constant(false));
  static const VerificationMeta _taxRateMeta =
      const VerificationMeta('taxRate');
  @override
  late final GeneratedColumn<double> taxRate = GeneratedColumn<double>(
      'tax_rate', aliasedName, true,
      type: DriftSqlType.double, requiredDuringInsert: false);
  static const VerificationMeta _unitMeta = const VerificationMeta('unit');
  @override
  late final GeneratedColumn<String> unit = GeneratedColumn<String>(
      'unit', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _allowDecimalMeta =
      const VerificationMeta('allowDecimal');
  @override
  late final GeneratedColumn<bool> allowDecimal = GeneratedColumn<bool>(
      'allow_decimal', aliasedName, false,
      type: DriftSqlType.bool,
      requiredDuringInsert: false,
      defaultConstraints: GeneratedColumn.constraintIsAlways(
          'CHECK ("allow_decimal" IN (0, 1))'),
      defaultValue: const Constant(false));
  static const VerificationMeta _packsMeta = const VerificationMeta('packs');
  @override
  late final GeneratedColumn<String> packs = GeneratedColumn<String>(
      'packs', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _colorMeta = const VerificationMeta('color');
  @override
  late final GeneratedColumn<String> color = GeneratedColumn<String>(
      'color', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _sizeMeta = const VerificationMeta('size');
  @override
  late final GeneratedColumn<String> size = GeneratedColumn<String>(
      'size', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _variantGroupMeta =
      const VerificationMeta('variantGroup');
  @override
  late final GeneratedColumn<String> variantGroup = GeneratedColumn<String>(
      'variant_group', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _attributesMeta =
      const VerificationMeta('attributes');
  @override
  late final GeneratedColumn<String> attributes = GeneratedColumn<String>(
      'attributes', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _specificationsMeta =
      const VerificationMeta('specifications');
  @override
  late final GeneratedColumn<String> specifications = GeneratedColumn<String>(
      'specifications', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _variantsMeta =
      const VerificationMeta('variants');
  @override
  late final GeneratedColumn<String> variants = GeneratedColumn<String>(
      'variants', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _createdAtMeta =
      const VerificationMeta('createdAt');
  @override
  late final GeneratedColumn<DateTime> createdAt = GeneratedColumn<DateTime>(
      'created_at', aliasedName, false,
      type: DriftSqlType.dateTime, requiredDuringInsert: true);
  static const VerificationMeta _updatedAtMeta =
      const VerificationMeta('updatedAt');
  @override
  late final GeneratedColumn<DateTime> updatedAt = GeneratedColumn<DateTime>(
      'updated_at', aliasedName, false,
      type: DriftSqlType.dateTime, requiredDuringInsert: true);
  @override
  List<GeneratedColumn> get $columns => [
        id,
        nameEn,
        nameBn,
        descriptionEn,
        descriptionBn,
        barcode,
        sku,
        price,
        costPrice,
        sellPrice,
        category,
        categoryId,
        brand,
        manufacturer,
        imageUrl,
        images,
        stockQuantity,
        minStockLevel,
        warrantyMonths,
        hasSerials,
        isActive,
        isTaxable,
        taxRate,
        unit,
        allowDecimal,
        packs,
        color,
        size,
        variantGroup,
        attributes,
        specifications,
        variants,
        createdAt,
        updatedAt
      ];
  @override
  String get aliasedName => _alias ?? actualTableName;
  @override
  String get actualTableName => $name;
  static const String $name = 'products';
  @override
  VerificationContext validateIntegrity(Insertable<Product> instance,
      {bool isInserting = false}) {
    final context = VerificationContext();
    final data = instance.toColumns(true);
    if (data.containsKey('id')) {
      context.handle(_idMeta, id.isAcceptableOrUnknown(data['id']!, _idMeta));
    } else if (isInserting) {
      context.missing(_idMeta);
    }
    if (data.containsKey('name_en')) {
      context.handle(_nameEnMeta,
          nameEn.isAcceptableOrUnknown(data['name_en']!, _nameEnMeta));
    } else if (isInserting) {
      context.missing(_nameEnMeta);
    }
    if (data.containsKey('name_bn')) {
      context.handle(_nameBnMeta,
          nameBn.isAcceptableOrUnknown(data['name_bn']!, _nameBnMeta));
    }
    if (data.containsKey('description_en')) {
      context.handle(
          _descriptionEnMeta,
          descriptionEn.isAcceptableOrUnknown(
              data['description_en']!, _descriptionEnMeta));
    }
    if (data.containsKey('description_bn')) {
      context.handle(
          _descriptionBnMeta,
          descriptionBn.isAcceptableOrUnknown(
              data['description_bn']!, _descriptionBnMeta));
    }
    if (data.containsKey('barcode')) {
      context.handle(_barcodeMeta,
          barcode.isAcceptableOrUnknown(data['barcode']!, _barcodeMeta));
    }
    if (data.containsKey('sku')) {
      context.handle(
          _skuMeta, sku.isAcceptableOrUnknown(data['sku']!, _skuMeta));
    }
    if (data.containsKey('price')) {
      context.handle(
          _priceMeta, price.isAcceptableOrUnknown(data['price']!, _priceMeta));
    } else if (isInserting) {
      context.missing(_priceMeta);
    }
    if (data.containsKey('cost_price')) {
      context.handle(_costPriceMeta,
          costPrice.isAcceptableOrUnknown(data['cost_price']!, _costPriceMeta));
    }
    if (data.containsKey('sell_price')) {
      context.handle(_sellPriceMeta,
          sellPrice.isAcceptableOrUnknown(data['sell_price']!, _sellPriceMeta));
    }
    if (data.containsKey('category')) {
      context.handle(_categoryMeta,
          category.isAcceptableOrUnknown(data['category']!, _categoryMeta));
    }
    if (data.containsKey('category_id')) {
      context.handle(
          _categoryIdMeta,
          categoryId.isAcceptableOrUnknown(
              data['category_id']!, _categoryIdMeta));
    }
    if (data.containsKey('brand')) {
      context.handle(
          _brandMeta, brand.isAcceptableOrUnknown(data['brand']!, _brandMeta));
    }
    if (data.containsKey('manufacturer')) {
      context.handle(
          _manufacturerMeta,
          manufacturer.isAcceptableOrUnknown(
              data['manufacturer']!, _manufacturerMeta));
    }
    if (data.containsKey('image_url')) {
      context.handle(_imageUrlMeta,
          imageUrl.isAcceptableOrUnknown(data['image_url']!, _imageUrlMeta));
    }
    if (data.containsKey('images')) {
      context.handle(_imagesMeta,
          images.isAcceptableOrUnknown(data['images']!, _imagesMeta));
    }
    if (data.containsKey('stock_quantity')) {
      context.handle(
          _stockQuantityMeta,
          stockQuantity.isAcceptableOrUnknown(
              data['stock_quantity']!, _stockQuantityMeta));
    } else if (isInserting) {
      context.missing(_stockQuantityMeta);
    }
    if (data.containsKey('min_stock_level')) {
      context.handle(
          _minStockLevelMeta,
          minStockLevel.isAcceptableOrUnknown(
              data['min_stock_level']!, _minStockLevelMeta));
    }
    if (data.containsKey('warranty_months')) {
      context.handle(
          _warrantyMonthsMeta,
          warrantyMonths.isAcceptableOrUnknown(
              data['warranty_months']!, _warrantyMonthsMeta));
    }
    if (data.containsKey('has_serials')) {
      context.handle(
          _hasSerialsMeta,
          hasSerials.isAcceptableOrUnknown(
              data['has_serials']!, _hasSerialsMeta));
    }
    if (data.containsKey('is_active')) {
      context.handle(_isActiveMeta,
          isActive.isAcceptableOrUnknown(data['is_active']!, _isActiveMeta));
    }
    if (data.containsKey('is_taxable')) {
      context.handle(_isTaxableMeta,
          isTaxable.isAcceptableOrUnknown(data['is_taxable']!, _isTaxableMeta));
    }
    if (data.containsKey('tax_rate')) {
      context.handle(_taxRateMeta,
          taxRate.isAcceptableOrUnknown(data['tax_rate']!, _taxRateMeta));
    }
    if (data.containsKey('unit')) {
      context.handle(
          _unitMeta, unit.isAcceptableOrUnknown(data['unit']!, _unitMeta));
    }
    if (data.containsKey('allow_decimal')) {
      context.handle(
          _allowDecimalMeta,
          allowDecimal.isAcceptableOrUnknown(
              data['allow_decimal']!, _allowDecimalMeta));
    }
    if (data.containsKey('packs')) {
      context.handle(
          _packsMeta, packs.isAcceptableOrUnknown(data['packs']!, _packsMeta));
    }
    if (data.containsKey('color')) {
      context.handle(
          _colorMeta, color.isAcceptableOrUnknown(data['color']!, _colorMeta));
    }
    if (data.containsKey('size')) {
      context.handle(
          _sizeMeta, size.isAcceptableOrUnknown(data['size']!, _sizeMeta));
    }
    if (data.containsKey('variant_group')) {
      context.handle(
          _variantGroupMeta,
          variantGroup.isAcceptableOrUnknown(
              data['variant_group']!, _variantGroupMeta));
    }
    if (data.containsKey('attributes')) {
      context.handle(
          _attributesMeta,
          attributes.isAcceptableOrUnknown(
              data['attributes']!, _attributesMeta));
    }
    if (data.containsKey('specifications')) {
      context.handle(
          _specificationsMeta,
          specifications.isAcceptableOrUnknown(
              data['specifications']!, _specificationsMeta));
    }
    if (data.containsKey('variants')) {
      context.handle(_variantsMeta,
          variants.isAcceptableOrUnknown(data['variants']!, _variantsMeta));
    }
    if (data.containsKey('created_at')) {
      context.handle(_createdAtMeta,
          createdAt.isAcceptableOrUnknown(data['created_at']!, _createdAtMeta));
    } else if (isInserting) {
      context.missing(_createdAtMeta);
    }
    if (data.containsKey('updated_at')) {
      context.handle(_updatedAtMeta,
          updatedAt.isAcceptableOrUnknown(data['updated_at']!, _updatedAtMeta));
    } else if (isInserting) {
      context.missing(_updatedAtMeta);
    }
    return context;
  }

  @override
  Set<GeneratedColumn> get $primaryKey => {id};
  @override
  Product map(Map<String, dynamic> data, {String? tablePrefix}) {
    final effectivePrefix = tablePrefix != null ? '$tablePrefix.' : '';
    return Product(
      id: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}id'])!,
      nameEn: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}name_en'])!,
      nameBn: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}name_bn']),
      descriptionEn: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}description_en']),
      descriptionBn: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}description_bn']),
      barcode: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}barcode']),
      sku: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}sku']),
      price: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}price'])!,
      costPrice: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}cost_price']),
      sellPrice: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}sell_price']),
      category: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}category']),
      categoryId: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}category_id']),
      brand: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}brand']),
      manufacturer: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}manufacturer']),
      imageUrl: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}image_url']),
      images: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}images']),
      stockQuantity: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}stock_quantity'])!,
      minStockLevel: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}min_stock_level']),
      warrantyMonths: attachedDatabase.typeMapping
          .read(DriftSqlType.int, data['${effectivePrefix}warranty_months']),
      hasSerials: attachedDatabase.typeMapping
          .read(DriftSqlType.bool, data['${effectivePrefix}has_serials'])!,
      isActive: attachedDatabase.typeMapping
          .read(DriftSqlType.bool, data['${effectivePrefix}is_active'])!,
      isTaxable: attachedDatabase.typeMapping
          .read(DriftSqlType.bool, data['${effectivePrefix}is_taxable'])!,
      taxRate: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}tax_rate']),
      unit: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}unit']),
      allowDecimal: attachedDatabase.typeMapping
          .read(DriftSqlType.bool, data['${effectivePrefix}allow_decimal'])!,
      packs: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}packs']),
      color: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}color']),
      size: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}size']),
      variantGroup: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}variant_group']),
      attributes: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}attributes']),
      specifications: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}specifications']),
      variants: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}variants']),
      createdAt: attachedDatabase.typeMapping
          .read(DriftSqlType.dateTime, data['${effectivePrefix}created_at'])!,
      updatedAt: attachedDatabase.typeMapping
          .read(DriftSqlType.dateTime, data['${effectivePrefix}updated_at'])!,
    );
  }

  @override
  $ProductsTable createAlias(String alias) {
    return $ProductsTable(attachedDatabase, alias);
  }
}

class Product extends DataClass implements Insertable<Product> {
  final String id;
  final String nameEn;
  final String? nameBn;
  final String? descriptionEn;
  final String? descriptionBn;
  final String? barcode;
  final String? sku;
  final double price;
  final double? costPrice;
  final double? sellPrice;
  final String? category;
  final String? categoryId;
  final String? brand;
  final String? manufacturer;
  final String? imageUrl;
  final String? images;
  final double stockQuantity;
  final double? minStockLevel;
  final int? warrantyMonths;
  final bool hasSerials;
  final bool isActive;
  final bool isTaxable;
  final double? taxRate;
  final String? unit;
  final bool allowDecimal;
  final String? packs;
  final String? color;
  final String? size;
  final String? variantGroup;
  final String? attributes;
  final String? specifications;
  final String? variants;
  final DateTime createdAt;
  final DateTime updatedAt;
  const Product(
      {required this.id,
      required this.nameEn,
      this.nameBn,
      this.descriptionEn,
      this.descriptionBn,
      this.barcode,
      this.sku,
      required this.price,
      this.costPrice,
      this.sellPrice,
      this.category,
      this.categoryId,
      this.brand,
      this.manufacturer,
      this.imageUrl,
      this.images,
      required this.stockQuantity,
      this.minStockLevel,
      this.warrantyMonths,
      required this.hasSerials,
      required this.isActive,
      required this.isTaxable,
      this.taxRate,
      this.unit,
      required this.allowDecimal,
      this.packs,
      this.color,
      this.size,
      this.variantGroup,
      this.attributes,
      this.specifications,
      this.variants,
      required this.createdAt,
      required this.updatedAt});
  @override
  Map<String, Expression> toColumns(bool nullToAbsent) {
    final map = <String, Expression>{};
    map['id'] = Variable<String>(id);
    map['name_en'] = Variable<String>(nameEn);
    if (!nullToAbsent || nameBn != null) {
      map['name_bn'] = Variable<String>(nameBn);
    }
    if (!nullToAbsent || descriptionEn != null) {
      map['description_en'] = Variable<String>(descriptionEn);
    }
    if (!nullToAbsent || descriptionBn != null) {
      map['description_bn'] = Variable<String>(descriptionBn);
    }
    if (!nullToAbsent || barcode != null) {
      map['barcode'] = Variable<String>(barcode);
    }
    if (!nullToAbsent || sku != null) {
      map['sku'] = Variable<String>(sku);
    }
    map['price'] = Variable<double>(price);
    if (!nullToAbsent || costPrice != null) {
      map['cost_price'] = Variable<double>(costPrice);
    }
    if (!nullToAbsent || sellPrice != null) {
      map['sell_price'] = Variable<double>(sellPrice);
    }
    if (!nullToAbsent || category != null) {
      map['category'] = Variable<String>(category);
    }
    if (!nullToAbsent || categoryId != null) {
      map['category_id'] = Variable<String>(categoryId);
    }
    if (!nullToAbsent || brand != null) {
      map['brand'] = Variable<String>(brand);
    }
    if (!nullToAbsent || manufacturer != null) {
      map['manufacturer'] = Variable<String>(manufacturer);
    }
    if (!nullToAbsent || imageUrl != null) {
      map['image_url'] = Variable<String>(imageUrl);
    }
    if (!nullToAbsent || images != null) {
      map['images'] = Variable<String>(images);
    }
    map['stock_quantity'] = Variable<double>(stockQuantity);
    if (!nullToAbsent || minStockLevel != null) {
      map['min_stock_level'] = Variable<double>(minStockLevel);
    }
    if (!nullToAbsent || warrantyMonths != null) {
      map['warranty_months'] = Variable<int>(warrantyMonths);
    }
    map['has_serials'] = Variable<bool>(hasSerials);
    map['is_active'] = Variable<bool>(isActive);
    map['is_taxable'] = Variable<bool>(isTaxable);
    if (!nullToAbsent || taxRate != null) {
      map['tax_rate'] = Variable<double>(taxRate);
    }
    if (!nullToAbsent || unit != null) {
      map['unit'] = Variable<String>(unit);
    }
    map['allow_decimal'] = Variable<bool>(allowDecimal);
    if (!nullToAbsent || packs != null) {
      map['packs'] = Variable<String>(packs);
    }
    if (!nullToAbsent || color != null) {
      map['color'] = Variable<String>(color);
    }
    if (!nullToAbsent || size != null) {
      map['size'] = Variable<String>(size);
    }
    if (!nullToAbsent || variantGroup != null) {
      map['variant_group'] = Variable<String>(variantGroup);
    }
    if (!nullToAbsent || attributes != null) {
      map['attributes'] = Variable<String>(attributes);
    }
    if (!nullToAbsent || specifications != null) {
      map['specifications'] = Variable<String>(specifications);
    }
    if (!nullToAbsent || variants != null) {
      map['variants'] = Variable<String>(variants);
    }
    map['created_at'] = Variable<DateTime>(createdAt);
    map['updated_at'] = Variable<DateTime>(updatedAt);
    return map;
  }

  ProductsCompanion toCompanion(bool nullToAbsent) {
    return ProductsCompanion(
      id: Value(id),
      nameEn: Value(nameEn),
      nameBn:
          nameBn == null && nullToAbsent ? const Value.absent() : Value(nameBn),
      descriptionEn: descriptionEn == null && nullToAbsent
          ? const Value.absent()
          : Value(descriptionEn),
      descriptionBn: descriptionBn == null && nullToAbsent
          ? const Value.absent()
          : Value(descriptionBn),
      barcode: barcode == null && nullToAbsent
          ? const Value.absent()
          : Value(barcode),
      sku: sku == null && nullToAbsent ? const Value.absent() : Value(sku),
      price: Value(price),
      costPrice: costPrice == null && nullToAbsent
          ? const Value.absent()
          : Value(costPrice),
      sellPrice: sellPrice == null && nullToAbsent
          ? const Value.absent()
          : Value(sellPrice),
      category: category == null && nullToAbsent
          ? const Value.absent()
          : Value(category),
      categoryId: categoryId == null && nullToAbsent
          ? const Value.absent()
          : Value(categoryId),
      brand:
          brand == null && nullToAbsent ? const Value.absent() : Value(brand),
      manufacturer: manufacturer == null && nullToAbsent
          ? const Value.absent()
          : Value(manufacturer),
      imageUrl: imageUrl == null && nullToAbsent
          ? const Value.absent()
          : Value(imageUrl),
      images:
          images == null && nullToAbsent ? const Value.absent() : Value(images),
      stockQuantity: Value(stockQuantity),
      minStockLevel: minStockLevel == null && nullToAbsent
          ? const Value.absent()
          : Value(minStockLevel),
      warrantyMonths: warrantyMonths == null && nullToAbsent
          ? const Value.absent()
          : Value(warrantyMonths),
      hasSerials: Value(hasSerials),
      isActive: Value(isActive),
      isTaxable: Value(isTaxable),
      taxRate: taxRate == null && nullToAbsent
          ? const Value.absent()
          : Value(taxRate),
      unit: unit == null && nullToAbsent ? const Value.absent() : Value(unit),
      allowDecimal: Value(allowDecimal),
      packs:
          packs == null && nullToAbsent ? const Value.absent() : Value(packs),
      color:
          color == null && nullToAbsent ? const Value.absent() : Value(color),
      size: size == null && nullToAbsent ? const Value.absent() : Value(size),
      variantGroup: variantGroup == null && nullToAbsent
          ? const Value.absent()
          : Value(variantGroup),
      attributes: attributes == null && nullToAbsent
          ? const Value.absent()
          : Value(attributes),
      specifications: specifications == null && nullToAbsent
          ? const Value.absent()
          : Value(specifications),
      variants: variants == null && nullToAbsent
          ? const Value.absent()
          : Value(variants),
      createdAt: Value(createdAt),
      updatedAt: Value(updatedAt),
    );
  }

  factory Product.fromJson(Map<String, dynamic> json,
      {ValueSerializer? serializer}) {
    serializer ??= driftRuntimeOptions.defaultSerializer;
    return Product(
      id: serializer.fromJson<String>(json['id']),
      nameEn: serializer.fromJson<String>(json['nameEn']),
      nameBn: serializer.fromJson<String?>(json['nameBn']),
      descriptionEn: serializer.fromJson<String?>(json['descriptionEn']),
      descriptionBn: serializer.fromJson<String?>(json['descriptionBn']),
      barcode: serializer.fromJson<String?>(json['barcode']),
      sku: serializer.fromJson<String?>(json['sku']),
      price: serializer.fromJson<double>(json['price']),
      costPrice: serializer.fromJson<double?>(json['costPrice']),
      sellPrice: serializer.fromJson<double?>(json['sellPrice']),
      category: serializer.fromJson<String?>(json['category']),
      categoryId: serializer.fromJson<String?>(json['categoryId']),
      brand: serializer.fromJson<String?>(json['brand']),
      manufacturer: serializer.fromJson<String?>(json['manufacturer']),
      imageUrl: serializer.fromJson<String?>(json['imageUrl']),
      images: serializer.fromJson<String?>(json['images']),
      stockQuantity: serializer.fromJson<double>(json['stockQuantity']),
      minStockLevel: serializer.fromJson<double?>(json['minStockLevel']),
      warrantyMonths: serializer.fromJson<int?>(json['warrantyMonths']),
      hasSerials: serializer.fromJson<bool>(json['hasSerials']),
      isActive: serializer.fromJson<bool>(json['isActive']),
      isTaxable: serializer.fromJson<bool>(json['isTaxable']),
      taxRate: serializer.fromJson<double?>(json['taxRate']),
      unit: serializer.fromJson<String?>(json['unit']),
      allowDecimal: serializer.fromJson<bool>(json['allowDecimal']),
      packs: serializer.fromJson<String?>(json['packs']),
      color: serializer.fromJson<String?>(json['color']),
      size: serializer.fromJson<String?>(json['size']),
      variantGroup: serializer.fromJson<String?>(json['variantGroup']),
      attributes: serializer.fromJson<String?>(json['attributes']),
      specifications: serializer.fromJson<String?>(json['specifications']),
      variants: serializer.fromJson<String?>(json['variants']),
      createdAt: serializer.fromJson<DateTime>(json['createdAt']),
      updatedAt: serializer.fromJson<DateTime>(json['updatedAt']),
    );
  }
  @override
  Map<String, dynamic> toJson({ValueSerializer? serializer}) {
    serializer ??= driftRuntimeOptions.defaultSerializer;
    return <String, dynamic>{
      'id': serializer.toJson<String>(id),
      'nameEn': serializer.toJson<String>(nameEn),
      'nameBn': serializer.toJson<String?>(nameBn),
      'descriptionEn': serializer.toJson<String?>(descriptionEn),
      'descriptionBn': serializer.toJson<String?>(descriptionBn),
      'barcode': serializer.toJson<String?>(barcode),
      'sku': serializer.toJson<String?>(sku),
      'price': serializer.toJson<double>(price),
      'costPrice': serializer.toJson<double?>(costPrice),
      'sellPrice': serializer.toJson<double?>(sellPrice),
      'category': serializer.toJson<String?>(category),
      'categoryId': serializer.toJson<String?>(categoryId),
      'brand': serializer.toJson<String?>(brand),
      'manufacturer': serializer.toJson<String?>(manufacturer),
      'imageUrl': serializer.toJson<String?>(imageUrl),
      'images': serializer.toJson<String?>(images),
      'stockQuantity': serializer.toJson<double>(stockQuantity),
      'minStockLevel': serializer.toJson<double?>(minStockLevel),
      'warrantyMonths': serializer.toJson<int?>(warrantyMonths),
      'hasSerials': serializer.toJson<bool>(hasSerials),
      'isActive': serializer.toJson<bool>(isActive),
      'isTaxable': serializer.toJson<bool>(isTaxable),
      'taxRate': serializer.toJson<double?>(taxRate),
      'unit': serializer.toJson<String?>(unit),
      'allowDecimal': serializer.toJson<bool>(allowDecimal),
      'packs': serializer.toJson<String?>(packs),
      'color': serializer.toJson<String?>(color),
      'size': serializer.toJson<String?>(size),
      'variantGroup': serializer.toJson<String?>(variantGroup),
      'attributes': serializer.toJson<String?>(attributes),
      'specifications': serializer.toJson<String?>(specifications),
      'variants': serializer.toJson<String?>(variants),
      'createdAt': serializer.toJson<DateTime>(createdAt),
      'updatedAt': serializer.toJson<DateTime>(updatedAt),
    };
  }

  Product copyWith(
          {String? id,
          String? nameEn,
          Value<String?> nameBn = const Value.absent(),
          Value<String?> descriptionEn = const Value.absent(),
          Value<String?> descriptionBn = const Value.absent(),
          Value<String?> barcode = const Value.absent(),
          Value<String?> sku = const Value.absent(),
          double? price,
          Value<double?> costPrice = const Value.absent(),
          Value<double?> sellPrice = const Value.absent(),
          Value<String?> category = const Value.absent(),
          Value<String?> categoryId = const Value.absent(),
          Value<String?> brand = const Value.absent(),
          Value<String?> manufacturer = const Value.absent(),
          Value<String?> imageUrl = const Value.absent(),
          Value<String?> images = const Value.absent(),
          double? stockQuantity,
          Value<double?> minStockLevel = const Value.absent(),
          Value<int?> warrantyMonths = const Value.absent(),
          bool? hasSerials,
          bool? isActive,
          bool? isTaxable,
          Value<double?> taxRate = const Value.absent(),
          Value<String?> unit = const Value.absent(),
          bool? allowDecimal,
          Value<String?> packs = const Value.absent(),
          Value<String?> color = const Value.absent(),
          Value<String?> size = const Value.absent(),
          Value<String?> variantGroup = const Value.absent(),
          Value<String?> attributes = const Value.absent(),
          Value<String?> specifications = const Value.absent(),
          Value<String?> variants = const Value.absent(),
          DateTime? createdAt,
          DateTime? updatedAt}) =>
      Product(
        id: id ?? this.id,
        nameEn: nameEn ?? this.nameEn,
        nameBn: nameBn.present ? nameBn.value : this.nameBn,
        descriptionEn:
            descriptionEn.present ? descriptionEn.value : this.descriptionEn,
        descriptionBn:
            descriptionBn.present ? descriptionBn.value : this.descriptionBn,
        barcode: barcode.present ? barcode.value : this.barcode,
        sku: sku.present ? sku.value : this.sku,
        price: price ?? this.price,
        costPrice: costPrice.present ? costPrice.value : this.costPrice,
        sellPrice: sellPrice.present ? sellPrice.value : this.sellPrice,
        category: category.present ? category.value : this.category,
        categoryId: categoryId.present ? categoryId.value : this.categoryId,
        brand: brand.present ? brand.value : this.brand,
        manufacturer:
            manufacturer.present ? manufacturer.value : this.manufacturer,
        imageUrl: imageUrl.present ? imageUrl.value : this.imageUrl,
        images: images.present ? images.value : this.images,
        stockQuantity: stockQuantity ?? this.stockQuantity,
        minStockLevel:
            minStockLevel.present ? minStockLevel.value : this.minStockLevel,
        warrantyMonths:
            warrantyMonths.present ? warrantyMonths.value : this.warrantyMonths,
        hasSerials: hasSerials ?? this.hasSerials,
        isActive: isActive ?? this.isActive,
        isTaxable: isTaxable ?? this.isTaxable,
        taxRate: taxRate.present ? taxRate.value : this.taxRate,
        unit: unit.present ? unit.value : this.unit,
        allowDecimal: allowDecimal ?? this.allowDecimal,
        packs: packs.present ? packs.value : this.packs,
        color: color.present ? color.value : this.color,
        size: size.present ? size.value : this.size,
        variantGroup:
            variantGroup.present ? variantGroup.value : this.variantGroup,
        attributes: attributes.present ? attributes.value : this.attributes,
        specifications:
            specifications.present ? specifications.value : this.specifications,
        variants: variants.present ? variants.value : this.variants,
        createdAt: createdAt ?? this.createdAt,
        updatedAt: updatedAt ?? this.updatedAt,
      );
  Product copyWithCompanion(ProductsCompanion data) {
    return Product(
      id: data.id.present ? data.id.value : this.id,
      nameEn: data.nameEn.present ? data.nameEn.value : this.nameEn,
      nameBn: data.nameBn.present ? data.nameBn.value : this.nameBn,
      descriptionEn: data.descriptionEn.present
          ? data.descriptionEn.value
          : this.descriptionEn,
      descriptionBn: data.descriptionBn.present
          ? data.descriptionBn.value
          : this.descriptionBn,
      barcode: data.barcode.present ? data.barcode.value : this.barcode,
      sku: data.sku.present ? data.sku.value : this.sku,
      price: data.price.present ? data.price.value : this.price,
      costPrice: data.costPrice.present ? data.costPrice.value : this.costPrice,
      sellPrice: data.sellPrice.present ? data.sellPrice.value : this.sellPrice,
      category: data.category.present ? data.category.value : this.category,
      categoryId:
          data.categoryId.present ? data.categoryId.value : this.categoryId,
      brand: data.brand.present ? data.brand.value : this.brand,
      manufacturer: data.manufacturer.present
          ? data.manufacturer.value
          : this.manufacturer,
      imageUrl: data.imageUrl.present ? data.imageUrl.value : this.imageUrl,
      images: data.images.present ? data.images.value : this.images,
      stockQuantity: data.stockQuantity.present
          ? data.stockQuantity.value
          : this.stockQuantity,
      minStockLevel: data.minStockLevel.present
          ? data.minStockLevel.value
          : this.minStockLevel,
      warrantyMonths: data.warrantyMonths.present
          ? data.warrantyMonths.value
          : this.warrantyMonths,
      hasSerials:
          data.hasSerials.present ? data.hasSerials.value : this.hasSerials,
      isActive: data.isActive.present ? data.isActive.value : this.isActive,
      isTaxable: data.isTaxable.present ? data.isTaxable.value : this.isTaxable,
      taxRate: data.taxRate.present ? data.taxRate.value : this.taxRate,
      unit: data.unit.present ? data.unit.value : this.unit,
      allowDecimal: data.allowDecimal.present
          ? data.allowDecimal.value
          : this.allowDecimal,
      packs: data.packs.present ? data.packs.value : this.packs,
      color: data.color.present ? data.color.value : this.color,
      size: data.size.present ? data.size.value : this.size,
      variantGroup: data.variantGroup.present
          ? data.variantGroup.value
          : this.variantGroup,
      attributes:
          data.attributes.present ? data.attributes.value : this.attributes,
      specifications: data.specifications.present
          ? data.specifications.value
          : this.specifications,
      variants: data.variants.present ? data.variants.value : this.variants,
      createdAt: data.createdAt.present ? data.createdAt.value : this.createdAt,
      updatedAt: data.updatedAt.present ? data.updatedAt.value : this.updatedAt,
    );
  }

  @override
  String toString() {
    return (StringBuffer('Product(')
          ..write('id: $id, ')
          ..write('nameEn: $nameEn, ')
          ..write('nameBn: $nameBn, ')
          ..write('descriptionEn: $descriptionEn, ')
          ..write('descriptionBn: $descriptionBn, ')
          ..write('barcode: $barcode, ')
          ..write('sku: $sku, ')
          ..write('price: $price, ')
          ..write('costPrice: $costPrice, ')
          ..write('sellPrice: $sellPrice, ')
          ..write('category: $category, ')
          ..write('categoryId: $categoryId, ')
          ..write('brand: $brand, ')
          ..write('manufacturer: $manufacturer, ')
          ..write('imageUrl: $imageUrl, ')
          ..write('images: $images, ')
          ..write('stockQuantity: $stockQuantity, ')
          ..write('minStockLevel: $minStockLevel, ')
          ..write('warrantyMonths: $warrantyMonths, ')
          ..write('hasSerials: $hasSerials, ')
          ..write('isActive: $isActive, ')
          ..write('isTaxable: $isTaxable, ')
          ..write('taxRate: $taxRate, ')
          ..write('unit: $unit, ')
          ..write('allowDecimal: $allowDecimal, ')
          ..write('packs: $packs, ')
          ..write('color: $color, ')
          ..write('size: $size, ')
          ..write('variantGroup: $variantGroup, ')
          ..write('attributes: $attributes, ')
          ..write('specifications: $specifications, ')
          ..write('variants: $variants, ')
          ..write('createdAt: $createdAt, ')
          ..write('updatedAt: $updatedAt')
          ..write(')'))
        .toString();
  }

  @override
  int get hashCode => Object.hashAll([
        id,
        nameEn,
        nameBn,
        descriptionEn,
        descriptionBn,
        barcode,
        sku,
        price,
        costPrice,
        sellPrice,
        category,
        categoryId,
        brand,
        manufacturer,
        imageUrl,
        images,
        stockQuantity,
        minStockLevel,
        warrantyMonths,
        hasSerials,
        isActive,
        isTaxable,
        taxRate,
        unit,
        allowDecimal,
        packs,
        color,
        size,
        variantGroup,
        attributes,
        specifications,
        variants,
        createdAt,
        updatedAt
      ]);
  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      (other is Product &&
          other.id == this.id &&
          other.nameEn == this.nameEn &&
          other.nameBn == this.nameBn &&
          other.descriptionEn == this.descriptionEn &&
          other.descriptionBn == this.descriptionBn &&
          other.barcode == this.barcode &&
          other.sku == this.sku &&
          other.price == this.price &&
          other.costPrice == this.costPrice &&
          other.sellPrice == this.sellPrice &&
          other.category == this.category &&
          other.categoryId == this.categoryId &&
          other.brand == this.brand &&
          other.manufacturer == this.manufacturer &&
          other.imageUrl == this.imageUrl &&
          other.images == this.images &&
          other.stockQuantity == this.stockQuantity &&
          other.minStockLevel == this.minStockLevel &&
          other.warrantyMonths == this.warrantyMonths &&
          other.hasSerials == this.hasSerials &&
          other.isActive == this.isActive &&
          other.isTaxable == this.isTaxable &&
          other.taxRate == this.taxRate &&
          other.unit == this.unit &&
          other.allowDecimal == this.allowDecimal &&
          other.packs == this.packs &&
          other.color == this.color &&
          other.size == this.size &&
          other.variantGroup == this.variantGroup &&
          other.attributes == this.attributes &&
          other.specifications == this.specifications &&
          other.variants == this.variants &&
          other.createdAt == this.createdAt &&
          other.updatedAt == this.updatedAt);
}

class ProductsCompanion extends UpdateCompanion<Product> {
  final Value<String> id;
  final Value<String> nameEn;
  final Value<String?> nameBn;
  final Value<String?> descriptionEn;
  final Value<String?> descriptionBn;
  final Value<String?> barcode;
  final Value<String?> sku;
  final Value<double> price;
  final Value<double?> costPrice;
  final Value<double?> sellPrice;
  final Value<String?> category;
  final Value<String?> categoryId;
  final Value<String?> brand;
  final Value<String?> manufacturer;
  final Value<String?> imageUrl;
  final Value<String?> images;
  final Value<double> stockQuantity;
  final Value<double?> minStockLevel;
  final Value<int?> warrantyMonths;
  final Value<bool> hasSerials;
  final Value<bool> isActive;
  final Value<bool> isTaxable;
  final Value<double?> taxRate;
  final Value<String?> unit;
  final Value<bool> allowDecimal;
  final Value<String?> packs;
  final Value<String?> color;
  final Value<String?> size;
  final Value<String?> variantGroup;
  final Value<String?> attributes;
  final Value<String?> specifications;
  final Value<String?> variants;
  final Value<DateTime> createdAt;
  final Value<DateTime> updatedAt;
  final Value<int> rowid;
  const ProductsCompanion({
    this.id = const Value.absent(),
    this.nameEn = const Value.absent(),
    this.nameBn = const Value.absent(),
    this.descriptionEn = const Value.absent(),
    this.descriptionBn = const Value.absent(),
    this.barcode = const Value.absent(),
    this.sku = const Value.absent(),
    this.price = const Value.absent(),
    this.costPrice = const Value.absent(),
    this.sellPrice = const Value.absent(),
    this.category = const Value.absent(),
    this.categoryId = const Value.absent(),
    this.brand = const Value.absent(),
    this.manufacturer = const Value.absent(),
    this.imageUrl = const Value.absent(),
    this.images = const Value.absent(),
    this.stockQuantity = const Value.absent(),
    this.minStockLevel = const Value.absent(),
    this.warrantyMonths = const Value.absent(),
    this.hasSerials = const Value.absent(),
    this.isActive = const Value.absent(),
    this.isTaxable = const Value.absent(),
    this.taxRate = const Value.absent(),
    this.unit = const Value.absent(),
    this.allowDecimal = const Value.absent(),
    this.packs = const Value.absent(),
    this.color = const Value.absent(),
    this.size = const Value.absent(),
    this.variantGroup = const Value.absent(),
    this.attributes = const Value.absent(),
    this.specifications = const Value.absent(),
    this.variants = const Value.absent(),
    this.createdAt = const Value.absent(),
    this.updatedAt = const Value.absent(),
    this.rowid = const Value.absent(),
  });
  ProductsCompanion.insert({
    required String id,
    required String nameEn,
    this.nameBn = const Value.absent(),
    this.descriptionEn = const Value.absent(),
    this.descriptionBn = const Value.absent(),
    this.barcode = const Value.absent(),
    this.sku = const Value.absent(),
    required double price,
    this.costPrice = const Value.absent(),
    this.sellPrice = const Value.absent(),
    this.category = const Value.absent(),
    this.categoryId = const Value.absent(),
    this.brand = const Value.absent(),
    this.manufacturer = const Value.absent(),
    this.imageUrl = const Value.absent(),
    this.images = const Value.absent(),
    required double stockQuantity,
    this.minStockLevel = const Value.absent(),
    this.warrantyMonths = const Value.absent(),
    this.hasSerials = const Value.absent(),
    this.isActive = const Value.absent(),
    this.isTaxable = const Value.absent(),
    this.taxRate = const Value.absent(),
    this.unit = const Value.absent(),
    this.allowDecimal = const Value.absent(),
    this.packs = const Value.absent(),
    this.color = const Value.absent(),
    this.size = const Value.absent(),
    this.variantGroup = const Value.absent(),
    this.attributes = const Value.absent(),
    this.specifications = const Value.absent(),
    this.variants = const Value.absent(),
    required DateTime createdAt,
    required DateTime updatedAt,
    this.rowid = const Value.absent(),
  })  : id = Value(id),
        nameEn = Value(nameEn),
        price = Value(price),
        stockQuantity = Value(stockQuantity),
        createdAt = Value(createdAt),
        updatedAt = Value(updatedAt);
  static Insertable<Product> custom({
    Expression<String>? id,
    Expression<String>? nameEn,
    Expression<String>? nameBn,
    Expression<String>? descriptionEn,
    Expression<String>? descriptionBn,
    Expression<String>? barcode,
    Expression<String>? sku,
    Expression<double>? price,
    Expression<double>? costPrice,
    Expression<double>? sellPrice,
    Expression<String>? category,
    Expression<String>? categoryId,
    Expression<String>? brand,
    Expression<String>? manufacturer,
    Expression<String>? imageUrl,
    Expression<String>? images,
    Expression<double>? stockQuantity,
    Expression<double>? minStockLevel,
    Expression<int>? warrantyMonths,
    Expression<bool>? hasSerials,
    Expression<bool>? isActive,
    Expression<bool>? isTaxable,
    Expression<double>? taxRate,
    Expression<String>? unit,
    Expression<bool>? allowDecimal,
    Expression<String>? packs,
    Expression<String>? color,
    Expression<String>? size,
    Expression<String>? variantGroup,
    Expression<String>? attributes,
    Expression<String>? specifications,
    Expression<String>? variants,
    Expression<DateTime>? createdAt,
    Expression<DateTime>? updatedAt,
    Expression<int>? rowid,
  }) {
    return RawValuesInsertable({
      if (id != null) 'id': id,
      if (nameEn != null) 'name_en': nameEn,
      if (nameBn != null) 'name_bn': nameBn,
      if (descriptionEn != null) 'description_en': descriptionEn,
      if (descriptionBn != null) 'description_bn': descriptionBn,
      if (barcode != null) 'barcode': barcode,
      if (sku != null) 'sku': sku,
      if (price != null) 'price': price,
      if (costPrice != null) 'cost_price': costPrice,
      if (sellPrice != null) 'sell_price': sellPrice,
      if (category != null) 'category': category,
      if (categoryId != null) 'category_id': categoryId,
      if (brand != null) 'brand': brand,
      if (manufacturer != null) 'manufacturer': manufacturer,
      if (imageUrl != null) 'image_url': imageUrl,
      if (images != null) 'images': images,
      if (stockQuantity != null) 'stock_quantity': stockQuantity,
      if (minStockLevel != null) 'min_stock_level': minStockLevel,
      if (warrantyMonths != null) 'warranty_months': warrantyMonths,
      if (hasSerials != null) 'has_serials': hasSerials,
      if (isActive != null) 'is_active': isActive,
      if (isTaxable != null) 'is_taxable': isTaxable,
      if (taxRate != null) 'tax_rate': taxRate,
      if (unit != null) 'unit': unit,
      if (allowDecimal != null) 'allow_decimal': allowDecimal,
      if (packs != null) 'packs': packs,
      if (color != null) 'color': color,
      if (size != null) 'size': size,
      if (variantGroup != null) 'variant_group': variantGroup,
      if (attributes != null) 'attributes': attributes,
      if (specifications != null) 'specifications': specifications,
      if (variants != null) 'variants': variants,
      if (createdAt != null) 'created_at': createdAt,
      if (updatedAt != null) 'updated_at': updatedAt,
      if (rowid != null) 'rowid': rowid,
    });
  }

  ProductsCompanion copyWith(
      {Value<String>? id,
      Value<String>? nameEn,
      Value<String?>? nameBn,
      Value<String?>? descriptionEn,
      Value<String?>? descriptionBn,
      Value<String?>? barcode,
      Value<String?>? sku,
      Value<double>? price,
      Value<double?>? costPrice,
      Value<double?>? sellPrice,
      Value<String?>? category,
      Value<String?>? categoryId,
      Value<String?>? brand,
      Value<String?>? manufacturer,
      Value<String?>? imageUrl,
      Value<String?>? images,
      Value<double>? stockQuantity,
      Value<double?>? minStockLevel,
      Value<int?>? warrantyMonths,
      Value<bool>? hasSerials,
      Value<bool>? isActive,
      Value<bool>? isTaxable,
      Value<double?>? taxRate,
      Value<String?>? unit,
      Value<bool>? allowDecimal,
      Value<String?>? packs,
      Value<String?>? color,
      Value<String?>? size,
      Value<String?>? variantGroup,
      Value<String?>? attributes,
      Value<String?>? specifications,
      Value<String?>? variants,
      Value<DateTime>? createdAt,
      Value<DateTime>? updatedAt,
      Value<int>? rowid}) {
    return ProductsCompanion(
      id: id ?? this.id,
      nameEn: nameEn ?? this.nameEn,
      nameBn: nameBn ?? this.nameBn,
      descriptionEn: descriptionEn ?? this.descriptionEn,
      descriptionBn: descriptionBn ?? this.descriptionBn,
      barcode: barcode ?? this.barcode,
      sku: sku ?? this.sku,
      price: price ?? this.price,
      costPrice: costPrice ?? this.costPrice,
      sellPrice: sellPrice ?? this.sellPrice,
      category: category ?? this.category,
      categoryId: categoryId ?? this.categoryId,
      brand: brand ?? this.brand,
      manufacturer: manufacturer ?? this.manufacturer,
      imageUrl: imageUrl ?? this.imageUrl,
      images: images ?? this.images,
      stockQuantity: stockQuantity ?? this.stockQuantity,
      minStockLevel: minStockLevel ?? this.minStockLevel,
      warrantyMonths: warrantyMonths ?? this.warrantyMonths,
      hasSerials: hasSerials ?? this.hasSerials,
      isActive: isActive ?? this.isActive,
      isTaxable: isTaxable ?? this.isTaxable,
      taxRate: taxRate ?? this.taxRate,
      unit: unit ?? this.unit,
      allowDecimal: allowDecimal ?? this.allowDecimal,
      packs: packs ?? this.packs,
      color: color ?? this.color,
      size: size ?? this.size,
      variantGroup: variantGroup ?? this.variantGroup,
      attributes: attributes ?? this.attributes,
      specifications: specifications ?? this.specifications,
      variants: variants ?? this.variants,
      createdAt: createdAt ?? this.createdAt,
      updatedAt: updatedAt ?? this.updatedAt,
      rowid: rowid ?? this.rowid,
    );
  }

  @override
  Map<String, Expression> toColumns(bool nullToAbsent) {
    final map = <String, Expression>{};
    if (id.present) {
      map['id'] = Variable<String>(id.value);
    }
    if (nameEn.present) {
      map['name_en'] = Variable<String>(nameEn.value);
    }
    if (nameBn.present) {
      map['name_bn'] = Variable<String>(nameBn.value);
    }
    if (descriptionEn.present) {
      map['description_en'] = Variable<String>(descriptionEn.value);
    }
    if (descriptionBn.present) {
      map['description_bn'] = Variable<String>(descriptionBn.value);
    }
    if (barcode.present) {
      map['barcode'] = Variable<String>(barcode.value);
    }
    if (sku.present) {
      map['sku'] = Variable<String>(sku.value);
    }
    if (price.present) {
      map['price'] = Variable<double>(price.value);
    }
    if (costPrice.present) {
      map['cost_price'] = Variable<double>(costPrice.value);
    }
    if (sellPrice.present) {
      map['sell_price'] = Variable<double>(sellPrice.value);
    }
    if (category.present) {
      map['category'] = Variable<String>(category.value);
    }
    if (categoryId.present) {
      map['category_id'] = Variable<String>(categoryId.value);
    }
    if (brand.present) {
      map['brand'] = Variable<String>(brand.value);
    }
    if (manufacturer.present) {
      map['manufacturer'] = Variable<String>(manufacturer.value);
    }
    if (imageUrl.present) {
      map['image_url'] = Variable<String>(imageUrl.value);
    }
    if (images.present) {
      map['images'] = Variable<String>(images.value);
    }
    if (stockQuantity.present) {
      map['stock_quantity'] = Variable<double>(stockQuantity.value);
    }
    if (minStockLevel.present) {
      map['min_stock_level'] = Variable<double>(minStockLevel.value);
    }
    if (warrantyMonths.present) {
      map['warranty_months'] = Variable<int>(warrantyMonths.value);
    }
    if (hasSerials.present) {
      map['has_serials'] = Variable<bool>(hasSerials.value);
    }
    if (isActive.present) {
      map['is_active'] = Variable<bool>(isActive.value);
    }
    if (isTaxable.present) {
      map['is_taxable'] = Variable<bool>(isTaxable.value);
    }
    if (taxRate.present) {
      map['tax_rate'] = Variable<double>(taxRate.value);
    }
    if (unit.present) {
      map['unit'] = Variable<String>(unit.value);
    }
    if (allowDecimal.present) {
      map['allow_decimal'] = Variable<bool>(allowDecimal.value);
    }
    if (packs.present) {
      map['packs'] = Variable<String>(packs.value);
    }
    if (color.present) {
      map['color'] = Variable<String>(color.value);
    }
    if (size.present) {
      map['size'] = Variable<String>(size.value);
    }
    if (variantGroup.present) {
      map['variant_group'] = Variable<String>(variantGroup.value);
    }
    if (attributes.present) {
      map['attributes'] = Variable<String>(attributes.value);
    }
    if (specifications.present) {
      map['specifications'] = Variable<String>(specifications.value);
    }
    if (variants.present) {
      map['variants'] = Variable<String>(variants.value);
    }
    if (createdAt.present) {
      map['created_at'] = Variable<DateTime>(createdAt.value);
    }
    if (updatedAt.present) {
      map['updated_at'] = Variable<DateTime>(updatedAt.value);
    }
    if (rowid.present) {
      map['rowid'] = Variable<int>(rowid.value);
    }
    return map;
  }

  @override
  String toString() {
    return (StringBuffer('ProductsCompanion(')
          ..write('id: $id, ')
          ..write('nameEn: $nameEn, ')
          ..write('nameBn: $nameBn, ')
          ..write('descriptionEn: $descriptionEn, ')
          ..write('descriptionBn: $descriptionBn, ')
          ..write('barcode: $barcode, ')
          ..write('sku: $sku, ')
          ..write('price: $price, ')
          ..write('costPrice: $costPrice, ')
          ..write('sellPrice: $sellPrice, ')
          ..write('category: $category, ')
          ..write('categoryId: $categoryId, ')
          ..write('brand: $brand, ')
          ..write('manufacturer: $manufacturer, ')
          ..write('imageUrl: $imageUrl, ')
          ..write('images: $images, ')
          ..write('stockQuantity: $stockQuantity, ')
          ..write('minStockLevel: $minStockLevel, ')
          ..write('warrantyMonths: $warrantyMonths, ')
          ..write('hasSerials: $hasSerials, ')
          ..write('isActive: $isActive, ')
          ..write('isTaxable: $isTaxable, ')
          ..write('taxRate: $taxRate, ')
          ..write('unit: $unit, ')
          ..write('allowDecimal: $allowDecimal, ')
          ..write('packs: $packs, ')
          ..write('color: $color, ')
          ..write('size: $size, ')
          ..write('variantGroup: $variantGroup, ')
          ..write('attributes: $attributes, ')
          ..write('specifications: $specifications, ')
          ..write('variants: $variants, ')
          ..write('createdAt: $createdAt, ')
          ..write('updatedAt: $updatedAt, ')
          ..write('rowid: $rowid')
          ..write(')'))
        .toString();
  }
}

class $CartItemsTable extends CartItems
    with TableInfo<$CartItemsTable, CartItem> {
  @override
  final GeneratedDatabase attachedDatabase;
  final String? _alias;
  $CartItemsTable(this.attachedDatabase, [this._alias]);
  static const VerificationMeta _idMeta = const VerificationMeta('id');
  @override
  late final GeneratedColumn<String> id = GeneratedColumn<String>(
      'id', aliasedName, false,
      type: DriftSqlType.string, requiredDuringInsert: true);
  static const VerificationMeta _productIdMeta =
      const VerificationMeta('productId');
  @override
  late final GeneratedColumn<String> productId = GeneratedColumn<String>(
      'product_id', aliasedName, false,
      type: DriftSqlType.string, requiredDuringInsert: true);
  static const VerificationMeta _productNameMeta =
      const VerificationMeta('productName');
  @override
  late final GeneratedColumn<String> productName = GeneratedColumn<String>(
      'product_name', aliasedName, false,
      type: DriftSqlType.string, requiredDuringInsert: true);
  static const VerificationMeta _productImageUrlMeta =
      const VerificationMeta('productImageUrl');
  @override
  late final GeneratedColumn<String> productImageUrl = GeneratedColumn<String>(
      'product_image_url', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _quantityMeta =
      const VerificationMeta('quantity');
  @override
  late final GeneratedColumn<double> quantity = GeneratedColumn<double>(
      'quantity', aliasedName, false,
      type: DriftSqlType.double, requiredDuringInsert: true);
  static const VerificationMeta _unitPriceMeta =
      const VerificationMeta('unitPrice');
  @override
  late final GeneratedColumn<double> unitPrice = GeneratedColumn<double>(
      'unit_price', aliasedName, false,
      type: DriftSqlType.double, requiredDuringInsert: true);
  static const VerificationMeta _packMeta = const VerificationMeta('pack');
  @override
  late final GeneratedColumn<String> pack = GeneratedColumn<String>(
      'pack', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _discountMeta =
      const VerificationMeta('discount');
  @override
  late final GeneratedColumn<double> discount = GeneratedColumn<double>(
      'discount', aliasedName, true,
      type: DriftSqlType.double, requiredDuringInsert: false);
  static const VerificationMeta _notesMeta = const VerificationMeta('notes');
  @override
  late final GeneratedColumn<String> notes = GeneratedColumn<String>(
      'notes', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _addedAtMeta =
      const VerificationMeta('addedAt');
  @override
  late final GeneratedColumn<DateTime> addedAt = GeneratedColumn<DateTime>(
      'added_at', aliasedName, false,
      type: DriftSqlType.dateTime, requiredDuringInsert: true);
  @override
  List<GeneratedColumn> get $columns => [
        id,
        productId,
        productName,
        productImageUrl,
        quantity,
        unitPrice,
        pack,
        discount,
        notes,
        addedAt
      ];
  @override
  String get aliasedName => _alias ?? actualTableName;
  @override
  String get actualTableName => $name;
  static const String $name = 'cart_items';
  @override
  VerificationContext validateIntegrity(Insertable<CartItem> instance,
      {bool isInserting = false}) {
    final context = VerificationContext();
    final data = instance.toColumns(true);
    if (data.containsKey('id')) {
      context.handle(_idMeta, id.isAcceptableOrUnknown(data['id']!, _idMeta));
    } else if (isInserting) {
      context.missing(_idMeta);
    }
    if (data.containsKey('product_id')) {
      context.handle(_productIdMeta,
          productId.isAcceptableOrUnknown(data['product_id']!, _productIdMeta));
    } else if (isInserting) {
      context.missing(_productIdMeta);
    }
    if (data.containsKey('product_name')) {
      context.handle(
          _productNameMeta,
          productName.isAcceptableOrUnknown(
              data['product_name']!, _productNameMeta));
    } else if (isInserting) {
      context.missing(_productNameMeta);
    }
    if (data.containsKey('product_image_url')) {
      context.handle(
          _productImageUrlMeta,
          productImageUrl.isAcceptableOrUnknown(
              data['product_image_url']!, _productImageUrlMeta));
    }
    if (data.containsKey('quantity')) {
      context.handle(_quantityMeta,
          quantity.isAcceptableOrUnknown(data['quantity']!, _quantityMeta));
    } else if (isInserting) {
      context.missing(_quantityMeta);
    }
    if (data.containsKey('unit_price')) {
      context.handle(_unitPriceMeta,
          unitPrice.isAcceptableOrUnknown(data['unit_price']!, _unitPriceMeta));
    } else if (isInserting) {
      context.missing(_unitPriceMeta);
    }
    if (data.containsKey('pack')) {
      context.handle(
          _packMeta, pack.isAcceptableOrUnknown(data['pack']!, _packMeta));
    }
    if (data.containsKey('discount')) {
      context.handle(_discountMeta,
          discount.isAcceptableOrUnknown(data['discount']!, _discountMeta));
    }
    if (data.containsKey('notes')) {
      context.handle(
          _notesMeta, notes.isAcceptableOrUnknown(data['notes']!, _notesMeta));
    }
    if (data.containsKey('added_at')) {
      context.handle(_addedAtMeta,
          addedAt.isAcceptableOrUnknown(data['added_at']!, _addedAtMeta));
    } else if (isInserting) {
      context.missing(_addedAtMeta);
    }
    return context;
  }

  @override
  Set<GeneratedColumn> get $primaryKey => {id};
  @override
  CartItem map(Map<String, dynamic> data, {String? tablePrefix}) {
    final effectivePrefix = tablePrefix != null ? '$tablePrefix.' : '';
    return CartItem(
      id: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}id'])!,
      productId: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}product_id'])!,
      productName: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}product_name'])!,
      productImageUrl: attachedDatabase.typeMapping.read(
          DriftSqlType.string, data['${effectivePrefix}product_image_url']),
      quantity: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}quantity'])!,
      unitPrice: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}unit_price'])!,
      pack: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}pack']),
      discount: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}discount']),
      notes: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}notes']),
      addedAt: attachedDatabase.typeMapping
          .read(DriftSqlType.dateTime, data['${effectivePrefix}added_at'])!,
    );
  }

  @override
  $CartItemsTable createAlias(String alias) {
    return $CartItemsTable(attachedDatabase, alias);
  }
}

class CartItem extends DataClass implements Insertable<CartItem> {
  final String id;
  final String productId;
  final String productName;
  final String? productImageUrl;
  final double quantity;
  final double unitPrice;
  final String? pack;
  final double? discount;
  final String? notes;
  final DateTime addedAt;
  const CartItem(
      {required this.id,
      required this.productId,
      required this.productName,
      this.productImageUrl,
      required this.quantity,
      required this.unitPrice,
      this.pack,
      this.discount,
      this.notes,
      required this.addedAt});
  @override
  Map<String, Expression> toColumns(bool nullToAbsent) {
    final map = <String, Expression>{};
    map['id'] = Variable<String>(id);
    map['product_id'] = Variable<String>(productId);
    map['product_name'] = Variable<String>(productName);
    if (!nullToAbsent || productImageUrl != null) {
      map['product_image_url'] = Variable<String>(productImageUrl);
    }
    map['quantity'] = Variable<double>(quantity);
    map['unit_price'] = Variable<double>(unitPrice);
    if (!nullToAbsent || pack != null) {
      map['pack'] = Variable<String>(pack);
    }
    if (!nullToAbsent || discount != null) {
      map['discount'] = Variable<double>(discount);
    }
    if (!nullToAbsent || notes != null) {
      map['notes'] = Variable<String>(notes);
    }
    map['added_at'] = Variable<DateTime>(addedAt);
    return map;
  }

  CartItemsCompanion toCompanion(bool nullToAbsent) {
    return CartItemsCompanion(
      id: Value(id),
      productId: Value(productId),
      productName: Value(productName),
      productImageUrl: productImageUrl == null && nullToAbsent
          ? const Value.absent()
          : Value(productImageUrl),
      quantity: Value(quantity),
      unitPrice: Value(unitPrice),
      pack: pack == null && nullToAbsent ? const Value.absent() : Value(pack),
      discount: discount == null && nullToAbsent
          ? const Value.absent()
          : Value(discount),
      notes:
          notes == null && nullToAbsent ? const Value.absent() : Value(notes),
      addedAt: Value(addedAt),
    );
  }

  factory CartItem.fromJson(Map<String, dynamic> json,
      {ValueSerializer? serializer}) {
    serializer ??= driftRuntimeOptions.defaultSerializer;
    return CartItem(
      id: serializer.fromJson<String>(json['id']),
      productId: serializer.fromJson<String>(json['productId']),
      productName: serializer.fromJson<String>(json['productName']),
      productImageUrl: serializer.fromJson<String?>(json['productImageUrl']),
      quantity: serializer.fromJson<double>(json['quantity']),
      unitPrice: serializer.fromJson<double>(json['unitPrice']),
      pack: serializer.fromJson<String?>(json['pack']),
      discount: serializer.fromJson<double?>(json['discount']),
      notes: serializer.fromJson<String?>(json['notes']),
      addedAt: serializer.fromJson<DateTime>(json['addedAt']),
    );
  }
  @override
  Map<String, dynamic> toJson({ValueSerializer? serializer}) {
    serializer ??= driftRuntimeOptions.defaultSerializer;
    return <String, dynamic>{
      'id': serializer.toJson<String>(id),
      'productId': serializer.toJson<String>(productId),
      'productName': serializer.toJson<String>(productName),
      'productImageUrl': serializer.toJson<String?>(productImageUrl),
      'quantity': serializer.toJson<double>(quantity),
      'unitPrice': serializer.toJson<double>(unitPrice),
      'pack': serializer.toJson<String?>(pack),
      'discount': serializer.toJson<double?>(discount),
      'notes': serializer.toJson<String?>(notes),
      'addedAt': serializer.toJson<DateTime>(addedAt),
    };
  }

  CartItem copyWith(
          {String? id,
          String? productId,
          String? productName,
          Value<String?> productImageUrl = const Value.absent(),
          double? quantity,
          double? unitPrice,
          Value<String?> pack = const Value.absent(),
          Value<double?> discount = const Value.absent(),
          Value<String?> notes = const Value.absent(),
          DateTime? addedAt}) =>
      CartItem(
        id: id ?? this.id,
        productId: productId ?? this.productId,
        productName: productName ?? this.productName,
        productImageUrl: productImageUrl.present
            ? productImageUrl.value
            : this.productImageUrl,
        quantity: quantity ?? this.quantity,
        unitPrice: unitPrice ?? this.unitPrice,
        pack: pack.present ? pack.value : this.pack,
        discount: discount.present ? discount.value : this.discount,
        notes: notes.present ? notes.value : this.notes,
        addedAt: addedAt ?? this.addedAt,
      );
  CartItem copyWithCompanion(CartItemsCompanion data) {
    return CartItem(
      id: data.id.present ? data.id.value : this.id,
      productId: data.productId.present ? data.productId.value : this.productId,
      productName:
          data.productName.present ? data.productName.value : this.productName,
      productImageUrl: data.productImageUrl.present
          ? data.productImageUrl.value
          : this.productImageUrl,
      quantity: data.quantity.present ? data.quantity.value : this.quantity,
      unitPrice: data.unitPrice.present ? data.unitPrice.value : this.unitPrice,
      pack: data.pack.present ? data.pack.value : this.pack,
      discount: data.discount.present ? data.discount.value : this.discount,
      notes: data.notes.present ? data.notes.value : this.notes,
      addedAt: data.addedAt.present ? data.addedAt.value : this.addedAt,
    );
  }

  @override
  String toString() {
    return (StringBuffer('CartItem(')
          ..write('id: $id, ')
          ..write('productId: $productId, ')
          ..write('productName: $productName, ')
          ..write('productImageUrl: $productImageUrl, ')
          ..write('quantity: $quantity, ')
          ..write('unitPrice: $unitPrice, ')
          ..write('pack: $pack, ')
          ..write('discount: $discount, ')
          ..write('notes: $notes, ')
          ..write('addedAt: $addedAt')
          ..write(')'))
        .toString();
  }

  @override
  int get hashCode => Object.hash(id, productId, productName, productImageUrl,
      quantity, unitPrice, pack, discount, notes, addedAt);
  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      (other is CartItem &&
          other.id == this.id &&
          other.productId == this.productId &&
          other.productName == this.productName &&
          other.productImageUrl == this.productImageUrl &&
          other.quantity == this.quantity &&
          other.unitPrice == this.unitPrice &&
          other.pack == this.pack &&
          other.discount == this.discount &&
          other.notes == this.notes &&
          other.addedAt == this.addedAt);
}

class CartItemsCompanion extends UpdateCompanion<CartItem> {
  final Value<String> id;
  final Value<String> productId;
  final Value<String> productName;
  final Value<String?> productImageUrl;
  final Value<double> quantity;
  final Value<double> unitPrice;
  final Value<String?> pack;
  final Value<double?> discount;
  final Value<String?> notes;
  final Value<DateTime> addedAt;
  final Value<int> rowid;
  const CartItemsCompanion({
    this.id = const Value.absent(),
    this.productId = const Value.absent(),
    this.productName = const Value.absent(),
    this.productImageUrl = const Value.absent(),
    this.quantity = const Value.absent(),
    this.unitPrice = const Value.absent(),
    this.pack = const Value.absent(),
    this.discount = const Value.absent(),
    this.notes = const Value.absent(),
    this.addedAt = const Value.absent(),
    this.rowid = const Value.absent(),
  });
  CartItemsCompanion.insert({
    required String id,
    required String productId,
    required String productName,
    this.productImageUrl = const Value.absent(),
    required double quantity,
    required double unitPrice,
    this.pack = const Value.absent(),
    this.discount = const Value.absent(),
    this.notes = const Value.absent(),
    required DateTime addedAt,
    this.rowid = const Value.absent(),
  })  : id = Value(id),
        productId = Value(productId),
        productName = Value(productName),
        quantity = Value(quantity),
        unitPrice = Value(unitPrice),
        addedAt = Value(addedAt);
  static Insertable<CartItem> custom({
    Expression<String>? id,
    Expression<String>? productId,
    Expression<String>? productName,
    Expression<String>? productImageUrl,
    Expression<double>? quantity,
    Expression<double>? unitPrice,
    Expression<String>? pack,
    Expression<double>? discount,
    Expression<String>? notes,
    Expression<DateTime>? addedAt,
    Expression<int>? rowid,
  }) {
    return RawValuesInsertable({
      if (id != null) 'id': id,
      if (productId != null) 'product_id': productId,
      if (productName != null) 'product_name': productName,
      if (productImageUrl != null) 'product_image_url': productImageUrl,
      if (quantity != null) 'quantity': quantity,
      if (unitPrice != null) 'unit_price': unitPrice,
      if (pack != null) 'pack': pack,
      if (discount != null) 'discount': discount,
      if (notes != null) 'notes': notes,
      if (addedAt != null) 'added_at': addedAt,
      if (rowid != null) 'rowid': rowid,
    });
  }

  CartItemsCompanion copyWith(
      {Value<String>? id,
      Value<String>? productId,
      Value<String>? productName,
      Value<String?>? productImageUrl,
      Value<double>? quantity,
      Value<double>? unitPrice,
      Value<String?>? pack,
      Value<double?>? discount,
      Value<String?>? notes,
      Value<DateTime>? addedAt,
      Value<int>? rowid}) {
    return CartItemsCompanion(
      id: id ?? this.id,
      productId: productId ?? this.productId,
      productName: productName ?? this.productName,
      productImageUrl: productImageUrl ?? this.productImageUrl,
      quantity: quantity ?? this.quantity,
      unitPrice: unitPrice ?? this.unitPrice,
      pack: pack ?? this.pack,
      discount: discount ?? this.discount,
      notes: notes ?? this.notes,
      addedAt: addedAt ?? this.addedAt,
      rowid: rowid ?? this.rowid,
    );
  }

  @override
  Map<String, Expression> toColumns(bool nullToAbsent) {
    final map = <String, Expression>{};
    if (id.present) {
      map['id'] = Variable<String>(id.value);
    }
    if (productId.present) {
      map['product_id'] = Variable<String>(productId.value);
    }
    if (productName.present) {
      map['product_name'] = Variable<String>(productName.value);
    }
    if (productImageUrl.present) {
      map['product_image_url'] = Variable<String>(productImageUrl.value);
    }
    if (quantity.present) {
      map['quantity'] = Variable<double>(quantity.value);
    }
    if (unitPrice.present) {
      map['unit_price'] = Variable<double>(unitPrice.value);
    }
    if (pack.present) {
      map['pack'] = Variable<String>(pack.value);
    }
    if (discount.present) {
      map['discount'] = Variable<double>(discount.value);
    }
    if (notes.present) {
      map['notes'] = Variable<String>(notes.value);
    }
    if (addedAt.present) {
      map['added_at'] = Variable<DateTime>(addedAt.value);
    }
    if (rowid.present) {
      map['rowid'] = Variable<int>(rowid.value);
    }
    return map;
  }

  @override
  String toString() {
    return (StringBuffer('CartItemsCompanion(')
          ..write('id: $id, ')
          ..write('productId: $productId, ')
          ..write('productName: $productName, ')
          ..write('productImageUrl: $productImageUrl, ')
          ..write('quantity: $quantity, ')
          ..write('unitPrice: $unitPrice, ')
          ..write('pack: $pack, ')
          ..write('discount: $discount, ')
          ..write('notes: $notes, ')
          ..write('addedAt: $addedAt, ')
          ..write('rowid: $rowid')
          ..write(')'))
        .toString();
  }
}

class $OrdersTable extends Orders with TableInfo<$OrdersTable, Order> {
  @override
  final GeneratedDatabase attachedDatabase;
  final String? _alias;
  $OrdersTable(this.attachedDatabase, [this._alias]);
  static const VerificationMeta _idMeta = const VerificationMeta('id');
  @override
  late final GeneratedColumn<String> id = GeneratedColumn<String>(
      'id', aliasedName, false,
      type: DriftSqlType.string, requiredDuringInsert: true);
  static const VerificationMeta _orderNumberMeta =
      const VerificationMeta('orderNumber');
  @override
  late final GeneratedColumn<String> orderNumber = GeneratedColumn<String>(
      'order_number', aliasedName, false,
      type: DriftSqlType.string, requiredDuringInsert: true);
  static const VerificationMeta _subtotalMeta =
      const VerificationMeta('subtotal');
  @override
  late final GeneratedColumn<double> subtotal = GeneratedColumn<double>(
      'subtotal', aliasedName, false,
      type: DriftSqlType.double, requiredDuringInsert: true);
  static const VerificationMeta _discountMeta =
      const VerificationMeta('discount');
  @override
  late final GeneratedColumn<double> discount = GeneratedColumn<double>(
      'discount', aliasedName, true,
      type: DriftSqlType.double, requiredDuringInsert: false);
  static const VerificationMeta _taxAmountMeta =
      const VerificationMeta('taxAmount');
  @override
  late final GeneratedColumn<double> taxAmount = GeneratedColumn<double>(
      'tax_amount', aliasedName, true,
      type: DriftSqlType.double, requiredDuringInsert: false);
  static const VerificationMeta _totalMeta = const VerificationMeta('total');
  @override
  late final GeneratedColumn<double> total = GeneratedColumn<double>(
      'total', aliasedName, false,
      type: DriftSqlType.double, requiredDuringInsert: true);
  static const VerificationMeta _statusMeta = const VerificationMeta('status');
  @override
  late final GeneratedColumn<String> status = GeneratedColumn<String>(
      'status', aliasedName, false,
      type: DriftSqlType.string, requiredDuringInsert: true);
  static const VerificationMeta _paymentStatusMeta =
      const VerificationMeta('paymentStatus');
  @override
  late final GeneratedColumn<String> paymentStatus = GeneratedColumn<String>(
      'payment_status', aliasedName, false,
      type: DriftSqlType.string, requiredDuringInsert: true);
  static const VerificationMeta _customerIdMeta =
      const VerificationMeta('customerId');
  @override
  late final GeneratedColumn<String> customerId = GeneratedColumn<String>(
      'customer_id', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _newCustomerMeta =
      const VerificationMeta('newCustomer');
  @override
  late final GeneratedColumn<bool> newCustomer = GeneratedColumn<bool>(
      'new_customer', aliasedName, false,
      type: DriftSqlType.bool,
      requiredDuringInsert: false,
      defaultConstraints: GeneratedColumn.constraintIsAlways(
          'CHECK ("new_customer" IN (0, 1))'),
      defaultValue: const Constant(false));
  static const VerificationMeta _customerNameMeta =
      const VerificationMeta('customerName');
  @override
  late final GeneratedColumn<String> customerName = GeneratedColumn<String>(
      'customer_name', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _customerPhoneMeta =
      const VerificationMeta('customerPhone');
  @override
  late final GeneratedColumn<String> customerPhone = GeneratedColumn<String>(
      'customer_phone', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _notesMeta = const VerificationMeta('notes');
  @override
  late final GeneratedColumn<String> notes = GeneratedColumn<String>(
      'notes', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _isSyncedMeta =
      const VerificationMeta('isSynced');
  @override
  late final GeneratedColumn<bool> isSynced = GeneratedColumn<bool>(
      'is_synced', aliasedName, false,
      type: DriftSqlType.bool,
      requiredDuringInsert: false,
      defaultConstraints:
          GeneratedColumn.constraintIsAlways('CHECK ("is_synced" IN (0, 1))'),
      defaultValue: const Constant(false));
  static const VerificationMeta _serverInvoiceIdMeta =
      const VerificationMeta('serverInvoiceId');
  @override
  late final GeneratedColumn<String> serverInvoiceId = GeneratedColumn<String>(
      'server_invoice_id', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _paymentMethodMeta =
      const VerificationMeta('paymentMethod');
  @override
  late final GeneratedColumn<String> paymentMethod = GeneratedColumn<String>(
      'payment_method', aliasedName, false,
      type: DriftSqlType.string,
      requiredDuringInsert: false,
      defaultValue: const Constant('cash'));
  static const VerificationMeta _amountPaidMeta =
      const VerificationMeta('amountPaid');
  @override
  late final GeneratedColumn<double> amountPaid = GeneratedColumn<double>(
      'amount_paid', aliasedName, false,
      type: DriftSqlType.double,
      requiredDuringInsert: false,
      defaultValue: const Constant(0.0));
  static const VerificationMeta _soldByMeta = const VerificationMeta('soldBy');
  @override
  late final GeneratedColumn<String> soldBy = GeneratedColumn<String>(
      'sold_by', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _lineDecimalsMeta =
      const VerificationMeta('lineDecimals');
  @override
  late final GeneratedColumn<int> lineDecimals = GeneratedColumn<int>(
      'line_decimals', aliasedName, false,
      type: DriftSqlType.int,
      requiredDuringInsert: false,
      defaultValue: const Constant(2));
  static const VerificationMeta _totalDecimalsMeta =
      const VerificationMeta('totalDecimals');
  @override
  late final GeneratedColumn<int> totalDecimals = GeneratedColumn<int>(
      'total_decimals', aliasedName, false,
      type: DriftSqlType.int,
      requiredDuringInsert: false,
      defaultValue: const Constant(2));
  static const VerificationMeta _roundingMeta =
      const VerificationMeta('rounding');
  @override
  late final GeneratedColumn<double> rounding = GeneratedColumn<double>(
      'rounding', aliasedName, false,
      type: DriftSqlType.double,
      requiredDuringInsert: false,
      defaultValue: const Constant(0.0));
  static const VerificationMeta _createdAtMeta =
      const VerificationMeta('createdAt');
  @override
  late final GeneratedColumn<DateTime> createdAt = GeneratedColumn<DateTime>(
      'created_at', aliasedName, false,
      type: DriftSqlType.dateTime, requiredDuringInsert: true);
  static const VerificationMeta _updatedAtMeta =
      const VerificationMeta('updatedAt');
  @override
  late final GeneratedColumn<DateTime> updatedAt = GeneratedColumn<DateTime>(
      'updated_at', aliasedName, false,
      type: DriftSqlType.dateTime, requiredDuringInsert: true);
  static const VerificationMeta _shiftIdMeta =
      const VerificationMeta('shiftId');
  @override
  late final GeneratedColumn<String> shiftId = GeneratedColumn<String>(
      'shift_id', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _vatAfterDiscountMeta =
      const VerificationMeta('vatAfterDiscount');
  @override
  late final GeneratedColumn<bool> vatAfterDiscount = GeneratedColumn<bool>(
      'vat_after_discount', aliasedName, false,
      type: DriftSqlType.bool,
      requiredDuringInsert: false,
      defaultConstraints: GeneratedColumn.constraintIsAlways(
          'CHECK ("vat_after_discount" IN (0, 1))'),
      defaultValue: const Constant(false));
  static const VerificationMeta _pricesIncludeVatMeta =
      const VerificationMeta('pricesIncludeVat');
  @override
  late final GeneratedColumn<bool> pricesIncludeVat = GeneratedColumn<bool>(
      'prices_include_vat', aliasedName, false,
      type: DriftSqlType.bool,
      requiredDuringInsert: false,
      defaultConstraints: GeneratedColumn.constraintIsAlways(
          'CHECK ("prices_include_vat" IN (0, 1))'),
      defaultValue: const Constant(false));
  @override
  List<GeneratedColumn> get $columns => [
        id,
        orderNumber,
        subtotal,
        discount,
        taxAmount,
        total,
        status,
        paymentStatus,
        customerId,
        newCustomer,
        customerName,
        customerPhone,
        notes,
        isSynced,
        serverInvoiceId,
        paymentMethod,
        amountPaid,
        soldBy,
        lineDecimals,
        totalDecimals,
        rounding,
        createdAt,
        updatedAt,
        shiftId,
        vatAfterDiscount,
        pricesIncludeVat
      ];
  @override
  String get aliasedName => _alias ?? actualTableName;
  @override
  String get actualTableName => $name;
  static const String $name = 'orders';
  @override
  VerificationContext validateIntegrity(Insertable<Order> instance,
      {bool isInserting = false}) {
    final context = VerificationContext();
    final data = instance.toColumns(true);
    if (data.containsKey('id')) {
      context.handle(_idMeta, id.isAcceptableOrUnknown(data['id']!, _idMeta));
    } else if (isInserting) {
      context.missing(_idMeta);
    }
    if (data.containsKey('order_number')) {
      context.handle(
          _orderNumberMeta,
          orderNumber.isAcceptableOrUnknown(
              data['order_number']!, _orderNumberMeta));
    } else if (isInserting) {
      context.missing(_orderNumberMeta);
    }
    if (data.containsKey('subtotal')) {
      context.handle(_subtotalMeta,
          subtotal.isAcceptableOrUnknown(data['subtotal']!, _subtotalMeta));
    } else if (isInserting) {
      context.missing(_subtotalMeta);
    }
    if (data.containsKey('discount')) {
      context.handle(_discountMeta,
          discount.isAcceptableOrUnknown(data['discount']!, _discountMeta));
    }
    if (data.containsKey('tax_amount')) {
      context.handle(_taxAmountMeta,
          taxAmount.isAcceptableOrUnknown(data['tax_amount']!, _taxAmountMeta));
    }
    if (data.containsKey('total')) {
      context.handle(
          _totalMeta, total.isAcceptableOrUnknown(data['total']!, _totalMeta));
    } else if (isInserting) {
      context.missing(_totalMeta);
    }
    if (data.containsKey('status')) {
      context.handle(_statusMeta,
          status.isAcceptableOrUnknown(data['status']!, _statusMeta));
    } else if (isInserting) {
      context.missing(_statusMeta);
    }
    if (data.containsKey('payment_status')) {
      context.handle(
          _paymentStatusMeta,
          paymentStatus.isAcceptableOrUnknown(
              data['payment_status']!, _paymentStatusMeta));
    } else if (isInserting) {
      context.missing(_paymentStatusMeta);
    }
    if (data.containsKey('customer_id')) {
      context.handle(
          _customerIdMeta,
          customerId.isAcceptableOrUnknown(
              data['customer_id']!, _customerIdMeta));
    }
    if (data.containsKey('new_customer')) {
      context.handle(
          _newCustomerMeta,
          newCustomer.isAcceptableOrUnknown(
              data['new_customer']!, _newCustomerMeta));
    }
    if (data.containsKey('customer_name')) {
      context.handle(
          _customerNameMeta,
          customerName.isAcceptableOrUnknown(
              data['customer_name']!, _customerNameMeta));
    }
    if (data.containsKey('customer_phone')) {
      context.handle(
          _customerPhoneMeta,
          customerPhone.isAcceptableOrUnknown(
              data['customer_phone']!, _customerPhoneMeta));
    }
    if (data.containsKey('notes')) {
      context.handle(
          _notesMeta, notes.isAcceptableOrUnknown(data['notes']!, _notesMeta));
    }
    if (data.containsKey('is_synced')) {
      context.handle(_isSyncedMeta,
          isSynced.isAcceptableOrUnknown(data['is_synced']!, _isSyncedMeta));
    }
    if (data.containsKey('server_invoice_id')) {
      context.handle(
          _serverInvoiceIdMeta,
          serverInvoiceId.isAcceptableOrUnknown(
              data['server_invoice_id']!, _serverInvoiceIdMeta));
    }
    if (data.containsKey('payment_method')) {
      context.handle(
          _paymentMethodMeta,
          paymentMethod.isAcceptableOrUnknown(
              data['payment_method']!, _paymentMethodMeta));
    }
    if (data.containsKey('amount_paid')) {
      context.handle(
          _amountPaidMeta,
          amountPaid.isAcceptableOrUnknown(
              data['amount_paid']!, _amountPaidMeta));
    }
    if (data.containsKey('sold_by')) {
      context.handle(_soldByMeta,
          soldBy.isAcceptableOrUnknown(data['sold_by']!, _soldByMeta));
    }
    if (data.containsKey('line_decimals')) {
      context.handle(
          _lineDecimalsMeta,
          lineDecimals.isAcceptableOrUnknown(
              data['line_decimals']!, _lineDecimalsMeta));
    }
    if (data.containsKey('total_decimals')) {
      context.handle(
          _totalDecimalsMeta,
          totalDecimals.isAcceptableOrUnknown(
              data['total_decimals']!, _totalDecimalsMeta));
    }
    if (data.containsKey('rounding')) {
      context.handle(_roundingMeta,
          rounding.isAcceptableOrUnknown(data['rounding']!, _roundingMeta));
    }
    if (data.containsKey('created_at')) {
      context.handle(_createdAtMeta,
          createdAt.isAcceptableOrUnknown(data['created_at']!, _createdAtMeta));
    } else if (isInserting) {
      context.missing(_createdAtMeta);
    }
    if (data.containsKey('updated_at')) {
      context.handle(_updatedAtMeta,
          updatedAt.isAcceptableOrUnknown(data['updated_at']!, _updatedAtMeta));
    } else if (isInserting) {
      context.missing(_updatedAtMeta);
    }
    if (data.containsKey('shift_id')) {
      context.handle(_shiftIdMeta,
          shiftId.isAcceptableOrUnknown(data['shift_id']!, _shiftIdMeta));
    }
    if (data.containsKey('vat_after_discount')) {
      context.handle(
          _vatAfterDiscountMeta,
          vatAfterDiscount.isAcceptableOrUnknown(
              data['vat_after_discount']!, _vatAfterDiscountMeta));
    }
    if (data.containsKey('prices_include_vat')) {
      context.handle(
          _pricesIncludeVatMeta,
          pricesIncludeVat.isAcceptableOrUnknown(
              data['prices_include_vat']!, _pricesIncludeVatMeta));
    }
    return context;
  }

  @override
  Set<GeneratedColumn> get $primaryKey => {id};
  @override
  Order map(Map<String, dynamic> data, {String? tablePrefix}) {
    final effectivePrefix = tablePrefix != null ? '$tablePrefix.' : '';
    return Order(
      id: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}id'])!,
      orderNumber: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}order_number'])!,
      subtotal: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}subtotal'])!,
      discount: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}discount']),
      taxAmount: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}tax_amount']),
      total: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}total'])!,
      status: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}status'])!,
      paymentStatus: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}payment_status'])!,
      customerId: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}customer_id']),
      newCustomer: attachedDatabase.typeMapping
          .read(DriftSqlType.bool, data['${effectivePrefix}new_customer'])!,
      customerName: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}customer_name']),
      customerPhone: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}customer_phone']),
      notes: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}notes']),
      isSynced: attachedDatabase.typeMapping
          .read(DriftSqlType.bool, data['${effectivePrefix}is_synced'])!,
      serverInvoiceId: attachedDatabase.typeMapping.read(
          DriftSqlType.string, data['${effectivePrefix}server_invoice_id']),
      paymentMethod: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}payment_method'])!,
      amountPaid: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}amount_paid'])!,
      soldBy: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}sold_by']),
      lineDecimals: attachedDatabase.typeMapping
          .read(DriftSqlType.int, data['${effectivePrefix}line_decimals'])!,
      totalDecimals: attachedDatabase.typeMapping
          .read(DriftSqlType.int, data['${effectivePrefix}total_decimals'])!,
      rounding: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}rounding'])!,
      createdAt: attachedDatabase.typeMapping
          .read(DriftSqlType.dateTime, data['${effectivePrefix}created_at'])!,
      updatedAt: attachedDatabase.typeMapping
          .read(DriftSqlType.dateTime, data['${effectivePrefix}updated_at'])!,
      shiftId: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}shift_id']),
      vatAfterDiscount: attachedDatabase.typeMapping.read(
          DriftSqlType.bool, data['${effectivePrefix}vat_after_discount'])!,
      pricesIncludeVat: attachedDatabase.typeMapping.read(
          DriftSqlType.bool, data['${effectivePrefix}prices_include_vat'])!,
    );
  }

  @override
  $OrdersTable createAlias(String alias) {
    return $OrdersTable(attachedDatabase, alias);
  }
}

class Order extends DataClass implements Insertable<Order> {
  final String id;
  final String orderNumber;
  final double subtotal;
  final double? discount;
  final double? taxAmount;
  final double total;
  final String status;
  final String paymentStatus;
  final String? customerId;
  final bool newCustomer;
  final String? customerName;
  final String? customerPhone;
  final String? notes;
  final bool isSynced;
  final String? serverInvoiceId;
  final String paymentMethod;
  final double amountPaid;
  final String? soldBy;
  final int lineDecimals;
  final int totalDecimals;
  final double rounding;
  final DateTime createdAt;
  final DateTime updatedAt;
  final String? shiftId;
  final bool vatAfterDiscount;
  final bool pricesIncludeVat;
  const Order(
      {required this.id,
      required this.orderNumber,
      required this.subtotal,
      this.discount,
      this.taxAmount,
      required this.total,
      required this.status,
      required this.paymentStatus,
      this.customerId,
      required this.newCustomer,
      this.customerName,
      this.customerPhone,
      this.notes,
      required this.isSynced,
      this.serverInvoiceId,
      required this.paymentMethod,
      required this.amountPaid,
      this.soldBy,
      required this.lineDecimals,
      required this.totalDecimals,
      required this.rounding,
      required this.createdAt,
      required this.updatedAt,
      this.shiftId,
      required this.vatAfterDiscount,
      required this.pricesIncludeVat});
  @override
  Map<String, Expression> toColumns(bool nullToAbsent) {
    final map = <String, Expression>{};
    map['id'] = Variable<String>(id);
    map['order_number'] = Variable<String>(orderNumber);
    map['subtotal'] = Variable<double>(subtotal);
    if (!nullToAbsent || discount != null) {
      map['discount'] = Variable<double>(discount);
    }
    if (!nullToAbsent || taxAmount != null) {
      map['tax_amount'] = Variable<double>(taxAmount);
    }
    map['total'] = Variable<double>(total);
    map['status'] = Variable<String>(status);
    map['payment_status'] = Variable<String>(paymentStatus);
    if (!nullToAbsent || customerId != null) {
      map['customer_id'] = Variable<String>(customerId);
    }
    map['new_customer'] = Variable<bool>(newCustomer);
    if (!nullToAbsent || customerName != null) {
      map['customer_name'] = Variable<String>(customerName);
    }
    if (!nullToAbsent || customerPhone != null) {
      map['customer_phone'] = Variable<String>(customerPhone);
    }
    if (!nullToAbsent || notes != null) {
      map['notes'] = Variable<String>(notes);
    }
    map['is_synced'] = Variable<bool>(isSynced);
    if (!nullToAbsent || serverInvoiceId != null) {
      map['server_invoice_id'] = Variable<String>(serverInvoiceId);
    }
    map['payment_method'] = Variable<String>(paymentMethod);
    map['amount_paid'] = Variable<double>(amountPaid);
    if (!nullToAbsent || soldBy != null) {
      map['sold_by'] = Variable<String>(soldBy);
    }
    map['line_decimals'] = Variable<int>(lineDecimals);
    map['total_decimals'] = Variable<int>(totalDecimals);
    map['rounding'] = Variable<double>(rounding);
    map['created_at'] = Variable<DateTime>(createdAt);
    map['updated_at'] = Variable<DateTime>(updatedAt);
    if (!nullToAbsent || shiftId != null) {
      map['shift_id'] = Variable<String>(shiftId);
    }
    map['vat_after_discount'] = Variable<bool>(vatAfterDiscount);
    map['prices_include_vat'] = Variable<bool>(pricesIncludeVat);
    return map;
  }

  OrdersCompanion toCompanion(bool nullToAbsent) {
    return OrdersCompanion(
      id: Value(id),
      orderNumber: Value(orderNumber),
      subtotal: Value(subtotal),
      discount: discount == null && nullToAbsent
          ? const Value.absent()
          : Value(discount),
      taxAmount: taxAmount == null && nullToAbsent
          ? const Value.absent()
          : Value(taxAmount),
      total: Value(total),
      status: Value(status),
      paymentStatus: Value(paymentStatus),
      customerId: customerId == null && nullToAbsent
          ? const Value.absent()
          : Value(customerId),
      newCustomer: Value(newCustomer),
      customerName: customerName == null && nullToAbsent
          ? const Value.absent()
          : Value(customerName),
      customerPhone: customerPhone == null && nullToAbsent
          ? const Value.absent()
          : Value(customerPhone),
      notes:
          notes == null && nullToAbsent ? const Value.absent() : Value(notes),
      isSynced: Value(isSynced),
      serverInvoiceId: serverInvoiceId == null && nullToAbsent
          ? const Value.absent()
          : Value(serverInvoiceId),
      paymentMethod: Value(paymentMethod),
      amountPaid: Value(amountPaid),
      soldBy:
          soldBy == null && nullToAbsent ? const Value.absent() : Value(soldBy),
      lineDecimals: Value(lineDecimals),
      totalDecimals: Value(totalDecimals),
      rounding: Value(rounding),
      createdAt: Value(createdAt),
      updatedAt: Value(updatedAt),
      shiftId: shiftId == null && nullToAbsent
          ? const Value.absent()
          : Value(shiftId),
      vatAfterDiscount: Value(vatAfterDiscount),
      pricesIncludeVat: Value(pricesIncludeVat),
    );
  }

  factory Order.fromJson(Map<String, dynamic> json,
      {ValueSerializer? serializer}) {
    serializer ??= driftRuntimeOptions.defaultSerializer;
    return Order(
      id: serializer.fromJson<String>(json['id']),
      orderNumber: serializer.fromJson<String>(json['orderNumber']),
      subtotal: serializer.fromJson<double>(json['subtotal']),
      discount: serializer.fromJson<double?>(json['discount']),
      taxAmount: serializer.fromJson<double?>(json['taxAmount']),
      total: serializer.fromJson<double>(json['total']),
      status: serializer.fromJson<String>(json['status']),
      paymentStatus: serializer.fromJson<String>(json['paymentStatus']),
      customerId: serializer.fromJson<String?>(json['customerId']),
      newCustomer: serializer.fromJson<bool>(json['newCustomer']),
      customerName: serializer.fromJson<String?>(json['customerName']),
      customerPhone: serializer.fromJson<String?>(json['customerPhone']),
      notes: serializer.fromJson<String?>(json['notes']),
      isSynced: serializer.fromJson<bool>(json['isSynced']),
      serverInvoiceId: serializer.fromJson<String?>(json['serverInvoiceId']),
      paymentMethod: serializer.fromJson<String>(json['paymentMethod']),
      amountPaid: serializer.fromJson<double>(json['amountPaid']),
      soldBy: serializer.fromJson<String?>(json['soldBy']),
      lineDecimals: serializer.fromJson<int>(json['lineDecimals']),
      totalDecimals: serializer.fromJson<int>(json['totalDecimals']),
      rounding: serializer.fromJson<double>(json['rounding']),
      createdAt: serializer.fromJson<DateTime>(json['createdAt']),
      updatedAt: serializer.fromJson<DateTime>(json['updatedAt']),
      shiftId: serializer.fromJson<String?>(json['shiftId']),
      vatAfterDiscount: serializer.fromJson<bool>(json['vatAfterDiscount']),
      pricesIncludeVat: serializer.fromJson<bool>(json['pricesIncludeVat']),
    );
  }
  @override
  Map<String, dynamic> toJson({ValueSerializer? serializer}) {
    serializer ??= driftRuntimeOptions.defaultSerializer;
    return <String, dynamic>{
      'id': serializer.toJson<String>(id),
      'orderNumber': serializer.toJson<String>(orderNumber),
      'subtotal': serializer.toJson<double>(subtotal),
      'discount': serializer.toJson<double?>(discount),
      'taxAmount': serializer.toJson<double?>(taxAmount),
      'total': serializer.toJson<double>(total),
      'status': serializer.toJson<String>(status),
      'paymentStatus': serializer.toJson<String>(paymentStatus),
      'customerId': serializer.toJson<String?>(customerId),
      'newCustomer': serializer.toJson<bool>(newCustomer),
      'customerName': serializer.toJson<String?>(customerName),
      'customerPhone': serializer.toJson<String?>(customerPhone),
      'notes': serializer.toJson<String?>(notes),
      'isSynced': serializer.toJson<bool>(isSynced),
      'serverInvoiceId': serializer.toJson<String?>(serverInvoiceId),
      'paymentMethod': serializer.toJson<String>(paymentMethod),
      'amountPaid': serializer.toJson<double>(amountPaid),
      'soldBy': serializer.toJson<String?>(soldBy),
      'lineDecimals': serializer.toJson<int>(lineDecimals),
      'totalDecimals': serializer.toJson<int>(totalDecimals),
      'rounding': serializer.toJson<double>(rounding),
      'createdAt': serializer.toJson<DateTime>(createdAt),
      'updatedAt': serializer.toJson<DateTime>(updatedAt),
      'shiftId': serializer.toJson<String?>(shiftId),
      'vatAfterDiscount': serializer.toJson<bool>(vatAfterDiscount),
      'pricesIncludeVat': serializer.toJson<bool>(pricesIncludeVat),
    };
  }

  Order copyWith(
          {String? id,
          String? orderNumber,
          double? subtotal,
          Value<double?> discount = const Value.absent(),
          Value<double?> taxAmount = const Value.absent(),
          double? total,
          String? status,
          String? paymentStatus,
          Value<String?> customerId = const Value.absent(),
          bool? newCustomer,
          Value<String?> customerName = const Value.absent(),
          Value<String?> customerPhone = const Value.absent(),
          Value<String?> notes = const Value.absent(),
          bool? isSynced,
          Value<String?> serverInvoiceId = const Value.absent(),
          String? paymentMethod,
          double? amountPaid,
          Value<String?> soldBy = const Value.absent(),
          int? lineDecimals,
          int? totalDecimals,
          double? rounding,
          DateTime? createdAt,
          DateTime? updatedAt,
          Value<String?> shiftId = const Value.absent(),
          bool? vatAfterDiscount,
          bool? pricesIncludeVat}) =>
      Order(
        id: id ?? this.id,
        orderNumber: orderNumber ?? this.orderNumber,
        subtotal: subtotal ?? this.subtotal,
        discount: discount.present ? discount.value : this.discount,
        taxAmount: taxAmount.present ? taxAmount.value : this.taxAmount,
        total: total ?? this.total,
        status: status ?? this.status,
        paymentStatus: paymentStatus ?? this.paymentStatus,
        customerId: customerId.present ? customerId.value : this.customerId,
        newCustomer: newCustomer ?? this.newCustomer,
        customerName:
            customerName.present ? customerName.value : this.customerName,
        customerPhone:
            customerPhone.present ? customerPhone.value : this.customerPhone,
        notes: notes.present ? notes.value : this.notes,
        isSynced: isSynced ?? this.isSynced,
        serverInvoiceId: serverInvoiceId.present
            ? serverInvoiceId.value
            : this.serverInvoiceId,
        paymentMethod: paymentMethod ?? this.paymentMethod,
        amountPaid: amountPaid ?? this.amountPaid,
        soldBy: soldBy.present ? soldBy.value : this.soldBy,
        lineDecimals: lineDecimals ?? this.lineDecimals,
        totalDecimals: totalDecimals ?? this.totalDecimals,
        rounding: rounding ?? this.rounding,
        createdAt: createdAt ?? this.createdAt,
        updatedAt: updatedAt ?? this.updatedAt,
        shiftId: shiftId.present ? shiftId.value : this.shiftId,
        vatAfterDiscount: vatAfterDiscount ?? this.vatAfterDiscount,
        pricesIncludeVat: pricesIncludeVat ?? this.pricesIncludeVat,
      );
  Order copyWithCompanion(OrdersCompanion data) {
    return Order(
      id: data.id.present ? data.id.value : this.id,
      orderNumber:
          data.orderNumber.present ? data.orderNumber.value : this.orderNumber,
      subtotal: data.subtotal.present ? data.subtotal.value : this.subtotal,
      discount: data.discount.present ? data.discount.value : this.discount,
      taxAmount: data.taxAmount.present ? data.taxAmount.value : this.taxAmount,
      total: data.total.present ? data.total.value : this.total,
      status: data.status.present ? data.status.value : this.status,
      paymentStatus: data.paymentStatus.present
          ? data.paymentStatus.value
          : this.paymentStatus,
      customerId:
          data.customerId.present ? data.customerId.value : this.customerId,
      newCustomer:
          data.newCustomer.present ? data.newCustomer.value : this.newCustomer,
      customerName: data.customerName.present
          ? data.customerName.value
          : this.customerName,
      customerPhone: data.customerPhone.present
          ? data.customerPhone.value
          : this.customerPhone,
      notes: data.notes.present ? data.notes.value : this.notes,
      isSynced: data.isSynced.present ? data.isSynced.value : this.isSynced,
      serverInvoiceId: data.serverInvoiceId.present
          ? data.serverInvoiceId.value
          : this.serverInvoiceId,
      paymentMethod: data.paymentMethod.present
          ? data.paymentMethod.value
          : this.paymentMethod,
      amountPaid:
          data.amountPaid.present ? data.amountPaid.value : this.amountPaid,
      soldBy: data.soldBy.present ? data.soldBy.value : this.soldBy,
      lineDecimals: data.lineDecimals.present
          ? data.lineDecimals.value
          : this.lineDecimals,
      totalDecimals: data.totalDecimals.present
          ? data.totalDecimals.value
          : this.totalDecimals,
      rounding: data.rounding.present ? data.rounding.value : this.rounding,
      createdAt: data.createdAt.present ? data.createdAt.value : this.createdAt,
      updatedAt: data.updatedAt.present ? data.updatedAt.value : this.updatedAt,
      shiftId: data.shiftId.present ? data.shiftId.value : this.shiftId,
      vatAfterDiscount: data.vatAfterDiscount.present
          ? data.vatAfterDiscount.value
          : this.vatAfterDiscount,
      pricesIncludeVat: data.pricesIncludeVat.present
          ? data.pricesIncludeVat.value
          : this.pricesIncludeVat,
    );
  }

  @override
  String toString() {
    return (StringBuffer('Order(')
          ..write('id: $id, ')
          ..write('orderNumber: $orderNumber, ')
          ..write('subtotal: $subtotal, ')
          ..write('discount: $discount, ')
          ..write('taxAmount: $taxAmount, ')
          ..write('total: $total, ')
          ..write('status: $status, ')
          ..write('paymentStatus: $paymentStatus, ')
          ..write('customerId: $customerId, ')
          ..write('newCustomer: $newCustomer, ')
          ..write('customerName: $customerName, ')
          ..write('customerPhone: $customerPhone, ')
          ..write('notes: $notes, ')
          ..write('isSynced: $isSynced, ')
          ..write('serverInvoiceId: $serverInvoiceId, ')
          ..write('paymentMethod: $paymentMethod, ')
          ..write('amountPaid: $amountPaid, ')
          ..write('soldBy: $soldBy, ')
          ..write('lineDecimals: $lineDecimals, ')
          ..write('totalDecimals: $totalDecimals, ')
          ..write('rounding: $rounding, ')
          ..write('createdAt: $createdAt, ')
          ..write('updatedAt: $updatedAt, ')
          ..write('shiftId: $shiftId, ')
          ..write('vatAfterDiscount: $vatAfterDiscount, ')
          ..write('pricesIncludeVat: $pricesIncludeVat')
          ..write(')'))
        .toString();
  }

  @override
  int get hashCode => Object.hashAll([
        id,
        orderNumber,
        subtotal,
        discount,
        taxAmount,
        total,
        status,
        paymentStatus,
        customerId,
        newCustomer,
        customerName,
        customerPhone,
        notes,
        isSynced,
        serverInvoiceId,
        paymentMethod,
        amountPaid,
        soldBy,
        lineDecimals,
        totalDecimals,
        rounding,
        createdAt,
        updatedAt,
        shiftId,
        vatAfterDiscount,
        pricesIncludeVat
      ]);
  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      (other is Order &&
          other.id == this.id &&
          other.orderNumber == this.orderNumber &&
          other.subtotal == this.subtotal &&
          other.discount == this.discount &&
          other.taxAmount == this.taxAmount &&
          other.total == this.total &&
          other.status == this.status &&
          other.paymentStatus == this.paymentStatus &&
          other.customerId == this.customerId &&
          other.newCustomer == this.newCustomer &&
          other.customerName == this.customerName &&
          other.customerPhone == this.customerPhone &&
          other.notes == this.notes &&
          other.isSynced == this.isSynced &&
          other.serverInvoiceId == this.serverInvoiceId &&
          other.paymentMethod == this.paymentMethod &&
          other.amountPaid == this.amountPaid &&
          other.soldBy == this.soldBy &&
          other.lineDecimals == this.lineDecimals &&
          other.totalDecimals == this.totalDecimals &&
          other.rounding == this.rounding &&
          other.createdAt == this.createdAt &&
          other.updatedAt == this.updatedAt &&
          other.shiftId == this.shiftId &&
          other.vatAfterDiscount == this.vatAfterDiscount &&
          other.pricesIncludeVat == this.pricesIncludeVat);
}

class OrdersCompanion extends UpdateCompanion<Order> {
  final Value<String> id;
  final Value<String> orderNumber;
  final Value<double> subtotal;
  final Value<double?> discount;
  final Value<double?> taxAmount;
  final Value<double> total;
  final Value<String> status;
  final Value<String> paymentStatus;
  final Value<String?> customerId;
  final Value<bool> newCustomer;
  final Value<String?> customerName;
  final Value<String?> customerPhone;
  final Value<String?> notes;
  final Value<bool> isSynced;
  final Value<String?> serverInvoiceId;
  final Value<String> paymentMethod;
  final Value<double> amountPaid;
  final Value<String?> soldBy;
  final Value<int> lineDecimals;
  final Value<int> totalDecimals;
  final Value<double> rounding;
  final Value<DateTime> createdAt;
  final Value<DateTime> updatedAt;
  final Value<String?> shiftId;
  final Value<bool> vatAfterDiscount;
  final Value<bool> pricesIncludeVat;
  final Value<int> rowid;
  const OrdersCompanion({
    this.id = const Value.absent(),
    this.orderNumber = const Value.absent(),
    this.subtotal = const Value.absent(),
    this.discount = const Value.absent(),
    this.taxAmount = const Value.absent(),
    this.total = const Value.absent(),
    this.status = const Value.absent(),
    this.paymentStatus = const Value.absent(),
    this.customerId = const Value.absent(),
    this.newCustomer = const Value.absent(),
    this.customerName = const Value.absent(),
    this.customerPhone = const Value.absent(),
    this.notes = const Value.absent(),
    this.isSynced = const Value.absent(),
    this.serverInvoiceId = const Value.absent(),
    this.paymentMethod = const Value.absent(),
    this.amountPaid = const Value.absent(),
    this.soldBy = const Value.absent(),
    this.lineDecimals = const Value.absent(),
    this.totalDecimals = const Value.absent(),
    this.rounding = const Value.absent(),
    this.createdAt = const Value.absent(),
    this.updatedAt = const Value.absent(),
    this.shiftId = const Value.absent(),
    this.vatAfterDiscount = const Value.absent(),
    this.pricesIncludeVat = const Value.absent(),
    this.rowid = const Value.absent(),
  });
  OrdersCompanion.insert({
    required String id,
    required String orderNumber,
    required double subtotal,
    this.discount = const Value.absent(),
    this.taxAmount = const Value.absent(),
    required double total,
    required String status,
    required String paymentStatus,
    this.customerId = const Value.absent(),
    this.newCustomer = const Value.absent(),
    this.customerName = const Value.absent(),
    this.customerPhone = const Value.absent(),
    this.notes = const Value.absent(),
    this.isSynced = const Value.absent(),
    this.serverInvoiceId = const Value.absent(),
    this.paymentMethod = const Value.absent(),
    this.amountPaid = const Value.absent(),
    this.soldBy = const Value.absent(),
    this.lineDecimals = const Value.absent(),
    this.totalDecimals = const Value.absent(),
    this.rounding = const Value.absent(),
    required DateTime createdAt,
    required DateTime updatedAt,
    this.shiftId = const Value.absent(),
    this.vatAfterDiscount = const Value.absent(),
    this.pricesIncludeVat = const Value.absent(),
    this.rowid = const Value.absent(),
  })  : id = Value(id),
        orderNumber = Value(orderNumber),
        subtotal = Value(subtotal),
        total = Value(total),
        status = Value(status),
        paymentStatus = Value(paymentStatus),
        createdAt = Value(createdAt),
        updatedAt = Value(updatedAt);
  static Insertable<Order> custom({
    Expression<String>? id,
    Expression<String>? orderNumber,
    Expression<double>? subtotal,
    Expression<double>? discount,
    Expression<double>? taxAmount,
    Expression<double>? total,
    Expression<String>? status,
    Expression<String>? paymentStatus,
    Expression<String>? customerId,
    Expression<bool>? newCustomer,
    Expression<String>? customerName,
    Expression<String>? customerPhone,
    Expression<String>? notes,
    Expression<bool>? isSynced,
    Expression<String>? serverInvoiceId,
    Expression<String>? paymentMethod,
    Expression<double>? amountPaid,
    Expression<String>? soldBy,
    Expression<int>? lineDecimals,
    Expression<int>? totalDecimals,
    Expression<double>? rounding,
    Expression<DateTime>? createdAt,
    Expression<DateTime>? updatedAt,
    Expression<String>? shiftId,
    Expression<bool>? vatAfterDiscount,
    Expression<bool>? pricesIncludeVat,
    Expression<int>? rowid,
  }) {
    return RawValuesInsertable({
      if (id != null) 'id': id,
      if (orderNumber != null) 'order_number': orderNumber,
      if (subtotal != null) 'subtotal': subtotal,
      if (discount != null) 'discount': discount,
      if (taxAmount != null) 'tax_amount': taxAmount,
      if (total != null) 'total': total,
      if (status != null) 'status': status,
      if (paymentStatus != null) 'payment_status': paymentStatus,
      if (customerId != null) 'customer_id': customerId,
      if (newCustomer != null) 'new_customer': newCustomer,
      if (customerName != null) 'customer_name': customerName,
      if (customerPhone != null) 'customer_phone': customerPhone,
      if (notes != null) 'notes': notes,
      if (isSynced != null) 'is_synced': isSynced,
      if (serverInvoiceId != null) 'server_invoice_id': serverInvoiceId,
      if (paymentMethod != null) 'payment_method': paymentMethod,
      if (amountPaid != null) 'amount_paid': amountPaid,
      if (soldBy != null) 'sold_by': soldBy,
      if (lineDecimals != null) 'line_decimals': lineDecimals,
      if (totalDecimals != null) 'total_decimals': totalDecimals,
      if (rounding != null) 'rounding': rounding,
      if (createdAt != null) 'created_at': createdAt,
      if (updatedAt != null) 'updated_at': updatedAt,
      if (shiftId != null) 'shift_id': shiftId,
      if (vatAfterDiscount != null) 'vat_after_discount': vatAfterDiscount,
      if (pricesIncludeVat != null) 'prices_include_vat': pricesIncludeVat,
      if (rowid != null) 'rowid': rowid,
    });
  }

  OrdersCompanion copyWith(
      {Value<String>? id,
      Value<String>? orderNumber,
      Value<double>? subtotal,
      Value<double?>? discount,
      Value<double?>? taxAmount,
      Value<double>? total,
      Value<String>? status,
      Value<String>? paymentStatus,
      Value<String?>? customerId,
      Value<bool>? newCustomer,
      Value<String?>? customerName,
      Value<String?>? customerPhone,
      Value<String?>? notes,
      Value<bool>? isSynced,
      Value<String?>? serverInvoiceId,
      Value<String>? paymentMethod,
      Value<double>? amountPaid,
      Value<String?>? soldBy,
      Value<int>? lineDecimals,
      Value<int>? totalDecimals,
      Value<double>? rounding,
      Value<DateTime>? createdAt,
      Value<DateTime>? updatedAt,
      Value<String?>? shiftId,
      Value<bool>? vatAfterDiscount,
      Value<bool>? pricesIncludeVat,
      Value<int>? rowid}) {
    return OrdersCompanion(
      id: id ?? this.id,
      orderNumber: orderNumber ?? this.orderNumber,
      subtotal: subtotal ?? this.subtotal,
      discount: discount ?? this.discount,
      taxAmount: taxAmount ?? this.taxAmount,
      total: total ?? this.total,
      status: status ?? this.status,
      paymentStatus: paymentStatus ?? this.paymentStatus,
      customerId: customerId ?? this.customerId,
      newCustomer: newCustomer ?? this.newCustomer,
      customerName: customerName ?? this.customerName,
      customerPhone: customerPhone ?? this.customerPhone,
      notes: notes ?? this.notes,
      isSynced: isSynced ?? this.isSynced,
      serverInvoiceId: serverInvoiceId ?? this.serverInvoiceId,
      paymentMethod: paymentMethod ?? this.paymentMethod,
      amountPaid: amountPaid ?? this.amountPaid,
      soldBy: soldBy ?? this.soldBy,
      lineDecimals: lineDecimals ?? this.lineDecimals,
      totalDecimals: totalDecimals ?? this.totalDecimals,
      rounding: rounding ?? this.rounding,
      createdAt: createdAt ?? this.createdAt,
      updatedAt: updatedAt ?? this.updatedAt,
      shiftId: shiftId ?? this.shiftId,
      vatAfterDiscount: vatAfterDiscount ?? this.vatAfterDiscount,
      pricesIncludeVat: pricesIncludeVat ?? this.pricesIncludeVat,
      rowid: rowid ?? this.rowid,
    );
  }

  @override
  Map<String, Expression> toColumns(bool nullToAbsent) {
    final map = <String, Expression>{};
    if (id.present) {
      map['id'] = Variable<String>(id.value);
    }
    if (orderNumber.present) {
      map['order_number'] = Variable<String>(orderNumber.value);
    }
    if (subtotal.present) {
      map['subtotal'] = Variable<double>(subtotal.value);
    }
    if (discount.present) {
      map['discount'] = Variable<double>(discount.value);
    }
    if (taxAmount.present) {
      map['tax_amount'] = Variable<double>(taxAmount.value);
    }
    if (total.present) {
      map['total'] = Variable<double>(total.value);
    }
    if (status.present) {
      map['status'] = Variable<String>(status.value);
    }
    if (paymentStatus.present) {
      map['payment_status'] = Variable<String>(paymentStatus.value);
    }
    if (customerId.present) {
      map['customer_id'] = Variable<String>(customerId.value);
    }
    if (newCustomer.present) {
      map['new_customer'] = Variable<bool>(newCustomer.value);
    }
    if (customerName.present) {
      map['customer_name'] = Variable<String>(customerName.value);
    }
    if (customerPhone.present) {
      map['customer_phone'] = Variable<String>(customerPhone.value);
    }
    if (notes.present) {
      map['notes'] = Variable<String>(notes.value);
    }
    if (isSynced.present) {
      map['is_synced'] = Variable<bool>(isSynced.value);
    }
    if (serverInvoiceId.present) {
      map['server_invoice_id'] = Variable<String>(serverInvoiceId.value);
    }
    if (paymentMethod.present) {
      map['payment_method'] = Variable<String>(paymentMethod.value);
    }
    if (amountPaid.present) {
      map['amount_paid'] = Variable<double>(amountPaid.value);
    }
    if (soldBy.present) {
      map['sold_by'] = Variable<String>(soldBy.value);
    }
    if (lineDecimals.present) {
      map['line_decimals'] = Variable<int>(lineDecimals.value);
    }
    if (totalDecimals.present) {
      map['total_decimals'] = Variable<int>(totalDecimals.value);
    }
    if (rounding.present) {
      map['rounding'] = Variable<double>(rounding.value);
    }
    if (createdAt.present) {
      map['created_at'] = Variable<DateTime>(createdAt.value);
    }
    if (updatedAt.present) {
      map['updated_at'] = Variable<DateTime>(updatedAt.value);
    }
    if (shiftId.present) {
      map['shift_id'] = Variable<String>(shiftId.value);
    }
    if (vatAfterDiscount.present) {
      map['vat_after_discount'] = Variable<bool>(vatAfterDiscount.value);
    }
    if (pricesIncludeVat.present) {
      map['prices_include_vat'] = Variable<bool>(pricesIncludeVat.value);
    }
    if (rowid.present) {
      map['rowid'] = Variable<int>(rowid.value);
    }
    return map;
  }

  @override
  String toString() {
    return (StringBuffer('OrdersCompanion(')
          ..write('id: $id, ')
          ..write('orderNumber: $orderNumber, ')
          ..write('subtotal: $subtotal, ')
          ..write('discount: $discount, ')
          ..write('taxAmount: $taxAmount, ')
          ..write('total: $total, ')
          ..write('status: $status, ')
          ..write('paymentStatus: $paymentStatus, ')
          ..write('customerId: $customerId, ')
          ..write('newCustomer: $newCustomer, ')
          ..write('customerName: $customerName, ')
          ..write('customerPhone: $customerPhone, ')
          ..write('notes: $notes, ')
          ..write('isSynced: $isSynced, ')
          ..write('serverInvoiceId: $serverInvoiceId, ')
          ..write('paymentMethod: $paymentMethod, ')
          ..write('amountPaid: $amountPaid, ')
          ..write('soldBy: $soldBy, ')
          ..write('lineDecimals: $lineDecimals, ')
          ..write('totalDecimals: $totalDecimals, ')
          ..write('rounding: $rounding, ')
          ..write('createdAt: $createdAt, ')
          ..write('updatedAt: $updatedAt, ')
          ..write('shiftId: $shiftId, ')
          ..write('vatAfterDiscount: $vatAfterDiscount, ')
          ..write('pricesIncludeVat: $pricesIncludeVat, ')
          ..write('rowid: $rowid')
          ..write(')'))
        .toString();
  }
}

class $OrderItemsTable extends OrderItems
    with TableInfo<$OrderItemsTable, OrderItem> {
  @override
  final GeneratedDatabase attachedDatabase;
  final String? _alias;
  $OrderItemsTable(this.attachedDatabase, [this._alias]);
  static const VerificationMeta _idMeta = const VerificationMeta('id');
  @override
  late final GeneratedColumn<String> id = GeneratedColumn<String>(
      'id', aliasedName, false,
      type: DriftSqlType.string, requiredDuringInsert: true);
  static const VerificationMeta _orderIdMeta =
      const VerificationMeta('orderId');
  @override
  late final GeneratedColumn<String> orderId = GeneratedColumn<String>(
      'order_id', aliasedName, false,
      type: DriftSqlType.string,
      requiredDuringInsert: true,
      defaultConstraints: GeneratedColumn.constraintIsAlways(
          'REFERENCES orders (id) ON DELETE CASCADE'));
  static const VerificationMeta _productIdMeta =
      const VerificationMeta('productId');
  @override
  late final GeneratedColumn<String> productId = GeneratedColumn<String>(
      'product_id', aliasedName, false,
      type: DriftSqlType.string, requiredDuringInsert: true);
  static const VerificationMeta _productNameMeta =
      const VerificationMeta('productName');
  @override
  late final GeneratedColumn<String> productName = GeneratedColumn<String>(
      'product_name', aliasedName, false,
      type: DriftSqlType.string, requiredDuringInsert: true);
  static const VerificationMeta _quantityMeta =
      const VerificationMeta('quantity');
  @override
  late final GeneratedColumn<double> quantity = GeneratedColumn<double>(
      'quantity', aliasedName, false,
      type: DriftSqlType.double, requiredDuringInsert: true);
  static const VerificationMeta _unitPriceMeta =
      const VerificationMeta('unitPrice');
  @override
  late final GeneratedColumn<double> unitPrice = GeneratedColumn<double>(
      'unit_price', aliasedName, false,
      type: DriftSqlType.double, requiredDuringInsert: true);
  static const VerificationMeta _packMeta = const VerificationMeta('pack');
  @override
  late final GeneratedColumn<String> pack = GeneratedColumn<String>(
      'pack', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _discountMeta =
      const VerificationMeta('discount');
  @override
  late final GeneratedColumn<double> discount = GeneratedColumn<double>(
      'discount', aliasedName, true,
      type: DriftSqlType.double, requiredDuringInsert: false);
  static const VerificationMeta _taxAmountMeta =
      const VerificationMeta('taxAmount');
  @override
  late final GeneratedColumn<double> taxAmount = GeneratedColumn<double>(
      'tax_amount', aliasedName, true,
      type: DriftSqlType.double, requiredDuringInsert: false);
  static const VerificationMeta _vatRatePctMeta =
      const VerificationMeta('vatRatePct');
  @override
  late final GeneratedColumn<double> vatRatePct = GeneratedColumn<double>(
      'vat_rate_pct', aliasedName, false,
      type: DriftSqlType.double,
      requiredDuringInsert: false,
      defaultValue: const Constant(0.0));
  static const VerificationMeta _vatAmountMeta =
      const VerificationMeta('vatAmount');
  @override
  late final GeneratedColumn<double> vatAmount = GeneratedColumn<double>(
      'vat_amount', aliasedName, false,
      type: DriftSqlType.double,
      requiredDuringInsert: false,
      defaultValue: const Constant(0.0));
  static const VerificationMeta _notesMeta = const VerificationMeta('notes');
  @override
  late final GeneratedColumn<String> notes = GeneratedColumn<String>(
      'notes', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _warrantyMonthsMeta =
      const VerificationMeta('warrantyMonths');
  @override
  late final GeneratedColumn<int> warrantyMonths = GeneratedColumn<int>(
      'warranty_months', aliasedName, true,
      type: DriftSqlType.int, requiredDuringInsert: false);
  static const VerificationMeta _serialsMeta =
      const VerificationMeta('serials');
  @override
  late final GeneratedColumn<String> serials = GeneratedColumn<String>(
      'serials', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  @override
  List<GeneratedColumn> get $columns => [
        id,
        orderId,
        productId,
        productName,
        quantity,
        unitPrice,
        pack,
        discount,
        taxAmount,
        vatRatePct,
        vatAmount,
        notes,
        warrantyMonths,
        serials
      ];
  @override
  String get aliasedName => _alias ?? actualTableName;
  @override
  String get actualTableName => $name;
  static const String $name = 'order_items';
  @override
  VerificationContext validateIntegrity(Insertable<OrderItem> instance,
      {bool isInserting = false}) {
    final context = VerificationContext();
    final data = instance.toColumns(true);
    if (data.containsKey('id')) {
      context.handle(_idMeta, id.isAcceptableOrUnknown(data['id']!, _idMeta));
    } else if (isInserting) {
      context.missing(_idMeta);
    }
    if (data.containsKey('order_id')) {
      context.handle(_orderIdMeta,
          orderId.isAcceptableOrUnknown(data['order_id']!, _orderIdMeta));
    } else if (isInserting) {
      context.missing(_orderIdMeta);
    }
    if (data.containsKey('product_id')) {
      context.handle(_productIdMeta,
          productId.isAcceptableOrUnknown(data['product_id']!, _productIdMeta));
    } else if (isInserting) {
      context.missing(_productIdMeta);
    }
    if (data.containsKey('product_name')) {
      context.handle(
          _productNameMeta,
          productName.isAcceptableOrUnknown(
              data['product_name']!, _productNameMeta));
    } else if (isInserting) {
      context.missing(_productNameMeta);
    }
    if (data.containsKey('quantity')) {
      context.handle(_quantityMeta,
          quantity.isAcceptableOrUnknown(data['quantity']!, _quantityMeta));
    } else if (isInserting) {
      context.missing(_quantityMeta);
    }
    if (data.containsKey('unit_price')) {
      context.handle(_unitPriceMeta,
          unitPrice.isAcceptableOrUnknown(data['unit_price']!, _unitPriceMeta));
    } else if (isInserting) {
      context.missing(_unitPriceMeta);
    }
    if (data.containsKey('pack')) {
      context.handle(
          _packMeta, pack.isAcceptableOrUnknown(data['pack']!, _packMeta));
    }
    if (data.containsKey('discount')) {
      context.handle(_discountMeta,
          discount.isAcceptableOrUnknown(data['discount']!, _discountMeta));
    }
    if (data.containsKey('tax_amount')) {
      context.handle(_taxAmountMeta,
          taxAmount.isAcceptableOrUnknown(data['tax_amount']!, _taxAmountMeta));
    }
    if (data.containsKey('vat_rate_pct')) {
      context.handle(
          _vatRatePctMeta,
          vatRatePct.isAcceptableOrUnknown(
              data['vat_rate_pct']!, _vatRatePctMeta));
    }
    if (data.containsKey('vat_amount')) {
      context.handle(_vatAmountMeta,
          vatAmount.isAcceptableOrUnknown(data['vat_amount']!, _vatAmountMeta));
    }
    if (data.containsKey('notes')) {
      context.handle(
          _notesMeta, notes.isAcceptableOrUnknown(data['notes']!, _notesMeta));
    }
    if (data.containsKey('warranty_months')) {
      context.handle(
          _warrantyMonthsMeta,
          warrantyMonths.isAcceptableOrUnknown(
              data['warranty_months']!, _warrantyMonthsMeta));
    }
    if (data.containsKey('serials')) {
      context.handle(_serialsMeta,
          serials.isAcceptableOrUnknown(data['serials']!, _serialsMeta));
    }
    return context;
  }

  @override
  Set<GeneratedColumn> get $primaryKey => {id};
  @override
  OrderItem map(Map<String, dynamic> data, {String? tablePrefix}) {
    final effectivePrefix = tablePrefix != null ? '$tablePrefix.' : '';
    return OrderItem(
      id: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}id'])!,
      orderId: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}order_id'])!,
      productId: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}product_id'])!,
      productName: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}product_name'])!,
      quantity: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}quantity'])!,
      unitPrice: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}unit_price'])!,
      pack: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}pack']),
      discount: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}discount']),
      taxAmount: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}tax_amount']),
      vatRatePct: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}vat_rate_pct'])!,
      vatAmount: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}vat_amount'])!,
      notes: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}notes']),
      warrantyMonths: attachedDatabase.typeMapping
          .read(DriftSqlType.int, data['${effectivePrefix}warranty_months']),
      serials: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}serials']),
    );
  }

  @override
  $OrderItemsTable createAlias(String alias) {
    return $OrderItemsTable(attachedDatabase, alias);
  }
}

class OrderItem extends DataClass implements Insertable<OrderItem> {
  final String id;
  final String orderId;
  final String productId;
  final String productName;
  final double quantity;
  final double unitPrice;
  final String? pack;
  final double? discount;
  final double? taxAmount;
  final double vatRatePct;
  final double vatAmount;
  final String? notes;
  final int? warrantyMonths;
  final String? serials;
  const OrderItem(
      {required this.id,
      required this.orderId,
      required this.productId,
      required this.productName,
      required this.quantity,
      required this.unitPrice,
      this.pack,
      this.discount,
      this.taxAmount,
      required this.vatRatePct,
      required this.vatAmount,
      this.notes,
      this.warrantyMonths,
      this.serials});
  @override
  Map<String, Expression> toColumns(bool nullToAbsent) {
    final map = <String, Expression>{};
    map['id'] = Variable<String>(id);
    map['order_id'] = Variable<String>(orderId);
    map['product_id'] = Variable<String>(productId);
    map['product_name'] = Variable<String>(productName);
    map['quantity'] = Variable<double>(quantity);
    map['unit_price'] = Variable<double>(unitPrice);
    if (!nullToAbsent || pack != null) {
      map['pack'] = Variable<String>(pack);
    }
    if (!nullToAbsent || discount != null) {
      map['discount'] = Variable<double>(discount);
    }
    if (!nullToAbsent || taxAmount != null) {
      map['tax_amount'] = Variable<double>(taxAmount);
    }
    map['vat_rate_pct'] = Variable<double>(vatRatePct);
    map['vat_amount'] = Variable<double>(vatAmount);
    if (!nullToAbsent || notes != null) {
      map['notes'] = Variable<String>(notes);
    }
    if (!nullToAbsent || warrantyMonths != null) {
      map['warranty_months'] = Variable<int>(warrantyMonths);
    }
    if (!nullToAbsent || serials != null) {
      map['serials'] = Variable<String>(serials);
    }
    return map;
  }

  OrderItemsCompanion toCompanion(bool nullToAbsent) {
    return OrderItemsCompanion(
      id: Value(id),
      orderId: Value(orderId),
      productId: Value(productId),
      productName: Value(productName),
      quantity: Value(quantity),
      unitPrice: Value(unitPrice),
      pack: pack == null && nullToAbsent ? const Value.absent() : Value(pack),
      discount: discount == null && nullToAbsent
          ? const Value.absent()
          : Value(discount),
      taxAmount: taxAmount == null && nullToAbsent
          ? const Value.absent()
          : Value(taxAmount),
      vatRatePct: Value(vatRatePct),
      vatAmount: Value(vatAmount),
      notes:
          notes == null && nullToAbsent ? const Value.absent() : Value(notes),
      warrantyMonths: warrantyMonths == null && nullToAbsent
          ? const Value.absent()
          : Value(warrantyMonths),
      serials: serials == null && nullToAbsent
          ? const Value.absent()
          : Value(serials),
    );
  }

  factory OrderItem.fromJson(Map<String, dynamic> json,
      {ValueSerializer? serializer}) {
    serializer ??= driftRuntimeOptions.defaultSerializer;
    return OrderItem(
      id: serializer.fromJson<String>(json['id']),
      orderId: serializer.fromJson<String>(json['orderId']),
      productId: serializer.fromJson<String>(json['productId']),
      productName: serializer.fromJson<String>(json['productName']),
      quantity: serializer.fromJson<double>(json['quantity']),
      unitPrice: serializer.fromJson<double>(json['unitPrice']),
      pack: serializer.fromJson<String?>(json['pack']),
      discount: serializer.fromJson<double?>(json['discount']),
      taxAmount: serializer.fromJson<double?>(json['taxAmount']),
      vatRatePct: serializer.fromJson<double>(json['vatRatePct']),
      vatAmount: serializer.fromJson<double>(json['vatAmount']),
      notes: serializer.fromJson<String?>(json['notes']),
      warrantyMonths: serializer.fromJson<int?>(json['warrantyMonths']),
      serials: serializer.fromJson<String?>(json['serials']),
    );
  }
  @override
  Map<String, dynamic> toJson({ValueSerializer? serializer}) {
    serializer ??= driftRuntimeOptions.defaultSerializer;
    return <String, dynamic>{
      'id': serializer.toJson<String>(id),
      'orderId': serializer.toJson<String>(orderId),
      'productId': serializer.toJson<String>(productId),
      'productName': serializer.toJson<String>(productName),
      'quantity': serializer.toJson<double>(quantity),
      'unitPrice': serializer.toJson<double>(unitPrice),
      'pack': serializer.toJson<String?>(pack),
      'discount': serializer.toJson<double?>(discount),
      'taxAmount': serializer.toJson<double?>(taxAmount),
      'vatRatePct': serializer.toJson<double>(vatRatePct),
      'vatAmount': serializer.toJson<double>(vatAmount),
      'notes': serializer.toJson<String?>(notes),
      'warrantyMonths': serializer.toJson<int?>(warrantyMonths),
      'serials': serializer.toJson<String?>(serials),
    };
  }

  OrderItem copyWith(
          {String? id,
          String? orderId,
          String? productId,
          String? productName,
          double? quantity,
          double? unitPrice,
          Value<String?> pack = const Value.absent(),
          Value<double?> discount = const Value.absent(),
          Value<double?> taxAmount = const Value.absent(),
          double? vatRatePct,
          double? vatAmount,
          Value<String?> notes = const Value.absent(),
          Value<int?> warrantyMonths = const Value.absent(),
          Value<String?> serials = const Value.absent()}) =>
      OrderItem(
        id: id ?? this.id,
        orderId: orderId ?? this.orderId,
        productId: productId ?? this.productId,
        productName: productName ?? this.productName,
        quantity: quantity ?? this.quantity,
        unitPrice: unitPrice ?? this.unitPrice,
        pack: pack.present ? pack.value : this.pack,
        discount: discount.present ? discount.value : this.discount,
        taxAmount: taxAmount.present ? taxAmount.value : this.taxAmount,
        vatRatePct: vatRatePct ?? this.vatRatePct,
        vatAmount: vatAmount ?? this.vatAmount,
        notes: notes.present ? notes.value : this.notes,
        warrantyMonths:
            warrantyMonths.present ? warrantyMonths.value : this.warrantyMonths,
        serials: serials.present ? serials.value : this.serials,
      );
  OrderItem copyWithCompanion(OrderItemsCompanion data) {
    return OrderItem(
      id: data.id.present ? data.id.value : this.id,
      orderId: data.orderId.present ? data.orderId.value : this.orderId,
      productId: data.productId.present ? data.productId.value : this.productId,
      productName:
          data.productName.present ? data.productName.value : this.productName,
      quantity: data.quantity.present ? data.quantity.value : this.quantity,
      unitPrice: data.unitPrice.present ? data.unitPrice.value : this.unitPrice,
      pack: data.pack.present ? data.pack.value : this.pack,
      discount: data.discount.present ? data.discount.value : this.discount,
      taxAmount: data.taxAmount.present ? data.taxAmount.value : this.taxAmount,
      vatRatePct:
          data.vatRatePct.present ? data.vatRatePct.value : this.vatRatePct,
      vatAmount: data.vatAmount.present ? data.vatAmount.value : this.vatAmount,
      notes: data.notes.present ? data.notes.value : this.notes,
      warrantyMonths: data.warrantyMonths.present
          ? data.warrantyMonths.value
          : this.warrantyMonths,
      serials: data.serials.present ? data.serials.value : this.serials,
    );
  }

  @override
  String toString() {
    return (StringBuffer('OrderItem(')
          ..write('id: $id, ')
          ..write('orderId: $orderId, ')
          ..write('productId: $productId, ')
          ..write('productName: $productName, ')
          ..write('quantity: $quantity, ')
          ..write('unitPrice: $unitPrice, ')
          ..write('pack: $pack, ')
          ..write('discount: $discount, ')
          ..write('taxAmount: $taxAmount, ')
          ..write('vatRatePct: $vatRatePct, ')
          ..write('vatAmount: $vatAmount, ')
          ..write('notes: $notes, ')
          ..write('warrantyMonths: $warrantyMonths, ')
          ..write('serials: $serials')
          ..write(')'))
        .toString();
  }

  @override
  int get hashCode => Object.hash(
      id,
      orderId,
      productId,
      productName,
      quantity,
      unitPrice,
      pack,
      discount,
      taxAmount,
      vatRatePct,
      vatAmount,
      notes,
      warrantyMonths,
      serials);
  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      (other is OrderItem &&
          other.id == this.id &&
          other.orderId == this.orderId &&
          other.productId == this.productId &&
          other.productName == this.productName &&
          other.quantity == this.quantity &&
          other.unitPrice == this.unitPrice &&
          other.pack == this.pack &&
          other.discount == this.discount &&
          other.taxAmount == this.taxAmount &&
          other.vatRatePct == this.vatRatePct &&
          other.vatAmount == this.vatAmount &&
          other.notes == this.notes &&
          other.warrantyMonths == this.warrantyMonths &&
          other.serials == this.serials);
}

class OrderItemsCompanion extends UpdateCompanion<OrderItem> {
  final Value<String> id;
  final Value<String> orderId;
  final Value<String> productId;
  final Value<String> productName;
  final Value<double> quantity;
  final Value<double> unitPrice;
  final Value<String?> pack;
  final Value<double?> discount;
  final Value<double?> taxAmount;
  final Value<double> vatRatePct;
  final Value<double> vatAmount;
  final Value<String?> notes;
  final Value<int?> warrantyMonths;
  final Value<String?> serials;
  final Value<int> rowid;
  const OrderItemsCompanion({
    this.id = const Value.absent(),
    this.orderId = const Value.absent(),
    this.productId = const Value.absent(),
    this.productName = const Value.absent(),
    this.quantity = const Value.absent(),
    this.unitPrice = const Value.absent(),
    this.pack = const Value.absent(),
    this.discount = const Value.absent(),
    this.taxAmount = const Value.absent(),
    this.vatRatePct = const Value.absent(),
    this.vatAmount = const Value.absent(),
    this.notes = const Value.absent(),
    this.warrantyMonths = const Value.absent(),
    this.serials = const Value.absent(),
    this.rowid = const Value.absent(),
  });
  OrderItemsCompanion.insert({
    required String id,
    required String orderId,
    required String productId,
    required String productName,
    required double quantity,
    required double unitPrice,
    this.pack = const Value.absent(),
    this.discount = const Value.absent(),
    this.taxAmount = const Value.absent(),
    this.vatRatePct = const Value.absent(),
    this.vatAmount = const Value.absent(),
    this.notes = const Value.absent(),
    this.warrantyMonths = const Value.absent(),
    this.serials = const Value.absent(),
    this.rowid = const Value.absent(),
  })  : id = Value(id),
        orderId = Value(orderId),
        productId = Value(productId),
        productName = Value(productName),
        quantity = Value(quantity),
        unitPrice = Value(unitPrice);
  static Insertable<OrderItem> custom({
    Expression<String>? id,
    Expression<String>? orderId,
    Expression<String>? productId,
    Expression<String>? productName,
    Expression<double>? quantity,
    Expression<double>? unitPrice,
    Expression<String>? pack,
    Expression<double>? discount,
    Expression<double>? taxAmount,
    Expression<double>? vatRatePct,
    Expression<double>? vatAmount,
    Expression<String>? notes,
    Expression<int>? warrantyMonths,
    Expression<String>? serials,
    Expression<int>? rowid,
  }) {
    return RawValuesInsertable({
      if (id != null) 'id': id,
      if (orderId != null) 'order_id': orderId,
      if (productId != null) 'product_id': productId,
      if (productName != null) 'product_name': productName,
      if (quantity != null) 'quantity': quantity,
      if (unitPrice != null) 'unit_price': unitPrice,
      if (pack != null) 'pack': pack,
      if (discount != null) 'discount': discount,
      if (taxAmount != null) 'tax_amount': taxAmount,
      if (vatRatePct != null) 'vat_rate_pct': vatRatePct,
      if (vatAmount != null) 'vat_amount': vatAmount,
      if (notes != null) 'notes': notes,
      if (warrantyMonths != null) 'warranty_months': warrantyMonths,
      if (serials != null) 'serials': serials,
      if (rowid != null) 'rowid': rowid,
    });
  }

  OrderItemsCompanion copyWith(
      {Value<String>? id,
      Value<String>? orderId,
      Value<String>? productId,
      Value<String>? productName,
      Value<double>? quantity,
      Value<double>? unitPrice,
      Value<String?>? pack,
      Value<double?>? discount,
      Value<double?>? taxAmount,
      Value<double>? vatRatePct,
      Value<double>? vatAmount,
      Value<String?>? notes,
      Value<int?>? warrantyMonths,
      Value<String?>? serials,
      Value<int>? rowid}) {
    return OrderItemsCompanion(
      id: id ?? this.id,
      orderId: orderId ?? this.orderId,
      productId: productId ?? this.productId,
      productName: productName ?? this.productName,
      quantity: quantity ?? this.quantity,
      unitPrice: unitPrice ?? this.unitPrice,
      pack: pack ?? this.pack,
      discount: discount ?? this.discount,
      taxAmount: taxAmount ?? this.taxAmount,
      vatRatePct: vatRatePct ?? this.vatRatePct,
      vatAmount: vatAmount ?? this.vatAmount,
      notes: notes ?? this.notes,
      warrantyMonths: warrantyMonths ?? this.warrantyMonths,
      serials: serials ?? this.serials,
      rowid: rowid ?? this.rowid,
    );
  }

  @override
  Map<String, Expression> toColumns(bool nullToAbsent) {
    final map = <String, Expression>{};
    if (id.present) {
      map['id'] = Variable<String>(id.value);
    }
    if (orderId.present) {
      map['order_id'] = Variable<String>(orderId.value);
    }
    if (productId.present) {
      map['product_id'] = Variable<String>(productId.value);
    }
    if (productName.present) {
      map['product_name'] = Variable<String>(productName.value);
    }
    if (quantity.present) {
      map['quantity'] = Variable<double>(quantity.value);
    }
    if (unitPrice.present) {
      map['unit_price'] = Variable<double>(unitPrice.value);
    }
    if (pack.present) {
      map['pack'] = Variable<String>(pack.value);
    }
    if (discount.present) {
      map['discount'] = Variable<double>(discount.value);
    }
    if (taxAmount.present) {
      map['tax_amount'] = Variable<double>(taxAmount.value);
    }
    if (vatRatePct.present) {
      map['vat_rate_pct'] = Variable<double>(vatRatePct.value);
    }
    if (vatAmount.present) {
      map['vat_amount'] = Variable<double>(vatAmount.value);
    }
    if (notes.present) {
      map['notes'] = Variable<String>(notes.value);
    }
    if (warrantyMonths.present) {
      map['warranty_months'] = Variable<int>(warrantyMonths.value);
    }
    if (serials.present) {
      map['serials'] = Variable<String>(serials.value);
    }
    if (rowid.present) {
      map['rowid'] = Variable<int>(rowid.value);
    }
    return map;
  }

  @override
  String toString() {
    return (StringBuffer('OrderItemsCompanion(')
          ..write('id: $id, ')
          ..write('orderId: $orderId, ')
          ..write('productId: $productId, ')
          ..write('productName: $productName, ')
          ..write('quantity: $quantity, ')
          ..write('unitPrice: $unitPrice, ')
          ..write('pack: $pack, ')
          ..write('discount: $discount, ')
          ..write('taxAmount: $taxAmount, ')
          ..write('vatRatePct: $vatRatePct, ')
          ..write('vatAmount: $vatAmount, ')
          ..write('notes: $notes, ')
          ..write('warrantyMonths: $warrantyMonths, ')
          ..write('serials: $serials, ')
          ..write('rowid: $rowid')
          ..write(')'))
        .toString();
  }
}

class $StockAdjustmentsTable extends StockAdjustments
    with TableInfo<$StockAdjustmentsTable, StockAdjustment> {
  @override
  final GeneratedDatabase attachedDatabase;
  final String? _alias;
  $StockAdjustmentsTable(this.attachedDatabase, [this._alias]);
  static const VerificationMeta _idMeta = const VerificationMeta('id');
  @override
  late final GeneratedColumn<String> id = GeneratedColumn<String>(
      'id', aliasedName, false,
      type: DriftSqlType.string, requiredDuringInsert: true);
  static const VerificationMeta _skuMeta = const VerificationMeta('sku');
  @override
  late final GeneratedColumn<String> sku = GeneratedColumn<String>(
      'sku', aliasedName, false,
      type: DriftSqlType.string, requiredDuringInsert: true);
  static const VerificationMeta _quantityMeta =
      const VerificationMeta('quantity');
  @override
  late final GeneratedColumn<double> quantity = GeneratedColumn<double>(
      'quantity', aliasedName, false,
      type: DriftSqlType.double, requiredDuringInsert: true);
  static const VerificationMeta _typeMeta = const VerificationMeta('type');
  @override
  late final GeneratedColumn<String> type = GeneratedColumn<String>(
      'type', aliasedName, false,
      type: DriftSqlType.string, requiredDuringInsert: true);
  static const VerificationMeta _reasonCodeMeta =
      const VerificationMeta('reasonCode');
  @override
  late final GeneratedColumn<String> reasonCode = GeneratedColumn<String>(
      'reason_code', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _notesMeta = const VerificationMeta('notes');
  @override
  late final GeneratedColumn<String> notes = GeneratedColumn<String>(
      'notes', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _isSyncedMeta =
      const VerificationMeta('isSynced');
  @override
  late final GeneratedColumn<bool> isSynced = GeneratedColumn<bool>(
      'is_synced', aliasedName, false,
      type: DriftSqlType.bool,
      requiredDuringInsert: false,
      defaultConstraints:
          GeneratedColumn.constraintIsAlways('CHECK ("is_synced" IN (0, 1))'),
      defaultValue: const Constant(false));
  static const VerificationMeta _createdAtMeta =
      const VerificationMeta('createdAt');
  @override
  late final GeneratedColumn<DateTime> createdAt = GeneratedColumn<DateTime>(
      'created_at', aliasedName, false,
      type: DriftSqlType.dateTime, requiredDuringInsert: true);
  @override
  List<GeneratedColumn> get $columns =>
      [id, sku, quantity, type, reasonCode, notes, isSynced, createdAt];
  @override
  String get aliasedName => _alias ?? actualTableName;
  @override
  String get actualTableName => $name;
  static const String $name = 'stock_adjustments';
  @override
  VerificationContext validateIntegrity(Insertable<StockAdjustment> instance,
      {bool isInserting = false}) {
    final context = VerificationContext();
    final data = instance.toColumns(true);
    if (data.containsKey('id')) {
      context.handle(_idMeta, id.isAcceptableOrUnknown(data['id']!, _idMeta));
    } else if (isInserting) {
      context.missing(_idMeta);
    }
    if (data.containsKey('sku')) {
      context.handle(
          _skuMeta, sku.isAcceptableOrUnknown(data['sku']!, _skuMeta));
    } else if (isInserting) {
      context.missing(_skuMeta);
    }
    if (data.containsKey('quantity')) {
      context.handle(_quantityMeta,
          quantity.isAcceptableOrUnknown(data['quantity']!, _quantityMeta));
    } else if (isInserting) {
      context.missing(_quantityMeta);
    }
    if (data.containsKey('type')) {
      context.handle(
          _typeMeta, type.isAcceptableOrUnknown(data['type']!, _typeMeta));
    } else if (isInserting) {
      context.missing(_typeMeta);
    }
    if (data.containsKey('reason_code')) {
      context.handle(
          _reasonCodeMeta,
          reasonCode.isAcceptableOrUnknown(
              data['reason_code']!, _reasonCodeMeta));
    }
    if (data.containsKey('notes')) {
      context.handle(
          _notesMeta, notes.isAcceptableOrUnknown(data['notes']!, _notesMeta));
    }
    if (data.containsKey('is_synced')) {
      context.handle(_isSyncedMeta,
          isSynced.isAcceptableOrUnknown(data['is_synced']!, _isSyncedMeta));
    }
    if (data.containsKey('created_at')) {
      context.handle(_createdAtMeta,
          createdAt.isAcceptableOrUnknown(data['created_at']!, _createdAtMeta));
    } else if (isInserting) {
      context.missing(_createdAtMeta);
    }
    return context;
  }

  @override
  Set<GeneratedColumn> get $primaryKey => {id};
  @override
  StockAdjustment map(Map<String, dynamic> data, {String? tablePrefix}) {
    final effectivePrefix = tablePrefix != null ? '$tablePrefix.' : '';
    return StockAdjustment(
      id: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}id'])!,
      sku: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}sku'])!,
      quantity: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}quantity'])!,
      type: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}type'])!,
      reasonCode: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}reason_code']),
      notes: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}notes']),
      isSynced: attachedDatabase.typeMapping
          .read(DriftSqlType.bool, data['${effectivePrefix}is_synced'])!,
      createdAt: attachedDatabase.typeMapping
          .read(DriftSqlType.dateTime, data['${effectivePrefix}created_at'])!,
    );
  }

  @override
  $StockAdjustmentsTable createAlias(String alias) {
    return $StockAdjustmentsTable(attachedDatabase, alias);
  }
}

class StockAdjustment extends DataClass implements Insertable<StockAdjustment> {
  final String id;
  final String sku;
  final double quantity;
  final String type;
  final String? reasonCode;
  final String? notes;
  final bool isSynced;
  final DateTime createdAt;
  const StockAdjustment(
      {required this.id,
      required this.sku,
      required this.quantity,
      required this.type,
      this.reasonCode,
      this.notes,
      required this.isSynced,
      required this.createdAt});
  @override
  Map<String, Expression> toColumns(bool nullToAbsent) {
    final map = <String, Expression>{};
    map['id'] = Variable<String>(id);
    map['sku'] = Variable<String>(sku);
    map['quantity'] = Variable<double>(quantity);
    map['type'] = Variable<String>(type);
    if (!nullToAbsent || reasonCode != null) {
      map['reason_code'] = Variable<String>(reasonCode);
    }
    if (!nullToAbsent || notes != null) {
      map['notes'] = Variable<String>(notes);
    }
    map['is_synced'] = Variable<bool>(isSynced);
    map['created_at'] = Variable<DateTime>(createdAt);
    return map;
  }

  StockAdjustmentsCompanion toCompanion(bool nullToAbsent) {
    return StockAdjustmentsCompanion(
      id: Value(id),
      sku: Value(sku),
      quantity: Value(quantity),
      type: Value(type),
      reasonCode: reasonCode == null && nullToAbsent
          ? const Value.absent()
          : Value(reasonCode),
      notes:
          notes == null && nullToAbsent ? const Value.absent() : Value(notes),
      isSynced: Value(isSynced),
      createdAt: Value(createdAt),
    );
  }

  factory StockAdjustment.fromJson(Map<String, dynamic> json,
      {ValueSerializer? serializer}) {
    serializer ??= driftRuntimeOptions.defaultSerializer;
    return StockAdjustment(
      id: serializer.fromJson<String>(json['id']),
      sku: serializer.fromJson<String>(json['sku']),
      quantity: serializer.fromJson<double>(json['quantity']),
      type: serializer.fromJson<String>(json['type']),
      reasonCode: serializer.fromJson<String?>(json['reasonCode']),
      notes: serializer.fromJson<String?>(json['notes']),
      isSynced: serializer.fromJson<bool>(json['isSynced']),
      createdAt: serializer.fromJson<DateTime>(json['createdAt']),
    );
  }
  @override
  Map<String, dynamic> toJson({ValueSerializer? serializer}) {
    serializer ??= driftRuntimeOptions.defaultSerializer;
    return <String, dynamic>{
      'id': serializer.toJson<String>(id),
      'sku': serializer.toJson<String>(sku),
      'quantity': serializer.toJson<double>(quantity),
      'type': serializer.toJson<String>(type),
      'reasonCode': serializer.toJson<String?>(reasonCode),
      'notes': serializer.toJson<String?>(notes),
      'isSynced': serializer.toJson<bool>(isSynced),
      'createdAt': serializer.toJson<DateTime>(createdAt),
    };
  }

  StockAdjustment copyWith(
          {String? id,
          String? sku,
          double? quantity,
          String? type,
          Value<String?> reasonCode = const Value.absent(),
          Value<String?> notes = const Value.absent(),
          bool? isSynced,
          DateTime? createdAt}) =>
      StockAdjustment(
        id: id ?? this.id,
        sku: sku ?? this.sku,
        quantity: quantity ?? this.quantity,
        type: type ?? this.type,
        reasonCode: reasonCode.present ? reasonCode.value : this.reasonCode,
        notes: notes.present ? notes.value : this.notes,
        isSynced: isSynced ?? this.isSynced,
        createdAt: createdAt ?? this.createdAt,
      );
  StockAdjustment copyWithCompanion(StockAdjustmentsCompanion data) {
    return StockAdjustment(
      id: data.id.present ? data.id.value : this.id,
      sku: data.sku.present ? data.sku.value : this.sku,
      quantity: data.quantity.present ? data.quantity.value : this.quantity,
      type: data.type.present ? data.type.value : this.type,
      reasonCode:
          data.reasonCode.present ? data.reasonCode.value : this.reasonCode,
      notes: data.notes.present ? data.notes.value : this.notes,
      isSynced: data.isSynced.present ? data.isSynced.value : this.isSynced,
      createdAt: data.createdAt.present ? data.createdAt.value : this.createdAt,
    );
  }

  @override
  String toString() {
    return (StringBuffer('StockAdjustment(')
          ..write('id: $id, ')
          ..write('sku: $sku, ')
          ..write('quantity: $quantity, ')
          ..write('type: $type, ')
          ..write('reasonCode: $reasonCode, ')
          ..write('notes: $notes, ')
          ..write('isSynced: $isSynced, ')
          ..write('createdAt: $createdAt')
          ..write(')'))
        .toString();
  }

  @override
  int get hashCode => Object.hash(
      id, sku, quantity, type, reasonCode, notes, isSynced, createdAt);
  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      (other is StockAdjustment &&
          other.id == this.id &&
          other.sku == this.sku &&
          other.quantity == this.quantity &&
          other.type == this.type &&
          other.reasonCode == this.reasonCode &&
          other.notes == this.notes &&
          other.isSynced == this.isSynced &&
          other.createdAt == this.createdAt);
}

class StockAdjustmentsCompanion extends UpdateCompanion<StockAdjustment> {
  final Value<String> id;
  final Value<String> sku;
  final Value<double> quantity;
  final Value<String> type;
  final Value<String?> reasonCode;
  final Value<String?> notes;
  final Value<bool> isSynced;
  final Value<DateTime> createdAt;
  final Value<int> rowid;
  const StockAdjustmentsCompanion({
    this.id = const Value.absent(),
    this.sku = const Value.absent(),
    this.quantity = const Value.absent(),
    this.type = const Value.absent(),
    this.reasonCode = const Value.absent(),
    this.notes = const Value.absent(),
    this.isSynced = const Value.absent(),
    this.createdAt = const Value.absent(),
    this.rowid = const Value.absent(),
  });
  StockAdjustmentsCompanion.insert({
    required String id,
    required String sku,
    required double quantity,
    required String type,
    this.reasonCode = const Value.absent(),
    this.notes = const Value.absent(),
    this.isSynced = const Value.absent(),
    required DateTime createdAt,
    this.rowid = const Value.absent(),
  })  : id = Value(id),
        sku = Value(sku),
        quantity = Value(quantity),
        type = Value(type),
        createdAt = Value(createdAt);
  static Insertable<StockAdjustment> custom({
    Expression<String>? id,
    Expression<String>? sku,
    Expression<double>? quantity,
    Expression<String>? type,
    Expression<String>? reasonCode,
    Expression<String>? notes,
    Expression<bool>? isSynced,
    Expression<DateTime>? createdAt,
    Expression<int>? rowid,
  }) {
    return RawValuesInsertable({
      if (id != null) 'id': id,
      if (sku != null) 'sku': sku,
      if (quantity != null) 'quantity': quantity,
      if (type != null) 'type': type,
      if (reasonCode != null) 'reason_code': reasonCode,
      if (notes != null) 'notes': notes,
      if (isSynced != null) 'is_synced': isSynced,
      if (createdAt != null) 'created_at': createdAt,
      if (rowid != null) 'rowid': rowid,
    });
  }

  StockAdjustmentsCompanion copyWith(
      {Value<String>? id,
      Value<String>? sku,
      Value<double>? quantity,
      Value<String>? type,
      Value<String?>? reasonCode,
      Value<String?>? notes,
      Value<bool>? isSynced,
      Value<DateTime>? createdAt,
      Value<int>? rowid}) {
    return StockAdjustmentsCompanion(
      id: id ?? this.id,
      sku: sku ?? this.sku,
      quantity: quantity ?? this.quantity,
      type: type ?? this.type,
      reasonCode: reasonCode ?? this.reasonCode,
      notes: notes ?? this.notes,
      isSynced: isSynced ?? this.isSynced,
      createdAt: createdAt ?? this.createdAt,
      rowid: rowid ?? this.rowid,
    );
  }

  @override
  Map<String, Expression> toColumns(bool nullToAbsent) {
    final map = <String, Expression>{};
    if (id.present) {
      map['id'] = Variable<String>(id.value);
    }
    if (sku.present) {
      map['sku'] = Variable<String>(sku.value);
    }
    if (quantity.present) {
      map['quantity'] = Variable<double>(quantity.value);
    }
    if (type.present) {
      map['type'] = Variable<String>(type.value);
    }
    if (reasonCode.present) {
      map['reason_code'] = Variable<String>(reasonCode.value);
    }
    if (notes.present) {
      map['notes'] = Variable<String>(notes.value);
    }
    if (isSynced.present) {
      map['is_synced'] = Variable<bool>(isSynced.value);
    }
    if (createdAt.present) {
      map['created_at'] = Variable<DateTime>(createdAt.value);
    }
    if (rowid.present) {
      map['rowid'] = Variable<int>(rowid.value);
    }
    return map;
  }

  @override
  String toString() {
    return (StringBuffer('StockAdjustmentsCompanion(')
          ..write('id: $id, ')
          ..write('sku: $sku, ')
          ..write('quantity: $quantity, ')
          ..write('type: $type, ')
          ..write('reasonCode: $reasonCode, ')
          ..write('notes: $notes, ')
          ..write('isSynced: $isSynced, ')
          ..write('createdAt: $createdAt, ')
          ..write('rowid: $rowid')
          ..write(')'))
        .toString();
  }
}

class $TillShiftsTable extends TillShifts
    with TableInfo<$TillShiftsTable, TillShift> {
  @override
  final GeneratedDatabase attachedDatabase;
  final String? _alias;
  $TillShiftsTable(this.attachedDatabase, [this._alias]);
  static const VerificationMeta _idMeta = const VerificationMeta('id');
  @override
  late final GeneratedColumn<String> id = GeneratedColumn<String>(
      'id', aliasedName, false,
      type: DriftSqlType.string, requiredDuringInsert: true);
  static const VerificationMeta _staffIdMeta =
      const VerificationMeta('staffId');
  @override
  late final GeneratedColumn<String> staffId = GeneratedColumn<String>(
      'staff_id', aliasedName, false,
      type: DriftSqlType.string, requiredDuringInsert: true);
  static const VerificationMeta _openedAtMeta =
      const VerificationMeta('openedAt');
  @override
  late final GeneratedColumn<DateTime> openedAt = GeneratedColumn<DateTime>(
      'opened_at', aliasedName, false,
      type: DriftSqlType.dateTime, requiredDuringInsert: true);
  static const VerificationMeta _openingCashMeta =
      const VerificationMeta('openingCash');
  @override
  late final GeneratedColumn<double> openingCash = GeneratedColumn<double>(
      'opening_cash', aliasedName, false,
      type: DriftSqlType.double, requiredDuringInsert: true);
  static const VerificationMeta _closedAtMeta =
      const VerificationMeta('closedAt');
  @override
  late final GeneratedColumn<DateTime> closedAt = GeneratedColumn<DateTime>(
      'closed_at', aliasedName, true,
      type: DriftSqlType.dateTime, requiredDuringInsert: false);
  static const VerificationMeta _countedCashMeta =
      const VerificationMeta('countedCash');
  @override
  late final GeneratedColumn<double> countedCash = GeneratedColumn<double>(
      'counted_cash', aliasedName, true,
      type: DriftSqlType.double, requiredDuringInsert: false);
  static const VerificationMeta _noteMeta = const VerificationMeta('note');
  @override
  late final GeneratedColumn<String> note = GeneratedColumn<String>(
      'note', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _expectedCashMeta =
      const VerificationMeta('expectedCash');
  @override
  late final GeneratedColumn<double> expectedCash = GeneratedColumn<double>(
      'expected_cash', aliasedName, true,
      type: DriftSqlType.double, requiredDuringInsert: false);
  static const VerificationMeta _differenceMeta =
      const VerificationMeta('difference');
  @override
  late final GeneratedColumn<double> difference = GeneratedColumn<double>(
      'difference', aliasedName, true,
      type: DriftSqlType.double, requiredDuringInsert: false);
  static const VerificationMeta _openSyncedMeta =
      const VerificationMeta('openSynced');
  @override
  late final GeneratedColumn<bool> openSynced = GeneratedColumn<bool>(
      'open_synced', aliasedName, false,
      type: DriftSqlType.bool,
      requiredDuringInsert: false,
      defaultConstraints:
          GeneratedColumn.constraintIsAlways('CHECK ("open_synced" IN (0, 1))'),
      defaultValue: const Constant(false));
  static const VerificationMeta _closeSyncedMeta =
      const VerificationMeta('closeSynced');
  @override
  late final GeneratedColumn<bool> closeSynced = GeneratedColumn<bool>(
      'close_synced', aliasedName, false,
      type: DriftSqlType.bool,
      requiredDuringInsert: false,
      defaultConstraints: GeneratedColumn.constraintIsAlways(
          'CHECK ("close_synced" IN (0, 1))'),
      defaultValue: const Constant(false));
  @override
  List<GeneratedColumn> get $columns => [
        id,
        staffId,
        openedAt,
        openingCash,
        closedAt,
        countedCash,
        note,
        expectedCash,
        difference,
        openSynced,
        closeSynced
      ];
  @override
  String get aliasedName => _alias ?? actualTableName;
  @override
  String get actualTableName => $name;
  static const String $name = 'till_shifts';
  @override
  VerificationContext validateIntegrity(Insertable<TillShift> instance,
      {bool isInserting = false}) {
    final context = VerificationContext();
    final data = instance.toColumns(true);
    if (data.containsKey('id')) {
      context.handle(_idMeta, id.isAcceptableOrUnknown(data['id']!, _idMeta));
    } else if (isInserting) {
      context.missing(_idMeta);
    }
    if (data.containsKey('staff_id')) {
      context.handle(_staffIdMeta,
          staffId.isAcceptableOrUnknown(data['staff_id']!, _staffIdMeta));
    } else if (isInserting) {
      context.missing(_staffIdMeta);
    }
    if (data.containsKey('opened_at')) {
      context.handle(_openedAtMeta,
          openedAt.isAcceptableOrUnknown(data['opened_at']!, _openedAtMeta));
    } else if (isInserting) {
      context.missing(_openedAtMeta);
    }
    if (data.containsKey('opening_cash')) {
      context.handle(
          _openingCashMeta,
          openingCash.isAcceptableOrUnknown(
              data['opening_cash']!, _openingCashMeta));
    } else if (isInserting) {
      context.missing(_openingCashMeta);
    }
    if (data.containsKey('closed_at')) {
      context.handle(_closedAtMeta,
          closedAt.isAcceptableOrUnknown(data['closed_at']!, _closedAtMeta));
    }
    if (data.containsKey('counted_cash')) {
      context.handle(
          _countedCashMeta,
          countedCash.isAcceptableOrUnknown(
              data['counted_cash']!, _countedCashMeta));
    }
    if (data.containsKey('note')) {
      context.handle(
          _noteMeta, note.isAcceptableOrUnknown(data['note']!, _noteMeta));
    }
    if (data.containsKey('expected_cash')) {
      context.handle(
          _expectedCashMeta,
          expectedCash.isAcceptableOrUnknown(
              data['expected_cash']!, _expectedCashMeta));
    }
    if (data.containsKey('difference')) {
      context.handle(
          _differenceMeta,
          difference.isAcceptableOrUnknown(
              data['difference']!, _differenceMeta));
    }
    if (data.containsKey('open_synced')) {
      context.handle(
          _openSyncedMeta,
          openSynced.isAcceptableOrUnknown(
              data['open_synced']!, _openSyncedMeta));
    }
    if (data.containsKey('close_synced')) {
      context.handle(
          _closeSyncedMeta,
          closeSynced.isAcceptableOrUnknown(
              data['close_synced']!, _closeSyncedMeta));
    }
    return context;
  }

  @override
  Set<GeneratedColumn> get $primaryKey => {id};
  @override
  TillShift map(Map<String, dynamic> data, {String? tablePrefix}) {
    final effectivePrefix = tablePrefix != null ? '$tablePrefix.' : '';
    return TillShift(
      id: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}id'])!,
      staffId: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}staff_id'])!,
      openedAt: attachedDatabase.typeMapping
          .read(DriftSqlType.dateTime, data['${effectivePrefix}opened_at'])!,
      openingCash: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}opening_cash'])!,
      closedAt: attachedDatabase.typeMapping
          .read(DriftSqlType.dateTime, data['${effectivePrefix}closed_at']),
      countedCash: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}counted_cash']),
      note: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}note']),
      expectedCash: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}expected_cash']),
      difference: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}difference']),
      openSynced: attachedDatabase.typeMapping
          .read(DriftSqlType.bool, data['${effectivePrefix}open_synced'])!,
      closeSynced: attachedDatabase.typeMapping
          .read(DriftSqlType.bool, data['${effectivePrefix}close_synced'])!,
    );
  }

  @override
  $TillShiftsTable createAlias(String alias) {
    return $TillShiftsTable(attachedDatabase, alias);
  }
}

class TillShift extends DataClass implements Insertable<TillShift> {
  final String id;
  final String staffId;
  final DateTime openedAt;
  final double openingCash;
  final DateTime? closedAt;
  final double? countedCash;
  final String? note;
  final double? expectedCash;
  final double? difference;
  final bool openSynced;
  final bool closeSynced;
  const TillShift(
      {required this.id,
      required this.staffId,
      required this.openedAt,
      required this.openingCash,
      this.closedAt,
      this.countedCash,
      this.note,
      this.expectedCash,
      this.difference,
      required this.openSynced,
      required this.closeSynced});
  @override
  Map<String, Expression> toColumns(bool nullToAbsent) {
    final map = <String, Expression>{};
    map['id'] = Variable<String>(id);
    map['staff_id'] = Variable<String>(staffId);
    map['opened_at'] = Variable<DateTime>(openedAt);
    map['opening_cash'] = Variable<double>(openingCash);
    if (!nullToAbsent || closedAt != null) {
      map['closed_at'] = Variable<DateTime>(closedAt);
    }
    if (!nullToAbsent || countedCash != null) {
      map['counted_cash'] = Variable<double>(countedCash);
    }
    if (!nullToAbsent || note != null) {
      map['note'] = Variable<String>(note);
    }
    if (!nullToAbsent || expectedCash != null) {
      map['expected_cash'] = Variable<double>(expectedCash);
    }
    if (!nullToAbsent || difference != null) {
      map['difference'] = Variable<double>(difference);
    }
    map['open_synced'] = Variable<bool>(openSynced);
    map['close_synced'] = Variable<bool>(closeSynced);
    return map;
  }

  TillShiftsCompanion toCompanion(bool nullToAbsent) {
    return TillShiftsCompanion(
      id: Value(id),
      staffId: Value(staffId),
      openedAt: Value(openedAt),
      openingCash: Value(openingCash),
      closedAt: closedAt == null && nullToAbsent
          ? const Value.absent()
          : Value(closedAt),
      countedCash: countedCash == null && nullToAbsent
          ? const Value.absent()
          : Value(countedCash),
      note: note == null && nullToAbsent ? const Value.absent() : Value(note),
      expectedCash: expectedCash == null && nullToAbsent
          ? const Value.absent()
          : Value(expectedCash),
      difference: difference == null && nullToAbsent
          ? const Value.absent()
          : Value(difference),
      openSynced: Value(openSynced),
      closeSynced: Value(closeSynced),
    );
  }

  factory TillShift.fromJson(Map<String, dynamic> json,
      {ValueSerializer? serializer}) {
    serializer ??= driftRuntimeOptions.defaultSerializer;
    return TillShift(
      id: serializer.fromJson<String>(json['id']),
      staffId: serializer.fromJson<String>(json['staffId']),
      openedAt: serializer.fromJson<DateTime>(json['openedAt']),
      openingCash: serializer.fromJson<double>(json['openingCash']),
      closedAt: serializer.fromJson<DateTime?>(json['closedAt']),
      countedCash: serializer.fromJson<double?>(json['countedCash']),
      note: serializer.fromJson<String?>(json['note']),
      expectedCash: serializer.fromJson<double?>(json['expectedCash']),
      difference: serializer.fromJson<double?>(json['difference']),
      openSynced: serializer.fromJson<bool>(json['openSynced']),
      closeSynced: serializer.fromJson<bool>(json['closeSynced']),
    );
  }
  @override
  Map<String, dynamic> toJson({ValueSerializer? serializer}) {
    serializer ??= driftRuntimeOptions.defaultSerializer;
    return <String, dynamic>{
      'id': serializer.toJson<String>(id),
      'staffId': serializer.toJson<String>(staffId),
      'openedAt': serializer.toJson<DateTime>(openedAt),
      'openingCash': serializer.toJson<double>(openingCash),
      'closedAt': serializer.toJson<DateTime?>(closedAt),
      'countedCash': serializer.toJson<double?>(countedCash),
      'note': serializer.toJson<String?>(note),
      'expectedCash': serializer.toJson<double?>(expectedCash),
      'difference': serializer.toJson<double?>(difference),
      'openSynced': serializer.toJson<bool>(openSynced),
      'closeSynced': serializer.toJson<bool>(closeSynced),
    };
  }

  TillShift copyWith(
          {String? id,
          String? staffId,
          DateTime? openedAt,
          double? openingCash,
          Value<DateTime?> closedAt = const Value.absent(),
          Value<double?> countedCash = const Value.absent(),
          Value<String?> note = const Value.absent(),
          Value<double?> expectedCash = const Value.absent(),
          Value<double?> difference = const Value.absent(),
          bool? openSynced,
          bool? closeSynced}) =>
      TillShift(
        id: id ?? this.id,
        staffId: staffId ?? this.staffId,
        openedAt: openedAt ?? this.openedAt,
        openingCash: openingCash ?? this.openingCash,
        closedAt: closedAt.present ? closedAt.value : this.closedAt,
        countedCash: countedCash.present ? countedCash.value : this.countedCash,
        note: note.present ? note.value : this.note,
        expectedCash:
            expectedCash.present ? expectedCash.value : this.expectedCash,
        difference: difference.present ? difference.value : this.difference,
        openSynced: openSynced ?? this.openSynced,
        closeSynced: closeSynced ?? this.closeSynced,
      );
  TillShift copyWithCompanion(TillShiftsCompanion data) {
    return TillShift(
      id: data.id.present ? data.id.value : this.id,
      staffId: data.staffId.present ? data.staffId.value : this.staffId,
      openedAt: data.openedAt.present ? data.openedAt.value : this.openedAt,
      openingCash:
          data.openingCash.present ? data.openingCash.value : this.openingCash,
      closedAt: data.closedAt.present ? data.closedAt.value : this.closedAt,
      countedCash:
          data.countedCash.present ? data.countedCash.value : this.countedCash,
      note: data.note.present ? data.note.value : this.note,
      expectedCash: data.expectedCash.present
          ? data.expectedCash.value
          : this.expectedCash,
      difference:
          data.difference.present ? data.difference.value : this.difference,
      openSynced:
          data.openSynced.present ? data.openSynced.value : this.openSynced,
      closeSynced:
          data.closeSynced.present ? data.closeSynced.value : this.closeSynced,
    );
  }

  @override
  String toString() {
    return (StringBuffer('TillShift(')
          ..write('id: $id, ')
          ..write('staffId: $staffId, ')
          ..write('openedAt: $openedAt, ')
          ..write('openingCash: $openingCash, ')
          ..write('closedAt: $closedAt, ')
          ..write('countedCash: $countedCash, ')
          ..write('note: $note, ')
          ..write('expectedCash: $expectedCash, ')
          ..write('difference: $difference, ')
          ..write('openSynced: $openSynced, ')
          ..write('closeSynced: $closeSynced')
          ..write(')'))
        .toString();
  }

  @override
  int get hashCode => Object.hash(id, staffId, openedAt, openingCash, closedAt,
      countedCash, note, expectedCash, difference, openSynced, closeSynced);
  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      (other is TillShift &&
          other.id == this.id &&
          other.staffId == this.staffId &&
          other.openedAt == this.openedAt &&
          other.openingCash == this.openingCash &&
          other.closedAt == this.closedAt &&
          other.countedCash == this.countedCash &&
          other.note == this.note &&
          other.expectedCash == this.expectedCash &&
          other.difference == this.difference &&
          other.openSynced == this.openSynced &&
          other.closeSynced == this.closeSynced);
}

class TillShiftsCompanion extends UpdateCompanion<TillShift> {
  final Value<String> id;
  final Value<String> staffId;
  final Value<DateTime> openedAt;
  final Value<double> openingCash;
  final Value<DateTime?> closedAt;
  final Value<double?> countedCash;
  final Value<String?> note;
  final Value<double?> expectedCash;
  final Value<double?> difference;
  final Value<bool> openSynced;
  final Value<bool> closeSynced;
  final Value<int> rowid;
  const TillShiftsCompanion({
    this.id = const Value.absent(),
    this.staffId = const Value.absent(),
    this.openedAt = const Value.absent(),
    this.openingCash = const Value.absent(),
    this.closedAt = const Value.absent(),
    this.countedCash = const Value.absent(),
    this.note = const Value.absent(),
    this.expectedCash = const Value.absent(),
    this.difference = const Value.absent(),
    this.openSynced = const Value.absent(),
    this.closeSynced = const Value.absent(),
    this.rowid = const Value.absent(),
  });
  TillShiftsCompanion.insert({
    required String id,
    required String staffId,
    required DateTime openedAt,
    required double openingCash,
    this.closedAt = const Value.absent(),
    this.countedCash = const Value.absent(),
    this.note = const Value.absent(),
    this.expectedCash = const Value.absent(),
    this.difference = const Value.absent(),
    this.openSynced = const Value.absent(),
    this.closeSynced = const Value.absent(),
    this.rowid = const Value.absent(),
  })  : id = Value(id),
        staffId = Value(staffId),
        openedAt = Value(openedAt),
        openingCash = Value(openingCash);
  static Insertable<TillShift> custom({
    Expression<String>? id,
    Expression<String>? staffId,
    Expression<DateTime>? openedAt,
    Expression<double>? openingCash,
    Expression<DateTime>? closedAt,
    Expression<double>? countedCash,
    Expression<String>? note,
    Expression<double>? expectedCash,
    Expression<double>? difference,
    Expression<bool>? openSynced,
    Expression<bool>? closeSynced,
    Expression<int>? rowid,
  }) {
    return RawValuesInsertable({
      if (id != null) 'id': id,
      if (staffId != null) 'staff_id': staffId,
      if (openedAt != null) 'opened_at': openedAt,
      if (openingCash != null) 'opening_cash': openingCash,
      if (closedAt != null) 'closed_at': closedAt,
      if (countedCash != null) 'counted_cash': countedCash,
      if (note != null) 'note': note,
      if (expectedCash != null) 'expected_cash': expectedCash,
      if (difference != null) 'difference': difference,
      if (openSynced != null) 'open_synced': openSynced,
      if (closeSynced != null) 'close_synced': closeSynced,
      if (rowid != null) 'rowid': rowid,
    });
  }

  TillShiftsCompanion copyWith(
      {Value<String>? id,
      Value<String>? staffId,
      Value<DateTime>? openedAt,
      Value<double>? openingCash,
      Value<DateTime?>? closedAt,
      Value<double?>? countedCash,
      Value<String?>? note,
      Value<double?>? expectedCash,
      Value<double?>? difference,
      Value<bool>? openSynced,
      Value<bool>? closeSynced,
      Value<int>? rowid}) {
    return TillShiftsCompanion(
      id: id ?? this.id,
      staffId: staffId ?? this.staffId,
      openedAt: openedAt ?? this.openedAt,
      openingCash: openingCash ?? this.openingCash,
      closedAt: closedAt ?? this.closedAt,
      countedCash: countedCash ?? this.countedCash,
      note: note ?? this.note,
      expectedCash: expectedCash ?? this.expectedCash,
      difference: difference ?? this.difference,
      openSynced: openSynced ?? this.openSynced,
      closeSynced: closeSynced ?? this.closeSynced,
      rowid: rowid ?? this.rowid,
    );
  }

  @override
  Map<String, Expression> toColumns(bool nullToAbsent) {
    final map = <String, Expression>{};
    if (id.present) {
      map['id'] = Variable<String>(id.value);
    }
    if (staffId.present) {
      map['staff_id'] = Variable<String>(staffId.value);
    }
    if (openedAt.present) {
      map['opened_at'] = Variable<DateTime>(openedAt.value);
    }
    if (openingCash.present) {
      map['opening_cash'] = Variable<double>(openingCash.value);
    }
    if (closedAt.present) {
      map['closed_at'] = Variable<DateTime>(closedAt.value);
    }
    if (countedCash.present) {
      map['counted_cash'] = Variable<double>(countedCash.value);
    }
    if (note.present) {
      map['note'] = Variable<String>(note.value);
    }
    if (expectedCash.present) {
      map['expected_cash'] = Variable<double>(expectedCash.value);
    }
    if (difference.present) {
      map['difference'] = Variable<double>(difference.value);
    }
    if (openSynced.present) {
      map['open_synced'] = Variable<bool>(openSynced.value);
    }
    if (closeSynced.present) {
      map['close_synced'] = Variable<bool>(closeSynced.value);
    }
    if (rowid.present) {
      map['rowid'] = Variable<int>(rowid.value);
    }
    return map;
  }

  @override
  String toString() {
    return (StringBuffer('TillShiftsCompanion(')
          ..write('id: $id, ')
          ..write('staffId: $staffId, ')
          ..write('openedAt: $openedAt, ')
          ..write('openingCash: $openingCash, ')
          ..write('closedAt: $closedAt, ')
          ..write('countedCash: $countedCash, ')
          ..write('note: $note, ')
          ..write('expectedCash: $expectedCash, ')
          ..write('difference: $difference, ')
          ..write('openSynced: $openSynced, ')
          ..write('closeSynced: $closeSynced, ')
          ..write('rowid: $rowid')
          ..write(')'))
        .toString();
  }
}

class $TillCustomersTable extends TillCustomers
    with TableInfo<$TillCustomersTable, TillCustomerRow> {
  @override
  final GeneratedDatabase attachedDatabase;
  final String? _alias;
  $TillCustomersTable(this.attachedDatabase, [this._alias]);
  static const VerificationMeta _idMeta = const VerificationMeta('id');
  @override
  late final GeneratedColumn<String> id = GeneratedColumn<String>(
      'id', aliasedName, false,
      type: DriftSqlType.string, requiredDuringInsert: true);
  static const VerificationMeta _codeMeta = const VerificationMeta('code');
  @override
  late final GeneratedColumn<String> code = GeneratedColumn<String>(
      'code', aliasedName, false,
      type: DriftSqlType.string, requiredDuringInsert: true);
  static const VerificationMeta _nameEnMeta = const VerificationMeta('nameEn');
  @override
  late final GeneratedColumn<String> nameEn = GeneratedColumn<String>(
      'name_en', aliasedName, false,
      type: DriftSqlType.string, requiredDuringInsert: true);
  static const VerificationMeta _nameBnMeta = const VerificationMeta('nameBn');
  @override
  late final GeneratedColumn<String> nameBn = GeneratedColumn<String>(
      'name_bn', aliasedName, false,
      type: DriftSqlType.string, requiredDuringInsert: true);
  static const VerificationMeta _phoneMeta = const VerificationMeta('phone');
  @override
  late final GeneratedColumn<String> phone = GeneratedColumn<String>(
      'phone', aliasedName, false,
      type: DriftSqlType.string, requiredDuringInsert: true);
  static const VerificationMeta _dueMeta = const VerificationMeta('due');
  @override
  late final GeneratedColumn<double> due = GeneratedColumn<double>(
      'due', aliasedName, false,
      type: DriftSqlType.double, requiredDuringInsert: true);
  @override
  List<GeneratedColumn> get $columns => [id, code, nameEn, nameBn, phone, due];
  @override
  String get aliasedName => _alias ?? actualTableName;
  @override
  String get actualTableName => $name;
  static const String $name = 'till_customers';
  @override
  VerificationContext validateIntegrity(Insertable<TillCustomerRow> instance,
      {bool isInserting = false}) {
    final context = VerificationContext();
    final data = instance.toColumns(true);
    if (data.containsKey('id')) {
      context.handle(_idMeta, id.isAcceptableOrUnknown(data['id']!, _idMeta));
    } else if (isInserting) {
      context.missing(_idMeta);
    }
    if (data.containsKey('code')) {
      context.handle(
          _codeMeta, code.isAcceptableOrUnknown(data['code']!, _codeMeta));
    } else if (isInserting) {
      context.missing(_codeMeta);
    }
    if (data.containsKey('name_en')) {
      context.handle(_nameEnMeta,
          nameEn.isAcceptableOrUnknown(data['name_en']!, _nameEnMeta));
    } else if (isInserting) {
      context.missing(_nameEnMeta);
    }
    if (data.containsKey('name_bn')) {
      context.handle(_nameBnMeta,
          nameBn.isAcceptableOrUnknown(data['name_bn']!, _nameBnMeta));
    } else if (isInserting) {
      context.missing(_nameBnMeta);
    }
    if (data.containsKey('phone')) {
      context.handle(
          _phoneMeta, phone.isAcceptableOrUnknown(data['phone']!, _phoneMeta));
    } else if (isInserting) {
      context.missing(_phoneMeta);
    }
    if (data.containsKey('due')) {
      context.handle(
          _dueMeta, due.isAcceptableOrUnknown(data['due']!, _dueMeta));
    } else if (isInserting) {
      context.missing(_dueMeta);
    }
    return context;
  }

  @override
  Set<GeneratedColumn> get $primaryKey => {id};
  @override
  TillCustomerRow map(Map<String, dynamic> data, {String? tablePrefix}) {
    final effectivePrefix = tablePrefix != null ? '$tablePrefix.' : '';
    return TillCustomerRow(
      id: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}id'])!,
      code: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}code'])!,
      nameEn: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}name_en'])!,
      nameBn: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}name_bn'])!,
      phone: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}phone'])!,
      due: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}due'])!,
    );
  }

  @override
  $TillCustomersTable createAlias(String alias) {
    return $TillCustomersTable(attachedDatabase, alias);
  }
}

class TillCustomerRow extends DataClass implements Insertable<TillCustomerRow> {
  final String id;
  final String code;
  final String nameEn;
  final String nameBn;
  final String phone;
  final double due;
  const TillCustomerRow(
      {required this.id,
      required this.code,
      required this.nameEn,
      required this.nameBn,
      required this.phone,
      required this.due});
  @override
  Map<String, Expression> toColumns(bool nullToAbsent) {
    final map = <String, Expression>{};
    map['id'] = Variable<String>(id);
    map['code'] = Variable<String>(code);
    map['name_en'] = Variable<String>(nameEn);
    map['name_bn'] = Variable<String>(nameBn);
    map['phone'] = Variable<String>(phone);
    map['due'] = Variable<double>(due);
    return map;
  }

  TillCustomersCompanion toCompanion(bool nullToAbsent) {
    return TillCustomersCompanion(
      id: Value(id),
      code: Value(code),
      nameEn: Value(nameEn),
      nameBn: Value(nameBn),
      phone: Value(phone),
      due: Value(due),
    );
  }

  factory TillCustomerRow.fromJson(Map<String, dynamic> json,
      {ValueSerializer? serializer}) {
    serializer ??= driftRuntimeOptions.defaultSerializer;
    return TillCustomerRow(
      id: serializer.fromJson<String>(json['id']),
      code: serializer.fromJson<String>(json['code']),
      nameEn: serializer.fromJson<String>(json['nameEn']),
      nameBn: serializer.fromJson<String>(json['nameBn']),
      phone: serializer.fromJson<String>(json['phone']),
      due: serializer.fromJson<double>(json['due']),
    );
  }
  @override
  Map<String, dynamic> toJson({ValueSerializer? serializer}) {
    serializer ??= driftRuntimeOptions.defaultSerializer;
    return <String, dynamic>{
      'id': serializer.toJson<String>(id),
      'code': serializer.toJson<String>(code),
      'nameEn': serializer.toJson<String>(nameEn),
      'nameBn': serializer.toJson<String>(nameBn),
      'phone': serializer.toJson<String>(phone),
      'due': serializer.toJson<double>(due),
    };
  }

  TillCustomerRow copyWith(
          {String? id,
          String? code,
          String? nameEn,
          String? nameBn,
          String? phone,
          double? due}) =>
      TillCustomerRow(
        id: id ?? this.id,
        code: code ?? this.code,
        nameEn: nameEn ?? this.nameEn,
        nameBn: nameBn ?? this.nameBn,
        phone: phone ?? this.phone,
        due: due ?? this.due,
      );
  TillCustomerRow copyWithCompanion(TillCustomersCompanion data) {
    return TillCustomerRow(
      id: data.id.present ? data.id.value : this.id,
      code: data.code.present ? data.code.value : this.code,
      nameEn: data.nameEn.present ? data.nameEn.value : this.nameEn,
      nameBn: data.nameBn.present ? data.nameBn.value : this.nameBn,
      phone: data.phone.present ? data.phone.value : this.phone,
      due: data.due.present ? data.due.value : this.due,
    );
  }

  @override
  String toString() {
    return (StringBuffer('TillCustomerRow(')
          ..write('id: $id, ')
          ..write('code: $code, ')
          ..write('nameEn: $nameEn, ')
          ..write('nameBn: $nameBn, ')
          ..write('phone: $phone, ')
          ..write('due: $due')
          ..write(')'))
        .toString();
  }

  @override
  int get hashCode => Object.hash(id, code, nameEn, nameBn, phone, due);
  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      (other is TillCustomerRow &&
          other.id == this.id &&
          other.code == this.code &&
          other.nameEn == this.nameEn &&
          other.nameBn == this.nameBn &&
          other.phone == this.phone &&
          other.due == this.due);
}

class TillCustomersCompanion extends UpdateCompanion<TillCustomerRow> {
  final Value<String> id;
  final Value<String> code;
  final Value<String> nameEn;
  final Value<String> nameBn;
  final Value<String> phone;
  final Value<double> due;
  final Value<int> rowid;
  const TillCustomersCompanion({
    this.id = const Value.absent(),
    this.code = const Value.absent(),
    this.nameEn = const Value.absent(),
    this.nameBn = const Value.absent(),
    this.phone = const Value.absent(),
    this.due = const Value.absent(),
    this.rowid = const Value.absent(),
  });
  TillCustomersCompanion.insert({
    required String id,
    required String code,
    required String nameEn,
    required String nameBn,
    required String phone,
    required double due,
    this.rowid = const Value.absent(),
  })  : id = Value(id),
        code = Value(code),
        nameEn = Value(nameEn),
        nameBn = Value(nameBn),
        phone = Value(phone),
        due = Value(due);
  static Insertable<TillCustomerRow> custom({
    Expression<String>? id,
    Expression<String>? code,
    Expression<String>? nameEn,
    Expression<String>? nameBn,
    Expression<String>? phone,
    Expression<double>? due,
    Expression<int>? rowid,
  }) {
    return RawValuesInsertable({
      if (id != null) 'id': id,
      if (code != null) 'code': code,
      if (nameEn != null) 'name_en': nameEn,
      if (nameBn != null) 'name_bn': nameBn,
      if (phone != null) 'phone': phone,
      if (due != null) 'due': due,
      if (rowid != null) 'rowid': rowid,
    });
  }

  TillCustomersCompanion copyWith(
      {Value<String>? id,
      Value<String>? code,
      Value<String>? nameEn,
      Value<String>? nameBn,
      Value<String>? phone,
      Value<double>? due,
      Value<int>? rowid}) {
    return TillCustomersCompanion(
      id: id ?? this.id,
      code: code ?? this.code,
      nameEn: nameEn ?? this.nameEn,
      nameBn: nameBn ?? this.nameBn,
      phone: phone ?? this.phone,
      due: due ?? this.due,
      rowid: rowid ?? this.rowid,
    );
  }

  @override
  Map<String, Expression> toColumns(bool nullToAbsent) {
    final map = <String, Expression>{};
    if (id.present) {
      map['id'] = Variable<String>(id.value);
    }
    if (code.present) {
      map['code'] = Variable<String>(code.value);
    }
    if (nameEn.present) {
      map['name_en'] = Variable<String>(nameEn.value);
    }
    if (nameBn.present) {
      map['name_bn'] = Variable<String>(nameBn.value);
    }
    if (phone.present) {
      map['phone'] = Variable<String>(phone.value);
    }
    if (due.present) {
      map['due'] = Variable<double>(due.value);
    }
    if (rowid.present) {
      map['rowid'] = Variable<int>(rowid.value);
    }
    return map;
  }

  @override
  String toString() {
    return (StringBuffer('TillCustomersCompanion(')
          ..write('id: $id, ')
          ..write('code: $code, ')
          ..write('nameEn: $nameEn, ')
          ..write('nameBn: $nameBn, ')
          ..write('phone: $phone, ')
          ..write('due: $due, ')
          ..write('rowid: $rowid')
          ..write(')'))
        .toString();
  }
}

class $CatalogCategoriesTable extends CatalogCategories
    with TableInfo<$CatalogCategoriesTable, CatalogCategory> {
  @override
  final GeneratedDatabase attachedDatabase;
  final String? _alias;
  $CatalogCategoriesTable(this.attachedDatabase, [this._alias]);
  static const VerificationMeta _idMeta = const VerificationMeta('id');
  @override
  late final GeneratedColumn<String> id = GeneratedColumn<String>(
      'id', aliasedName, false,
      type: DriftSqlType.string, requiredDuringInsert: true);
  static const VerificationMeta _nameMeta = const VerificationMeta('name');
  @override
  late final GeneratedColumn<String> name = GeneratedColumn<String>(
      'name', aliasedName, false,
      type: DriftSqlType.string, requiredDuringInsert: true);
  @override
  List<GeneratedColumn> get $columns => [id, name];
  @override
  String get aliasedName => _alias ?? actualTableName;
  @override
  String get actualTableName => $name;
  static const String $name = 'catalog_categories';
  @override
  VerificationContext validateIntegrity(Insertable<CatalogCategory> instance,
      {bool isInserting = false}) {
    final context = VerificationContext();
    final data = instance.toColumns(true);
    if (data.containsKey('id')) {
      context.handle(_idMeta, id.isAcceptableOrUnknown(data['id']!, _idMeta));
    } else if (isInserting) {
      context.missing(_idMeta);
    }
    if (data.containsKey('name')) {
      context.handle(
          _nameMeta, name.isAcceptableOrUnknown(data['name']!, _nameMeta));
    } else if (isInserting) {
      context.missing(_nameMeta);
    }
    return context;
  }

  @override
  Set<GeneratedColumn> get $primaryKey => {id};
  @override
  CatalogCategory map(Map<String, dynamic> data, {String? tablePrefix}) {
    final effectivePrefix = tablePrefix != null ? '$tablePrefix.' : '';
    return CatalogCategory(
      id: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}id'])!,
      name: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}name'])!,
    );
  }

  @override
  $CatalogCategoriesTable createAlias(String alias) {
    return $CatalogCategoriesTable(attachedDatabase, alias);
  }
}

class CatalogCategory extends DataClass implements Insertable<CatalogCategory> {
  final String id;
  final String name;
  const CatalogCategory({required this.id, required this.name});
  @override
  Map<String, Expression> toColumns(bool nullToAbsent) {
    final map = <String, Expression>{};
    map['id'] = Variable<String>(id);
    map['name'] = Variable<String>(name);
    return map;
  }

  CatalogCategoriesCompanion toCompanion(bool nullToAbsent) {
    return CatalogCategoriesCompanion(
      id: Value(id),
      name: Value(name),
    );
  }

  factory CatalogCategory.fromJson(Map<String, dynamic> json,
      {ValueSerializer? serializer}) {
    serializer ??= driftRuntimeOptions.defaultSerializer;
    return CatalogCategory(
      id: serializer.fromJson<String>(json['id']),
      name: serializer.fromJson<String>(json['name']),
    );
  }
  @override
  Map<String, dynamic> toJson({ValueSerializer? serializer}) {
    serializer ??= driftRuntimeOptions.defaultSerializer;
    return <String, dynamic>{
      'id': serializer.toJson<String>(id),
      'name': serializer.toJson<String>(name),
    };
  }

  CatalogCategory copyWith({String? id, String? name}) => CatalogCategory(
        id: id ?? this.id,
        name: name ?? this.name,
      );
  CatalogCategory copyWithCompanion(CatalogCategoriesCompanion data) {
    return CatalogCategory(
      id: data.id.present ? data.id.value : this.id,
      name: data.name.present ? data.name.value : this.name,
    );
  }

  @override
  String toString() {
    return (StringBuffer('CatalogCategory(')
          ..write('id: $id, ')
          ..write('name: $name')
          ..write(')'))
        .toString();
  }

  @override
  int get hashCode => Object.hash(id, name);
  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      (other is CatalogCategory &&
          other.id == this.id &&
          other.name == this.name);
}

class CatalogCategoriesCompanion extends UpdateCompanion<CatalogCategory> {
  final Value<String> id;
  final Value<String> name;
  final Value<int> rowid;
  const CatalogCategoriesCompanion({
    this.id = const Value.absent(),
    this.name = const Value.absent(),
    this.rowid = const Value.absent(),
  });
  CatalogCategoriesCompanion.insert({
    required String id,
    required String name,
    this.rowid = const Value.absent(),
  })  : id = Value(id),
        name = Value(name);
  static Insertable<CatalogCategory> custom({
    Expression<String>? id,
    Expression<String>? name,
    Expression<int>? rowid,
  }) {
    return RawValuesInsertable({
      if (id != null) 'id': id,
      if (name != null) 'name': name,
      if (rowid != null) 'rowid': rowid,
    });
  }

  CatalogCategoriesCompanion copyWith(
      {Value<String>? id, Value<String>? name, Value<int>? rowid}) {
    return CatalogCategoriesCompanion(
      id: id ?? this.id,
      name: name ?? this.name,
      rowid: rowid ?? this.rowid,
    );
  }

  @override
  Map<String, Expression> toColumns(bool nullToAbsent) {
    final map = <String, Expression>{};
    if (id.present) {
      map['id'] = Variable<String>(id.value);
    }
    if (name.present) {
      map['name'] = Variable<String>(name.value);
    }
    if (rowid.present) {
      map['rowid'] = Variable<int>(rowid.value);
    }
    return map;
  }

  @override
  String toString() {
    return (StringBuffer('CatalogCategoriesCompanion(')
          ..write('id: $id, ')
          ..write('name: $name, ')
          ..write('rowid: $rowid')
          ..write(')'))
        .toString();
  }
}

class $HeldSalesTable extends HeldSales
    with TableInfo<$HeldSalesTable, HeldSaleRow> {
  @override
  final GeneratedDatabase attachedDatabase;
  final String? _alias;
  $HeldSalesTable(this.attachedDatabase, [this._alias]);
  static const VerificationMeta _idMeta = const VerificationMeta('id');
  @override
  late final GeneratedColumn<String> id = GeneratedColumn<String>(
      'id', aliasedName, false,
      type: DriftSqlType.string, requiredDuringInsert: true);
  static const VerificationMeta _tenantMeta = const VerificationMeta('tenant');
  @override
  late final GeneratedColumn<String> tenant = GeneratedColumn<String>(
      'tenant', aliasedName, false,
      type: DriftSqlType.string,
      requiredDuringInsert: false,
      defaultValue: const Constant(''));
  static const VerificationMeta _branchMeta = const VerificationMeta('branch');
  @override
  late final GeneratedColumn<String> branch = GeneratedColumn<String>(
      'branch', aliasedName, false,
      type: DriftSqlType.string,
      requiredDuringInsert: false,
      defaultValue: const Constant(''));
  static const VerificationMeta _usernameMeta =
      const VerificationMeta('username');
  @override
  late final GeneratedColumn<String> username = GeneratedColumn<String>(
      'username', aliasedName, false,
      type: DriftSqlType.string,
      requiredDuringInsert: false,
      defaultValue: const Constant(''));
  static const VerificationMeta _heldAtMeta = const VerificationMeta('heldAt');
  @override
  late final GeneratedColumn<DateTime> heldAt = GeneratedColumn<DateTime>(
      'held_at', aliasedName, false,
      type: DriftSqlType.dateTime, requiredDuringInsert: true);
  static const VerificationMeta _noteMeta = const VerificationMeta('note');
  @override
  late final GeneratedColumn<String> note = GeneratedColumn<String>(
      'note', aliasedName, false,
      type: DriftSqlType.string,
      requiredDuringInsert: false,
      defaultValue: const Constant(''));
  static const VerificationMeta _draftMeta = const VerificationMeta('draft');
  @override
  late final GeneratedColumn<String> draft = GeneratedColumn<String>(
      'draft', aliasedName, true,
      type: DriftSqlType.string, requiredDuringInsert: false);
  static const VerificationMeta _linesMeta = const VerificationMeta('lines');
  @override
  late final GeneratedColumn<String> lines = GeneratedColumn<String>(
      'lines', aliasedName, false,
      type: DriftSqlType.string,
      requiredDuringInsert: false,
      defaultValue: const Constant('[]'));
  static const VerificationMeta _totalMeta = const VerificationMeta('total');
  @override
  late final GeneratedColumn<double> total = GeneratedColumn<double>(
      'total', aliasedName, false,
      type: DriftSqlType.double,
      requiredDuringInsert: false,
      defaultValue: const Constant(0));
  static const VerificationMeta _itemsMeta = const VerificationMeta('items');
  @override
  late final GeneratedColumn<int> items = GeneratedColumn<int>(
      'items', aliasedName, false,
      type: DriftSqlType.int,
      requiredDuringInsert: false,
      defaultValue: const Constant(0));
  @override
  List<GeneratedColumn> get $columns =>
      [id, tenant, branch, username, heldAt, note, draft, lines, total, items];
  @override
  String get aliasedName => _alias ?? actualTableName;
  @override
  String get actualTableName => $name;
  static const String $name = 'held_sales';
  @override
  VerificationContext validateIntegrity(Insertable<HeldSaleRow> instance,
      {bool isInserting = false}) {
    final context = VerificationContext();
    final data = instance.toColumns(true);
    if (data.containsKey('id')) {
      context.handle(_idMeta, id.isAcceptableOrUnknown(data['id']!, _idMeta));
    } else if (isInserting) {
      context.missing(_idMeta);
    }
    if (data.containsKey('tenant')) {
      context.handle(_tenantMeta,
          tenant.isAcceptableOrUnknown(data['tenant']!, _tenantMeta));
    }
    if (data.containsKey('branch')) {
      context.handle(_branchMeta,
          branch.isAcceptableOrUnknown(data['branch']!, _branchMeta));
    }
    if (data.containsKey('username')) {
      context.handle(_usernameMeta,
          username.isAcceptableOrUnknown(data['username']!, _usernameMeta));
    }
    if (data.containsKey('held_at')) {
      context.handle(_heldAtMeta,
          heldAt.isAcceptableOrUnknown(data['held_at']!, _heldAtMeta));
    } else if (isInserting) {
      context.missing(_heldAtMeta);
    }
    if (data.containsKey('note')) {
      context.handle(
          _noteMeta, note.isAcceptableOrUnknown(data['note']!, _noteMeta));
    }
    if (data.containsKey('draft')) {
      context.handle(
          _draftMeta, draft.isAcceptableOrUnknown(data['draft']!, _draftMeta));
    }
    if (data.containsKey('lines')) {
      context.handle(
          _linesMeta, lines.isAcceptableOrUnknown(data['lines']!, _linesMeta));
    }
    if (data.containsKey('total')) {
      context.handle(
          _totalMeta, total.isAcceptableOrUnknown(data['total']!, _totalMeta));
    }
    if (data.containsKey('items')) {
      context.handle(
          _itemsMeta, items.isAcceptableOrUnknown(data['items']!, _itemsMeta));
    }
    return context;
  }

  @override
  Set<GeneratedColumn> get $primaryKey => {id};
  @override
  HeldSaleRow map(Map<String, dynamic> data, {String? tablePrefix}) {
    final effectivePrefix = tablePrefix != null ? '$tablePrefix.' : '';
    return HeldSaleRow(
      id: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}id'])!,
      tenant: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}tenant'])!,
      branch: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}branch'])!,
      username: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}username'])!,
      heldAt: attachedDatabase.typeMapping
          .read(DriftSqlType.dateTime, data['${effectivePrefix}held_at'])!,
      note: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}note'])!,
      draft: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}draft']),
      lines: attachedDatabase.typeMapping
          .read(DriftSqlType.string, data['${effectivePrefix}lines'])!,
      total: attachedDatabase.typeMapping
          .read(DriftSqlType.double, data['${effectivePrefix}total'])!,
      items: attachedDatabase.typeMapping
          .read(DriftSqlType.int, data['${effectivePrefix}items'])!,
    );
  }

  @override
  $HeldSalesTable createAlias(String alias) {
    return $HeldSalesTable(attachedDatabase, alias);
  }
}

class HeldSaleRow extends DataClass implements Insertable<HeldSaleRow> {
  final String id;
  final String tenant;
  final String branch;
  final String username;
  final DateTime heldAt;
  final String note;
  final String? draft;
  final String lines;
  final double total;
  final int items;
  const HeldSaleRow(
      {required this.id,
      required this.tenant,
      required this.branch,
      required this.username,
      required this.heldAt,
      required this.note,
      this.draft,
      required this.lines,
      required this.total,
      required this.items});
  @override
  Map<String, Expression> toColumns(bool nullToAbsent) {
    final map = <String, Expression>{};
    map['id'] = Variable<String>(id);
    map['tenant'] = Variable<String>(tenant);
    map['branch'] = Variable<String>(branch);
    map['username'] = Variable<String>(username);
    map['held_at'] = Variable<DateTime>(heldAt);
    map['note'] = Variable<String>(note);
    if (!nullToAbsent || draft != null) {
      map['draft'] = Variable<String>(draft);
    }
    map['lines'] = Variable<String>(lines);
    map['total'] = Variable<double>(total);
    map['items'] = Variable<int>(items);
    return map;
  }

  HeldSalesCompanion toCompanion(bool nullToAbsent) {
    return HeldSalesCompanion(
      id: Value(id),
      tenant: Value(tenant),
      branch: Value(branch),
      username: Value(username),
      heldAt: Value(heldAt),
      note: Value(note),
      draft:
          draft == null && nullToAbsent ? const Value.absent() : Value(draft),
      lines: Value(lines),
      total: Value(total),
      items: Value(items),
    );
  }

  factory HeldSaleRow.fromJson(Map<String, dynamic> json,
      {ValueSerializer? serializer}) {
    serializer ??= driftRuntimeOptions.defaultSerializer;
    return HeldSaleRow(
      id: serializer.fromJson<String>(json['id']),
      tenant: serializer.fromJson<String>(json['tenant']),
      branch: serializer.fromJson<String>(json['branch']),
      username: serializer.fromJson<String>(json['username']),
      heldAt: serializer.fromJson<DateTime>(json['heldAt']),
      note: serializer.fromJson<String>(json['note']),
      draft: serializer.fromJson<String?>(json['draft']),
      lines: serializer.fromJson<String>(json['lines']),
      total: serializer.fromJson<double>(json['total']),
      items: serializer.fromJson<int>(json['items']),
    );
  }
  @override
  Map<String, dynamic> toJson({ValueSerializer? serializer}) {
    serializer ??= driftRuntimeOptions.defaultSerializer;
    return <String, dynamic>{
      'id': serializer.toJson<String>(id),
      'tenant': serializer.toJson<String>(tenant),
      'branch': serializer.toJson<String>(branch),
      'username': serializer.toJson<String>(username),
      'heldAt': serializer.toJson<DateTime>(heldAt),
      'note': serializer.toJson<String>(note),
      'draft': serializer.toJson<String?>(draft),
      'lines': serializer.toJson<String>(lines),
      'total': serializer.toJson<double>(total),
      'items': serializer.toJson<int>(items),
    };
  }

  HeldSaleRow copyWith(
          {String? id,
          String? tenant,
          String? branch,
          String? username,
          DateTime? heldAt,
          String? note,
          Value<String?> draft = const Value.absent(),
          String? lines,
          double? total,
          int? items}) =>
      HeldSaleRow(
        id: id ?? this.id,
        tenant: tenant ?? this.tenant,
        branch: branch ?? this.branch,
        username: username ?? this.username,
        heldAt: heldAt ?? this.heldAt,
        note: note ?? this.note,
        draft: draft.present ? draft.value : this.draft,
        lines: lines ?? this.lines,
        total: total ?? this.total,
        items: items ?? this.items,
      );
  HeldSaleRow copyWithCompanion(HeldSalesCompanion data) {
    return HeldSaleRow(
      id: data.id.present ? data.id.value : this.id,
      tenant: data.tenant.present ? data.tenant.value : this.tenant,
      branch: data.branch.present ? data.branch.value : this.branch,
      username: data.username.present ? data.username.value : this.username,
      heldAt: data.heldAt.present ? data.heldAt.value : this.heldAt,
      note: data.note.present ? data.note.value : this.note,
      draft: data.draft.present ? data.draft.value : this.draft,
      lines: data.lines.present ? data.lines.value : this.lines,
      total: data.total.present ? data.total.value : this.total,
      items: data.items.present ? data.items.value : this.items,
    );
  }

  @override
  String toString() {
    return (StringBuffer('HeldSaleRow(')
          ..write('id: $id, ')
          ..write('tenant: $tenant, ')
          ..write('branch: $branch, ')
          ..write('username: $username, ')
          ..write('heldAt: $heldAt, ')
          ..write('note: $note, ')
          ..write('draft: $draft, ')
          ..write('lines: $lines, ')
          ..write('total: $total, ')
          ..write('items: $items')
          ..write(')'))
        .toString();
  }

  @override
  int get hashCode => Object.hash(
      id, tenant, branch, username, heldAt, note, draft, lines, total, items);
  @override
  bool operator ==(Object other) =>
      identical(this, other) ||
      (other is HeldSaleRow &&
          other.id == this.id &&
          other.tenant == this.tenant &&
          other.branch == this.branch &&
          other.username == this.username &&
          other.heldAt == this.heldAt &&
          other.note == this.note &&
          other.draft == this.draft &&
          other.lines == this.lines &&
          other.total == this.total &&
          other.items == this.items);
}

class HeldSalesCompanion extends UpdateCompanion<HeldSaleRow> {
  final Value<String> id;
  final Value<String> tenant;
  final Value<String> branch;
  final Value<String> username;
  final Value<DateTime> heldAt;
  final Value<String> note;
  final Value<String?> draft;
  final Value<String> lines;
  final Value<double> total;
  final Value<int> items;
  final Value<int> rowid;
  const HeldSalesCompanion({
    this.id = const Value.absent(),
    this.tenant = const Value.absent(),
    this.branch = const Value.absent(),
    this.username = const Value.absent(),
    this.heldAt = const Value.absent(),
    this.note = const Value.absent(),
    this.draft = const Value.absent(),
    this.lines = const Value.absent(),
    this.total = const Value.absent(),
    this.items = const Value.absent(),
    this.rowid = const Value.absent(),
  });
  HeldSalesCompanion.insert({
    required String id,
    this.tenant = const Value.absent(),
    this.branch = const Value.absent(),
    this.username = const Value.absent(),
    required DateTime heldAt,
    this.note = const Value.absent(),
    this.draft = const Value.absent(),
    this.lines = const Value.absent(),
    this.total = const Value.absent(),
    this.items = const Value.absent(),
    this.rowid = const Value.absent(),
  })  : id = Value(id),
        heldAt = Value(heldAt);
  static Insertable<HeldSaleRow> custom({
    Expression<String>? id,
    Expression<String>? tenant,
    Expression<String>? branch,
    Expression<String>? username,
    Expression<DateTime>? heldAt,
    Expression<String>? note,
    Expression<String>? draft,
    Expression<String>? lines,
    Expression<double>? total,
    Expression<int>? items,
    Expression<int>? rowid,
  }) {
    return RawValuesInsertable({
      if (id != null) 'id': id,
      if (tenant != null) 'tenant': tenant,
      if (branch != null) 'branch': branch,
      if (username != null) 'username': username,
      if (heldAt != null) 'held_at': heldAt,
      if (note != null) 'note': note,
      if (draft != null) 'draft': draft,
      if (lines != null) 'lines': lines,
      if (total != null) 'total': total,
      if (items != null) 'items': items,
      if (rowid != null) 'rowid': rowid,
    });
  }

  HeldSalesCompanion copyWith(
      {Value<String>? id,
      Value<String>? tenant,
      Value<String>? branch,
      Value<String>? username,
      Value<DateTime>? heldAt,
      Value<String>? note,
      Value<String?>? draft,
      Value<String>? lines,
      Value<double>? total,
      Value<int>? items,
      Value<int>? rowid}) {
    return HeldSalesCompanion(
      id: id ?? this.id,
      tenant: tenant ?? this.tenant,
      branch: branch ?? this.branch,
      username: username ?? this.username,
      heldAt: heldAt ?? this.heldAt,
      note: note ?? this.note,
      draft: draft ?? this.draft,
      lines: lines ?? this.lines,
      total: total ?? this.total,
      items: items ?? this.items,
      rowid: rowid ?? this.rowid,
    );
  }

  @override
  Map<String, Expression> toColumns(bool nullToAbsent) {
    final map = <String, Expression>{};
    if (id.present) {
      map['id'] = Variable<String>(id.value);
    }
    if (tenant.present) {
      map['tenant'] = Variable<String>(tenant.value);
    }
    if (branch.present) {
      map['branch'] = Variable<String>(branch.value);
    }
    if (username.present) {
      map['username'] = Variable<String>(username.value);
    }
    if (heldAt.present) {
      map['held_at'] = Variable<DateTime>(heldAt.value);
    }
    if (note.present) {
      map['note'] = Variable<String>(note.value);
    }
    if (draft.present) {
      map['draft'] = Variable<String>(draft.value);
    }
    if (lines.present) {
      map['lines'] = Variable<String>(lines.value);
    }
    if (total.present) {
      map['total'] = Variable<double>(total.value);
    }
    if (items.present) {
      map['items'] = Variable<int>(items.value);
    }
    if (rowid.present) {
      map['rowid'] = Variable<int>(rowid.value);
    }
    return map;
  }

  @override
  String toString() {
    return (StringBuffer('HeldSalesCompanion(')
          ..write('id: $id, ')
          ..write('tenant: $tenant, ')
          ..write('branch: $branch, ')
          ..write('username: $username, ')
          ..write('heldAt: $heldAt, ')
          ..write('note: $note, ')
          ..write('draft: $draft, ')
          ..write('lines: $lines, ')
          ..write('total: $total, ')
          ..write('items: $items, ')
          ..write('rowid: $rowid')
          ..write(')'))
        .toString();
  }
}

abstract class _$AppDatabase extends GeneratedDatabase {
  _$AppDatabase(QueryExecutor e) : super(e);
  $AppDatabaseManager get managers => $AppDatabaseManager(this);
  late final $ProductsTable products = $ProductsTable(this);
  late final $CartItemsTable cartItems = $CartItemsTable(this);
  late final $OrdersTable orders = $OrdersTable(this);
  late final $OrderItemsTable orderItems = $OrderItemsTable(this);
  late final $StockAdjustmentsTable stockAdjustments =
      $StockAdjustmentsTable(this);
  late final $TillShiftsTable tillShifts = $TillShiftsTable(this);
  late final $TillCustomersTable tillCustomers = $TillCustomersTable(this);
  late final $CatalogCategoriesTable catalogCategories =
      $CatalogCategoriesTable(this);
  late final $HeldSalesTable heldSales = $HeldSalesTable(this);
  late final Index productsBarcode = Index('products_barcode',
      'CREATE INDEX products_barcode ON products (barcode)');
  late final Index productsSku =
      Index('products_sku', 'CREATE INDEX products_sku ON products (sku)');
  late final Index productsName = Index(
      'products_name', 'CREATE INDEX products_name ON products (name_en)');
  @override
  Iterable<TableInfo<Table, Object?>> get allTables =>
      allSchemaEntities.whereType<TableInfo<Table, Object?>>();
  @override
  List<DatabaseSchemaEntity> get allSchemaEntities => [
        products,
        cartItems,
        orders,
        orderItems,
        stockAdjustments,
        tillShifts,
        tillCustomers,
        catalogCategories,
        heldSales,
        productsBarcode,
        productsSku,
        productsName
      ];
  @override
  StreamQueryUpdateRules get streamUpdateRules => const StreamQueryUpdateRules(
        [
          WritePropagation(
            on: TableUpdateQuery.onTableName('orders',
                limitUpdateKind: UpdateKind.delete),
            result: [
              TableUpdate('order_items', kind: UpdateKind.delete),
            ],
          ),
        ],
      );
}

typedef $$ProductsTableCreateCompanionBuilder = ProductsCompanion Function({
  required String id,
  required String nameEn,
  Value<String?> nameBn,
  Value<String?> descriptionEn,
  Value<String?> descriptionBn,
  Value<String?> barcode,
  Value<String?> sku,
  required double price,
  Value<double?> costPrice,
  Value<double?> sellPrice,
  Value<String?> category,
  Value<String?> categoryId,
  Value<String?> brand,
  Value<String?> manufacturer,
  Value<String?> imageUrl,
  Value<String?> images,
  required double stockQuantity,
  Value<double?> minStockLevel,
  Value<int?> warrantyMonths,
  Value<bool> hasSerials,
  Value<bool> isActive,
  Value<bool> isTaxable,
  Value<double?> taxRate,
  Value<String?> unit,
  Value<bool> allowDecimal,
  Value<String?> packs,
  Value<String?> color,
  Value<String?> size,
  Value<String?> variantGroup,
  Value<String?> attributes,
  Value<String?> specifications,
  Value<String?> variants,
  required DateTime createdAt,
  required DateTime updatedAt,
  Value<int> rowid,
});
typedef $$ProductsTableUpdateCompanionBuilder = ProductsCompanion Function({
  Value<String> id,
  Value<String> nameEn,
  Value<String?> nameBn,
  Value<String?> descriptionEn,
  Value<String?> descriptionBn,
  Value<String?> barcode,
  Value<String?> sku,
  Value<double> price,
  Value<double?> costPrice,
  Value<double?> sellPrice,
  Value<String?> category,
  Value<String?> categoryId,
  Value<String?> brand,
  Value<String?> manufacturer,
  Value<String?> imageUrl,
  Value<String?> images,
  Value<double> stockQuantity,
  Value<double?> minStockLevel,
  Value<int?> warrantyMonths,
  Value<bool> hasSerials,
  Value<bool> isActive,
  Value<bool> isTaxable,
  Value<double?> taxRate,
  Value<String?> unit,
  Value<bool> allowDecimal,
  Value<String?> packs,
  Value<String?> color,
  Value<String?> size,
  Value<String?> variantGroup,
  Value<String?> attributes,
  Value<String?> specifications,
  Value<String?> variants,
  Value<DateTime> createdAt,
  Value<DateTime> updatedAt,
  Value<int> rowid,
});

class $$ProductsTableFilterComposer
    extends Composer<_$AppDatabase, $ProductsTable> {
  $$ProductsTableFilterComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  ColumnFilters<String> get id => $composableBuilder(
      column: $table.id, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get nameEn => $composableBuilder(
      column: $table.nameEn, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get nameBn => $composableBuilder(
      column: $table.nameBn, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get descriptionEn => $composableBuilder(
      column: $table.descriptionEn, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get descriptionBn => $composableBuilder(
      column: $table.descriptionBn, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get barcode => $composableBuilder(
      column: $table.barcode, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get sku => $composableBuilder(
      column: $table.sku, builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get price => $composableBuilder(
      column: $table.price, builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get costPrice => $composableBuilder(
      column: $table.costPrice, builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get sellPrice => $composableBuilder(
      column: $table.sellPrice, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get category => $composableBuilder(
      column: $table.category, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get categoryId => $composableBuilder(
      column: $table.categoryId, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get brand => $composableBuilder(
      column: $table.brand, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get manufacturer => $composableBuilder(
      column: $table.manufacturer, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get imageUrl => $composableBuilder(
      column: $table.imageUrl, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get images => $composableBuilder(
      column: $table.images, builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get stockQuantity => $composableBuilder(
      column: $table.stockQuantity, builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get minStockLevel => $composableBuilder(
      column: $table.minStockLevel, builder: (column) => ColumnFilters(column));

  ColumnFilters<int> get warrantyMonths => $composableBuilder(
      column: $table.warrantyMonths,
      builder: (column) => ColumnFilters(column));

  ColumnFilters<bool> get hasSerials => $composableBuilder(
      column: $table.hasSerials, builder: (column) => ColumnFilters(column));

  ColumnFilters<bool> get isActive => $composableBuilder(
      column: $table.isActive, builder: (column) => ColumnFilters(column));

  ColumnFilters<bool> get isTaxable => $composableBuilder(
      column: $table.isTaxable, builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get taxRate => $composableBuilder(
      column: $table.taxRate, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get unit => $composableBuilder(
      column: $table.unit, builder: (column) => ColumnFilters(column));

  ColumnFilters<bool> get allowDecimal => $composableBuilder(
      column: $table.allowDecimal, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get packs => $composableBuilder(
      column: $table.packs, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get color => $composableBuilder(
      column: $table.color, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get size => $composableBuilder(
      column: $table.size, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get variantGroup => $composableBuilder(
      column: $table.variantGroup, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get attributes => $composableBuilder(
      column: $table.attributes, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get specifications => $composableBuilder(
      column: $table.specifications,
      builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get variants => $composableBuilder(
      column: $table.variants, builder: (column) => ColumnFilters(column));

  ColumnFilters<DateTime> get createdAt => $composableBuilder(
      column: $table.createdAt, builder: (column) => ColumnFilters(column));

  ColumnFilters<DateTime> get updatedAt => $composableBuilder(
      column: $table.updatedAt, builder: (column) => ColumnFilters(column));
}

class $$ProductsTableOrderingComposer
    extends Composer<_$AppDatabase, $ProductsTable> {
  $$ProductsTableOrderingComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  ColumnOrderings<String> get id => $composableBuilder(
      column: $table.id, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get nameEn => $composableBuilder(
      column: $table.nameEn, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get nameBn => $composableBuilder(
      column: $table.nameBn, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get descriptionEn => $composableBuilder(
      column: $table.descriptionEn,
      builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get descriptionBn => $composableBuilder(
      column: $table.descriptionBn,
      builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get barcode => $composableBuilder(
      column: $table.barcode, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get sku => $composableBuilder(
      column: $table.sku, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get price => $composableBuilder(
      column: $table.price, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get costPrice => $composableBuilder(
      column: $table.costPrice, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get sellPrice => $composableBuilder(
      column: $table.sellPrice, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get category => $composableBuilder(
      column: $table.category, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get categoryId => $composableBuilder(
      column: $table.categoryId, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get brand => $composableBuilder(
      column: $table.brand, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get manufacturer => $composableBuilder(
      column: $table.manufacturer,
      builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get imageUrl => $composableBuilder(
      column: $table.imageUrl, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get images => $composableBuilder(
      column: $table.images, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get stockQuantity => $composableBuilder(
      column: $table.stockQuantity,
      builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get minStockLevel => $composableBuilder(
      column: $table.minStockLevel,
      builder: (column) => ColumnOrderings(column));

  ColumnOrderings<int> get warrantyMonths => $composableBuilder(
      column: $table.warrantyMonths,
      builder: (column) => ColumnOrderings(column));

  ColumnOrderings<bool> get hasSerials => $composableBuilder(
      column: $table.hasSerials, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<bool> get isActive => $composableBuilder(
      column: $table.isActive, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<bool> get isTaxable => $composableBuilder(
      column: $table.isTaxable, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get taxRate => $composableBuilder(
      column: $table.taxRate, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get unit => $composableBuilder(
      column: $table.unit, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<bool> get allowDecimal => $composableBuilder(
      column: $table.allowDecimal,
      builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get packs => $composableBuilder(
      column: $table.packs, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get color => $composableBuilder(
      column: $table.color, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get size => $composableBuilder(
      column: $table.size, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get variantGroup => $composableBuilder(
      column: $table.variantGroup,
      builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get attributes => $composableBuilder(
      column: $table.attributes, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get specifications => $composableBuilder(
      column: $table.specifications,
      builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get variants => $composableBuilder(
      column: $table.variants, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<DateTime> get createdAt => $composableBuilder(
      column: $table.createdAt, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<DateTime> get updatedAt => $composableBuilder(
      column: $table.updatedAt, builder: (column) => ColumnOrderings(column));
}

class $$ProductsTableAnnotationComposer
    extends Composer<_$AppDatabase, $ProductsTable> {
  $$ProductsTableAnnotationComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  GeneratedColumn<String> get id =>
      $composableBuilder(column: $table.id, builder: (column) => column);

  GeneratedColumn<String> get nameEn =>
      $composableBuilder(column: $table.nameEn, builder: (column) => column);

  GeneratedColumn<String> get nameBn =>
      $composableBuilder(column: $table.nameBn, builder: (column) => column);

  GeneratedColumn<String> get descriptionEn => $composableBuilder(
      column: $table.descriptionEn, builder: (column) => column);

  GeneratedColumn<String> get descriptionBn => $composableBuilder(
      column: $table.descriptionBn, builder: (column) => column);

  GeneratedColumn<String> get barcode =>
      $composableBuilder(column: $table.barcode, builder: (column) => column);

  GeneratedColumn<String> get sku =>
      $composableBuilder(column: $table.sku, builder: (column) => column);

  GeneratedColumn<double> get price =>
      $composableBuilder(column: $table.price, builder: (column) => column);

  GeneratedColumn<double> get costPrice =>
      $composableBuilder(column: $table.costPrice, builder: (column) => column);

  GeneratedColumn<double> get sellPrice =>
      $composableBuilder(column: $table.sellPrice, builder: (column) => column);

  GeneratedColumn<String> get category =>
      $composableBuilder(column: $table.category, builder: (column) => column);

  GeneratedColumn<String> get categoryId => $composableBuilder(
      column: $table.categoryId, builder: (column) => column);

  GeneratedColumn<String> get brand =>
      $composableBuilder(column: $table.brand, builder: (column) => column);

  GeneratedColumn<String> get manufacturer => $composableBuilder(
      column: $table.manufacturer, builder: (column) => column);

  GeneratedColumn<String> get imageUrl =>
      $composableBuilder(column: $table.imageUrl, builder: (column) => column);

  GeneratedColumn<String> get images =>
      $composableBuilder(column: $table.images, builder: (column) => column);

  GeneratedColumn<double> get stockQuantity => $composableBuilder(
      column: $table.stockQuantity, builder: (column) => column);

  GeneratedColumn<double> get minStockLevel => $composableBuilder(
      column: $table.minStockLevel, builder: (column) => column);

  GeneratedColumn<int> get warrantyMonths => $composableBuilder(
      column: $table.warrantyMonths, builder: (column) => column);

  GeneratedColumn<bool> get hasSerials => $composableBuilder(
      column: $table.hasSerials, builder: (column) => column);

  GeneratedColumn<bool> get isActive =>
      $composableBuilder(column: $table.isActive, builder: (column) => column);

  GeneratedColumn<bool> get isTaxable =>
      $composableBuilder(column: $table.isTaxable, builder: (column) => column);

  GeneratedColumn<double> get taxRate =>
      $composableBuilder(column: $table.taxRate, builder: (column) => column);

  GeneratedColumn<String> get unit =>
      $composableBuilder(column: $table.unit, builder: (column) => column);

  GeneratedColumn<bool> get allowDecimal => $composableBuilder(
      column: $table.allowDecimal, builder: (column) => column);

  GeneratedColumn<String> get packs =>
      $composableBuilder(column: $table.packs, builder: (column) => column);

  GeneratedColumn<String> get color =>
      $composableBuilder(column: $table.color, builder: (column) => column);

  GeneratedColumn<String> get size =>
      $composableBuilder(column: $table.size, builder: (column) => column);

  GeneratedColumn<String> get variantGroup => $composableBuilder(
      column: $table.variantGroup, builder: (column) => column);

  GeneratedColumn<String> get attributes => $composableBuilder(
      column: $table.attributes, builder: (column) => column);

  GeneratedColumn<String> get specifications => $composableBuilder(
      column: $table.specifications, builder: (column) => column);

  GeneratedColumn<String> get variants =>
      $composableBuilder(column: $table.variants, builder: (column) => column);

  GeneratedColumn<DateTime> get createdAt =>
      $composableBuilder(column: $table.createdAt, builder: (column) => column);

  GeneratedColumn<DateTime> get updatedAt =>
      $composableBuilder(column: $table.updatedAt, builder: (column) => column);
}

class $$ProductsTableTableManager extends RootTableManager<
    _$AppDatabase,
    $ProductsTable,
    Product,
    $$ProductsTableFilterComposer,
    $$ProductsTableOrderingComposer,
    $$ProductsTableAnnotationComposer,
    $$ProductsTableCreateCompanionBuilder,
    $$ProductsTableUpdateCompanionBuilder,
    (Product, BaseReferences<_$AppDatabase, $ProductsTable, Product>),
    Product,
    PrefetchHooks Function()> {
  $$ProductsTableTableManager(_$AppDatabase db, $ProductsTable table)
      : super(TableManagerState(
          db: db,
          table: table,
          createFilteringComposer: () =>
              $$ProductsTableFilterComposer($db: db, $table: table),
          createOrderingComposer: () =>
              $$ProductsTableOrderingComposer($db: db, $table: table),
          createComputedFieldComposer: () =>
              $$ProductsTableAnnotationComposer($db: db, $table: table),
          updateCompanionCallback: ({
            Value<String> id = const Value.absent(),
            Value<String> nameEn = const Value.absent(),
            Value<String?> nameBn = const Value.absent(),
            Value<String?> descriptionEn = const Value.absent(),
            Value<String?> descriptionBn = const Value.absent(),
            Value<String?> barcode = const Value.absent(),
            Value<String?> sku = const Value.absent(),
            Value<double> price = const Value.absent(),
            Value<double?> costPrice = const Value.absent(),
            Value<double?> sellPrice = const Value.absent(),
            Value<String?> category = const Value.absent(),
            Value<String?> categoryId = const Value.absent(),
            Value<String?> brand = const Value.absent(),
            Value<String?> manufacturer = const Value.absent(),
            Value<String?> imageUrl = const Value.absent(),
            Value<String?> images = const Value.absent(),
            Value<double> stockQuantity = const Value.absent(),
            Value<double?> minStockLevel = const Value.absent(),
            Value<int?> warrantyMonths = const Value.absent(),
            Value<bool> hasSerials = const Value.absent(),
            Value<bool> isActive = const Value.absent(),
            Value<bool> isTaxable = const Value.absent(),
            Value<double?> taxRate = const Value.absent(),
            Value<String?> unit = const Value.absent(),
            Value<bool> allowDecimal = const Value.absent(),
            Value<String?> packs = const Value.absent(),
            Value<String?> color = const Value.absent(),
            Value<String?> size = const Value.absent(),
            Value<String?> variantGroup = const Value.absent(),
            Value<String?> attributes = const Value.absent(),
            Value<String?> specifications = const Value.absent(),
            Value<String?> variants = const Value.absent(),
            Value<DateTime> createdAt = const Value.absent(),
            Value<DateTime> updatedAt = const Value.absent(),
            Value<int> rowid = const Value.absent(),
          }) =>
              ProductsCompanion(
            id: id,
            nameEn: nameEn,
            nameBn: nameBn,
            descriptionEn: descriptionEn,
            descriptionBn: descriptionBn,
            barcode: barcode,
            sku: sku,
            price: price,
            costPrice: costPrice,
            sellPrice: sellPrice,
            category: category,
            categoryId: categoryId,
            brand: brand,
            manufacturer: manufacturer,
            imageUrl: imageUrl,
            images: images,
            stockQuantity: stockQuantity,
            minStockLevel: minStockLevel,
            warrantyMonths: warrantyMonths,
            hasSerials: hasSerials,
            isActive: isActive,
            isTaxable: isTaxable,
            taxRate: taxRate,
            unit: unit,
            allowDecimal: allowDecimal,
            packs: packs,
            color: color,
            size: size,
            variantGroup: variantGroup,
            attributes: attributes,
            specifications: specifications,
            variants: variants,
            createdAt: createdAt,
            updatedAt: updatedAt,
            rowid: rowid,
          ),
          createCompanionCallback: ({
            required String id,
            required String nameEn,
            Value<String?> nameBn = const Value.absent(),
            Value<String?> descriptionEn = const Value.absent(),
            Value<String?> descriptionBn = const Value.absent(),
            Value<String?> barcode = const Value.absent(),
            Value<String?> sku = const Value.absent(),
            required double price,
            Value<double?> costPrice = const Value.absent(),
            Value<double?> sellPrice = const Value.absent(),
            Value<String?> category = const Value.absent(),
            Value<String?> categoryId = const Value.absent(),
            Value<String?> brand = const Value.absent(),
            Value<String?> manufacturer = const Value.absent(),
            Value<String?> imageUrl = const Value.absent(),
            Value<String?> images = const Value.absent(),
            required double stockQuantity,
            Value<double?> minStockLevel = const Value.absent(),
            Value<int?> warrantyMonths = const Value.absent(),
            Value<bool> hasSerials = const Value.absent(),
            Value<bool> isActive = const Value.absent(),
            Value<bool> isTaxable = const Value.absent(),
            Value<double?> taxRate = const Value.absent(),
            Value<String?> unit = const Value.absent(),
            Value<bool> allowDecimal = const Value.absent(),
            Value<String?> packs = const Value.absent(),
            Value<String?> color = const Value.absent(),
            Value<String?> size = const Value.absent(),
            Value<String?> variantGroup = const Value.absent(),
            Value<String?> attributes = const Value.absent(),
            Value<String?> specifications = const Value.absent(),
            Value<String?> variants = const Value.absent(),
            required DateTime createdAt,
            required DateTime updatedAt,
            Value<int> rowid = const Value.absent(),
          }) =>
              ProductsCompanion.insert(
            id: id,
            nameEn: nameEn,
            nameBn: nameBn,
            descriptionEn: descriptionEn,
            descriptionBn: descriptionBn,
            barcode: barcode,
            sku: sku,
            price: price,
            costPrice: costPrice,
            sellPrice: sellPrice,
            category: category,
            categoryId: categoryId,
            brand: brand,
            manufacturer: manufacturer,
            imageUrl: imageUrl,
            images: images,
            stockQuantity: stockQuantity,
            minStockLevel: minStockLevel,
            warrantyMonths: warrantyMonths,
            hasSerials: hasSerials,
            isActive: isActive,
            isTaxable: isTaxable,
            taxRate: taxRate,
            unit: unit,
            allowDecimal: allowDecimal,
            packs: packs,
            color: color,
            size: size,
            variantGroup: variantGroup,
            attributes: attributes,
            specifications: specifications,
            variants: variants,
            createdAt: createdAt,
            updatedAt: updatedAt,
            rowid: rowid,
          ),
          withReferenceMapper: (p0) => p0
              .map((e) => (e.readTable(table), BaseReferences(db, table, e)))
              .toList(),
          prefetchHooksCallback: null,
        ));
}

typedef $$ProductsTableProcessedTableManager = ProcessedTableManager<
    _$AppDatabase,
    $ProductsTable,
    Product,
    $$ProductsTableFilterComposer,
    $$ProductsTableOrderingComposer,
    $$ProductsTableAnnotationComposer,
    $$ProductsTableCreateCompanionBuilder,
    $$ProductsTableUpdateCompanionBuilder,
    (Product, BaseReferences<_$AppDatabase, $ProductsTable, Product>),
    Product,
    PrefetchHooks Function()>;
typedef $$CartItemsTableCreateCompanionBuilder = CartItemsCompanion Function({
  required String id,
  required String productId,
  required String productName,
  Value<String?> productImageUrl,
  required double quantity,
  required double unitPrice,
  Value<String?> pack,
  Value<double?> discount,
  Value<String?> notes,
  required DateTime addedAt,
  Value<int> rowid,
});
typedef $$CartItemsTableUpdateCompanionBuilder = CartItemsCompanion Function({
  Value<String> id,
  Value<String> productId,
  Value<String> productName,
  Value<String?> productImageUrl,
  Value<double> quantity,
  Value<double> unitPrice,
  Value<String?> pack,
  Value<double?> discount,
  Value<String?> notes,
  Value<DateTime> addedAt,
  Value<int> rowid,
});

class $$CartItemsTableFilterComposer
    extends Composer<_$AppDatabase, $CartItemsTable> {
  $$CartItemsTableFilterComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  ColumnFilters<String> get id => $composableBuilder(
      column: $table.id, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get productId => $composableBuilder(
      column: $table.productId, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get productName => $composableBuilder(
      column: $table.productName, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get productImageUrl => $composableBuilder(
      column: $table.productImageUrl,
      builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get quantity => $composableBuilder(
      column: $table.quantity, builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get unitPrice => $composableBuilder(
      column: $table.unitPrice, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get pack => $composableBuilder(
      column: $table.pack, builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get discount => $composableBuilder(
      column: $table.discount, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get notes => $composableBuilder(
      column: $table.notes, builder: (column) => ColumnFilters(column));

  ColumnFilters<DateTime> get addedAt => $composableBuilder(
      column: $table.addedAt, builder: (column) => ColumnFilters(column));
}

class $$CartItemsTableOrderingComposer
    extends Composer<_$AppDatabase, $CartItemsTable> {
  $$CartItemsTableOrderingComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  ColumnOrderings<String> get id => $composableBuilder(
      column: $table.id, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get productId => $composableBuilder(
      column: $table.productId, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get productName => $composableBuilder(
      column: $table.productName, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get productImageUrl => $composableBuilder(
      column: $table.productImageUrl,
      builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get quantity => $composableBuilder(
      column: $table.quantity, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get unitPrice => $composableBuilder(
      column: $table.unitPrice, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get pack => $composableBuilder(
      column: $table.pack, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get discount => $composableBuilder(
      column: $table.discount, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get notes => $composableBuilder(
      column: $table.notes, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<DateTime> get addedAt => $composableBuilder(
      column: $table.addedAt, builder: (column) => ColumnOrderings(column));
}

class $$CartItemsTableAnnotationComposer
    extends Composer<_$AppDatabase, $CartItemsTable> {
  $$CartItemsTableAnnotationComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  GeneratedColumn<String> get id =>
      $composableBuilder(column: $table.id, builder: (column) => column);

  GeneratedColumn<String> get productId =>
      $composableBuilder(column: $table.productId, builder: (column) => column);

  GeneratedColumn<String> get productName => $composableBuilder(
      column: $table.productName, builder: (column) => column);

  GeneratedColumn<String> get productImageUrl => $composableBuilder(
      column: $table.productImageUrl, builder: (column) => column);

  GeneratedColumn<double> get quantity =>
      $composableBuilder(column: $table.quantity, builder: (column) => column);

  GeneratedColumn<double> get unitPrice =>
      $composableBuilder(column: $table.unitPrice, builder: (column) => column);

  GeneratedColumn<String> get pack =>
      $composableBuilder(column: $table.pack, builder: (column) => column);

  GeneratedColumn<double> get discount =>
      $composableBuilder(column: $table.discount, builder: (column) => column);

  GeneratedColumn<String> get notes =>
      $composableBuilder(column: $table.notes, builder: (column) => column);

  GeneratedColumn<DateTime> get addedAt =>
      $composableBuilder(column: $table.addedAt, builder: (column) => column);
}

class $$CartItemsTableTableManager extends RootTableManager<
    _$AppDatabase,
    $CartItemsTable,
    CartItem,
    $$CartItemsTableFilterComposer,
    $$CartItemsTableOrderingComposer,
    $$CartItemsTableAnnotationComposer,
    $$CartItemsTableCreateCompanionBuilder,
    $$CartItemsTableUpdateCompanionBuilder,
    (CartItem, BaseReferences<_$AppDatabase, $CartItemsTable, CartItem>),
    CartItem,
    PrefetchHooks Function()> {
  $$CartItemsTableTableManager(_$AppDatabase db, $CartItemsTable table)
      : super(TableManagerState(
          db: db,
          table: table,
          createFilteringComposer: () =>
              $$CartItemsTableFilterComposer($db: db, $table: table),
          createOrderingComposer: () =>
              $$CartItemsTableOrderingComposer($db: db, $table: table),
          createComputedFieldComposer: () =>
              $$CartItemsTableAnnotationComposer($db: db, $table: table),
          updateCompanionCallback: ({
            Value<String> id = const Value.absent(),
            Value<String> productId = const Value.absent(),
            Value<String> productName = const Value.absent(),
            Value<String?> productImageUrl = const Value.absent(),
            Value<double> quantity = const Value.absent(),
            Value<double> unitPrice = const Value.absent(),
            Value<String?> pack = const Value.absent(),
            Value<double?> discount = const Value.absent(),
            Value<String?> notes = const Value.absent(),
            Value<DateTime> addedAt = const Value.absent(),
            Value<int> rowid = const Value.absent(),
          }) =>
              CartItemsCompanion(
            id: id,
            productId: productId,
            productName: productName,
            productImageUrl: productImageUrl,
            quantity: quantity,
            unitPrice: unitPrice,
            pack: pack,
            discount: discount,
            notes: notes,
            addedAt: addedAt,
            rowid: rowid,
          ),
          createCompanionCallback: ({
            required String id,
            required String productId,
            required String productName,
            Value<String?> productImageUrl = const Value.absent(),
            required double quantity,
            required double unitPrice,
            Value<String?> pack = const Value.absent(),
            Value<double?> discount = const Value.absent(),
            Value<String?> notes = const Value.absent(),
            required DateTime addedAt,
            Value<int> rowid = const Value.absent(),
          }) =>
              CartItemsCompanion.insert(
            id: id,
            productId: productId,
            productName: productName,
            productImageUrl: productImageUrl,
            quantity: quantity,
            unitPrice: unitPrice,
            pack: pack,
            discount: discount,
            notes: notes,
            addedAt: addedAt,
            rowid: rowid,
          ),
          withReferenceMapper: (p0) => p0
              .map((e) => (e.readTable(table), BaseReferences(db, table, e)))
              .toList(),
          prefetchHooksCallback: null,
        ));
}

typedef $$CartItemsTableProcessedTableManager = ProcessedTableManager<
    _$AppDatabase,
    $CartItemsTable,
    CartItem,
    $$CartItemsTableFilterComposer,
    $$CartItemsTableOrderingComposer,
    $$CartItemsTableAnnotationComposer,
    $$CartItemsTableCreateCompanionBuilder,
    $$CartItemsTableUpdateCompanionBuilder,
    (CartItem, BaseReferences<_$AppDatabase, $CartItemsTable, CartItem>),
    CartItem,
    PrefetchHooks Function()>;
typedef $$OrdersTableCreateCompanionBuilder = OrdersCompanion Function({
  required String id,
  required String orderNumber,
  required double subtotal,
  Value<double?> discount,
  Value<double?> taxAmount,
  required double total,
  required String status,
  required String paymentStatus,
  Value<String?> customerId,
  Value<bool> newCustomer,
  Value<String?> customerName,
  Value<String?> customerPhone,
  Value<String?> notes,
  Value<bool> isSynced,
  Value<String?> serverInvoiceId,
  Value<String> paymentMethod,
  Value<double> amountPaid,
  Value<String?> soldBy,
  Value<int> lineDecimals,
  Value<int> totalDecimals,
  Value<double> rounding,
  required DateTime createdAt,
  required DateTime updatedAt,
  Value<String?> shiftId,
  Value<bool> vatAfterDiscount,
  Value<bool> pricesIncludeVat,
  Value<int> rowid,
});
typedef $$OrdersTableUpdateCompanionBuilder = OrdersCompanion Function({
  Value<String> id,
  Value<String> orderNumber,
  Value<double> subtotal,
  Value<double?> discount,
  Value<double?> taxAmount,
  Value<double> total,
  Value<String> status,
  Value<String> paymentStatus,
  Value<String?> customerId,
  Value<bool> newCustomer,
  Value<String?> customerName,
  Value<String?> customerPhone,
  Value<String?> notes,
  Value<bool> isSynced,
  Value<String?> serverInvoiceId,
  Value<String> paymentMethod,
  Value<double> amountPaid,
  Value<String?> soldBy,
  Value<int> lineDecimals,
  Value<int> totalDecimals,
  Value<double> rounding,
  Value<DateTime> createdAt,
  Value<DateTime> updatedAt,
  Value<String?> shiftId,
  Value<bool> vatAfterDiscount,
  Value<bool> pricesIncludeVat,
  Value<int> rowid,
});

final class $$OrdersTableReferences
    extends BaseReferences<_$AppDatabase, $OrdersTable, Order> {
  $$OrdersTableReferences(super.$_db, super.$_table, super.$_typedResult);

  static MultiTypedResultKey<$OrderItemsTable, List<OrderItem>>
      _orderItemsRefsTable(_$AppDatabase db) => MultiTypedResultKey.fromTable(
          db.orderItems,
          aliasName: $_aliasNameGenerator(db.orders.id, db.orderItems.orderId));

  $$OrderItemsTableProcessedTableManager get orderItemsRefs {
    final manager = $$OrderItemsTableTableManager($_db, $_db.orderItems)
        .filter((f) => f.orderId.id.sqlEquals($_itemColumn<String>('id')!));

    final cache = $_typedResult.readTableOrNull(_orderItemsRefsTable($_db));
    return ProcessedTableManager(
        manager.$state.copyWith(prefetchedData: cache));
  }
}

class $$OrdersTableFilterComposer
    extends Composer<_$AppDatabase, $OrdersTable> {
  $$OrdersTableFilterComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  ColumnFilters<String> get id => $composableBuilder(
      column: $table.id, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get orderNumber => $composableBuilder(
      column: $table.orderNumber, builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get subtotal => $composableBuilder(
      column: $table.subtotal, builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get discount => $composableBuilder(
      column: $table.discount, builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get taxAmount => $composableBuilder(
      column: $table.taxAmount, builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get total => $composableBuilder(
      column: $table.total, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get status => $composableBuilder(
      column: $table.status, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get paymentStatus => $composableBuilder(
      column: $table.paymentStatus, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get customerId => $composableBuilder(
      column: $table.customerId, builder: (column) => ColumnFilters(column));

  ColumnFilters<bool> get newCustomer => $composableBuilder(
      column: $table.newCustomer, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get customerName => $composableBuilder(
      column: $table.customerName, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get customerPhone => $composableBuilder(
      column: $table.customerPhone, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get notes => $composableBuilder(
      column: $table.notes, builder: (column) => ColumnFilters(column));

  ColumnFilters<bool> get isSynced => $composableBuilder(
      column: $table.isSynced, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get serverInvoiceId => $composableBuilder(
      column: $table.serverInvoiceId,
      builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get paymentMethod => $composableBuilder(
      column: $table.paymentMethod, builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get amountPaid => $composableBuilder(
      column: $table.amountPaid, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get soldBy => $composableBuilder(
      column: $table.soldBy, builder: (column) => ColumnFilters(column));

  ColumnFilters<int> get lineDecimals => $composableBuilder(
      column: $table.lineDecimals, builder: (column) => ColumnFilters(column));

  ColumnFilters<int> get totalDecimals => $composableBuilder(
      column: $table.totalDecimals, builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get rounding => $composableBuilder(
      column: $table.rounding, builder: (column) => ColumnFilters(column));

  ColumnFilters<DateTime> get createdAt => $composableBuilder(
      column: $table.createdAt, builder: (column) => ColumnFilters(column));

  ColumnFilters<DateTime> get updatedAt => $composableBuilder(
      column: $table.updatedAt, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get shiftId => $composableBuilder(
      column: $table.shiftId, builder: (column) => ColumnFilters(column));

  ColumnFilters<bool> get vatAfterDiscount => $composableBuilder(
      column: $table.vatAfterDiscount,
      builder: (column) => ColumnFilters(column));

  ColumnFilters<bool> get pricesIncludeVat => $composableBuilder(
      column: $table.pricesIncludeVat,
      builder: (column) => ColumnFilters(column));

  Expression<bool> orderItemsRefs(
      Expression<bool> Function($$OrderItemsTableFilterComposer f) f) {
    final $$OrderItemsTableFilterComposer composer = $composerBuilder(
        composer: this,
        getCurrentColumn: (t) => t.id,
        referencedTable: $db.orderItems,
        getReferencedColumn: (t) => t.orderId,
        builder: (joinBuilder,
                {$addJoinBuilderToRootComposer,
                $removeJoinBuilderFromRootComposer}) =>
            $$OrderItemsTableFilterComposer(
              $db: $db,
              $table: $db.orderItems,
              $addJoinBuilderToRootComposer: $addJoinBuilderToRootComposer,
              joinBuilder: joinBuilder,
              $removeJoinBuilderFromRootComposer:
                  $removeJoinBuilderFromRootComposer,
            ));
    return f(composer);
  }
}

class $$OrdersTableOrderingComposer
    extends Composer<_$AppDatabase, $OrdersTable> {
  $$OrdersTableOrderingComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  ColumnOrderings<String> get id => $composableBuilder(
      column: $table.id, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get orderNumber => $composableBuilder(
      column: $table.orderNumber, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get subtotal => $composableBuilder(
      column: $table.subtotal, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get discount => $composableBuilder(
      column: $table.discount, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get taxAmount => $composableBuilder(
      column: $table.taxAmount, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get total => $composableBuilder(
      column: $table.total, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get status => $composableBuilder(
      column: $table.status, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get paymentStatus => $composableBuilder(
      column: $table.paymentStatus,
      builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get customerId => $composableBuilder(
      column: $table.customerId, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<bool> get newCustomer => $composableBuilder(
      column: $table.newCustomer, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get customerName => $composableBuilder(
      column: $table.customerName,
      builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get customerPhone => $composableBuilder(
      column: $table.customerPhone,
      builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get notes => $composableBuilder(
      column: $table.notes, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<bool> get isSynced => $composableBuilder(
      column: $table.isSynced, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get serverInvoiceId => $composableBuilder(
      column: $table.serverInvoiceId,
      builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get paymentMethod => $composableBuilder(
      column: $table.paymentMethod,
      builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get amountPaid => $composableBuilder(
      column: $table.amountPaid, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get soldBy => $composableBuilder(
      column: $table.soldBy, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<int> get lineDecimals => $composableBuilder(
      column: $table.lineDecimals,
      builder: (column) => ColumnOrderings(column));

  ColumnOrderings<int> get totalDecimals => $composableBuilder(
      column: $table.totalDecimals,
      builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get rounding => $composableBuilder(
      column: $table.rounding, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<DateTime> get createdAt => $composableBuilder(
      column: $table.createdAt, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<DateTime> get updatedAt => $composableBuilder(
      column: $table.updatedAt, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get shiftId => $composableBuilder(
      column: $table.shiftId, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<bool> get vatAfterDiscount => $composableBuilder(
      column: $table.vatAfterDiscount,
      builder: (column) => ColumnOrderings(column));

  ColumnOrderings<bool> get pricesIncludeVat => $composableBuilder(
      column: $table.pricesIncludeVat,
      builder: (column) => ColumnOrderings(column));
}

class $$OrdersTableAnnotationComposer
    extends Composer<_$AppDatabase, $OrdersTable> {
  $$OrdersTableAnnotationComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  GeneratedColumn<String> get id =>
      $composableBuilder(column: $table.id, builder: (column) => column);

  GeneratedColumn<String> get orderNumber => $composableBuilder(
      column: $table.orderNumber, builder: (column) => column);

  GeneratedColumn<double> get subtotal =>
      $composableBuilder(column: $table.subtotal, builder: (column) => column);

  GeneratedColumn<double> get discount =>
      $composableBuilder(column: $table.discount, builder: (column) => column);

  GeneratedColumn<double> get taxAmount =>
      $composableBuilder(column: $table.taxAmount, builder: (column) => column);

  GeneratedColumn<double> get total =>
      $composableBuilder(column: $table.total, builder: (column) => column);

  GeneratedColumn<String> get status =>
      $composableBuilder(column: $table.status, builder: (column) => column);

  GeneratedColumn<String> get paymentStatus => $composableBuilder(
      column: $table.paymentStatus, builder: (column) => column);

  GeneratedColumn<String> get customerId => $composableBuilder(
      column: $table.customerId, builder: (column) => column);

  GeneratedColumn<bool> get newCustomer => $composableBuilder(
      column: $table.newCustomer, builder: (column) => column);

  GeneratedColumn<String> get customerName => $composableBuilder(
      column: $table.customerName, builder: (column) => column);

  GeneratedColumn<String> get customerPhone => $composableBuilder(
      column: $table.customerPhone, builder: (column) => column);

  GeneratedColumn<String> get notes =>
      $composableBuilder(column: $table.notes, builder: (column) => column);

  GeneratedColumn<bool> get isSynced =>
      $composableBuilder(column: $table.isSynced, builder: (column) => column);

  GeneratedColumn<String> get serverInvoiceId => $composableBuilder(
      column: $table.serverInvoiceId, builder: (column) => column);

  GeneratedColumn<String> get paymentMethod => $composableBuilder(
      column: $table.paymentMethod, builder: (column) => column);

  GeneratedColumn<double> get amountPaid => $composableBuilder(
      column: $table.amountPaid, builder: (column) => column);

  GeneratedColumn<String> get soldBy =>
      $composableBuilder(column: $table.soldBy, builder: (column) => column);

  GeneratedColumn<int> get lineDecimals => $composableBuilder(
      column: $table.lineDecimals, builder: (column) => column);

  GeneratedColumn<int> get totalDecimals => $composableBuilder(
      column: $table.totalDecimals, builder: (column) => column);

  GeneratedColumn<double> get rounding =>
      $composableBuilder(column: $table.rounding, builder: (column) => column);

  GeneratedColumn<DateTime> get createdAt =>
      $composableBuilder(column: $table.createdAt, builder: (column) => column);

  GeneratedColumn<DateTime> get updatedAt =>
      $composableBuilder(column: $table.updatedAt, builder: (column) => column);

  GeneratedColumn<String> get shiftId =>
      $composableBuilder(column: $table.shiftId, builder: (column) => column);

  GeneratedColumn<bool> get vatAfterDiscount => $composableBuilder(
      column: $table.vatAfterDiscount, builder: (column) => column);

  GeneratedColumn<bool> get pricesIncludeVat => $composableBuilder(
      column: $table.pricesIncludeVat, builder: (column) => column);

  Expression<T> orderItemsRefs<T extends Object>(
      Expression<T> Function($$OrderItemsTableAnnotationComposer a) f) {
    final $$OrderItemsTableAnnotationComposer composer = $composerBuilder(
        composer: this,
        getCurrentColumn: (t) => t.id,
        referencedTable: $db.orderItems,
        getReferencedColumn: (t) => t.orderId,
        builder: (joinBuilder,
                {$addJoinBuilderToRootComposer,
                $removeJoinBuilderFromRootComposer}) =>
            $$OrderItemsTableAnnotationComposer(
              $db: $db,
              $table: $db.orderItems,
              $addJoinBuilderToRootComposer: $addJoinBuilderToRootComposer,
              joinBuilder: joinBuilder,
              $removeJoinBuilderFromRootComposer:
                  $removeJoinBuilderFromRootComposer,
            ));
    return f(composer);
  }
}

class $$OrdersTableTableManager extends RootTableManager<
    _$AppDatabase,
    $OrdersTable,
    Order,
    $$OrdersTableFilterComposer,
    $$OrdersTableOrderingComposer,
    $$OrdersTableAnnotationComposer,
    $$OrdersTableCreateCompanionBuilder,
    $$OrdersTableUpdateCompanionBuilder,
    (Order, $$OrdersTableReferences),
    Order,
    PrefetchHooks Function({bool orderItemsRefs})> {
  $$OrdersTableTableManager(_$AppDatabase db, $OrdersTable table)
      : super(TableManagerState(
          db: db,
          table: table,
          createFilteringComposer: () =>
              $$OrdersTableFilterComposer($db: db, $table: table),
          createOrderingComposer: () =>
              $$OrdersTableOrderingComposer($db: db, $table: table),
          createComputedFieldComposer: () =>
              $$OrdersTableAnnotationComposer($db: db, $table: table),
          updateCompanionCallback: ({
            Value<String> id = const Value.absent(),
            Value<String> orderNumber = const Value.absent(),
            Value<double> subtotal = const Value.absent(),
            Value<double?> discount = const Value.absent(),
            Value<double?> taxAmount = const Value.absent(),
            Value<double> total = const Value.absent(),
            Value<String> status = const Value.absent(),
            Value<String> paymentStatus = const Value.absent(),
            Value<String?> customerId = const Value.absent(),
            Value<bool> newCustomer = const Value.absent(),
            Value<String?> customerName = const Value.absent(),
            Value<String?> customerPhone = const Value.absent(),
            Value<String?> notes = const Value.absent(),
            Value<bool> isSynced = const Value.absent(),
            Value<String?> serverInvoiceId = const Value.absent(),
            Value<String> paymentMethod = const Value.absent(),
            Value<double> amountPaid = const Value.absent(),
            Value<String?> soldBy = const Value.absent(),
            Value<int> lineDecimals = const Value.absent(),
            Value<int> totalDecimals = const Value.absent(),
            Value<double> rounding = const Value.absent(),
            Value<DateTime> createdAt = const Value.absent(),
            Value<DateTime> updatedAt = const Value.absent(),
            Value<String?> shiftId = const Value.absent(),
            Value<bool> vatAfterDiscount = const Value.absent(),
            Value<bool> pricesIncludeVat = const Value.absent(),
            Value<int> rowid = const Value.absent(),
          }) =>
              OrdersCompanion(
            id: id,
            orderNumber: orderNumber,
            subtotal: subtotal,
            discount: discount,
            taxAmount: taxAmount,
            total: total,
            status: status,
            paymentStatus: paymentStatus,
            customerId: customerId,
            newCustomer: newCustomer,
            customerName: customerName,
            customerPhone: customerPhone,
            notes: notes,
            isSynced: isSynced,
            serverInvoiceId: serverInvoiceId,
            paymentMethod: paymentMethod,
            amountPaid: amountPaid,
            soldBy: soldBy,
            lineDecimals: lineDecimals,
            totalDecimals: totalDecimals,
            rounding: rounding,
            createdAt: createdAt,
            updatedAt: updatedAt,
            shiftId: shiftId,
            vatAfterDiscount: vatAfterDiscount,
            pricesIncludeVat: pricesIncludeVat,
            rowid: rowid,
          ),
          createCompanionCallback: ({
            required String id,
            required String orderNumber,
            required double subtotal,
            Value<double?> discount = const Value.absent(),
            Value<double?> taxAmount = const Value.absent(),
            required double total,
            required String status,
            required String paymentStatus,
            Value<String?> customerId = const Value.absent(),
            Value<bool> newCustomer = const Value.absent(),
            Value<String?> customerName = const Value.absent(),
            Value<String?> customerPhone = const Value.absent(),
            Value<String?> notes = const Value.absent(),
            Value<bool> isSynced = const Value.absent(),
            Value<String?> serverInvoiceId = const Value.absent(),
            Value<String> paymentMethod = const Value.absent(),
            Value<double> amountPaid = const Value.absent(),
            Value<String?> soldBy = const Value.absent(),
            Value<int> lineDecimals = const Value.absent(),
            Value<int> totalDecimals = const Value.absent(),
            Value<double> rounding = const Value.absent(),
            required DateTime createdAt,
            required DateTime updatedAt,
            Value<String?> shiftId = const Value.absent(),
            Value<bool> vatAfterDiscount = const Value.absent(),
            Value<bool> pricesIncludeVat = const Value.absent(),
            Value<int> rowid = const Value.absent(),
          }) =>
              OrdersCompanion.insert(
            id: id,
            orderNumber: orderNumber,
            subtotal: subtotal,
            discount: discount,
            taxAmount: taxAmount,
            total: total,
            status: status,
            paymentStatus: paymentStatus,
            customerId: customerId,
            newCustomer: newCustomer,
            customerName: customerName,
            customerPhone: customerPhone,
            notes: notes,
            isSynced: isSynced,
            serverInvoiceId: serverInvoiceId,
            paymentMethod: paymentMethod,
            amountPaid: amountPaid,
            soldBy: soldBy,
            lineDecimals: lineDecimals,
            totalDecimals: totalDecimals,
            rounding: rounding,
            createdAt: createdAt,
            updatedAt: updatedAt,
            shiftId: shiftId,
            vatAfterDiscount: vatAfterDiscount,
            pricesIncludeVat: pricesIncludeVat,
            rowid: rowid,
          ),
          withReferenceMapper: (p0) => p0
              .map((e) =>
                  (e.readTable(table), $$OrdersTableReferences(db, table, e)))
              .toList(),
          prefetchHooksCallback: ({orderItemsRefs = false}) {
            return PrefetchHooks(
              db: db,
              explicitlyWatchedTables: [if (orderItemsRefs) db.orderItems],
              addJoins: null,
              getPrefetchedDataCallback: (items) async {
                return [
                  if (orderItemsRefs)
                    await $_getPrefetchedData<Order, $OrdersTable, OrderItem>(
                        currentTable: table,
                        referencedTable:
                            $$OrdersTableReferences._orderItemsRefsTable(db),
                        managerFromTypedResult: (p0) =>
                            $$OrdersTableReferences(db, table, p0)
                                .orderItemsRefs,
                        referencedItemsForCurrentItem: (item,
                                referencedItems) =>
                            referencedItems.where((e) => e.orderId == item.id),
                        typedResults: items)
                ];
              },
            );
          },
        ));
}

typedef $$OrdersTableProcessedTableManager = ProcessedTableManager<
    _$AppDatabase,
    $OrdersTable,
    Order,
    $$OrdersTableFilterComposer,
    $$OrdersTableOrderingComposer,
    $$OrdersTableAnnotationComposer,
    $$OrdersTableCreateCompanionBuilder,
    $$OrdersTableUpdateCompanionBuilder,
    (Order, $$OrdersTableReferences),
    Order,
    PrefetchHooks Function({bool orderItemsRefs})>;
typedef $$OrderItemsTableCreateCompanionBuilder = OrderItemsCompanion Function({
  required String id,
  required String orderId,
  required String productId,
  required String productName,
  required double quantity,
  required double unitPrice,
  Value<String?> pack,
  Value<double?> discount,
  Value<double?> taxAmount,
  Value<double> vatRatePct,
  Value<double> vatAmount,
  Value<String?> notes,
  Value<int?> warrantyMonths,
  Value<String?> serials,
  Value<int> rowid,
});
typedef $$OrderItemsTableUpdateCompanionBuilder = OrderItemsCompanion Function({
  Value<String> id,
  Value<String> orderId,
  Value<String> productId,
  Value<String> productName,
  Value<double> quantity,
  Value<double> unitPrice,
  Value<String?> pack,
  Value<double?> discount,
  Value<double?> taxAmount,
  Value<double> vatRatePct,
  Value<double> vatAmount,
  Value<String?> notes,
  Value<int?> warrantyMonths,
  Value<String?> serials,
  Value<int> rowid,
});

final class $$OrderItemsTableReferences
    extends BaseReferences<_$AppDatabase, $OrderItemsTable, OrderItem> {
  $$OrderItemsTableReferences(super.$_db, super.$_table, super.$_typedResult);

  static $OrdersTable _orderIdTable(_$AppDatabase db) => db.orders
      .createAlias($_aliasNameGenerator(db.orderItems.orderId, db.orders.id));

  $$OrdersTableProcessedTableManager get orderId {
    final $_column = $_itemColumn<String>('order_id')!;

    final manager = $$OrdersTableTableManager($_db, $_db.orders)
        .filter((f) => f.id.sqlEquals($_column));
    final item = $_typedResult.readTableOrNull(_orderIdTable($_db));
    if (item == null) return manager;
    return ProcessedTableManager(
        manager.$state.copyWith(prefetchedData: [item]));
  }
}

class $$OrderItemsTableFilterComposer
    extends Composer<_$AppDatabase, $OrderItemsTable> {
  $$OrderItemsTableFilterComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  ColumnFilters<String> get id => $composableBuilder(
      column: $table.id, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get productId => $composableBuilder(
      column: $table.productId, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get productName => $composableBuilder(
      column: $table.productName, builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get quantity => $composableBuilder(
      column: $table.quantity, builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get unitPrice => $composableBuilder(
      column: $table.unitPrice, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get pack => $composableBuilder(
      column: $table.pack, builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get discount => $composableBuilder(
      column: $table.discount, builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get taxAmount => $composableBuilder(
      column: $table.taxAmount, builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get vatRatePct => $composableBuilder(
      column: $table.vatRatePct, builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get vatAmount => $composableBuilder(
      column: $table.vatAmount, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get notes => $composableBuilder(
      column: $table.notes, builder: (column) => ColumnFilters(column));

  ColumnFilters<int> get warrantyMonths => $composableBuilder(
      column: $table.warrantyMonths,
      builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get serials => $composableBuilder(
      column: $table.serials, builder: (column) => ColumnFilters(column));

  $$OrdersTableFilterComposer get orderId {
    final $$OrdersTableFilterComposer composer = $composerBuilder(
        composer: this,
        getCurrentColumn: (t) => t.orderId,
        referencedTable: $db.orders,
        getReferencedColumn: (t) => t.id,
        builder: (joinBuilder,
                {$addJoinBuilderToRootComposer,
                $removeJoinBuilderFromRootComposer}) =>
            $$OrdersTableFilterComposer(
              $db: $db,
              $table: $db.orders,
              $addJoinBuilderToRootComposer: $addJoinBuilderToRootComposer,
              joinBuilder: joinBuilder,
              $removeJoinBuilderFromRootComposer:
                  $removeJoinBuilderFromRootComposer,
            ));
    return composer;
  }
}

class $$OrderItemsTableOrderingComposer
    extends Composer<_$AppDatabase, $OrderItemsTable> {
  $$OrderItemsTableOrderingComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  ColumnOrderings<String> get id => $composableBuilder(
      column: $table.id, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get productId => $composableBuilder(
      column: $table.productId, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get productName => $composableBuilder(
      column: $table.productName, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get quantity => $composableBuilder(
      column: $table.quantity, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get unitPrice => $composableBuilder(
      column: $table.unitPrice, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get pack => $composableBuilder(
      column: $table.pack, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get discount => $composableBuilder(
      column: $table.discount, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get taxAmount => $composableBuilder(
      column: $table.taxAmount, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get vatRatePct => $composableBuilder(
      column: $table.vatRatePct, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get vatAmount => $composableBuilder(
      column: $table.vatAmount, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get notes => $composableBuilder(
      column: $table.notes, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<int> get warrantyMonths => $composableBuilder(
      column: $table.warrantyMonths,
      builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get serials => $composableBuilder(
      column: $table.serials, builder: (column) => ColumnOrderings(column));

  $$OrdersTableOrderingComposer get orderId {
    final $$OrdersTableOrderingComposer composer = $composerBuilder(
        composer: this,
        getCurrentColumn: (t) => t.orderId,
        referencedTable: $db.orders,
        getReferencedColumn: (t) => t.id,
        builder: (joinBuilder,
                {$addJoinBuilderToRootComposer,
                $removeJoinBuilderFromRootComposer}) =>
            $$OrdersTableOrderingComposer(
              $db: $db,
              $table: $db.orders,
              $addJoinBuilderToRootComposer: $addJoinBuilderToRootComposer,
              joinBuilder: joinBuilder,
              $removeJoinBuilderFromRootComposer:
                  $removeJoinBuilderFromRootComposer,
            ));
    return composer;
  }
}

class $$OrderItemsTableAnnotationComposer
    extends Composer<_$AppDatabase, $OrderItemsTable> {
  $$OrderItemsTableAnnotationComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  GeneratedColumn<String> get id =>
      $composableBuilder(column: $table.id, builder: (column) => column);

  GeneratedColumn<String> get productId =>
      $composableBuilder(column: $table.productId, builder: (column) => column);

  GeneratedColumn<String> get productName => $composableBuilder(
      column: $table.productName, builder: (column) => column);

  GeneratedColumn<double> get quantity =>
      $composableBuilder(column: $table.quantity, builder: (column) => column);

  GeneratedColumn<double> get unitPrice =>
      $composableBuilder(column: $table.unitPrice, builder: (column) => column);

  GeneratedColumn<String> get pack =>
      $composableBuilder(column: $table.pack, builder: (column) => column);

  GeneratedColumn<double> get discount =>
      $composableBuilder(column: $table.discount, builder: (column) => column);

  GeneratedColumn<double> get taxAmount =>
      $composableBuilder(column: $table.taxAmount, builder: (column) => column);

  GeneratedColumn<double> get vatRatePct => $composableBuilder(
      column: $table.vatRatePct, builder: (column) => column);

  GeneratedColumn<double> get vatAmount =>
      $composableBuilder(column: $table.vatAmount, builder: (column) => column);

  GeneratedColumn<String> get notes =>
      $composableBuilder(column: $table.notes, builder: (column) => column);

  GeneratedColumn<int> get warrantyMonths => $composableBuilder(
      column: $table.warrantyMonths, builder: (column) => column);

  GeneratedColumn<String> get serials =>
      $composableBuilder(column: $table.serials, builder: (column) => column);

  $$OrdersTableAnnotationComposer get orderId {
    final $$OrdersTableAnnotationComposer composer = $composerBuilder(
        composer: this,
        getCurrentColumn: (t) => t.orderId,
        referencedTable: $db.orders,
        getReferencedColumn: (t) => t.id,
        builder: (joinBuilder,
                {$addJoinBuilderToRootComposer,
                $removeJoinBuilderFromRootComposer}) =>
            $$OrdersTableAnnotationComposer(
              $db: $db,
              $table: $db.orders,
              $addJoinBuilderToRootComposer: $addJoinBuilderToRootComposer,
              joinBuilder: joinBuilder,
              $removeJoinBuilderFromRootComposer:
                  $removeJoinBuilderFromRootComposer,
            ));
    return composer;
  }
}

class $$OrderItemsTableTableManager extends RootTableManager<
    _$AppDatabase,
    $OrderItemsTable,
    OrderItem,
    $$OrderItemsTableFilterComposer,
    $$OrderItemsTableOrderingComposer,
    $$OrderItemsTableAnnotationComposer,
    $$OrderItemsTableCreateCompanionBuilder,
    $$OrderItemsTableUpdateCompanionBuilder,
    (OrderItem, $$OrderItemsTableReferences),
    OrderItem,
    PrefetchHooks Function({bool orderId})> {
  $$OrderItemsTableTableManager(_$AppDatabase db, $OrderItemsTable table)
      : super(TableManagerState(
          db: db,
          table: table,
          createFilteringComposer: () =>
              $$OrderItemsTableFilterComposer($db: db, $table: table),
          createOrderingComposer: () =>
              $$OrderItemsTableOrderingComposer($db: db, $table: table),
          createComputedFieldComposer: () =>
              $$OrderItemsTableAnnotationComposer($db: db, $table: table),
          updateCompanionCallback: ({
            Value<String> id = const Value.absent(),
            Value<String> orderId = const Value.absent(),
            Value<String> productId = const Value.absent(),
            Value<String> productName = const Value.absent(),
            Value<double> quantity = const Value.absent(),
            Value<double> unitPrice = const Value.absent(),
            Value<String?> pack = const Value.absent(),
            Value<double?> discount = const Value.absent(),
            Value<double?> taxAmount = const Value.absent(),
            Value<double> vatRatePct = const Value.absent(),
            Value<double> vatAmount = const Value.absent(),
            Value<String?> notes = const Value.absent(),
            Value<int?> warrantyMonths = const Value.absent(),
            Value<String?> serials = const Value.absent(),
            Value<int> rowid = const Value.absent(),
          }) =>
              OrderItemsCompanion(
            id: id,
            orderId: orderId,
            productId: productId,
            productName: productName,
            quantity: quantity,
            unitPrice: unitPrice,
            pack: pack,
            discount: discount,
            taxAmount: taxAmount,
            vatRatePct: vatRatePct,
            vatAmount: vatAmount,
            notes: notes,
            warrantyMonths: warrantyMonths,
            serials: serials,
            rowid: rowid,
          ),
          createCompanionCallback: ({
            required String id,
            required String orderId,
            required String productId,
            required String productName,
            required double quantity,
            required double unitPrice,
            Value<String?> pack = const Value.absent(),
            Value<double?> discount = const Value.absent(),
            Value<double?> taxAmount = const Value.absent(),
            Value<double> vatRatePct = const Value.absent(),
            Value<double> vatAmount = const Value.absent(),
            Value<String?> notes = const Value.absent(),
            Value<int?> warrantyMonths = const Value.absent(),
            Value<String?> serials = const Value.absent(),
            Value<int> rowid = const Value.absent(),
          }) =>
              OrderItemsCompanion.insert(
            id: id,
            orderId: orderId,
            productId: productId,
            productName: productName,
            quantity: quantity,
            unitPrice: unitPrice,
            pack: pack,
            discount: discount,
            taxAmount: taxAmount,
            vatRatePct: vatRatePct,
            vatAmount: vatAmount,
            notes: notes,
            warrantyMonths: warrantyMonths,
            serials: serials,
            rowid: rowid,
          ),
          withReferenceMapper: (p0) => p0
              .map((e) => (
                    e.readTable(table),
                    $$OrderItemsTableReferences(db, table, e)
                  ))
              .toList(),
          prefetchHooksCallback: ({orderId = false}) {
            return PrefetchHooks(
              db: db,
              explicitlyWatchedTables: [],
              addJoins: <
                  T extends TableManagerState<
                      dynamic,
                      dynamic,
                      dynamic,
                      dynamic,
                      dynamic,
                      dynamic,
                      dynamic,
                      dynamic,
                      dynamic,
                      dynamic,
                      dynamic>>(state) {
                if (orderId) {
                  state = state.withJoin(
                    currentTable: table,
                    currentColumn: table.orderId,
                    referencedTable:
                        $$OrderItemsTableReferences._orderIdTable(db),
                    referencedColumn:
                        $$OrderItemsTableReferences._orderIdTable(db).id,
                  ) as T;
                }

                return state;
              },
              getPrefetchedDataCallback: (items) async {
                return [];
              },
            );
          },
        ));
}

typedef $$OrderItemsTableProcessedTableManager = ProcessedTableManager<
    _$AppDatabase,
    $OrderItemsTable,
    OrderItem,
    $$OrderItemsTableFilterComposer,
    $$OrderItemsTableOrderingComposer,
    $$OrderItemsTableAnnotationComposer,
    $$OrderItemsTableCreateCompanionBuilder,
    $$OrderItemsTableUpdateCompanionBuilder,
    (OrderItem, $$OrderItemsTableReferences),
    OrderItem,
    PrefetchHooks Function({bool orderId})>;
typedef $$StockAdjustmentsTableCreateCompanionBuilder
    = StockAdjustmentsCompanion Function({
  required String id,
  required String sku,
  required double quantity,
  required String type,
  Value<String?> reasonCode,
  Value<String?> notes,
  Value<bool> isSynced,
  required DateTime createdAt,
  Value<int> rowid,
});
typedef $$StockAdjustmentsTableUpdateCompanionBuilder
    = StockAdjustmentsCompanion Function({
  Value<String> id,
  Value<String> sku,
  Value<double> quantity,
  Value<String> type,
  Value<String?> reasonCode,
  Value<String?> notes,
  Value<bool> isSynced,
  Value<DateTime> createdAt,
  Value<int> rowid,
});

class $$StockAdjustmentsTableFilterComposer
    extends Composer<_$AppDatabase, $StockAdjustmentsTable> {
  $$StockAdjustmentsTableFilterComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  ColumnFilters<String> get id => $composableBuilder(
      column: $table.id, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get sku => $composableBuilder(
      column: $table.sku, builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get quantity => $composableBuilder(
      column: $table.quantity, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get type => $composableBuilder(
      column: $table.type, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get reasonCode => $composableBuilder(
      column: $table.reasonCode, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get notes => $composableBuilder(
      column: $table.notes, builder: (column) => ColumnFilters(column));

  ColumnFilters<bool> get isSynced => $composableBuilder(
      column: $table.isSynced, builder: (column) => ColumnFilters(column));

  ColumnFilters<DateTime> get createdAt => $composableBuilder(
      column: $table.createdAt, builder: (column) => ColumnFilters(column));
}

class $$StockAdjustmentsTableOrderingComposer
    extends Composer<_$AppDatabase, $StockAdjustmentsTable> {
  $$StockAdjustmentsTableOrderingComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  ColumnOrderings<String> get id => $composableBuilder(
      column: $table.id, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get sku => $composableBuilder(
      column: $table.sku, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get quantity => $composableBuilder(
      column: $table.quantity, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get type => $composableBuilder(
      column: $table.type, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get reasonCode => $composableBuilder(
      column: $table.reasonCode, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get notes => $composableBuilder(
      column: $table.notes, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<bool> get isSynced => $composableBuilder(
      column: $table.isSynced, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<DateTime> get createdAt => $composableBuilder(
      column: $table.createdAt, builder: (column) => ColumnOrderings(column));
}

class $$StockAdjustmentsTableAnnotationComposer
    extends Composer<_$AppDatabase, $StockAdjustmentsTable> {
  $$StockAdjustmentsTableAnnotationComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  GeneratedColumn<String> get id =>
      $composableBuilder(column: $table.id, builder: (column) => column);

  GeneratedColumn<String> get sku =>
      $composableBuilder(column: $table.sku, builder: (column) => column);

  GeneratedColumn<double> get quantity =>
      $composableBuilder(column: $table.quantity, builder: (column) => column);

  GeneratedColumn<String> get type =>
      $composableBuilder(column: $table.type, builder: (column) => column);

  GeneratedColumn<String> get reasonCode => $composableBuilder(
      column: $table.reasonCode, builder: (column) => column);

  GeneratedColumn<String> get notes =>
      $composableBuilder(column: $table.notes, builder: (column) => column);

  GeneratedColumn<bool> get isSynced =>
      $composableBuilder(column: $table.isSynced, builder: (column) => column);

  GeneratedColumn<DateTime> get createdAt =>
      $composableBuilder(column: $table.createdAt, builder: (column) => column);
}

class $$StockAdjustmentsTableTableManager extends RootTableManager<
    _$AppDatabase,
    $StockAdjustmentsTable,
    StockAdjustment,
    $$StockAdjustmentsTableFilterComposer,
    $$StockAdjustmentsTableOrderingComposer,
    $$StockAdjustmentsTableAnnotationComposer,
    $$StockAdjustmentsTableCreateCompanionBuilder,
    $$StockAdjustmentsTableUpdateCompanionBuilder,
    (
      StockAdjustment,
      BaseReferences<_$AppDatabase, $StockAdjustmentsTable, StockAdjustment>
    ),
    StockAdjustment,
    PrefetchHooks Function()> {
  $$StockAdjustmentsTableTableManager(
      _$AppDatabase db, $StockAdjustmentsTable table)
      : super(TableManagerState(
          db: db,
          table: table,
          createFilteringComposer: () =>
              $$StockAdjustmentsTableFilterComposer($db: db, $table: table),
          createOrderingComposer: () =>
              $$StockAdjustmentsTableOrderingComposer($db: db, $table: table),
          createComputedFieldComposer: () =>
              $$StockAdjustmentsTableAnnotationComposer($db: db, $table: table),
          updateCompanionCallback: ({
            Value<String> id = const Value.absent(),
            Value<String> sku = const Value.absent(),
            Value<double> quantity = const Value.absent(),
            Value<String> type = const Value.absent(),
            Value<String?> reasonCode = const Value.absent(),
            Value<String?> notes = const Value.absent(),
            Value<bool> isSynced = const Value.absent(),
            Value<DateTime> createdAt = const Value.absent(),
            Value<int> rowid = const Value.absent(),
          }) =>
              StockAdjustmentsCompanion(
            id: id,
            sku: sku,
            quantity: quantity,
            type: type,
            reasonCode: reasonCode,
            notes: notes,
            isSynced: isSynced,
            createdAt: createdAt,
            rowid: rowid,
          ),
          createCompanionCallback: ({
            required String id,
            required String sku,
            required double quantity,
            required String type,
            Value<String?> reasonCode = const Value.absent(),
            Value<String?> notes = const Value.absent(),
            Value<bool> isSynced = const Value.absent(),
            required DateTime createdAt,
            Value<int> rowid = const Value.absent(),
          }) =>
              StockAdjustmentsCompanion.insert(
            id: id,
            sku: sku,
            quantity: quantity,
            type: type,
            reasonCode: reasonCode,
            notes: notes,
            isSynced: isSynced,
            createdAt: createdAt,
            rowid: rowid,
          ),
          withReferenceMapper: (p0) => p0
              .map((e) => (e.readTable(table), BaseReferences(db, table, e)))
              .toList(),
          prefetchHooksCallback: null,
        ));
}

typedef $$StockAdjustmentsTableProcessedTableManager = ProcessedTableManager<
    _$AppDatabase,
    $StockAdjustmentsTable,
    StockAdjustment,
    $$StockAdjustmentsTableFilterComposer,
    $$StockAdjustmentsTableOrderingComposer,
    $$StockAdjustmentsTableAnnotationComposer,
    $$StockAdjustmentsTableCreateCompanionBuilder,
    $$StockAdjustmentsTableUpdateCompanionBuilder,
    (
      StockAdjustment,
      BaseReferences<_$AppDatabase, $StockAdjustmentsTable, StockAdjustment>
    ),
    StockAdjustment,
    PrefetchHooks Function()>;
typedef $$TillShiftsTableCreateCompanionBuilder = TillShiftsCompanion Function({
  required String id,
  required String staffId,
  required DateTime openedAt,
  required double openingCash,
  Value<DateTime?> closedAt,
  Value<double?> countedCash,
  Value<String?> note,
  Value<double?> expectedCash,
  Value<double?> difference,
  Value<bool> openSynced,
  Value<bool> closeSynced,
  Value<int> rowid,
});
typedef $$TillShiftsTableUpdateCompanionBuilder = TillShiftsCompanion Function({
  Value<String> id,
  Value<String> staffId,
  Value<DateTime> openedAt,
  Value<double> openingCash,
  Value<DateTime?> closedAt,
  Value<double?> countedCash,
  Value<String?> note,
  Value<double?> expectedCash,
  Value<double?> difference,
  Value<bool> openSynced,
  Value<bool> closeSynced,
  Value<int> rowid,
});

class $$TillShiftsTableFilterComposer
    extends Composer<_$AppDatabase, $TillShiftsTable> {
  $$TillShiftsTableFilterComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  ColumnFilters<String> get id => $composableBuilder(
      column: $table.id, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get staffId => $composableBuilder(
      column: $table.staffId, builder: (column) => ColumnFilters(column));

  ColumnFilters<DateTime> get openedAt => $composableBuilder(
      column: $table.openedAt, builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get openingCash => $composableBuilder(
      column: $table.openingCash, builder: (column) => ColumnFilters(column));

  ColumnFilters<DateTime> get closedAt => $composableBuilder(
      column: $table.closedAt, builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get countedCash => $composableBuilder(
      column: $table.countedCash, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get note => $composableBuilder(
      column: $table.note, builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get expectedCash => $composableBuilder(
      column: $table.expectedCash, builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get difference => $composableBuilder(
      column: $table.difference, builder: (column) => ColumnFilters(column));

  ColumnFilters<bool> get openSynced => $composableBuilder(
      column: $table.openSynced, builder: (column) => ColumnFilters(column));

  ColumnFilters<bool> get closeSynced => $composableBuilder(
      column: $table.closeSynced, builder: (column) => ColumnFilters(column));
}

class $$TillShiftsTableOrderingComposer
    extends Composer<_$AppDatabase, $TillShiftsTable> {
  $$TillShiftsTableOrderingComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  ColumnOrderings<String> get id => $composableBuilder(
      column: $table.id, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get staffId => $composableBuilder(
      column: $table.staffId, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<DateTime> get openedAt => $composableBuilder(
      column: $table.openedAt, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get openingCash => $composableBuilder(
      column: $table.openingCash, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<DateTime> get closedAt => $composableBuilder(
      column: $table.closedAt, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get countedCash => $composableBuilder(
      column: $table.countedCash, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get note => $composableBuilder(
      column: $table.note, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get expectedCash => $composableBuilder(
      column: $table.expectedCash,
      builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get difference => $composableBuilder(
      column: $table.difference, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<bool> get openSynced => $composableBuilder(
      column: $table.openSynced, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<bool> get closeSynced => $composableBuilder(
      column: $table.closeSynced, builder: (column) => ColumnOrderings(column));
}

class $$TillShiftsTableAnnotationComposer
    extends Composer<_$AppDatabase, $TillShiftsTable> {
  $$TillShiftsTableAnnotationComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  GeneratedColumn<String> get id =>
      $composableBuilder(column: $table.id, builder: (column) => column);

  GeneratedColumn<String> get staffId =>
      $composableBuilder(column: $table.staffId, builder: (column) => column);

  GeneratedColumn<DateTime> get openedAt =>
      $composableBuilder(column: $table.openedAt, builder: (column) => column);

  GeneratedColumn<double> get openingCash => $composableBuilder(
      column: $table.openingCash, builder: (column) => column);

  GeneratedColumn<DateTime> get closedAt =>
      $composableBuilder(column: $table.closedAt, builder: (column) => column);

  GeneratedColumn<double> get countedCash => $composableBuilder(
      column: $table.countedCash, builder: (column) => column);

  GeneratedColumn<String> get note =>
      $composableBuilder(column: $table.note, builder: (column) => column);

  GeneratedColumn<double> get expectedCash => $composableBuilder(
      column: $table.expectedCash, builder: (column) => column);

  GeneratedColumn<double> get difference => $composableBuilder(
      column: $table.difference, builder: (column) => column);

  GeneratedColumn<bool> get openSynced => $composableBuilder(
      column: $table.openSynced, builder: (column) => column);

  GeneratedColumn<bool> get closeSynced => $composableBuilder(
      column: $table.closeSynced, builder: (column) => column);
}

class $$TillShiftsTableTableManager extends RootTableManager<
    _$AppDatabase,
    $TillShiftsTable,
    TillShift,
    $$TillShiftsTableFilterComposer,
    $$TillShiftsTableOrderingComposer,
    $$TillShiftsTableAnnotationComposer,
    $$TillShiftsTableCreateCompanionBuilder,
    $$TillShiftsTableUpdateCompanionBuilder,
    (TillShift, BaseReferences<_$AppDatabase, $TillShiftsTable, TillShift>),
    TillShift,
    PrefetchHooks Function()> {
  $$TillShiftsTableTableManager(_$AppDatabase db, $TillShiftsTable table)
      : super(TableManagerState(
          db: db,
          table: table,
          createFilteringComposer: () =>
              $$TillShiftsTableFilterComposer($db: db, $table: table),
          createOrderingComposer: () =>
              $$TillShiftsTableOrderingComposer($db: db, $table: table),
          createComputedFieldComposer: () =>
              $$TillShiftsTableAnnotationComposer($db: db, $table: table),
          updateCompanionCallback: ({
            Value<String> id = const Value.absent(),
            Value<String> staffId = const Value.absent(),
            Value<DateTime> openedAt = const Value.absent(),
            Value<double> openingCash = const Value.absent(),
            Value<DateTime?> closedAt = const Value.absent(),
            Value<double?> countedCash = const Value.absent(),
            Value<String?> note = const Value.absent(),
            Value<double?> expectedCash = const Value.absent(),
            Value<double?> difference = const Value.absent(),
            Value<bool> openSynced = const Value.absent(),
            Value<bool> closeSynced = const Value.absent(),
            Value<int> rowid = const Value.absent(),
          }) =>
              TillShiftsCompanion(
            id: id,
            staffId: staffId,
            openedAt: openedAt,
            openingCash: openingCash,
            closedAt: closedAt,
            countedCash: countedCash,
            note: note,
            expectedCash: expectedCash,
            difference: difference,
            openSynced: openSynced,
            closeSynced: closeSynced,
            rowid: rowid,
          ),
          createCompanionCallback: ({
            required String id,
            required String staffId,
            required DateTime openedAt,
            required double openingCash,
            Value<DateTime?> closedAt = const Value.absent(),
            Value<double?> countedCash = const Value.absent(),
            Value<String?> note = const Value.absent(),
            Value<double?> expectedCash = const Value.absent(),
            Value<double?> difference = const Value.absent(),
            Value<bool> openSynced = const Value.absent(),
            Value<bool> closeSynced = const Value.absent(),
            Value<int> rowid = const Value.absent(),
          }) =>
              TillShiftsCompanion.insert(
            id: id,
            staffId: staffId,
            openedAt: openedAt,
            openingCash: openingCash,
            closedAt: closedAt,
            countedCash: countedCash,
            note: note,
            expectedCash: expectedCash,
            difference: difference,
            openSynced: openSynced,
            closeSynced: closeSynced,
            rowid: rowid,
          ),
          withReferenceMapper: (p0) => p0
              .map((e) => (e.readTable(table), BaseReferences(db, table, e)))
              .toList(),
          prefetchHooksCallback: null,
        ));
}

typedef $$TillShiftsTableProcessedTableManager = ProcessedTableManager<
    _$AppDatabase,
    $TillShiftsTable,
    TillShift,
    $$TillShiftsTableFilterComposer,
    $$TillShiftsTableOrderingComposer,
    $$TillShiftsTableAnnotationComposer,
    $$TillShiftsTableCreateCompanionBuilder,
    $$TillShiftsTableUpdateCompanionBuilder,
    (TillShift, BaseReferences<_$AppDatabase, $TillShiftsTable, TillShift>),
    TillShift,
    PrefetchHooks Function()>;
typedef $$TillCustomersTableCreateCompanionBuilder = TillCustomersCompanion
    Function({
  required String id,
  required String code,
  required String nameEn,
  required String nameBn,
  required String phone,
  required double due,
  Value<int> rowid,
});
typedef $$TillCustomersTableUpdateCompanionBuilder = TillCustomersCompanion
    Function({
  Value<String> id,
  Value<String> code,
  Value<String> nameEn,
  Value<String> nameBn,
  Value<String> phone,
  Value<double> due,
  Value<int> rowid,
});

class $$TillCustomersTableFilterComposer
    extends Composer<_$AppDatabase, $TillCustomersTable> {
  $$TillCustomersTableFilterComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  ColumnFilters<String> get id => $composableBuilder(
      column: $table.id, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get code => $composableBuilder(
      column: $table.code, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get nameEn => $composableBuilder(
      column: $table.nameEn, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get nameBn => $composableBuilder(
      column: $table.nameBn, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get phone => $composableBuilder(
      column: $table.phone, builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get due => $composableBuilder(
      column: $table.due, builder: (column) => ColumnFilters(column));
}

class $$TillCustomersTableOrderingComposer
    extends Composer<_$AppDatabase, $TillCustomersTable> {
  $$TillCustomersTableOrderingComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  ColumnOrderings<String> get id => $composableBuilder(
      column: $table.id, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get code => $composableBuilder(
      column: $table.code, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get nameEn => $composableBuilder(
      column: $table.nameEn, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get nameBn => $composableBuilder(
      column: $table.nameBn, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get phone => $composableBuilder(
      column: $table.phone, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get due => $composableBuilder(
      column: $table.due, builder: (column) => ColumnOrderings(column));
}

class $$TillCustomersTableAnnotationComposer
    extends Composer<_$AppDatabase, $TillCustomersTable> {
  $$TillCustomersTableAnnotationComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  GeneratedColumn<String> get id =>
      $composableBuilder(column: $table.id, builder: (column) => column);

  GeneratedColumn<String> get code =>
      $composableBuilder(column: $table.code, builder: (column) => column);

  GeneratedColumn<String> get nameEn =>
      $composableBuilder(column: $table.nameEn, builder: (column) => column);

  GeneratedColumn<String> get nameBn =>
      $composableBuilder(column: $table.nameBn, builder: (column) => column);

  GeneratedColumn<String> get phone =>
      $composableBuilder(column: $table.phone, builder: (column) => column);

  GeneratedColumn<double> get due =>
      $composableBuilder(column: $table.due, builder: (column) => column);
}

class $$TillCustomersTableTableManager extends RootTableManager<
    _$AppDatabase,
    $TillCustomersTable,
    TillCustomerRow,
    $$TillCustomersTableFilterComposer,
    $$TillCustomersTableOrderingComposer,
    $$TillCustomersTableAnnotationComposer,
    $$TillCustomersTableCreateCompanionBuilder,
    $$TillCustomersTableUpdateCompanionBuilder,
    (
      TillCustomerRow,
      BaseReferences<_$AppDatabase, $TillCustomersTable, TillCustomerRow>
    ),
    TillCustomerRow,
    PrefetchHooks Function()> {
  $$TillCustomersTableTableManager(_$AppDatabase db, $TillCustomersTable table)
      : super(TableManagerState(
          db: db,
          table: table,
          createFilteringComposer: () =>
              $$TillCustomersTableFilterComposer($db: db, $table: table),
          createOrderingComposer: () =>
              $$TillCustomersTableOrderingComposer($db: db, $table: table),
          createComputedFieldComposer: () =>
              $$TillCustomersTableAnnotationComposer($db: db, $table: table),
          updateCompanionCallback: ({
            Value<String> id = const Value.absent(),
            Value<String> code = const Value.absent(),
            Value<String> nameEn = const Value.absent(),
            Value<String> nameBn = const Value.absent(),
            Value<String> phone = const Value.absent(),
            Value<double> due = const Value.absent(),
            Value<int> rowid = const Value.absent(),
          }) =>
              TillCustomersCompanion(
            id: id,
            code: code,
            nameEn: nameEn,
            nameBn: nameBn,
            phone: phone,
            due: due,
            rowid: rowid,
          ),
          createCompanionCallback: ({
            required String id,
            required String code,
            required String nameEn,
            required String nameBn,
            required String phone,
            required double due,
            Value<int> rowid = const Value.absent(),
          }) =>
              TillCustomersCompanion.insert(
            id: id,
            code: code,
            nameEn: nameEn,
            nameBn: nameBn,
            phone: phone,
            due: due,
            rowid: rowid,
          ),
          withReferenceMapper: (p0) => p0
              .map((e) => (e.readTable(table), BaseReferences(db, table, e)))
              .toList(),
          prefetchHooksCallback: null,
        ));
}

typedef $$TillCustomersTableProcessedTableManager = ProcessedTableManager<
    _$AppDatabase,
    $TillCustomersTable,
    TillCustomerRow,
    $$TillCustomersTableFilterComposer,
    $$TillCustomersTableOrderingComposer,
    $$TillCustomersTableAnnotationComposer,
    $$TillCustomersTableCreateCompanionBuilder,
    $$TillCustomersTableUpdateCompanionBuilder,
    (
      TillCustomerRow,
      BaseReferences<_$AppDatabase, $TillCustomersTable, TillCustomerRow>
    ),
    TillCustomerRow,
    PrefetchHooks Function()>;
typedef $$CatalogCategoriesTableCreateCompanionBuilder
    = CatalogCategoriesCompanion Function({
  required String id,
  required String name,
  Value<int> rowid,
});
typedef $$CatalogCategoriesTableUpdateCompanionBuilder
    = CatalogCategoriesCompanion Function({
  Value<String> id,
  Value<String> name,
  Value<int> rowid,
});

class $$CatalogCategoriesTableFilterComposer
    extends Composer<_$AppDatabase, $CatalogCategoriesTable> {
  $$CatalogCategoriesTableFilterComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  ColumnFilters<String> get id => $composableBuilder(
      column: $table.id, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get name => $composableBuilder(
      column: $table.name, builder: (column) => ColumnFilters(column));
}

class $$CatalogCategoriesTableOrderingComposer
    extends Composer<_$AppDatabase, $CatalogCategoriesTable> {
  $$CatalogCategoriesTableOrderingComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  ColumnOrderings<String> get id => $composableBuilder(
      column: $table.id, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get name => $composableBuilder(
      column: $table.name, builder: (column) => ColumnOrderings(column));
}

class $$CatalogCategoriesTableAnnotationComposer
    extends Composer<_$AppDatabase, $CatalogCategoriesTable> {
  $$CatalogCategoriesTableAnnotationComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  GeneratedColumn<String> get id =>
      $composableBuilder(column: $table.id, builder: (column) => column);

  GeneratedColumn<String> get name =>
      $composableBuilder(column: $table.name, builder: (column) => column);
}

class $$CatalogCategoriesTableTableManager extends RootTableManager<
    _$AppDatabase,
    $CatalogCategoriesTable,
    CatalogCategory,
    $$CatalogCategoriesTableFilterComposer,
    $$CatalogCategoriesTableOrderingComposer,
    $$CatalogCategoriesTableAnnotationComposer,
    $$CatalogCategoriesTableCreateCompanionBuilder,
    $$CatalogCategoriesTableUpdateCompanionBuilder,
    (
      CatalogCategory,
      BaseReferences<_$AppDatabase, $CatalogCategoriesTable, CatalogCategory>
    ),
    CatalogCategory,
    PrefetchHooks Function()> {
  $$CatalogCategoriesTableTableManager(
      _$AppDatabase db, $CatalogCategoriesTable table)
      : super(TableManagerState(
          db: db,
          table: table,
          createFilteringComposer: () =>
              $$CatalogCategoriesTableFilterComposer($db: db, $table: table),
          createOrderingComposer: () =>
              $$CatalogCategoriesTableOrderingComposer($db: db, $table: table),
          createComputedFieldComposer: () =>
              $$CatalogCategoriesTableAnnotationComposer(
                  $db: db, $table: table),
          updateCompanionCallback: ({
            Value<String> id = const Value.absent(),
            Value<String> name = const Value.absent(),
            Value<int> rowid = const Value.absent(),
          }) =>
              CatalogCategoriesCompanion(
            id: id,
            name: name,
            rowid: rowid,
          ),
          createCompanionCallback: ({
            required String id,
            required String name,
            Value<int> rowid = const Value.absent(),
          }) =>
              CatalogCategoriesCompanion.insert(
            id: id,
            name: name,
            rowid: rowid,
          ),
          withReferenceMapper: (p0) => p0
              .map((e) => (e.readTable(table), BaseReferences(db, table, e)))
              .toList(),
          prefetchHooksCallback: null,
        ));
}

typedef $$CatalogCategoriesTableProcessedTableManager = ProcessedTableManager<
    _$AppDatabase,
    $CatalogCategoriesTable,
    CatalogCategory,
    $$CatalogCategoriesTableFilterComposer,
    $$CatalogCategoriesTableOrderingComposer,
    $$CatalogCategoriesTableAnnotationComposer,
    $$CatalogCategoriesTableCreateCompanionBuilder,
    $$CatalogCategoriesTableUpdateCompanionBuilder,
    (
      CatalogCategory,
      BaseReferences<_$AppDatabase, $CatalogCategoriesTable, CatalogCategory>
    ),
    CatalogCategory,
    PrefetchHooks Function()>;
typedef $$HeldSalesTableCreateCompanionBuilder = HeldSalesCompanion Function({
  required String id,
  Value<String> tenant,
  Value<String> branch,
  Value<String> username,
  required DateTime heldAt,
  Value<String> note,
  Value<String?> draft,
  Value<String> lines,
  Value<double> total,
  Value<int> items,
  Value<int> rowid,
});
typedef $$HeldSalesTableUpdateCompanionBuilder = HeldSalesCompanion Function({
  Value<String> id,
  Value<String> tenant,
  Value<String> branch,
  Value<String> username,
  Value<DateTime> heldAt,
  Value<String> note,
  Value<String?> draft,
  Value<String> lines,
  Value<double> total,
  Value<int> items,
  Value<int> rowid,
});

class $$HeldSalesTableFilterComposer
    extends Composer<_$AppDatabase, $HeldSalesTable> {
  $$HeldSalesTableFilterComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  ColumnFilters<String> get id => $composableBuilder(
      column: $table.id, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get tenant => $composableBuilder(
      column: $table.tenant, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get branch => $composableBuilder(
      column: $table.branch, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get username => $composableBuilder(
      column: $table.username, builder: (column) => ColumnFilters(column));

  ColumnFilters<DateTime> get heldAt => $composableBuilder(
      column: $table.heldAt, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get note => $composableBuilder(
      column: $table.note, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get draft => $composableBuilder(
      column: $table.draft, builder: (column) => ColumnFilters(column));

  ColumnFilters<String> get lines => $composableBuilder(
      column: $table.lines, builder: (column) => ColumnFilters(column));

  ColumnFilters<double> get total => $composableBuilder(
      column: $table.total, builder: (column) => ColumnFilters(column));

  ColumnFilters<int> get items => $composableBuilder(
      column: $table.items, builder: (column) => ColumnFilters(column));
}

class $$HeldSalesTableOrderingComposer
    extends Composer<_$AppDatabase, $HeldSalesTable> {
  $$HeldSalesTableOrderingComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  ColumnOrderings<String> get id => $composableBuilder(
      column: $table.id, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get tenant => $composableBuilder(
      column: $table.tenant, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get branch => $composableBuilder(
      column: $table.branch, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get username => $composableBuilder(
      column: $table.username, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<DateTime> get heldAt => $composableBuilder(
      column: $table.heldAt, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get note => $composableBuilder(
      column: $table.note, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get draft => $composableBuilder(
      column: $table.draft, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<String> get lines => $composableBuilder(
      column: $table.lines, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<double> get total => $composableBuilder(
      column: $table.total, builder: (column) => ColumnOrderings(column));

  ColumnOrderings<int> get items => $composableBuilder(
      column: $table.items, builder: (column) => ColumnOrderings(column));
}

class $$HeldSalesTableAnnotationComposer
    extends Composer<_$AppDatabase, $HeldSalesTable> {
  $$HeldSalesTableAnnotationComposer({
    required super.$db,
    required super.$table,
    super.joinBuilder,
    super.$addJoinBuilderToRootComposer,
    super.$removeJoinBuilderFromRootComposer,
  });
  GeneratedColumn<String> get id =>
      $composableBuilder(column: $table.id, builder: (column) => column);

  GeneratedColumn<String> get tenant =>
      $composableBuilder(column: $table.tenant, builder: (column) => column);

  GeneratedColumn<String> get branch =>
      $composableBuilder(column: $table.branch, builder: (column) => column);

  GeneratedColumn<String> get username =>
      $composableBuilder(column: $table.username, builder: (column) => column);

  GeneratedColumn<DateTime> get heldAt =>
      $composableBuilder(column: $table.heldAt, builder: (column) => column);

  GeneratedColumn<String> get note =>
      $composableBuilder(column: $table.note, builder: (column) => column);

  GeneratedColumn<String> get draft =>
      $composableBuilder(column: $table.draft, builder: (column) => column);

  GeneratedColumn<String> get lines =>
      $composableBuilder(column: $table.lines, builder: (column) => column);

  GeneratedColumn<double> get total =>
      $composableBuilder(column: $table.total, builder: (column) => column);

  GeneratedColumn<int> get items =>
      $composableBuilder(column: $table.items, builder: (column) => column);
}

class $$HeldSalesTableTableManager extends RootTableManager<
    _$AppDatabase,
    $HeldSalesTable,
    HeldSaleRow,
    $$HeldSalesTableFilterComposer,
    $$HeldSalesTableOrderingComposer,
    $$HeldSalesTableAnnotationComposer,
    $$HeldSalesTableCreateCompanionBuilder,
    $$HeldSalesTableUpdateCompanionBuilder,
    (HeldSaleRow, BaseReferences<_$AppDatabase, $HeldSalesTable, HeldSaleRow>),
    HeldSaleRow,
    PrefetchHooks Function()> {
  $$HeldSalesTableTableManager(_$AppDatabase db, $HeldSalesTable table)
      : super(TableManagerState(
          db: db,
          table: table,
          createFilteringComposer: () =>
              $$HeldSalesTableFilterComposer($db: db, $table: table),
          createOrderingComposer: () =>
              $$HeldSalesTableOrderingComposer($db: db, $table: table),
          createComputedFieldComposer: () =>
              $$HeldSalesTableAnnotationComposer($db: db, $table: table),
          updateCompanionCallback: ({
            Value<String> id = const Value.absent(),
            Value<String> tenant = const Value.absent(),
            Value<String> branch = const Value.absent(),
            Value<String> username = const Value.absent(),
            Value<DateTime> heldAt = const Value.absent(),
            Value<String> note = const Value.absent(),
            Value<String?> draft = const Value.absent(),
            Value<String> lines = const Value.absent(),
            Value<double> total = const Value.absent(),
            Value<int> items = const Value.absent(),
            Value<int> rowid = const Value.absent(),
          }) =>
              HeldSalesCompanion(
            id: id,
            tenant: tenant,
            branch: branch,
            username: username,
            heldAt: heldAt,
            note: note,
            draft: draft,
            lines: lines,
            total: total,
            items: items,
            rowid: rowid,
          ),
          createCompanionCallback: ({
            required String id,
            Value<String> tenant = const Value.absent(),
            Value<String> branch = const Value.absent(),
            Value<String> username = const Value.absent(),
            required DateTime heldAt,
            Value<String> note = const Value.absent(),
            Value<String?> draft = const Value.absent(),
            Value<String> lines = const Value.absent(),
            Value<double> total = const Value.absent(),
            Value<int> items = const Value.absent(),
            Value<int> rowid = const Value.absent(),
          }) =>
              HeldSalesCompanion.insert(
            id: id,
            tenant: tenant,
            branch: branch,
            username: username,
            heldAt: heldAt,
            note: note,
            draft: draft,
            lines: lines,
            total: total,
            items: items,
            rowid: rowid,
          ),
          withReferenceMapper: (p0) => p0
              .map((e) => (e.readTable(table), BaseReferences(db, table, e)))
              .toList(),
          prefetchHooksCallback: null,
        ));
}

typedef $$HeldSalesTableProcessedTableManager = ProcessedTableManager<
    _$AppDatabase,
    $HeldSalesTable,
    HeldSaleRow,
    $$HeldSalesTableFilterComposer,
    $$HeldSalesTableOrderingComposer,
    $$HeldSalesTableAnnotationComposer,
    $$HeldSalesTableCreateCompanionBuilder,
    $$HeldSalesTableUpdateCompanionBuilder,
    (HeldSaleRow, BaseReferences<_$AppDatabase, $HeldSalesTable, HeldSaleRow>),
    HeldSaleRow,
    PrefetchHooks Function()>;

class $AppDatabaseManager {
  final _$AppDatabase _db;
  $AppDatabaseManager(this._db);
  $$ProductsTableTableManager get products =>
      $$ProductsTableTableManager(_db, _db.products);
  $$CartItemsTableTableManager get cartItems =>
      $$CartItemsTableTableManager(_db, _db.cartItems);
  $$OrdersTableTableManager get orders =>
      $$OrdersTableTableManager(_db, _db.orders);
  $$OrderItemsTableTableManager get orderItems =>
      $$OrderItemsTableTableManager(_db, _db.orderItems);
  $$StockAdjustmentsTableTableManager get stockAdjustments =>
      $$StockAdjustmentsTableTableManager(_db, _db.stockAdjustments);
  $$TillShiftsTableTableManager get tillShifts =>
      $$TillShiftsTableTableManager(_db, _db.tillShifts);
  $$TillCustomersTableTableManager get tillCustomers =>
      $$TillCustomersTableTableManager(_db, _db.tillCustomers);
  $$CatalogCategoriesTableTableManager get catalogCategories =>
      $$CatalogCategoriesTableTableManager(_db, _db.catalogCategories);
  $$HeldSalesTableTableManager get heldSales =>
      $$HeldSalesTableTableManager(_db, _db.heldSales);
}
