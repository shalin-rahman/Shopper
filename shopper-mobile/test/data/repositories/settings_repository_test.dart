import 'package:bloc_test/bloc_test.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:mocktail/mocktail.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:shopper_mobile/core/bloc/settings/settings_bloc.dart';
import 'package:shopper_mobile/data/repositories/settings_repository_impl.dart';
import 'package:shopper_mobile/data/sources/local/preferences/app_preferences.dart';
import 'package:shopper_mobile/domain/entities/settings.dart';
import 'package:shopper_mobile/domain/usecases/settings/get_settings_usecase.dart';
import 'package:shopper_mobile/domain/usecases/settings/update_settings_usecase.dart';

class _MockSecureStorage extends Mock implements FlutterSecureStorage {}

void main() {
  TestWidgetsFlutterBinding.ensureInitialized();

  late AppPreferences preferences;
  late SettingsRepositoryImpl repository;

  setUp(() async {
    SharedPreferences.setMockInitialValues({});
    final sp = await SharedPreferences.getInstance();
    preferences = AppPreferences(sp, _MockSecureStorage());
    repository = SettingsRepositoryImpl(preferences);
  });

  tearDown(() {
    repository.dispose();
  });

  group('SettingsRepositoryImpl', () {
    test('persists updated settings, broadcasts updates, and resets to defaults', () async {
      final initial = (await repository.getSettings()).getOrElse(() => throw AssertionError());
      expect(initial.language, Language.english);

      final streamed = <AppSettings>[];
      final sub = repository.watchSettings().listen(streamed.add);

      final updatedSettings = initial.copyWith(language: Language.bengali, themeMode: ThemeMode.dark, paperWidthMm: 80);
      final updateRes = await repository.updateSettings(updatedSettings);
      expect(updateRes.isRight(), isTrue);

      final reloaded = (await repository.getSettings()).getOrElse(() => throw AssertionError());
      expect(reloaded.language, Language.bengali);
      expect(reloaded.themeMode, ThemeMode.dark);
      expect((initial.paperWidthMm, reloaded.paperWidthMm), (58, 80));

      final resetRes = await repository.resetSettings();
      expect(resetRes.isRight(), isTrue);
      final afterReset = (await repository.getSettings()).getOrElse(() => throw AssertionError());
      expect(afterReset.language, Language.english);

      await Future<void>.delayed(Duration.zero);
      expect(streamed.map((s) => s.language), [Language.bengali, Language.english]);
      await sub.cancel();
    });
  });

  group('SettingsBloc', () {
    SettingsBloc buildBloc() => SettingsBloc(
          getSettingsUseCase: GetSettingsUseCase(repository),
          updateSettingsUseCase: UpdateSettingsUseCase(repository),
        );

    blocTest<SettingsBloc, SettingsState>(
      'loads persisted settings and emits SettingsUpdatedSuccess when language changes',
      build: buildBloc,
      act: (bloc) async {
        bloc.add(LoadSettings());
        await Future<void>.delayed(Duration.zero);
        bloc.add(const SettingsUpdated(AppSettings(language: Language.bengali)));
      },
      expect: () => [
        SettingsLoading(),
        const SettingsLoaded(AppSettings()),
        SettingsLoading(),
        const SettingsUpdatedSuccess(AppSettings(language: Language.bengali)),
      ],
    );
  });
}
