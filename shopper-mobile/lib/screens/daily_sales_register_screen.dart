import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';

import '../core/bloc/orders/orders_bloc.dart';
import '../core/bloc/printer/printer_bloc.dart';
import '../domain/entities/order.dart';
import '../domain/repositories/order_repository.dart';
import '../widgets/index.dart';
import '../core/design_system.dart';
import '../core/localized_text.dart';

class DailySalesRegisterScreen extends StatefulWidget {
  const DailySalesRegisterScreen({super.key});

  @override
  State<DailySalesRegisterScreen> createState() => _DailySalesRegisterScreenState();
}

class _DailySalesRegisterScreenState extends State<DailySalesRegisterScreen> {
  @override
  void initState() {
    super.initState();
    context.read<OrdersBloc>().add(const OrdersLoaded());
  }

  String _formatReceipt(Order order) {
    final buffer = StringBuffer();
    buffer.writeln('SHOPPER POS');
    buffer.writeln('Order: ${order.orderNumber}');
    if (order.customerName != null && order.customerName!.isNotEmpty) {
      buffer.writeln('Customer: ${order.customerName}');
    }
    buffer.writeln('--------------------------------');
    for (final item in order.items) {
      buffer.writeln(item.productName);
      buffer.writeln(
        '  ${item.quantityText} x ${item.countPrice.toStringAsFixed(2)} = ${item.total.toStringAsFixed(2)}',
      );
    }
    buffer.writeln('--------------------------------');
    buffer.writeln('Subtotal: ${order.subtotal.toStringAsFixed(2)}');
    buffer.writeln('VAT: ${(order.taxAmount ?? 0).toStringAsFixed(2)}');
    if (order.rounding != 0) buffer.writeln('Rounding: ${order.rounding.toStringAsFixed(2)}');
    buffer.writeln('Total: ${order.total.toStringAsFixed(2)}');
    buffer.writeln('');
    buffer.writeln('');
    return buffer.toString();
  }

  // Sales the server refused. They are never deleted from here.
  Widget _buildRejected(
    AppLocalizations l10n,
    List<({SyncRejection reason, Order order})> rejected,
  ) {
    return ShopperCard(
      padding: const EdgeInsets.all(kSpacing16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Text(
            l10n.syncRejected(rejected.length),
            style: kBodyMedium.copyWith(color: kErrorColor, fontWeight: FontWeight.w900),
          ),
          for (final r in rejected)
            Padding(
              key: Key('rejected-${r.order.id}'),
              padding: const EdgeInsets.only(top: kSpacing12),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.start,
                children: [
                  Text(r.order.orderNumber, style: kBodyMedium.copyWith(fontWeight: FontWeight.bold)),
                  Text('৳${r.order.total.toStringAsFixed(2)}', style: kBodyMedium),
                  Text(
                    errorText(l10n, r.reason.message),
                    style: kBodySmall,
                  ),
                ],
              ),
            ),
          const SizedBox(height: kSpacing12),
          ShopperPrimaryButton(
            text: l10n.retry,
            onPressed: () => context.read<OrdersBloc>().add(const OrdersSyncRequested()),
          ),
        ],
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;

    return ShopperScreen(
      title: l10n.salesRegister,
      actions: [
        IconButton(
          icon: const Icon(Icons.sync),
          tooltip: l10n.syncNow,
          onPressed: () => context.read<OrdersBloc>().add(const OrdersSyncRequested()),
        ),
      ],
      body: BlocConsumer<OrdersBloc, OrdersState>(
        listener: (context, state) {
          if (state is OrdersSyncSuccess) {
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(content: Text(l10n.syncComplete)),
            );
          } else if (state is OrdersSyncPartial) {
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(content: Text(l10n.syncRejected(state.result.rejected.length))),
            );
          } else if (state is OrdersError) {
            ScaffoldMessenger.of(context).showSnackBar(
              SnackBar(content: Text(errorText(l10n, state.message))),
            );
          }
        },
        builder: (context, state) {
          if (state is OrdersLoading) {
            return const Center(child: ShopperLoadingIndicator());
          } else if (state is OrdersLoadSuccess) {
            final orders = state.orders;
            if (orders.isEmpty) {
              return ShopperEmptyState(
                title: l10n.noSalesTitle,
                icon: Icons.receipt_long_outlined,
                message: l10n.noSalesMessage,
              );
            }

            final waiting = {
              for (final o in orders)
                if (!o.isSynced) o.id: o,
            };
            final rejected = [
              for (final r in state.rejected)
                if (waiting[r.localId] case final order?) (reason: r, order: order),
            ];
            final top = rejected.isEmpty ? 0 : 1;

            return ListView.separated(
              padding: const EdgeInsets.all(kSpacing16),
              itemCount: orders.length + top,
              separatorBuilder: (context, index) => const SizedBox(height: kSpacing12),
              itemBuilder: (context, index) {
                if (index < top) return _buildRejected(l10n, rejected);
                final order = orders[index - top];
                final isSynced = order.isSynced;

                return ShopperCard(
                  padding: const EdgeInsets.all(kSpacing16),
                  child: Column(
                    children: [
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Expanded(
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(order.orderNumber, style: kHeadline6.copyWith(fontSize: 16, fontWeight: FontWeight.w900)),
                                Text(
                                  '${order.createdAt.hour}:${order.createdAt.minute.toString().padLeft(2, '0')} • ${order.items.length} ${l10n.itemsCount}',
                                  style: kBodySmall.copyWith(color: Colors.grey),
                                ),
                              ],
                            ),
                          ),
                          Row(
                            children: [
                              IconButton(
                                icon: const Icon(Icons.print_outlined, size: 20, color: kPrimaryColor),
                                tooltip: l10n.printReceipt,
                                onPressed: () {
                                  context.read<PrinterBloc>().add(
                                    PrinterReceiptRequested(_formatReceipt(order)),
                                  );
                                },
                              ),
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                                decoration: BoxDecoration(
                                  color: isSynced ? Colors.green.withValues(alpha: 0.1) : Colors.orange.withValues(alpha: 0.1),
                                  borderRadius: BorderRadius.circular(4),
                                ),
                                child: Text(
                                  isSynced ? l10n.syncedBadge : l10n.offlineBadge,
                                  style: TextStyle(
                                    color: isSynced ? Colors.green : Colors.orange,
                                    fontSize: 10,
                                    fontWeight: FontWeight.bold,
                                    letterSpacing: 1,
                                  ),
                                ),
                              ),
                            ],
                          ),
                        ],
                      ),
                      const SizedBox(height: 16),
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Text(l10n.totalAmount, style: kBodyMedium),
                          Text('৳${order.total.toStringAsFixed(2)}', style: kHeadline6.copyWith(color: kPrimaryColor, fontWeight: FontWeight.w900)),
                        ],
                      ),
                    ],
                  ),
                );
              },
            );
          } else if (state is OrdersError) {
            return Center(child: ShopperErrorText(error: errorText(l10n, state.message)));
          }
          return const SizedBox.shrink();
        },
      ),
    );
  }
}
