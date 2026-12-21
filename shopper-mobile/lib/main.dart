import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:shopper_mobile/l10n/app_localizations.dart';
import 'package:flutter_bloc/flutter_bloc.dart';
import 'package:provider/provider.dart';
import 'core/di/injection.dart';
import 'core/theme_provider.dart';
import 'navigation/app_router.dart';
import 'core/bloc/auth/auth_bloc.dart';
import 'core/bloc/products/products_bloc.dart';
import 'core/bloc/cart/cart_bloc.dart';
import 'core/bloc/orders/orders_bloc.dart';
import 'core/bloc/settings/settings_bloc.dart';
import 'core/bloc/printer/printer_bloc.dart';

void main() async {
  WidgetsFlutterBinding.ensureInitialized();

  // Initialize dependency injection
  await setupDependencyInjection();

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
              listenWhen: (_, current) => current is AuthUnauthenticated,
              listener: (context, state) {
                _navigatorKey.currentState?.popUntil((route) => route.isFirst);
              },
              child: MaterialApp(
                navigatorKey: _navigatorKey,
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
                home: const AuthGate(),
              ),
            );
          },
        );
      },
    );
  }
}
