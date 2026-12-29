import 'dart:math';

import '../data/sources/local/preferences/app_preferences.dart';

/// Sales read at once for a list on the screen.
const kSalesPage = 100;

const _bangladesh = Duration(hours: 6);

/// The first moment of the day in Bangladesh that [time] is in, [daysBack] days earlier.
DateTime bangladeshDay(DateTime time, {int daysBack = 0}) {
  final local = time.toUtc().add(_bangladesh);
  return DateTime.utc(local.year, local.month, local.day - daysBack).subtract(_bangladesh);
}

/// The days of sales a report on this phone can cover.
class PhoneSales {
  /// Today is one of them.
  final int days;
  final DateTime from;

  /// Some of these days were already removed: the shop kept sales for a shorter time before.
  final bool incomplete;

  const PhoneSales._(this.days, this.from, this.incomplete);

  factory PhoneSales.of(AppPreferences? preferences, {DateTime? now}) {
    final setting = preferences?.phoneSaleDays ?? 30;
    // A shop that never removes sales: a report still reads a year at most.
    final days = setting > 0 ? min(setting, 365) : 365;
    final from = bangladeshDay(now ?? DateTime.now(), daysBack: days - 1);
    return PhoneSales._(days, from, preferences?.salesRemovedBefore?.isAfter(from) ?? false);
  }
}
