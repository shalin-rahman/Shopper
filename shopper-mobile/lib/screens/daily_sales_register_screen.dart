import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:intl/intl.dart' hide TextDirection;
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
    context.read<OrdersBloc>().add(const OrdersLoaded(limit: kSalesPage, withUnsent: true));
  }

  // Sales the server refused. They are never deleted from here.
  Widget _buildEnd(AppLocalizations l10n, {required bool more}) => Column(
        children: [
          if (more)
            TextButton(
              onPressed: () => context.read<OrdersBloc>().add(const OrdersMoreRequested()),
              child: Text(l10n.showMore),
            ),
          Text(l10n.olderSalesOnWeb, style: kBodySmall, textAlign: TextAlign.center),
        ],
      );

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
                message: '${l10n.noSalesMessage}\n${l10n.olderSalesOnWeb}',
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
              itemCount: orders.length + top + 1,
              separatorBuilder: (context, index) => const SizedBox(height: kSpacing12),
              itemBuilder: (context, index) {
                if (index < top) return _buildRejected(l10n, rejected);
                if (index == orders.length + top) return _buildEnd(l10n, more: !state.hasReachedMax);
                final order = orders[index - top];
                final isSynced = order.isSynced;
                final (badge, badgeColor) = order.status == OrderStatus.cancelled
                    ? (l10n.cancelledBadge, kErrorColor)
                    : isSynced
                        ? (l10n.syncedBadge, Colors.green)
                        : (l10n.offlineBadge, Colors.orange);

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
                                  '${DateFormat('d MMM, h:mm a', l10n.localeName).format(order.createdAt)} • ${order.items.length} ${l10n.itemsCount}',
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
                                    PrinterReceiptRequested(order: order, l10n: l10n, copy: true),
                                  );
                                },
                              ),
                              Container(
                                padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 4),
                                decoration: BoxDecoration(
                                  color: badgeColor.withValues(alpha: 0.1),
                                  borderRadius: BorderRadius.circular(4),
                                ),
                                child: Text(
                                  badge,
                                  style: TextStyle(
                                    color: badgeColor,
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
                          Flexible(child: Text(l10n.totalAmount, style: kBodyMedium)),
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
