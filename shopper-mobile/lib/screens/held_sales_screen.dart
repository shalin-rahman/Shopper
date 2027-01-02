import 'package:flutter/material.dart';
import 'package:intl/intl.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';

import '../core/design_system.dart';
import '../core/localized_text.dart';
import '../data/repositories/till_desk.dart';
import '../domain/entities/held_sale.dart';
import '../widgets/index.dart';

/// The sales set aside on this phone. Closes with the id of the one to bring back.
class HeldSalesScreen extends StatefulWidget {
  const HeldSalesScreen({super.key, this.desk = const TillDesk()});

  final TillDesk desk;

  @override
  State<HeldSalesScreen> createState() => _HeldSalesScreenState();
}

class _HeldSalesScreenState extends State<HeldSalesScreen> {
  late final Stream<List<HeldSale>> _held = widget.desk.held();

  Future<void> _delete(AppLocalizations l10n, HeldSale sale) async {
    final sure = await showDialog<bool>(
      context: context,
      builder: (context) => AlertDialog(
        title: Text(l10n.heldDeleteTitle),
        content: Text(l10n.heldDeleteBody),
        actions: [
          TextButton(onPressed: () => Navigator.pop(context, false), child: Text(l10n.cancel)),
          TextButton(onPressed: () => Navigator.pop(context, true), child: Text(l10n.heldDelete)),
        ],
      ),
    );
    if (sure == true) await widget.desk.deleteHeld(sale.id);
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;
    return ShopperScreen(
      title: l10n.heldSales,
      body: StreamBuilder<List<HeldSale>>(
        stream: _held,
        builder: (context, snapshot) {
          final held = snapshot.data;
          if (held == null) return const Center(child: ShopperLoadingIndicator());
          if (held.isEmpty) {
            return ShopperEmptyState(title: l10n.heldSales, message: l10n.heldNone, icon: Icons.pause_circle_outline);
          }
          return ListView.separated(
            padding: const EdgeInsets.all(kSpacing16),
            itemCount: held.length,
            separatorBuilder: (_, __) => const SizedBox(height: kSpacing12),
            itemBuilder: (context, index) => _row(l10n, held[index]),
          );
        },
      ),
    );
  }

  Widget _row(AppLocalizations l10n, HeldSale sale) {
    final time = DateFormat('d MMM, h:mm a', l10n.localeName)
        .format(sale.heldAt.toUtc().add(const Duration(hours: 6)));
    final about = [sale.customerName, sale.note].where((t) => t.isNotEmpty).join(' · ');
    return ShopperCard(
      child: ListTile(
        contentPadding: const EdgeInsets.only(left: kSpacing12),
        title: Text(l10n.taka(sale.total), style: kHeadline6),
        subtitle: Text([l10n.heldAtLines(time, sale.items), if (about.isNotEmpty) about].join('\n')),
        onTap: () => Navigator.pop(context, sale.id),
        trailing: IconButton(
          icon: const Icon(Icons.delete_outline),
          tooltip: l10n.heldDelete,
          onPressed: () => _delete(l10n, sale),
        ),
      ),
    );
  }
}
