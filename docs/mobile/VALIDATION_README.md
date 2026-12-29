# Validation System Documentation

## Overview

The Shopper Mobile POS application implements a comprehensive validation system that ensures data integrity across all layers of the application. The validation system provides early error detection, user-friendly error messages, and consistent validation behavior throughout the app.

## Architecture

### Core Components

1. **ValidationResult Class** (`lib/core/validation/validation.dart`)
   - Represents the result of a validation operation
   - Contains `isValid` boolean and `errors` list
   - Provides `merge()` method for combining multiple validations

2. **ValidationUtils Class** (`lib/core/validation/validation.dart`)
   - Static utility methods for common validation rules
   - Includes email, phone, URL, date, numeric, and string validations

3. **ValidationFailure Class** (`lib/core/error/failures.dart`)
   - Extends the base Failure class
   - Handles validation-specific error information
   - Supports both single and multiple error messages

### Validation Flow

```
User Input → BLoC Event → Use Case → Parameter Validation → Repository → API/Local Storage
     ↓              ↓              ↓              ↓              ↓
Validation     Validation     Validation     Business     Network/
Failure        Failure        Failure        Logic        Database
     ↓              ↓              ↓              ↓              ↓
UI Error       UI Error       UI Error       UI Error     UI Error
Display        Display        Display        Display      Display
```

## Entity Validation

These entities have `validate()`, which returns a `ValidationResult`; the rules are in `lib/domain/entities/`.

- **User:** id, name and role required; role is one of admin, manager, accountant, cashier, staff; email and phone are checked when given.
- **Product:** id, English name and price required; optional fields are checked when given.
- **CartItem, Cart:** quantity above 0 (up to 9999, or 999999 for goods sold by weight without a pack), price and discount limits, at most 999 items.
- **OrderSummary:** counts and revenue not negative and consistent.
- **AppSettings:** sync every 5 to 1440 minutes, backup every 1 to 365 days, printer address and type, currency symbol of 1 to 5 characters, 0 to 4 decimal places.

## Use Case Validation

- **LoginParams:** shop code (letters, digits, hyphens), username and password required; password at most 128 characters.
- **AddToCartParams:** product id, quantity above 0 and at most 999999, discount, notes.
- **CreateOrderParams:** a valid, non-empty cart; customer name, phone and notes when given.
- **GetProductsParams:** limit 1 to 1000, offset, category, search text.

## BLoC Layer Integration

All BLoC classes handle `ValidationFailure` specifically:

```dart
result.fold(
  (failure) {
    if (failure is ValidationFailure) {
      emit(ErrorState(failure.errors.isNotEmpty ? failure.errors.first : failure.message));
    } else {
      emit(ErrorState(failure.message));
    }
  },
  (data) => emit(SuccessState(data)),
);
```

## UI Components

### ValidationErrorDisplay
- Displays multiple validation errors in a styled container
- Includes error icon and bullet-pointed error list
- Consistent with app design system

### ValidationErrorText
- Shows single error message below form fields
- Customizable styling and positioning

### ValidatedTextFormField
- Pre-styled form field with built-in error display
- Consistent theming with app design system
- Supports all standard TextFormField properties

## Testing

Comprehensive test suite covers:
- Entity validation (valid/invalid scenarios)
- Use case parameter validation
- ValidationUtils utility methods
- ValidationFailure error handling
- Edge cases and boundary conditions

Run tests with:
```bash
flutter test test/domain
```

## Usage Examples

### Entity Validation
```dart
final user = User(...);
final result = user.validate();
if (!result.isValid) {
  // Handle validation errors
  print(result.errors);
}
```

### Use Case Validation
```dart
final params = LoginParams(tenant: 'demo', username: 'owner', password: 'secret');
final result = params.validate();
if (!result.isValid) {
  return Left(ValidationFailure(result.errors));
}
```

### UI Error Display
```dart
ValidationErrorDisplay(errors: validationErrors)

ValidationErrorText(error: 'Invalid email format')

ValidatedTextFormField(
  controller: emailController,
  labelText: 'Email',
  errorText: emailError,
)
```

## Business Rules Enforced

1. **Authentication**: Secure password requirements, valid email formats
2. **Inventory**: Stock limits, pricing constraints, discount rules
3. **Orders**: Order number formats, status transitions, total limits
4. **Settings**: Configuration ranges, printer validation, sync intervals
5. **Data Integrity**: Required fields, format validation, range checking

## Error Messages

All error messages are:
- User-friendly and actionable
- Consistent in tone and format
- Specific to the validation rule violated
- Include field names and expected values where helpful

## Future Enhancements

- Localization support for error messages
- Custom validation rules per tenant
- Real-time validation feedback
- Validation rule configuration via API
- Advanced business rule engine integration