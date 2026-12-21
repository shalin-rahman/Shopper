import 'package:flutter/material.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import '../core/design_system.dart';
import '../navigation/app_router.dart';
import '../widgets/index.dart';

class ReportsScreen extends StatelessWidget {
  const ReportsScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;

    return ShopperScreen(
      title: l10n.reports,
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(kSpacing16),
        child: ShopperColumn(
          spacing: kSpacing16,
          children: [
            _buildReportCard(
              context,
              l10n.inventorySummary,
              l10n.inventorySummaryDesc,
              Icons.inventory,
              onTap: () => Navigator.pushNamed(context, AppRouter.inventorySummary),
            ),
            _buildReportCard(
              context,
              l10n.salesRegister,
              l10n.salesRegisterDesc,
              Icons.receipt_long,
              onTap: () => Navigator.pushNamed(context, AppRouter.salesRegister),
            ),
            _buildReportCard(
              context,
              l10n.vatReport,
              l10n.vatReportDesc,
              Icons.account_balance,
              onTap: () => Navigator.pushNamed(context, AppRouter.vatReport),
            ),
            _buildReportCard(
              context,
              l10n.businessAnalytics,
              l10n.businessAnalyticsDesc,
              Icons.insights,
              onTap: () => Navigator.pushNamed(context, AppRouter.businessAnalytics),
            ),
          ],
        ),
      ),
    );
  }

  Widget _buildReportCard(
    BuildContext context,
    String title,
    String subtitle,
    IconData icon, {
    VoidCallback? onTap,
  }) {
    return ShopperCard(
      child: ListTile(
        leading: CircleAvatar(
          backgroundColor: kPrimaryColor.withValues(alpha: 0.1),
          child: Icon(icon, color: kPrimaryColor),
        ),
        title: Text(title, style: const TextStyle(fontWeight: FontWeight.bold)),
        subtitle: Text(subtitle),
        trailing: const Icon(Icons.chevron_right),
        onTap: onTap,
      ),
    );
  }
}
