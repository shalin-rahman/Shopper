import 'dart:async';

import 'package:connectivity_plus/connectivity_plus.dart';
import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'core/config/api_config.dart';
import 'core/di/injection.dart';
import 'core/error/error_reporter.dart';
import 'data/sources/remote/api_client.dart';
import 'core/theme_provider.dart';
import 'navigation/app_router.dart';
import 'core/bloc/auth/auth_bloc.dart';
import 'core/bloc/products/products_bloc.dart';
import 'core/bloc/cart/cart_bloc.dart';
import 'core/bloc/orders/orders_bloc.dart';
import 'core/bloc/settings/settings_bloc.dart';
import 'core/bloc/printer/printer_bloc.dart';

void main() async {
  ApiConfig.requireAddress();
  WidgetsFlutterBinding.ensureInitialized();

  // Initialize dependency injection
  await setupDependencyInjection();

  final reporter = ErrorReporter(getIt<ApiClient>(), getIt<SharedPreferences>());
  getIt.registerSingleton<ErrorReporter>(reporter);
  FlutterError.onError = (details) {
    FlutterError.presentError(details);
    reporter.report(details.exception, details.stack);
  };
  WidgetsBinding.instance.platformDispatcher.onError = (error, stack) {
    reporter.report(error, stack);
    return false; // Still printed as before.
  };

  runApp(
    MultiProvider(
      providers: [
        ChangeNotifierProvider(
          create: (context) => ThemeProvider(),
        ),
      ],
      child: MultiBlocProvider(
        providers: [
          BlocProvider<AuthBloc>(
            create: (context) => getIt<AuthBloc>()..add(AuthStatusChecked()),
          ),
          BlocProvider<ProductsBloc>(
            create: (context) => getIt<ProductsBloc>(),
          ),
          BlocProvider<CartBloc>(
            create: (context) => getIt<CartBloc>(),
          ),
          BlocProvider<OrdersBloc>(
            create: (context) => getIt<OrdersBloc>(),
          ),
          BlocProvider<SettingsBloc>(
            create: (context) => getIt<SettingsBloc>()..add(LoadSettings()),
          ),
          BlocProvider<PrinterBloc>(
            create: (context) => getIt<PrinterBloc>(),
          ),
        ],
        child: const ShopperMobileApp(),
      ),
    ),
  );
}

class ShopperMobileApp extends StatefulWidget {
  const ShopperMobileApp({super.key});

  @override
  State<ShopperMobileApp> createState() => _ShopperMobileAppState();
}

class _ShopperMobileAppState extends State<ShopperMobileApp> {
  final GlobalKey<NavigatorState> _navigatorKey = GlobalKey<NavigatorState>();
  final GlobalKey<ScaffoldMessengerState> _messengerKey = GlobalKey<ScaffoldMessengerState>();
  late final StreamSubscription<ConnectivityResult> _connection;

  @override
  void initState() {
    super.initState();
    _connection = getIt<Connectivity>().onConnectivityChanged.listen((result) {
      if (!mounted) return;
      if (result != ConnectivityResult.none && context.read<AuthBloc>().state is AuthAuthenticated) {
        _syncSales();
      }
    });
  }

  @override
  void dispose() {
    _connection.cancel();
    super.dispose();
  }

  void _syncSales() => context.read<OrdersBloc>().add(const OrdersSyncRequested(automatic: true));

  // The button starts a normal sync, which ends the expired session and opens sign-in.
  void _showSignInToSync() {
    final messenger = _messengerKey.currentState;
    if (messenger == null) return;
    final l10n = AppLocalizations.of(_navigatorKey.currentContext!)!;
    messenger.showSnackBar(SnackBar(
      persist: false,
      content: Text(l10n.syncSignIn),
      action: SnackBarAction(
        label: l10n.signIn,
        onPressed: () => context.read<OrdersBloc>().add(const OrdersSyncRequested()),
      ),
    ));
  }

  @override
  Widget build(BuildContext context) {
    return Consumer<ThemeProvider>(
      builder: (context, themeProvider, child) {
        return BlocBuilder<SettingsBloc, SettingsState>(
          builder: (context, settingsState) {
            Locale? locale;
            if (settingsState is SettingsLoaded) {
              locale = Locale(settingsState.settings.language.value);
            } else if (settingsState is SettingsUpdatedSuccess) {
              locale = Locale(settingsState.settings.language.value);
            }
            return BlocListener<AuthBloc, AuthState>(
              listenWhen: (previous, current) =>
                  current is AuthUnauthenticated ||
                  (current is AuthAuthenticated && previous is! AuthAuthenticated),
              listener: (context, state) {
                if (state is AuthAuthenticated) {
                  _syncSales();
                  return;
                }
                _navigatorKey.currentState?.popUntil((route) => route.isFirst);
              },
              child: BlocListener<OrdersBloc, OrdersState>(
                listenWhen: (_, current) => current is OrdersSyncSignInNeeded,
                listener: (_, __) => _showSignInToSync(),
                child: MaterialApp(
                  navigatorKey: _navigatorKey,
                  scaffoldMessengerKey: _messengerKey,
                  title: 'Shopper Mobile',
                  locale: locale,
                  localizationsDelegates: const [
                    AppLocalizations.delegate,
                    GlobalMaterialLocalizations.delegate,
                    GlobalWidgetsLocalizations.delegate,
                    GlobalCupertinoLocalizations.delegate,
                  ],
                  supportedLocales: const [
                    Locale('en'), // English
                    Locale('bn'), // Bengali
                  ],
                  theme: themeProvider.themeData,
                  onGenerateRoute: AppRouter.generateRoute,
                  navigatorObservers: [
                    if (getIt.isRegistered<ErrorReporter>()) getIt<ErrorReporter>().observer,
                  ],
                  home: const AuthGate(),
                ),
              ),
            );
          },
        );
      },
    );
  }
}
