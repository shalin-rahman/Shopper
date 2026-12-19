// ignore: unused_import
import 'package:intl/intl.dart' as intl;
import 'app_localizations.dart';

// ignore_for_file: type=lint

/// The translations for English (`en`).
class AppLocalizationsEn extends AppLocalizations {
  AppLocalizationsEn([String locale = 'en']) : super(locale);

  @override
  String get appTitle => 'Shopper Mobile';

  @override
  String get welcomeMessage => 'Welcome to Shopper Mobile POS';

  @override
  String get scanProduct => 'Scan Product';

  @override
  String get search => 'Search';

  @override
  String get cart => 'Cart';

  @override
  String get checkout => 'Checkout';

  @override
  String get products => 'Products';

  @override
  String get reports => 'Reports';

  @override
  String get settings => 'Settings';

  @override
  String get logout => 'Logout';

  @override
  String get online => 'Online';

  @override
  String get offline => 'Offline';

  @override
  String get syncing => 'Syncing...';

  @override
  String get syncComplete => 'Sync Complete';

  @override
  String get error => 'Error';

  @override
  String get retry => 'Retry';

  @override
  String get loading => 'Loading...';

  @override
  String get noData => 'No data available';

  @override
  String get confirm => 'Confirm';

  @override
  String get cancel => 'Cancel';

  @override
  String get searchProducts => 'Search products...';

  @override
  String get noProductsFound => 'No products found';

  @override
  String get refresh => 'Refresh';

  @override
  String get cartEmpty => 'Your cart is empty';

  @override
  String get goToProducts => 'Go to Products';

  @override
  String get pricePrefix => 'Price:';

  @override
  String get subtotal => 'Subtotal';

  @override
  String get taxVat => 'Tax (VAT)';

  @override
  String get total => 'Total';

  @override
  String get orderPlacedSuccess => 'Order placed successfully!';

  @override
  String get placeOrder => 'Place Order & Print Receipt';

  @override
  String get orderSummary => 'Order Summary';

  @override
  String get totalAmount => 'Total Amount';

  @override
  String get customerInfo => 'Customer Information (Optional)';

  @override
  String get customerName => 'Customer Name';

  @override
  String get enterCustomerName => 'Enter customer name';

  @override
  String get phoneNumber => 'Phone Number';

  @override
  String get enterPhoneNumber => 'Enter phone number';

  @override
  String get orderNotes => 'Order Notes';

  @override
  String get notes => 'Notes';

  @override
  String get specialInstructions => 'Special instructions...';

  @override
  String get signIn => 'Sign in';

  @override
  String get shopCode => 'Shop code';

  @override
  String get shopCodeHint => 'e.g. demo';

  @override
  String get shopCodeRequired => 'Shop code is required';

  @override
  String get shopCodeOwnerHint => 'e.g. demo, or empty for owner';

  @override
  String get ownerPickShop => 'Choose a shop';

  @override
  String get ownerNoShops => 'There are no shops yet.';

  @override
  String get username => 'Username';

  @override
  String get usernameHint => 'Enter username';

  @override
  String get usernameRequired => 'Username is required';

  @override
  String get password => 'Password';

  @override
  String get passwordHint => 'Enter password';

  @override
  String get passwordRequired => 'Password is required';

  @override
  String get sessionExpired => 'Session expired. Please sign in again.';

  @override
  String get offlineSignInToSync =>
      'Offline. Sales are saved on this device. Sign in to sync.';

  @override
  String get logoutDiscardTitle => 'Delete unsynced sales?';

  @override
  String get logoutDiscardBody =>
      'These sales and stock changes are only on this device. Logging out deletes them for good. Sync first if you can.';

  @override
  String get logoutDiscardConfirm => 'Delete and log out';

  @override
  String get ownerLoginFailed =>
      'Enter your shop code. Only the platform owner can leave it empty.';

  @override
  String get noInternet => 'No internet connection';

  @override
  String get close => 'Close';

  @override
  String get homeYourShop => 'Your shop';

  @override
  String get homeTodaySales => 'Today\'s sales';

  @override
  String get homeTodayCount => 'Sales today';

  @override
  String get homeUnsynced => 'Not synced';

  @override
  String get homeLowStock => 'Low stock';

  @override
  String get homeQuickActions => 'Quick actions';

  @override
  String get homeNewSale => 'New sale';

  @override
  String get homeStockAdjustment => 'Stock adjustment';
}
