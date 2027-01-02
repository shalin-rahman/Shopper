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

  /// No description provided for @refreshAll.
  ///
  /// In en, this message translates to:
  /// **'Download all products again'**
  String get refreshAll;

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

  /// No description provided for @rounding.
  ///
  /// In en, this message translates to:
  /// **'Rounding'**
  String get rounding;

  /// No description provided for @vatIncluded.
  ///
  /// In en, this message translates to:
  /// **'VAT (included)'**
  String get vatIncluded;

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

  /// No description provided for @paymentDetails.
  ///
  /// In en, this message translates to:
  /// **'Payment Details'**
  String get paymentDetails;

  /// No description provided for @paymentMethod.
  ///
  /// In en, this message translates to:
  /// **'Payment Method'**
  String get paymentMethod;

  /// No description provided for @payCash.
  ///
  /// In en, this message translates to:
  /// **'Cash'**
  String get payCash;

  /// No description provided for @banglaQrLabel.
  ///
  /// In en, this message translates to:
  /// **'Bangla QR with the amount'**
  String get banglaQrLabel;

  /// No description provided for @banglaQrHint.
  ///
  /// In en, this message translates to:
  /// **'The customer scans this with a bank or wallet app. Check that the money has arrived before you save the sale.'**
  String get banglaQrHint;

  /// No description provided for @payBkash.
  ///
  /// In en, this message translates to:
  /// **'bKash'**
  String get payBkash;

  /// No description provided for @payNagad.
  ///
  /// In en, this message translates to:
  /// **'Nagad'**
  String get payNagad;

  /// No description provided for @payRocket.
  ///
  /// In en, this message translates to:
  /// **'Rocket'**
  String get payRocket;

  /// No description provided for @payCard.
  ///
  /// In en, this message translates to:
  /// **'Bank Card'**
  String get payCard;

  /// No description provided for @payCredit.
  ///
  /// In en, this message translates to:
  /// **'On Credit'**
  String get payCredit;

  /// No description provided for @appearance.
  ///
  /// In en, this message translates to:
  /// **'Appearance'**
  String get appearance;

  /// No description provided for @customizeLook.
  ///
  /// In en, this message translates to:
  /// **'Customize your look'**
  String get customizeLook;

  /// No description provided for @regional.
  ///
  /// In en, this message translates to:
  /// **'Regional'**
  String get regional;

  /// No description provided for @languageCurrency.
  ///
  /// In en, this message translates to:
  /// **'Language and currency'**
  String get languageCurrency;

  /// No description provided for @thermalPrinter.
  ///
  /// In en, this message translates to:
  /// **'Thermal Printer'**
  String get thermalPrinter;

  /// No description provided for @bluetoothPrinterSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Pair a 58 mm or 80 mm Bluetooth receipt printer'**
  String get bluetoothPrinterSubtitle;

  /// No description provided for @scanPrinters.
  ///
  /// In en, this message translates to:
  /// **'Scan Printers'**
  String get scanPrinters;

  /// No description provided for @scanningPrinters.
  ///
  /// In en, this message translates to:
  /// **'Scanning Bluetooth printers...'**
  String get scanningPrinters;

  /// No description provided for @disconnectPrinter.
  ///
  /// In en, this message translates to:
  /// **'Disconnect'**
  String get disconnectPrinter;

  /// No description provided for @testPrint.
  ///
  /// In en, this message translates to:
  /// **'Test Print'**
  String get testPrint;

  /// No description provided for @printerConnected.
  ///
  /// In en, this message translates to:
  /// **'Printer Connected'**
  String get printerConnected;

  /// No description provided for @noPrintersFound.
  ///
  /// In en, this message translates to:
  /// **'No bonded Bluetooth printers found'**
  String get noPrintersFound;

  /// No description provided for @versionLabel.
  ///
  /// In en, this message translates to:
  /// **'Version'**
  String get versionLabel;

  /// No description provided for @engineLabel.
  ///
  /// In en, this message translates to:
  /// **'Engine'**
  String get engineLabel;

  /// No description provided for @complianceLabel.
  ///
  /// In en, this message translates to:
  /// **'Compliance'**
  String get complianceLabel;

  /// No description provided for @inventoryAudit.
  ///
  /// In en, this message translates to:
  /// **'Inventory Audit'**
  String get inventoryAudit;

  /// No description provided for @searchSkuOrName.
  ///
  /// In en, this message translates to:
  /// **'Search SKU or Name...'**
  String get searchSkuOrName;

  /// No description provided for @noMatchingItems.
  ///
  /// In en, this message translates to:
  /// **'No items matching search'**
  String get noMatchingItems;

  /// No description provided for @stockLabel.
  ///
  /// In en, this message translates to:
  /// **'Stock'**
  String get stockLabel;

  /// No description provided for @adjustLabel.
  ///
  /// In en, this message translates to:
  /// **'Adjust'**
  String get adjustLabel;

  /// No description provided for @adjustStock.
  ///
  /// In en, this message translates to:
  /// **'Adjust Stock'**
  String get adjustStock;

  /// No description provided for @adjustmentReason.
  ///
  /// In en, this message translates to:
  /// **'Adjustment Reason'**
  String get adjustmentReason;

  /// No description provided for @reasonDamaged.
  ///
  /// In en, this message translates to:
  /// **'Damaged'**
  String get reasonDamaged;

  /// No description provided for @reasonGiftOut.
  ///
  /// In en, this message translates to:
  /// **'Gift/Promotional'**
  String get reasonGiftOut;

  /// No description provided for @reasonExpired.
  ///
  /// In en, this message translates to:
  /// **'Expired'**
  String get reasonExpired;

  /// No description provided for @reasonReturnOut.
  ///
  /// In en, this message translates to:
  /// **'Return Out'**
  String get reasonReturnOut;

  /// No description provided for @reasonAuditOut.
  ///
  /// In en, this message translates to:
  /// **'Audit Deduction'**
  String get reasonAuditOut;

  /// No description provided for @quantityToDeduct.
  ///
  /// In en, this message translates to:
  /// **'Quantity to Deduct'**
  String get quantityToDeduct;

  /// No description provided for @notesOptional.
  ///
  /// In en, this message translates to:
  /// **'Notes (Optional)'**
  String get notesOptional;

  /// No description provided for @confirmAdjustment.
  ///
  /// In en, this message translates to:
  /// **'Confirm Adjustment'**
  String get confirmAdjustment;

  /// No description provided for @adjustmentRecordedSyncing.
  ///
  /// In en, this message translates to:
  /// **'Adjustment recorded and syncing...'**
  String get adjustmentRecordedSyncing;

  /// No description provided for @inventorySummary.
  ///
  /// In en, this message translates to:
  /// **'Inventory Summary'**
  String get inventorySummary;

  /// No description provided for @inventorySummaryDesc.
  ///
  /// In en, this message translates to:
  /// **'Detailed valuation of stock'**
  String get inventorySummaryDesc;

  /// No description provided for @salesRegister.
  ///
  /// In en, this message translates to:
  /// **'Sales Register'**
  String get salesRegister;

  /// No description provided for @salesRegisterDesc.
  ///
  /// In en, this message translates to:
  /// **'Daily and monthly sales logs'**
  String get salesRegisterDesc;

  /// No description provided for @vatReport.
  ///
  /// In en, this message translates to:
  /// **'VAT Report'**
  String get vatReport;

  /// No description provided for @vatReportDesc.
  ///
  /// In en, this message translates to:
  /// **'Mushak 6.3 compliance totals'**
  String get vatReportDesc;

  /// No description provided for @businessAnalytics.
  ///
  /// In en, this message translates to:
  /// **'Business Analytics'**
  String get businessAnalytics;

  /// No description provided for @businessAnalyticsDesc.
  ///
  /// In en, this message translates to:
  /// **'ITR & reorder metrics'**
  String get businessAnalyticsDesc;

  /// No description provided for @noSalesTitle.
  ///
  /// In en, this message translates to:
  /// **'No Sales'**
  String get noSalesTitle;

  /// No description provided for @noSalesMessage.
  ///
  /// In en, this message translates to:
  /// **'No sales recorded yet'**
  String get noSalesMessage;

  /// No description provided for @syncedBadge.
  ///
  /// In en, this message translates to:
  /// **'SYNCED'**
  String get syncedBadge;

  /// No description provided for @offlineBadge.
  ///
  /// In en, this message translates to:
  /// **'OFFLINE'**
  String get offlineBadge;

  /// No description provided for @cancelledBadge.
  ///
  /// In en, this message translates to:
  /// **'CANCELLED'**
  String get cancelledBadge;

  /// No description provided for @itemsCount.
  ///
  /// In en, this message translates to:
  /// **'items'**
  String get itemsCount;

  /// No description provided for @printReceipt.
  ///
  /// In en, this message translates to:
  /// **'Print Receipt'**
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

  /// No description provided for @loginWaitMinutes.
  ///
  /// In en, this message translates to:
  /// **'Too many wrong tries. Wait {minutes} min, then try again.'**
  String loginWaitMinutes(String minutes);

  /// No description provided for @loginWait.
  ///
  /// In en, this message translates to:
  /// **'Too many tries. Wait a little, then try again.'**
  String get loginWait;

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

  /// No description provided for @scanHint.
  ///
  /// In en, this message translates to:
  /// **'Point the camera at a price tag, or type the code.'**
  String get scanHint;

  /// No description provided for @scanCode.
  ///
  /// In en, this message translates to:
  /// **'Barcode or SKU'**
  String get scanCode;

  /// No description provided for @scanNotFound.
  ///
  /// In en, this message translates to:
  /// **'No product has the code {code}. Refresh products and try again.'**
  String scanNotFound(String code);

  /// No description provided for @scanAdd.
  ///
  /// In en, this message translates to:
  /// **'Add to sale'**
  String get scanAdd;

  /// No description provided for @scanAdded.
  ///
  /// In en, this message translates to:
  /// **'{name} added to the sale'**
  String scanAdded(String name);

  /// No description provided for @scanStock.
  ///
  /// In en, this message translates to:
  /// **'In stock: {count}'**
  String scanStock(String count);

  /// No description provided for @theme.
  ///
  /// In en, this message translates to:
  /// **'Theme'**
  String get theme;

  /// No description provided for @themeSubtitle.
  ///
  /// In en, this message translates to:
  /// **'Choose your preferred theme'**
  String get themeSubtitle;

  /// No description provided for @themeLight.
  ///
  /// In en, this message translates to:
  /// **'Light'**
  String get themeLight;

  /// No description provided for @themeDark.
  ///
  /// In en, this message translates to:
  /// **'Dark'**
  String get themeDark;

  /// No description provided for @themeSystem.
  ///
  /// In en, this message translates to:
  /// **'System'**
  String get themeSystem;

  /// No description provided for @outOfStock.
  ///
  /// In en, this message translates to:
  /// **'Out of Stock'**
  String get outOfStock;

  /// No description provided for @syncNow.
  ///
  /// In en, this message translates to:
  /// **'Sync now'**
  String get syncNow;

  /// No description provided for @increaseQuantity.
  ///
  /// In en, this message translates to:
  /// **'Increase quantity'**
  String get increaseQuantity;

  /// No description provided for @decreaseQuantity.
  ///
  /// In en, this message translates to:
  /// **'Decrease quantity'**
  String get decreaseQuantity;

  /// No description provided for @clearSearch.
  ///
  /// In en, this message translates to:
  /// **'Clear search'**
  String get clearSearch;

  /// No description provided for @serverUnreachable.
  ///
  /// In en, this message translates to:
  /// **'Server cannot be reached'**
  String get serverUnreachable;

  /// No description provided for @salesWaiting.
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 sale waiting to be sent} other{{count} sales waiting to be sent}}'**
  String salesWaiting(int count);

  /// No description provided for @navHome.
  ///
  /// In en, this message translates to:
  /// **'Home'**
  String get navHome;

  /// No description provided for @vatReportTitle.
  ///
  /// In en, this message translates to:
  /// **'VAT Report (Mushak 6.3)'**
  String get vatReportTitle;

  /// No description provided for @amountReceived.
  ///
  /// In en, this message translates to:
  /// **'Money received (৳)'**
  String get amountReceived;

  /// No description provided for @changeDue.
  ///
  /// In en, this message translates to:
  /// **'Change'**
  String get changeDue;

  /// No description provided for @dueConfirmTitle.
  ///
  /// In en, this message translates to:
  /// **'Leave {amount} due?'**
  String dueConfirmTitle(String amount);

  /// No description provided for @dueConfirmBody.
  ///
  /// In en, this message translates to:
  /// **'The money received is less than the total. The rest is recorded as due.'**
  String get dueConfirmBody;

  /// No description provided for @buyerNumberTitle.
  ///
  /// In en, this message translates to:
  /// **'Take the buyer\'s number'**
  String get buyerNumberTitle;

  /// No description provided for @buyerNumberBody.
  ///
  /// In en, this message translates to:
  /// **'A sale of {amount} or more needs the buyer\'s name and BIN, NID or TIN. Write them down now. The office adds the number on the web.'**
  String buyerNumberBody(String amount);

  /// No description provided for @syncRejected.
  ///
  /// In en, this message translates to:
  /// **'Sales the server did not accept: {count}'**
  String syncRejected(int count);

  /// No description provided for @syncNoStock.
  ///
  /// In en, this message translates to:
  /// **'Not enough stock on the server. Receive the stock there, then retry.'**
  String get syncNoStock;

  /// No description provided for @amountInvalid.
  ///
  /// In en, this message translates to:
  /// **'Enter the money received as a number.'**
  String get amountInvalid;

  /// No description provided for @syncSignIn.
  ///
  /// In en, this message translates to:
  /// **'Sign in to sync. Your sales are saved on this phone.'**
  String get syncSignIn;

  /// No description provided for @analyticsEmpty.
  ///
  /// In en, this message translates to:
  /// **'Make a sale or load products to see numbers here.'**
  String get analyticsEmpty;

  /// No description provided for @avgSale.
  ///
  /// In en, this message translates to:
  /// **'Average sale'**
  String get avgSale;

  /// No description provided for @stockValueCost.
  ///
  /// In en, this message translates to:
  /// **'Stock value at cost'**
  String get stockValueCost;

  /// No description provided for @stockValueRetail.
  ///
  /// In en, this message translates to:
  /// **'Stock value at sale price'**
  String get stockValueRetail;

  /// No description provided for @costOfSales.
  ///
  /// In en, this message translates to:
  /// **'Cost of goods sold (estimate)'**
  String get costOfSales;

  /// No description provided for @stockTurnover.
  ///
  /// In en, this message translates to:
  /// **'Stock turnover'**
  String get stockTurnover;

  /// No description provided for @topProducts.
  ///
  /// In en, this message translates to:
  /// **'Top selling products'**
  String get topProducts;

  /// No description provided for @soldCount.
  ///
  /// In en, this message translates to:
  /// **'{count} sold'**
  String soldCount(String count);

  /// No description provided for @reorderSoon.
  ///
  /// In en, this message translates to:
  /// **'Reorder soon'**
  String get reorderSoon;

  /// No description provided for @reorderNone.
  ///
  /// In en, this message translates to:
  /// **'No product is running low.'**
  String get reorderNone;

  /// No description provided for @leftCount.
  ///
  /// In en, this message translates to:
  /// **'{count} left'**
  String leftCount(String count);

  /// No description provided for @unitsInStock.
  ///
  /// In en, this message translates to:
  /// **'Units in stock'**
  String get unitsInStock;

  /// No description provided for @unitsOfProducts.
  ///
  /// In en, this message translates to:
  /// **'{units} ({products} products)'**
  String unitsOfProducts(String units, int products);

  /// No description provided for @lowOrOut.
  ///
  /// In en, this message translates to:
  /// **'Low or out of stock'**
  String get lowOrOut;

  /// No description provided for @badgeOut.
  ///
  /// In en, this message translates to:
  /// **'OUT'**
  String get badgeOut;

  /// No description provided for @badgeLow.
  ///
  /// In en, this message translates to:
  /// **'LOW'**
  String get badgeLow;

  /// No description provided for @badgeOk.
  ///
  /// In en, this message translates to:
  /// **'OK'**
  String get badgeOk;

  /// No description provided for @unitPiece.
  ///
  /// In en, this message translates to:
  /// **'pcs'**
  String get unitPiece;

  /// No description provided for @unitCost.
  ///
  /// In en, this message translates to:
  /// **'Unit cost'**
  String get unitCost;

  /// No description provided for @unitPrice.
  ///
  /// In en, this message translates to:
  /// **'Unit price'**
  String get unitPrice;

  /// No description provided for @vatSummary.
  ///
  /// In en, this message translates to:
  /// **'Mushak 6.3 summary'**
  String get vatSummary;

  /// No description provided for @taxableValue.
  ///
  /// In en, this message translates to:
  /// **'Taxable value'**
  String get taxableValue;

  /// No description provided for @complianceValue.
  ///
  /// In en, this message translates to:
  /// **'Mushak 6.3 ready'**
  String get complianceValue;

  /// No description provided for @shopActive.
  ///
  /// In en, this message translates to:
  /// **'Active'**
  String get shopActive;

  /// No description provided for @shopTrialing.
  ///
  /// In en, this message translates to:
  /// **'Trial'**
  String get shopTrialing;

  /// No description provided for @shopPastDue.
  ///
  /// In en, this message translates to:
  /// **'Payment due'**
  String get shopPastDue;

  /// No description provided for @errorGeneric.
  ///
  /// In en, this message translates to:
  /// **'Something went wrong. Try again.'**
  String get errorGeneric;

  /// No description provided for @errorServer.
  ///
  /// In en, this message translates to:
  /// **'Could not reach the server. Check the connection and try again.'**
  String get errorServer;

  /// No description provided for @errorLogin.
  ///
  /// In en, this message translates to:
  /// **'Wrong shop code, username or password.'**
  String get errorLogin;

  /// No description provided for @errorShopCode.
  ///
  /// In en, this message translates to:
  /// **'Enter the shop code with letters, digits and hyphens only.'**
  String get errorShopCode;

  /// No description provided for @errorShopUnknown.
  ///
  /// In en, this message translates to:
  /// **'This shop was not found or is not active.'**
  String get errorShopUnknown;

  /// No description provided for @errorShopUnsynced.
  ///
  /// In en, this message translates to:
  /// **'The last shop on this phone has sales or stock changes that are not synced. Log in to {shop} and sync first.'**
  String errorShopUnsynced(String shop);

  /// No description provided for @errorQuantity.
  ///
  /// In en, this message translates to:
  /// **'The quantity must be more than 0.'**
  String get errorQuantity;

  /// No description provided for @errorCartEmpty.
  ///
  /// In en, this message translates to:
  /// **'The cart is empty.'**
  String get errorCartEmpty;

  /// No description provided for @errorPhone.
  ///
  /// In en, this message translates to:
  /// **'Enter a valid phone number for the customer.'**
  String get errorPhone;

  /// No description provided for @errorProductMissing.
  ///
  /// In en, this message translates to:
  /// **'This product is not on the phone. Refresh the products.'**
  String get errorProductMissing;

  /// No description provided for @errorSync.
  ///
  /// In en, this message translates to:
  /// **'The server did not accept the sales. They are saved on this phone. Try again later.'**
  String get errorSync;

  /// No description provided for @errorAdjustment.
  ///
  /// In en, this message translates to:
  /// **'The server did not accept the stock change.'**
  String get errorAdjustment;

  /// No description provided for @errorPrinterConnect.
  ///
  /// In en, this message translates to:
  /// **'Could not connect to the printer.'**
  String get errorPrinterConnect;

  /// No description provided for @errorPrint.
  ///
  /// In en, this message translates to:
  /// **'Could not print the receipt.'**
  String get errorPrint;

  /// No description provided for @adjustmentsRejected.
  ///
  /// In en, this message translates to:
  /// **'The server did not accept these stock changes: {count}. They stay on this phone and are tried again.'**
  String adjustmentsRejected(int count);

  /// No description provided for @adjustmentsNeedManager.
  ///
  /// In en, this message translates to:
  /// **'Stock changes waiting on this phone: {count}. A manager must sign in to send them.'**
  String adjustmentsNeedManager(int count);

  /// No description provided for @quantityIn.
  ///
  /// In en, this message translates to:
  /// **'Quantity {unit}'**
  String quantityIn(String unit);

  /// No description provided for @quantityByMoney.
  ///
  /// In en, this message translates to:
  /// **'Taka'**
  String get quantityByMoney;

  /// No description provided for @quantityMoneyLabel.
  ///
  /// In en, this message translates to:
  /// **'Money to spend, with VAT (৳)'**
  String get quantityMoneyLabel;

  /// No description provided for @removeLine.
  ///
  /// In en, this message translates to:
  /// **'Remove from the cart'**
  String get removeLine;

  /// No description provided for @receiptInvoice.
  ///
  /// In en, this message translates to:
  /// **'Invoice'**
  String get receiptInvoice;

  /// No description provided for @receiptDate.
  ///
  /// In en, this message translates to:
  /// **'Date'**
  String get receiptDate;

  /// No description provided for @receiptCashier.
  ///
  /// In en, this message translates to:
  /// **'Cashier'**
  String get receiptCashier;

  /// No description provided for @receiptCustomer.
  ///
  /// In en, this message translates to:
  /// **'Customer'**
  String get receiptCustomer;

  /// No description provided for @receiptDiscount.
  ///
  /// In en, this message translates to:
  /// **'Discount'**
  String get receiptDiscount;

  /// No description provided for @receiptVat.
  ///
  /// In en, this message translates to:
  /// **'VAT'**
  String get receiptVat;

  /// No description provided for @receiptReceived.
  ///
  /// In en, this message translates to:
  /// **'Received'**
  String get receiptReceived;

  /// No description provided for @receiptChange.
  ///
  /// In en, this message translates to:
  /// **'Change'**
  String get receiptChange;

  /// No description provided for @receiptPaid.
  ///
  /// In en, this message translates to:
  /// **'Paid'**
  String get receiptPaid;

  /// No description provided for @receiptDue.
  ///
  /// In en, this message translates to:
  /// **'Due'**
  String get receiptDue;

  /// No description provided for @receiptCopy.
  ///
  /// In en, this message translates to:
  /// **'Copy'**
  String get receiptCopy;

  /// No description provided for @receiptMushak.
  ///
  /// In en, this message translates to:
  /// **'Mushak 6.3'**
  String get receiptMushak;

  /// No description provided for @receiptVatOn.
  ///
  /// In en, this message translates to:
  /// **'VAT {rate}% on {value}: {vat}'**
  String receiptVatOn(String rate, String value, String vat);

  /// No description provided for @receiptWarranty.
  ///
  /// In en, this message translates to:
  /// **'Warranty: {months, plural, =1{1 month} other{{months} months}}, until {date}'**
  String receiptWarranty(int months, String date);

  /// No description provided for @receiptSerial.
  ///
  /// In en, this message translates to:
  /// **'No. {number}'**
  String receiptSerial(String number);

  /// No description provided for @serials.
  ///
  /// In en, this message translates to:
  /// **'Serial numbers'**
  String get serials;

  /// No description provided for @serialsHint.
  ///
  /// In en, this message translates to:
  /// **'Scan or type one number on each line. You can leave it empty and fill it in later on the web.'**
  String get serialsHint;

  /// No description provided for @serialsCount.
  ///
  /// In en, this message translates to:
  /// **'{n} of {of}'**
  String serialsCount(int n, int of);

  /// No description provided for @serialsTooMany.
  ///
  /// In en, this message translates to:
  /// **'{name}: more numbers than pieces sold.'**
  String serialsTooMany(String name);

  /// No description provided for @serialsTwice.
  ///
  /// In en, this message translates to:
  /// **'Number {number} is on two lines.'**
  String serialsTwice(String number);

  /// No description provided for @serialsScan.
  ///
  /// In en, this message translates to:
  /// **'Scan with the camera'**
  String get serialsScan;

  /// No description provided for @receiptThanks.
  ///
  /// In en, this message translates to:
  /// **'Thank you for shopping!'**
  String get receiptThanks;

  /// No description provided for @paperWidth.
  ///
  /// In en, this message translates to:
  /// **'Paper width'**
  String get paperWidth;

  /// No description provided for @paperWidthMm.
  ///
  /// In en, this message translates to:
  /// **'{mm} mm'**
  String paperWidthMm(String mm);

  /// No description provided for @discount.
  ///
  /// In en, this message translates to:
  /// **'Discount'**
  String get discount;

  /// No description provided for @discountInvalid.
  ///
  /// In en, this message translates to:
  /// **'The discount is not valid for this bill.'**
  String get discountInvalid;

  /// No description provided for @creditNeedsCustomer.
  ///
  /// In en, this message translates to:
  /// **'Choose a customer, or give a name and phone, to sell on credit.'**
  String get creditNeedsCustomer;

  /// No description provided for @customerOwes.
  ///
  /// In en, this message translates to:
  /// **'Owes {amount}'**
  String customerOwes(String amount);

  /// No description provided for @managerApprovalTitle.
  ///
  /// In en, this message translates to:
  /// **'Manager\'s approval'**
  String get managerApprovalTitle;

  /// No description provided for @managerApprovalBody.
  ///
  /// In en, this message translates to:
  /// **'This discount is above the cashier\'s limit.'**
  String get managerApprovalBody;

  /// No description provided for @managerNeedsConnection.
  ///
  /// In en, this message translates to:
  /// **'A manager\'s approval needs a connection.'**
  String get managerNeedsConnection;

  /// No description provided for @managerRefused.
  ///
  /// In en, this message translates to:
  /// **'That login cannot approve this discount.'**
  String get managerRefused;

  /// No description provided for @shift.
  ///
  /// In en, this message translates to:
  /// **'Shift'**
  String get shift;

  /// No description provided for @shiftOpeningCash.
  ///
  /// In en, this message translates to:
  /// **'Cash in the drawer at the start'**
  String get shiftOpeningCash;

  /// No description provided for @shiftOpen.
  ///
  /// In en, this message translates to:
  /// **'Open shift'**
  String get shiftOpen;

  /// No description provided for @shiftOpenedAt.
  ///
  /// In en, this message translates to:
  /// **'Open since {time}'**
  String shiftOpenedAt(String time);

  /// No description provided for @shiftStartedWith.
  ///
  /// In en, this message translates to:
  /// **'Started with {amount}'**
  String shiftStartedWith(String amount);

  /// No description provided for @shiftCounted.
  ///
  /// In en, this message translates to:
  /// **'Cash counted now'**
  String get shiftCounted;

  /// No description provided for @shiftNote.
  ///
  /// In en, this message translates to:
  /// **'Note (optional)'**
  String get shiftNote;

  /// No description provided for @shiftClose.
  ///
  /// In en, this message translates to:
  /// **'Close shift'**
  String get shiftClose;

  /// No description provided for @shiftCloseAnyway.
  ///
  /// In en, this message translates to:
  /// **'Close anyway'**
  String get shiftCloseAnyway;

  /// No description provided for @shiftSyncNow.
  ///
  /// In en, this message translates to:
  /// **'Sync now'**
  String get shiftSyncNow;

  /// No description provided for @shiftUnsent.
  ///
  /// In en, this message translates to:
  /// **'{count, plural, =1{1 sale is not sent yet. Send it before closing.} other{{count} sales are not sent yet. Send them before closing.}}'**
  String shiftUnsent(int count);

  /// No description provided for @shiftBadAmount.
  ///
  /// In en, this message translates to:
  /// **'Enter an amount'**
  String get shiftBadAmount;

  /// No description provided for @shiftLast.
  ///
  /// In en, this message translates to:
  /// **'Last shift'**
  String get shiftLast;

  /// No description provided for @shiftCountedAmount.
  ///
  /// In en, this message translates to:
  /// **'Counted {amount}'**
  String shiftCountedAmount(String amount);

  /// No description provided for @shiftExpectedAmount.
  ///
  /// In en, this message translates to:
  /// **'Expected {amount}'**
  String shiftExpectedAmount(String amount);

  /// No description provided for @shiftDifferenceAmount.
  ///
  /// In en, this message translates to:
  /// **'Difference {amount}'**
  String shiftDifferenceAmount(String amount);

  /// No description provided for @shiftWaiting.
  ///
  /// In en, this message translates to:
  /// **'The expected cash shows after this is sent to the server.'**
  String get shiftWaiting;

  /// No description provided for @pricesFrom.
  ///
  /// In en, this message translates to:
  /// **'Prices from {time}'**
  String pricesFrom(String time);

  /// No description provided for @pricesNever.
  ///
  /// In en, this message translates to:
  /// **'Prices were never downloaded to this phone.'**
  String get pricesNever;

  /// No description provided for @pricesRefreshing.
  ///
  /// In en, this message translates to:
  /// **'Getting new prices…'**
  String get pricesRefreshing;

  /// No description provided for @pricesRefreshFailed.
  ///
  /// In en, this message translates to:
  /// **'Could not get new prices.'**
  String get pricesRefreshFailed;

  /// No description provided for @pricesMayBeOld.
  ///
  /// In en, this message translates to:
  /// **'They may have changed since. You can still sell.'**
  String get pricesMayBeOld;

  /// No description provided for @changePrice.
  ///
  /// In en, this message translates to:
  /// **'Change price'**
  String get changePrice;

  /// No description provided for @priceOf.
  ///
  /// In en, this message translates to:
  /// **'Price of 1 {unit}'**
  String priceOf(String unit);

  /// No description provided for @phoneSalesDays.
  ///
  /// In en, this message translates to:
  /// **'Last {days} days on this phone. Older sales are on the web.'**
  String phoneSalesDays(int days);

  /// No description provided for @phoneSalesIncomplete.
  ///
  /// In en, this message translates to:
  /// **'Some of these days were already removed from this phone. See the web for full figures.'**
  String get phoneSalesIncomplete;

  /// No description provided for @olderSalesOnWeb.
  ///
  /// In en, this message translates to:
  /// **'Older sales are not on this phone. Reprint or return them on the web.'**
  String get olderSalesOnWeb;

  /// No description provided for @showMore.
  ///
  /// In en, this message translates to:
  /// **'Show more'**
  String get showMore;

  /// No description provided for @priceThisSaleOnly.
  ///
  /// In en, this message translates to:
  /// **'For this sale only. The product keeps its price.'**
  String get priceThisSaleOnly;

  /// No description provided for @amountExact.
  ///
  /// In en, this message translates to:
  /// **'Exact amount'**
  String get amountExact;

  /// No description provided for @showPassword.
  ///
  /// In en, this message translates to:
  /// **'Show password'**
  String get showPassword;

  /// No description provided for @hidePassword.
  ///
  /// In en, this message translates to:
  /// **'Hide password'**
  String get hidePassword;

  /// No description provided for @holdSale.
  ///
  /// In en, this message translates to:
  /// **'Hold this sale'**
  String get holdSale;

  /// No description provided for @hold.
  ///
  /// In en, this message translates to:
  /// **'Hold'**
  String get hold;

  /// No description provided for @holdSaleBody.
  ///
  /// In en, this message translates to:
  /// **'The cart is set aside on this phone. Stock does not change until you sell it. Logging out deletes held sales.'**
  String get holdSaleBody;

  /// No description provided for @heldSales.
  ///
  /// In en, this message translates to:
  /// **'Held sales'**
  String get heldSales;

  /// No description provided for @heldSalesCount.
  ///
  /// In en, this message translates to:
  /// **'Held sales ({count})'**
  String heldSalesCount(int count);

  /// No description provided for @heldNone.
  ///
  /// In en, this message translates to:
  /// **'No held sales'**
  String get heldNone;

  /// No description provided for @heldAtLines.
  ///
  /// In en, this message translates to:
  /// **'{time} · {lines} products'**
  String heldAtLines(String time, int lines);

  /// No description provided for @heldDelete.
  ///
  /// In en, this message translates to:
  /// **'Delete'**
  String get heldDelete;

  /// No description provided for @heldDeleteTitle.
  ///
  /// In en, this message translates to:
  /// **'Delete this held sale?'**
  String get heldDeleteTitle;

  /// No description provided for @heldDeleteBody.
  ///
  /// In en, this message translates to:
  /// **'It cannot be brought back.'**
  String get heldDeleteBody;

  /// No description provided for @heldBack.
  ///
  /// In en, this message translates to:
  /// **'Check this sale'**
  String get heldBack;

  /// No description provided for @heldCurrentToo.
  ///
  /// In en, this message translates to:
  /// **'The cart that was open is now in held sales.'**
  String get heldCurrentToo;

  /// No description provided for @heldPriceChanged.
  ///
  /// In en, this message translates to:
  /// **'{name}: the price was ৳{from}, now ৳{to}.'**
  String heldPriceChanged(String name, String from, String to);

  /// No description provided for @heldMissing.
  ///
  /// In en, this message translates to:
  /// **'{name} is no longer sold and was left out.'**
  String heldMissing(String name);

  /// No description provided for @errorHeldGone.
  ///
  /// In en, this message translates to:
  /// **'This held sale is no longer on the phone.'**
  String get errorHeldGone;

  /// No description provided for @errorHeldNothing.
  ///
  /// In en, this message translates to:
  /// **'None of these products is sold any more. Delete this held sale.'**
  String get errorHeldNothing;

  /// No description provided for @cameraRefused.
  ///
  /// In en, this message translates to:
  /// **'The camera cannot be used. Allow it in the phone settings, or type the number.'**
  String get cameraRefused;

  /// No description provided for @bluetoothRefused.
  ///
  /// In en, this message translates to:
  /// **'Bluetooth cannot be used. In the phone settings, allow Location or Nearby devices for this app. Android asks for it to find printers.'**
  String get bluetoothRefused;

  /// No description provided for @bluetoothOff.
  ///
  /// In en, this message translates to:
  /// **'Bluetooth is off. Turn it on, then scan again.'**
  String get bluetoothOff;

  /// No description provided for @weight250g.
  ///
  /// In en, this message translates to:
  /// **'250 g'**
  String get weight250g;

  /// No description provided for @weight500g.
  ///
  /// In en, this message translates to:
  /// **'500 g'**
  String get weight500g;

  /// No description provided for @weight1kg.
  ///
  /// In en, this message translates to:
  /// **'1 kg'**
  String get weight1kg;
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
