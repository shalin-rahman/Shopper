import 'package:flutter/material.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import '../core/bloc/auth/auth_bloc.dart';
import '../core/design_system.dart';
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
        null => error.message,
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
                subtitle: Text('${shop.code} · ${shop.status}'),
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
                  spacing: kSpacing16,
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    if (sessionExpired)
                      ShopperErrorText(error: l10n.sessionExpired),
                    ShopperInputField(
                      controller: _shopCodeController,
                      label: l10n.shopCode,
                      hint: l10n.shopCodeOwnerHint,
                    ),
                    ShopperInputField(
                      controller: _usernameController,
                      label: l10n.username,
                      hint: l10n.usernameHint,
                      validator: (v) => (v == null || v.trim().isEmpty)
                          ? l10n.usernameRequired
                          : null,
                    ),
                    ShopperInputField(
                      controller: _passwordController,
                      label: l10n.password,
                      hint: l10n.passwordHint,
                      obscureText: true,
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
