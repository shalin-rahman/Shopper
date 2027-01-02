import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';

import '../core/bloc/orders/orders_bloc.dart';
import '../core/design_system.dart';
import '../core/localized_text.dart';
import '../core/money.dart';
import '../domain/entities/order.dart';
import '../widgets/index.dart';

/// The value without VAT, after the discount.
double _taxable(Order o) =>
    roundMoney(o.subtotal - (o.discount ?? 0) - (o.pricesIncludeVat ? o.taxAmount ?? 0 : 0));

class VatReportScreen extends StatefulWidget {
  const VatReportScreen({super.key});

  @override
  State<VatReportScreen> createState() => _VatReportScreenState();
}

class _VatReportScreenState extends State<VatReportScreen> {
  @override
  void initState() {
    super.initState();
    // Always: after a sale or a sync the state holds no list.
    context.read<OrdersBloc>().add(OrdersLoaded(startDate: phoneSales().from));
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;

    return ShopperScreen(
      title: l10n.vatReportTitle,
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
          }
          if (state is OrdersError) {
            return Center(child: ShopperErrorText(error: errorText(l10n, state.message)));
          }
          if (state is OrdersLoadSuccess) {
            final activeOrders = state.orders
                .where((o) => o.status != OrderStatus.cancelled && o.status != OrderStatus.refunded)
                .toList();
            if (activeOrders.isEmpty) {
              return ShopperEmptyState(
                title: l10n.noData,
                icon: Icons.account_balance_outlined,
                message: '${l10n.noSalesMessage}\n${phoneSalesText(l10n, phoneSales())}',
              );
            }

            final taxableTotal = activeOrders.fold<double>(
              0.0,
              (sum, o) => sum + _taxable(o),
            );
            final vatTotal = activeOrders.fold<double>(
              0.0,
              (sum, o) => sum + (o.taxAmount ?? 0.0),
            );
            final roundingTotal = roundMoney(activeOrders.fold<double>(0.0, (sum, o) => sum + o.rounding));
            final grossTotal = activeOrders.fold<double>(0.0, (sum, o) => sum + o.total);

            return ListView(
              padding: const EdgeInsets.all(kSpacing16),
              children: [
                const PhoneSalesNote(),
                ShopperCard(
                  padding: const EdgeInsets.all(kSpacing16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        l10n.vatSummary,
                        style: const TextStyle(fontSize: 11, fontWeight: FontWeight.w900, color: Colors.grey, letterSpacing: 1),
                      ),
                      const SizedBox(height: kSpacing12),
                      _vatRow(l10n.subtotal, taxableTotal),
                      const SizedBox(height: 6),
                      _vatRow(l10n.taxVat, vatTotal, highlight: true),
                      if (roundingTotal != 0) ...[
                        const SizedBox(height: 6),
                        _vatRow(l10n.rounding, roundingTotal),
                      ],
                      const Divider(height: 20),
                      _vatRow(l10n.totalAmount, grossTotal, bold: true),
                    ],
                  ),
                ),
                const SizedBox(height: kSpacing16),
                ...activeOrders.map((order) {
                  final taxable = _taxable(order);
                  final vat = order.taxAmount ?? 0.0;
                  return Padding(
                    padding: const EdgeInsets.only(bottom: kSpacing12),
                    child: ShopperCard(
                      padding: const EdgeInsets.all(kSpacing16),
                      child: Column(
                        crossAxisAlignment: CrossAxisAlignment.start,
                        children: [
                          Row(
                            mainAxisAlignment: MainAxisAlignment.spaceBetween,
                            children: [
                              Expanded(
                                child: Text(
                                  order.orderNumber,
                                  style: kHeadline6.copyWith(fontSize: 15, fontWeight: FontWeight.w900),
                                ),
                              ),
                              Text(
                                order.isSynced ? l10n.syncedBadge : l10n.offlineBadge,
                                style: TextStyle(
                                  fontSize: 10,
                                  fontWeight: FontWeight.bold,
                                  color: order.isSynced ? Colors.green : Colors.orange,
                                ),
                              ),
                            ],
                          ),
                          const SizedBox(height: 8),
                          _vatRow(l10n.taxableValue, taxable),
                          const SizedBox(height: 4),
                          _vatRow(l10n.taxVat, vat, highlight: true),
                          if (order.rounding != 0) ...[
                            const SizedBox(height: 4),
                            _vatRow(l10n.rounding, order.rounding),
                          ],
                          const SizedBox(height: 4),
                          _vatRow(l10n.total, order.total, bold: true),
                        ],
                      ),
                    ),
                  );
                }),
              ],
            );
          }
          return const SizedBox.shrink();
        },
      ),
    );
  }

  Widget _vatRow(String label, double amount, {bool highlight = false, bool bold = false}) {
    final style = kBodyMedium.copyWith(
      fontWeight: bold || highlight ? FontWeight.w900 : FontWeight.normal,
      color: highlight ? kPrimaryColor : null,
    );
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Expanded(child: Text(label, style: style)),
        Text(AppLocalizations.of(context)!.taka(amount), style: style),
      ],
    );
  }
}
