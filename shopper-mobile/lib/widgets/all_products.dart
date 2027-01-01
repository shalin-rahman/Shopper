import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';

import '../core/bloc/products/products_bloc.dart';
import '../domain/entities/product.dart';

/// The state of [ProductsBloc], but with every product saved on this phone: the
/// bloc may hold only the last search or category, which is no basis for totals.
class AllProducts extends StatefulWidget {
  final Widget Function(BuildContext context, ProductsState state) builder;

  const AllProducts({super.key, required this.builder});

  @override
  State<AllProducts> createState() => _AllProductsState();
}

class _AllProductsState extends State<AllProducts> {
  List<Product> _all = const [];

  @override
  void initState() {
    super.initState();
    _read();
  }

  Future<void> _read() async {
    final saved = context.read<ProductsBloc>().savedProducts;
    if (saved == null) return;
    try {
      final all = await saved();
      if (mounted) setState(() => _all = all);
    } catch (_) {
      // An unreadable database: the bloc's list is what there is.
    }
  }

  @override
  Widget build(BuildContext context) {
    return BlocConsumer<ProductsBloc, ProductsState>(
      listener: (_, __) => _read(),
      builder: (context, state) => widget.builder(
        context,
        state is ProductsLoadSuccess && _all.isNotEmpty ? ProductsLoadSuccess(products: _all) : state,
      ),
    );
  }
}
