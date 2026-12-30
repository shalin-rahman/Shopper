import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

void main() {
  final gradle = File('android/app/build.gradle.kts').readAsStringSync();

  test('the application id never changes', () {
    expect(gradle, contains('applicationId = "com.shopper.shopper_mobile"'));
  });

  test('the debug key signs a release only when asked for', () {
    expect(gradle, contains('getByName(if (debugSigning) "debug" else "release")'));
    expect(gradle, contains('environmentVariable("SHOPPER_DEBUG_SIGNING")'));
    expect('getByName('.allMatches(gradle), hasLength(1));
  });

  test('Android copies no app data off the phone', () {
    final manifest = File('android/app/src/main/AndroidManifest.xml').readAsStringSync();
    expect(manifest, contains('android:allowBackup="false"'));
    expect(manifest, contains('android:dataExtractionRules="@xml/data_extraction_rules"'));
    final rules = File('android/app/src/main/res/xml/data_extraction_rules.xml').readAsStringSync();
    expect(rules, contains('<device-transfer>'));
    for (final domain in ['root', 'file', 'database', 'sharedpref', 'external']) {
      expect('domain="$domain"'.allMatches(rules), hasLength(2), reason: domain);
    }
  });

  test('a release is obfuscated, and its symbols are named', () {
    final script = File('tool/build_release.sh').readAsStringSync();
    expect(script, contains('--obfuscate --split-debug-info='));
    expect(script, contains('Symbols:'));
  });

  test('git ignores the key and its passwords', () {
    final ignored = File('android/.gitignore').readAsLinesSync();
    expect(ignored, containsAll(['key.properties', '**/*.jks', '**/*.keystore']));
  });

  group('build_release.sh refuses', () {
    const goodUrl = 'https://{tenant}.example.com/api';
    late Directory repo;

    void git(List<String> args) {
      final result = Process.runSync('git', args, workingDirectory: repo.path);
      expect(result.exitCode, 0, reason: '${result.stderr}');
    }

    void commitAll() {
      git(['add', '-A']);
      git(['-c', 'user.name=t', '-c', 'user.email=t@example.com', 'commit', '-q', '-m', 'x']);
    }

    void expectRefused(String url, String message) {
      final result = Process.runSync('bash', ['tool/build_release.sh', url], workingDirectory: repo.path);
      expect(result.exitCode, 1);
      expect(result.stderr, contains(message));
    }

    setUp(() {
      repo = Directory.systemTemp.createTempSync('release_build_test');
      Directory('${repo.path}/tool').createSync();
      File('tool/build_release.sh').copySync('${repo.path}/tool/build_release.sh');
      File('${repo.path}/pubspec.yaml').writeAsStringSync('name: x\nversion: 1.2.0+9\n');
      git(['init', '-q']);
      commitAll();
    });

    tearDown(() => repo.deleteSync(recursive: true));

    test('an address without https', () => expectRefused('http://shop.example.com', 'must start with https://'));

    test('{tenant} outside the start of the host',
        () => expectRefused('https://example.com/{tenant}', '{tenant} must start the host'));

    test('uncommitted changes', () {
      File('${repo.path}/new.txt').writeAsStringSync('x');
      expectRefused(goodUrl, 'commit or stash');
    });

    test('a version code that is not above the last tag', () {
      // As numbers, 10 is above 9; as text it is not.
      git(['tag', 'app-v1.0.0+2']);
      git(['tag', 'app-v1.1.0+10']);
      expectRefused(goodUrl, 'version code 9 is not above 10 (app-v1.1.0+10)');
    });

    test('a missing key, once everything else is right', () {
      git(['tag', 'app-v1.1.0+8']);
      expectRefused(goodUrl, 'key.properties is missing');
    });
  }, skip: Platform.isWindows ? 'needs bash' : false);
}
