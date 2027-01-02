import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import '../core/bloc/auth/auth_bloc.dart';
import '../core/design_system.dart';
import '../core/localized_text.dart';
import '../domain/entities/owner_shop.dart';
import '../widgets/index.dart';

class LoginScreen extends StatefulWidget {
  const LoginScreen({super.key});

  @override
  State<LoginScreen> createState() => _LoginScreenState();
}

class _LoginScreenState extends State<LoginScreen> {
  final _formKey = GlobalKey<FormState>();
  final _shopCodeController = TextEditingController();
  final _usernameController = TextEditingController();
  final _passwordController = TextEditingController();
  bool _showPassword = false;

  @override
  void dispose() {
    _shopCodeController.dispose();
    _usernameController.dispose();
    _passwordController.dispose();
    super.dispose();
  }

  void _submit() {
    if (!(_formKey.currentState?.validate() ?? false)) {
      return;
    }
    context.read<AuthBloc>().add(
          LoginRequested(
            tenant: _shopCodeController.text.trim(),
            username: _usernameController.text.trim(),
            password: _passwordController.text,
          ),
        );
  }

  String _errorText(AppLocalizations l10n, AuthError error) => switch (error.reason) {
        AuthErrorReason.ownerLoginFailed => l10n.ownerLoginFailed,
        AuthErrorReason.noInternet => l10n.noInternet,
        AuthErrorReason.tooManyTries => switch (error.waitMinutes) {
            final minutes? => l10n.loginWaitMinutes(l10n.digits('$minutes')),
            null => l10n.loginWait,
          },
        null when error.message == 'Authentication failed' => l10n.errorLogin,
        null => errorText(l10n, error.message),
      };

  Future<void> _pickShop(List<OwnerShop> shops) async {
    final l10n = AppLocalizations.of(context)!;
    final code = await showDialog<String>(
      context: context,
      builder: (dialogContext) => SimpleDialog(
        title: Text(l10n.ownerPickShop),
        children: [
          if (shops.isEmpty)
            Padding(
              padding: const EdgeInsets.all(kSpacing16),
              child: Text(l10n.ownerNoShops),
            ),
          for (final shop in shops)
            SimpleDialogOption(
              onPressed: () => Navigator.of(dialogContext).pop(shop.code),
              child: ListTile(
                title: Text(shop.name),
                subtitle: Text('${shop.code} · ${_statusText(l10n, shop.status)}'),
              ),
            ),
          SimpleDialogOption(
            onPressed: () => Navigator.of(dialogContext).pop(),
            child: Text(l10n.close),
          ),
        ],
      ),
    );
    if (!mounted || code == null) return;
    _shopCodeController.text = code;
    _submit();
  }

  // AuthBloc lists only shops with these statuses.
  static String _statusText(AppLocalizations l10n, String status) => switch (status) {
        'active' => l10n.shopActive,
        'trialing' => l10n.shopTrialing,
        'past_due' => l10n.shopPastDue,
        _ => status,
      };

  @override
  Widget build(BuildContext context) {
    final l10n = AppLocalizations.of(context)!;

    return ShopperScreen(
      title: l10n.signIn,
      showBackButton: false,
      body: BlocConsumer<AuthBloc, AuthState>(
        listener: (context, state) {
          if (state is AuthShopChoice) {
            _pickShop(state.shops);
            return;
          }
          if (state is AuthAuthenticated &&
              ModalRoute.of(context)?.isFirst == false) {
            Navigator.of(context).popUntil((route) => route.isFirst);
          }
        },
        builder: (context, state) {
          final isLoading = state is AuthLoading;
          final sessionExpired =
              state is AuthUnauthenticated && state.sessionExpired;
          return Center(
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(kSpacing16),
              child: Form(
                key: _formKey,
                child: ShopperColumn(
                  spacing: kSpacing12,
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    if (sessionExpired)
                      ShopperErrorText(error: l10n.sessionExpired),
                    ShopperInputField(
                      controller: _shopCodeController,
                      label: l10n.shopCode,
                      hint: l10n.shopCodeOwnerHint,
                      textInputAction: TextInputAction.next,
                    ),
                    ShopperInputField(
                      controller: _usernameController,
                      label: l10n.username,
                      hint: l10n.usernameHint,
                      textInputAction: TextInputAction.next,
                      validator: (v) => (v == null || v.trim().isEmpty)
                          ? l10n.usernameRequired
                          : null,
                    ),
                    ShopperInputField(
                      controller: _passwordController,
                      label: l10n.password,
                      hint: l10n.passwordHint,
                      obscureText: !_showPassword,
                      textInputAction: TextInputAction.done,
                      onSubmitted: (_) => _submit(),
                      // Skipped by "next", so that Enter goes field to field.
                      suffixIcon: ExcludeFocus(
                        child: IconButton(
                          tooltip: _showPassword ? l10n.hidePassword : l10n.showPassword,
                          icon: Icon(_showPassword ? Icons.visibility_off : Icons.visibility),
                          onPressed: () => setState(() => _showPassword = !_showPassword),
                        ),
                      ),
                      validator: (v) => (v == null || v.isEmpty)
                          ? l10n.passwordRequired
                          : null,
                    ),
                    if (state is AuthError) ShopperErrorText(error: _errorText(l10n, state)),
                    ShopperPrimaryButton(
                      text: l10n.signIn,
                      isLoading: isLoading,
                      onPressed: _submit,
                    ),
                  ],
                ),
              ),
            ),
          );
        },
      ),
    );
  }
}
