import 'package:flutter/material.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';

import '../core/design_system.dart';
import '../core/di/injection.dart';
import '../core/phone_sales.dart';
import '../data/sources/local/preferences/app_preferences.dart';

/// What a report on this phone covers, by the setting of the shop.
PhoneSales phoneSales() =>
    PhoneSales.of(getIt.isRegistered<AppPreferences>() ? getIt<AppPreferences>() : null);

String phoneSalesText(AppLocalizations l10n, PhoneSales sales) => [
      l10n.phoneSalesDays(sales.days),
      if (sales.incomplete) l10n.phoneSalesIncomplete,
    ].join('\n');

/// Says that the figures below are of the last days only.
class PhoneSalesNote extends StatelessWidget {
  const PhoneSalesNote({super.key});

  @override
  Widget build(BuildContext context) => Padding(
        padding: const EdgeInsets.only(bottom: kSpacing12),
        child: Text(phoneSalesText(AppLocalizations.of(context)!, phoneSales()), style: kBodySmall),
      );
}
