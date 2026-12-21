import 'dart:async';

import 'package:flutter/foundation.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:intl/intl.dart' as intl;

import 'app_localizations_bn.dart';
import 'app_localizations_en.dart';

// ignore_for_file: type=lint

/// Callers can lookup localized strings with an instance of AppLocalizations
/// returned by `AppLocalizations.of(context)`.
///
/// Applications need to include `AppLocalizations.delegate()` in their app's
/// `localizationDelegates` list, and the locales they support in the app's
/// `supportedLocales` list. For example:
///
/// ```dart
/// import 'l10n/app_localizations.dart';
///
/// return MaterialApp(
///   localizationsDelegates: AppLocalizations.localizationsDelegates,
///   supportedLocales: AppLocalizations.supportedLocales,
///   home: MyApplicationHome(),
/// );
/// ```
///
/// ## Update pubspec.yaml
///
/// Please make sure to update your pubspec.yaml to include the following
/// packages:
///
/// ```yaml
/// dependencies:
///   # Internationalization support.
///   flutter_localizations:
///     sdk: flutter
///   intl: any # Use the pinned version from flutter_localizations
///
///   # Rest of dependencies
/// ```
///
/// ## iOS Applications
///
/// iOS applications define key application metadata, including supported
/// locales, in an Info.plist file that is built into the application bundle.
/// To configure the locales supported by your app, you’ll need to edit this
/// file.
///
/// First, open your project’s ios/Runner.xcworkspace Xcode workspace file.
/// Then, in the Project Navigator, open the Info.plist file under the Runner
/// project’s Runner folder.
///
/// Next, select the Information Property List item, select Add Item from the
/// Editor menu, then select Localizations from the pop-up menu.
///
/// Select and expand the newly-created Localizations item then, for each
/// locale your application supports, add a new item and select the locale
/// you wish to add from the pop-up menu in the Value field. This list should
/// be consistent with the languages listed in the AppLocalizations.supportedLocales
/// property.
abstract class AppLocalizations {
  AppLocalizations(String locale)
      : localeName = intl.Intl.canonicalizedLocale(locale.toString());

  final String localeName;

  static AppLocalizations? of(BuildContext context) {
    return Localizations.of<AppLocalizations>(context, AppLocalizations);
  }

  static const LocalizationsDelegate<AppLocalizations> delegate =
      _AppLocalizationsDelegate();

  /// A list of this localizations delegate along with the default localizations
  /// delegates.
  ///
  /// Returns a list of localizations delegates containing this delegate along with
  /// GlobalMaterialLocalizations.delegate, GlobalCupertinoLocalizations.delegate,
  /// and GlobalWidgetsLocalizations.delegate.
  ///
  /// Additional delegates can be added by appending to this list in
  /// MaterialApp. This list does not have to be used at all if a custom list
  /// of delegates is preferred or required.
  static const List<LocalizationsDelegate<dynamic>> localizationsDelegates =
      <LocalizationsDelegate<dynamic>>[
    delegate,
    GlobalMaterialLocalizations.delegate,
    GlobalCupertinoLocalizations.delegate,
    GlobalWidgetsLocalizations.delegate,
  ];

  /// A list of this localizations delegate's supported locales.
  static const List<Locale> supportedLocales = <Locale>[
    Locale('bn'),
    Locale('en')
  ];

  /// No description provided for @appTitle.
  ///
  /// In en, this message translates to:
  /// **'Shopper Mobile'**
  String get appTitle;

  /// No description provided for @welcomeMessage.
  ///
  /// In en, this message translates to:
  /// **'Welcome to Shopper Mobile POS'**
  String get welcomeMessage;

  /// No description provided for @scanProduct.
  ///
  /// In en, this message translates to:
  /// **'Scan Product'**
  String get scanProduct;

  /// No description provided for @search.
  ///
  /// In en, this message translates to:
  /// **'Search'**
  String get search;

  /// No description provided for @cart.
  ///
  /// In en, this message translates to:
  /// **'Cart'**
  String get cart;

  /// No description provided for @checkout.
  ///
  /// In en, this message translates to:
  /// **'Checkout'**
  String get checkout;

  /// No description provided for @products.
  ///
  /// In en, this message translates to:
  /// **'Products'**
  String get products;

  /// No description provided for @reports.
  ///
  /// In en, this message translates to:
  /// **'Reports'**
  String get reports;

  /// No description provided for @settings.
  ///
  /// In en, this message translates to:
  /// **'Settings'**
  String get settings;

  /// No description provided for @logout.
  ///
  /// In en, this message translates to:
  /// **'Logout'**
  String get logout;

  /// No description provided for @online.
  ///
  /// In en, this message translates to:
  /// **'Online'**
  String get online;

  /// No description provided for @offline.
  ///
  /// In en, this message translates to:
  /// **'Offline'**
  String get offline;

  /// No description provided for @syncing.
  ///
  /// In en, this message translates to:
  /// **'Syncing...'**
  String get syncing;

  /// No description provided for @syncComplete.
  ///
  /// In en, this message translates to:
  /// **'Sync Complete'**
  String get syncComplete;

  /// No description provided for @error.
  ///
  /// In en, this message translates to:
  /// **'Error'**
  String get error;

  /// No description provided for @retry.
  ///
  /// In en, this message translates to:
  /// **'Retry'**
  String get retry;

  /// No description provided for @loading.
  ///
  /// In en, this message translates to:
  /// **'Loading...'**
  String get loading;

  /// No description provided for @noData.
  ///
  /// In en, this message translates to:
  /// **'No data available'**
  String get noData;

  /// No description provided for @confirm.
  ///
  /// In en, this message translates to:
  /// **'Confirm'**
  String get confirm;

  /// No description provided for @cancel.
  ///
  /// In en, this message translates to:
  /// **'Cancel'**
  String get cancel;

  /// No description provided for @searchProducts.
  ///
  /// In en, this message translates to:
  /// **'Search products...'**
  String get searchProducts;

  /// No description provided for @noProductsFound.
  ///
  /// In en, this message translates to:
  /// **'No products found'**
  String get noProductsFound;

  /// No description provided for @refresh.
  ///
  /// In en, this message translates to:
  /// **'Refresh'**
  String get refresh;

  /// No description provided for @cartEmpty.
  ///
  /// In en, this message translates to:
  /// **'Your cart is empty'**
  String get cartEmpty;

  /// No description provided for @goToProducts.
  ///
  /// In en, this message translates to:
  /// **'Go to Products'**
  String get goToProducts;

  /// No description provided for @pricePrefix.
  ///
  /// In en, this message translates to:
  /// **'Price:'**
  String get pricePrefix;

  /// No description provided for @subtotal.
  ///
  /// In en, this message translates to:
  /// **'Subtotal'**
  String get subtotal;

  /// No description provided for @taxVat.
  ///
  /// In en, this message translates to:
  /// **'Tax (VAT)'**
  String get taxVat;

  /// No description provided for @total.
  ///
  /// In en, this message translates to:
  /// **'Total'**
  String get total;

  /// No description provided for @orderPlacedSuccess.
  ///
  /// In en, this message translates to:
  /// **'Order placed successfully!'**
  String get orderPlacedSuccess;

  /// No description provided for @placeOrder.
  ///
  /// In en, this message translates to:
  /// **'Place Order & Print Receipt'**
  String get placeOrder;

  /// No description provided for @orderSummary.
  ///
  /// In en, this message translates to:
  /// **'Order Summary'**
  String get orderSummary;

  /// No description provided for @totalAmount.
  ///
  /// In en, this message translates to:
  /// **'Total Amount'**
  String get totalAmount;

  /// No description provided for @customerInfo.
  ///
  /// In en, this message translates to:
  /// **'Customer Information (Optional)'**
  String get customerInfo;

  /// No description provided for @customerName.
  ///
  /// In en, this message translates to:
  /// **'Customer Name'**
  String get customerName;

  /// No description provided for @enterCustomerName.
  ///
  /// In en, this message translates to:
  /// **'Enter customer name'**
  String get enterCustomerName;

  /// No description provided for @phoneNumber.
  ///
  /// In en, this message translates to:
  /// **'Phone Number'**
  String get phoneNumber;

  /// No description provided for @enterPhoneNumber.
  ///
  /// In en, this message translates to:
  /// **'Enter phone number'**
  String get enterPhoneNumber;

  /// No description provided for @orderNotes.
  ///
  /// In en, this message translates to:
  /// **'Order Notes'**
  String get orderNotes;

  /// No description provided for @notes.
  ///
  /// In en, this message translates to:
  /// **'Notes'**
  String get notes;

  /// No description provided for @specialInstructions.
  ///
  /// In en, this message translates to:
  /// **'Special instructions...'**
  String get specialInstructions;

  /// No description provided for @signIn.
  ///
  /// In en, this message translates to:
  /// **'Sign in'**
  String get signIn;

  /// No description provided for @shopCode.
  ///
  /// In en, this message translates to:
  /// **'Shop code'**
  String get shopCode;

  /// No description provided for @shopCodeHint.
  ///
  /// In en, this message translates to:
  /// **'e.g. demo'**
  String get shopCodeHint;

  /// No description provided for @shopCodeRequired.
  ///
  /// In en, this message translates to:
  /// **'Shop code is required'**
  String get shopCodeRequired;

  /// No description provided for @shopCodeOwnerHint.
  ///
  /// In en, this message translates to:
  /// **'e.g. demo, or empty for owner'**
  String get shopCodeOwnerHint;

  /// No description provided for @ownerPickShop.
  ///
  /// In en, this message translates to:
  /// **'Choose a shop'**
  String get ownerPickShop;

  /// No description provided for @ownerNoShops.
  ///
  /// In en, this message translates to:
  /// **'There are no shops yet.'**
  String get ownerNoShops;

  /// No description provided for @username.
  ///
  /// In en, this message translates to:
  /// **'Username'**
  String get username;

  /// No description provided for @usernameHint.
  ///
  /// In en, this message translates to:
  /// **'Enter username'**
  String get usernameHint;

  /// No description provided for @usernameRequired.
  ///
  /// In en, this message translates to:
  /// **'Username is required'**
  String get usernameRequired;

  /// No description provided for @password.
  ///
  /// In en, this message translates to:
  /// **'Password'**
  String get password;

  /// No description provided for @passwordHint.
  ///
  /// In en, this message translates to:
  /// **'Enter password'**
  String get passwordHint;

  /// No description provided for @passwordRequired.
  ///
  /// In en, this message translates to:
  /// **'Password is required'**
  String get passwordRequired;

  /// No description provided for @sessionExpired.
  ///
  /// In en, this message translates to:
  /// **'Session expired. Please sign in again.'**
  String get sessionExpired;

  String get paymentDetails;
  String get paymentMethod;
  String get payCash;
  String get payBkash;
  String get payNagad;
  String get payRocket;
  String get payCard;
  String get payCredit;
  String get amountCollected;
  String get appearance;
  String get customizeLook;
  String get regional;
  String get languageCurrency;
  String get thermalPrinter;
  String get bluetoothPrinterSubtitle;
  String get scanPrinters;
  String get scanningPrinters;
  String get disconnectPrinter;
  String get testPrint;
  String get printerConnected;
  String get noPrintersFound;
  String get versionLabel;
  String get engineLabel;
  String get complianceLabel;
  String get inventoryAudit;
  String get searchSkuOrName;
  String get noMatchingItems;
  String get stockLabel;
  String get adjustLabel;
  String get adjustStock;
  String get adjustmentReason;
  String get reasonDamaged;
  String get reasonGiftOut;
  String get reasonExpired;
  String get reasonReturnOut;
  String get reasonAuditOut;
  String get quantityToDeduct;
  String get notesOptional;
  String get confirmAdjustment;
  String get adjustmentRecordedSyncing;
  String get inventorySummary;
  String get inventorySummaryDesc;
  String get salesRegister;
  String get salesRegisterDesc;
  String get vatReport;
  String get vatReportDesc;
  String get businessAnalytics;
  String get businessAnalyticsDesc;
  String get noSalesTitle;
  String get noSalesMessage;
  String get syncedBadge;
  String get offlineBadge;
  String get itemsCount;
  String get printReceipt;

  /// No description provided for @offlineSignInToSync.
  ///
  /// In en, this message translates to:
  /// **'Offline. Sales are saved on this device. Sign in to sync.'**
  String get offlineSignInToSync;

  /// No description provided for @logoutDiscardTitle.
  ///
  /// In en, this message translates to:
  /// **'Delete unsynced sales?'**
  String get logoutDiscardTitle;

  /// No description provided for @logoutDiscardBody.
  ///
  /// In en, this message translates to:
  /// **'These sales and stock changes are only on this device. Logging out deletes them for good. Sync first if you can.'**
  String get logoutDiscardBody;

  /// No description provided for @logoutDiscardConfirm.
  ///
  /// In en, this message translates to:
  /// **'Delete and log out'**
  String get logoutDiscardConfirm;

  /// No description provided for @ownerLoginFailed.
  ///
  /// In en, this message translates to:
  /// **'Enter your shop code. Only the platform owner can leave it empty.'**
  String get ownerLoginFailed;

  /// No description provided for @noInternet.
  ///
  /// In en, this message translates to:
  /// **'No internet connection'**
  String get noInternet;

  /// No description provided for @close.
  ///
  /// In en, this message translates to:
  /// **'Close'**
  String get close;

  /// No description provided for @homeYourShop.
  ///
  /// In en, this message translates to:
  /// **'Your shop'**
  String get homeYourShop;

  /// No description provided for @homeTodaySales.
  ///
  /// In en, this message translates to:
  /// **'Today\'s sales'**
  String get homeTodaySales;

  /// No description provided for @homeTodayCount.
  ///
  /// In en, this message translates to:
  /// **'Sales today'**
  String get homeTodayCount;

  /// No description provided for @homeUnsynced.
  ///
  /// In en, this message translates to:
  /// **'Not synced'**
  String get homeUnsynced;

  /// No description provided for @homeLowStock.
  ///
  /// In en, this message translates to:
  /// **'Low stock'**
  String get homeLowStock;

  /// No description provided for @homeQuickActions.
  ///
  /// In en, this message translates to:
  /// **'Quick actions'**
  String get homeQuickActions;

  /// No description provided for @homeNewSale.
  ///
  /// In en, this message translates to:
  /// **'New sale'**
  String get homeNewSale;

  /// No description provided for @homeStockAdjustment.
  ///
  /// In en, this message translates to:
  /// **'Stock adjustment'**
  String get homeStockAdjustment;
}

class _AppLocalizationsDelegate
    extends LocalizationsDelegate<AppLocalizations> {
  const _AppLocalizationsDelegate();

  @override
  Future<AppLocalizations> load(Locale locale) {
    return SynchronousFuture<AppLocalizations>(lookupAppLocalizations(locale));
  }

  @override
  bool isSupported(Locale locale) =>
      <String>['bn', 'en'].contains(locale.languageCode);

  @override
  bool shouldReload(_AppLocalizationsDelegate old) => false;
}

AppLocalizations lookupAppLocalizations(Locale locale) {
  // Lookup logic when only language code is specified.
  switch (locale.languageCode) {
    case 'bn':
      return AppLocalizationsBn();
    case 'en':
      return AppLocalizationsEn();
  }

  throw FlutterError(
      'AppLocalizations.delegate failed to load unsupported locale "$locale". This is likely '
      'an issue with the localizations generation tool. Please file an issue '
      'on GitHub with a reproducible sample app and the gen-l10n configuration '
      'that was used.');
}
