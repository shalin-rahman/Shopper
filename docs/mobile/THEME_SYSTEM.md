# Shopper Mobile - Theme System

## Themes

`AppTheme` in `core/theme_provider.dart` lists ten themes: `indigo` (default), `midnight`, `emerald`, `ruby`, `amber`, `amethyst`, `cyberpunk`, `coffee`, `minimalist`, `sunset`. `midnight` and `cyberpunk` are dark. There is no "follow the system" mode.

The colours of each theme are in `kThemePalettes` (`core/design_system.dart`), keyed by the theme's name. `ThemeProvider` builds a Material 3 `ThemeData` from the palette.

## Usage

```dart
final themes = Provider.of<ThemeProvider>(context);
themes.setTheme(AppTheme.midnight);
themes.currentTheme; // AppTheme
themes.themeData;    // ThemeData
```

`ShopperThemeSwitcher` (`widgets/common.dart`) is the picker on the settings screen.

## Storage

The choice is kept in SharedPreferences under `app_theme_type`, as the index in the enum. Add new themes at the end of the enum, or saved choices change.

## Adding a theme

1. Add the name to `AppTheme`.
2. Add a `ShopperThemeColors` entry with the same name to `kThemePalettes`.

Take colours from `Theme.of(context)` in widgets, and check a light and a dark theme.
