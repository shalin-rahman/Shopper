import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:intl/intl.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import '../core/bloc/auth/auth_bloc.dart';
import '../core/bloc/printer/printer_bloc.dart';
import '../core/bloc/settings/settings_bloc.dart';
import '../domain/entities/settings.dart' show AppSettings, Language;
import '../widgets/index.dart';
import '../core/design_system.dart';
import '../core/error/error_reporter.dart';
import '../core/localized_text.dart';

class SettingsScreen extends StatelessWidget {
  const SettingsScreen({super.key});

  AppSettings _currentSettings(SettingsState state) {
    if (state is SettingsLoaded) return state.settings;
    if (state is SettingsUpdatedSuccess) return state.settings;
    return const AppSettings();
  }

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;

    return BlocListener<AuthBloc, AuthState>(
      listenWhen: (_, current) => current is AuthLogoutBlocked,
      listener: (context, _) => _confirmDiscardLogout(context, l10n),
      child: ShopperScreen(
        title: l10n.settings,
        body: ListView(
          padding: const EdgeInsets.all(kSpacing16),
          children: [
            _buildThemeSection(context, l10n),
            const SizedBox(height: kSpacing12),
            _buildLanguageSettings(context, l10n),
            const SizedBox(height: kSpacing12),
            _buildPrinterSection(context, l10n),
            const SizedBox(height: kSpacing12),
            _buildInfoSection(context, l10n),
            const SizedBox(height: kSpacing12),
            ShopperSecondaryButton(
              text: l10n.logout,
              onPressed: () {
                context.read<AuthBloc>().add(const LogoutRequested());
              },
            ),
          ],
        ),
      ),
    );
  }

  Future<void> _confirmDiscardLogout(BuildContext context, AppLocalizations l10n) async {
    final bloc = context.read<AuthBloc>();
    final discard = await showDialog<bool>(
      context: context,
      builder: (dialogContext) => AlertDialog(
        title: Text(l10n.logoutDiscardTitle),
        content: Text(l10n.logoutDiscardBody),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(false),
            child: Text(l10n.cancel),
          ),
          TextButton(
            onPressed: () => Navigator.of(dialogContext).pop(true),
            style: TextButton.styleFrom(
              foregroundColor: Theme.of(dialogContext).colorScheme.error,
            ),
            child: Text(l10n.logoutDiscardConfirm),
          ),
        ],
      ),
    );
    if (discard == true) bloc.add(const LogoutRequested(discardUnsynced: true));
  }

  Widget _buildThemeSection(BuildContext context, AppLocalizations l10n) {
    return ShopperCard(
      padding: const EdgeInsets.all(kSpacing16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          ShopperSectionHeader(
            title: l10n.appearance,
            subtitle: l10n.customizeLook,
          ),
          const SizedBox(height: kSpacing12),
          const ShopperThemeSwitcher(),
        ],
      ),
    );
  }

  Widget _buildLanguageSettings(BuildContext context, AppLocalizations l10n) {
    return BlocBuilder<SettingsBloc, SettingsState>(
      builder: (context, state) {
        final current = _currentSettings(state);
        final activeCode = (state is SettingsLoaded || state is SettingsUpdatedSuccess)
            ? current.language.value
            : Localizations.localeOf(context).languageCode;
        final value = activeCode == 'bn' ? 'bn' : 'en';

        return ShopperCard(
          padding: const EdgeInsets.all(kSpacing16),
          child: ShopperColumn(
            spacing: kSpacing12,
            children: [
              ShopperSectionHeader(
                title: l10n.regional,
                subtitle: l10n.languageCurrency,
              ),
              ShopperDropdown<String>(
                value: value,
                items: const [
                  DropdownMenuItem(value: 'en', child: Text('English')),
                  DropdownMenuItem(value: 'bn', child: Text('বাংলা')),
                ],
                onChanged: (selected) {
                  if (selected == null || selected == value) return;
                  context.read<SettingsBloc>().add(
                        SettingsUpdated(
                          current.copyWith(language: Language.fromString(selected)),
                        ),
                      );
                },
              ),
            ],
          ),
        );
      },
    );
  }

  Widget _buildPrinterSection(BuildContext context, AppLocalizations l10n) {
    return BlocBuilder<PrinterBloc, PrinterState>(
      builder: (context, state) {
        return ShopperCard(
          padding: const EdgeInsets.all(kSpacing16),
          child: ShopperColumn(
            spacing: kSpacing12,
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              ShopperSectionHeader(
                title: l10n.thermalPrinter,
                subtitle: l10n.bluetoothPrinterSubtitle,
              ),
              BlocBuilder<SettingsBloc, SettingsState>(
                builder: (context, settings) {
                  final current = _currentSettings(settings);
                  return ShopperDropdown<int>(
                    key: const Key('paper-width'),
                    label: l10n.paperWidth,
                    value: current.paperWidthMm,
                    items: [
                      for (final mm in const [58, 80])
                        DropdownMenuItem(value: mm, child: Text(l10n.paperWidthMm(NumberFormat.decimalPattern(l10n.localeName).format(mm)))),
                    ],
                    onChanged: (mm) {
                      if (mm == null || mm == current.paperWidthMm) return;
                      context.read<SettingsBloc>().add(SettingsUpdated(current.copyWith(paperWidthMm: mm)));
                    },
                  );
                },
              ),
              if (state is PrinterConnected) ...[
                Row(
                  children: [
                    const Icon(Icons.bluetooth_connected, color: Colors.green, size: 20),
                    const SizedBox(width: 8),
                    Expanded(
                      child: Text(
                        '${l10n.printerConnected}: ${state.device.name ?? state.device.address ?? ''}',
                        style: const TextStyle(fontWeight: FontWeight.bold),
                      ),
                    ),
                  ],
                ),
                Row(
                  children: [
                    Expanded(
                      child: ShopperSecondaryButton(
                        text: l10n.testPrint,
                        onPressed: () {
                          context.read<PrinterBloc>().add(PrinterTestPrintRequested(l10n));
                        },
                      ),
                    ),
                    const SizedBox(width: kSpacing12),
                    Expanded(
                      child: ShopperSecondaryButton(
                        text: l10n.disconnectPrinter,
                        onPressed: () {
                          context.read<PrinterBloc>().add(PrinterDisconnectRequested());
                        },
                      ),
                    ),
                  ],
                ),
              ] else ...[
                ShopperSecondaryButton(
                  text: state is PrinterScanning ? l10n.scanningPrinters : l10n.scanPrinters,
                  onPressed: state is PrinterScanning
                      ? null
                      : () {
                          context.read<PrinterBloc>().add(PrinterScanRequested());
                        },
                ),
                if (state is PrinterScanSuccess)
                  state.devices.isEmpty
                      ? Text(l10n.noPrintersFound, style: const TextStyle(color: Colors.grey))
                      : Column(
                          children: state.devices.map((device) {
                            return ListTile(
                              dense: true,
                              contentPadding: EdgeInsets.zero,
                              leading: const Icon(Icons.print_outlined, color: kPrimaryColor),
                              title: Text(device.name ?? device.address ?? l10n.thermalPrinter),
                              subtitle: device.address != null ? Text(device.address!) : null,
                              trailing: const Icon(Icons.chevron_right),
                              onTap: () {
                                context.read<PrinterBloc>().add(PrinterConnectRequested(device));
                              },
                            );
                          }).toList(),
                        ),
              ],
              if (state is PrinterError) ShopperErrorText(error: errorText(l10n, state.message)),
            ],
          ),
        );
      },
    );
  }

  Widget _buildInfoSection(BuildContext context, AppLocalizations l10n) {
    return ShopperCard(
      padding: const EdgeInsets.all(kSpacing16),
      child: Column(
        children: [
          _buildInfoRow(l10n.versionLabel, kAppVersion),
          const Divider(),
          _buildInfoRow(l10n.engineLabel, 'Flutter 3.x'),
          const Divider(),
          _buildInfoRow(l10n.complianceLabel, l10n.complianceValue),
        ],
      ),
    );
  }

  Widget _buildInfoRow(String label, String value) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 8),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Text(label,
              style: const TextStyle(
                  color: Colors.grey, fontWeight: FontWeight.bold)),
          const SizedBox(width: kSpacing8),
          Flexible(
            child: Text(value,
                textAlign: TextAlign.end, style: const TextStyle(fontWeight: FontWeight.w900)),
          ),
        ],
      ),
    );
  }
}
