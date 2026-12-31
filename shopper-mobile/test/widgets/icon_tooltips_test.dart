import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

/// The arguments of each `IconButton(` in [source], brackets matched.
Iterable<String> iconButtons(String source) sync* {
  for (final match in RegExp(r'\bIconButton(\.\w+)?\(').allMatches(source)) {
    if (match.group(1) == '.styleFrom') continue;
    var depth = 1;
    var end = match.end;
    while (depth > 0 && end < source.length) {
      if (source[end] == '(') depth++;
      if (source[end] == ')') depth--;
      end++;
    }
    yield source.substring(match.end, end - 1);
  }
}

void main() {
  test('every icon button has a tooltip in the language of the app', () {
    final missing = <String>[];
    var found = 0;
    for (final file in Directory('lib').listSync(recursive: true).whereType<File>()) {
      if (!file.path.endsWith('.dart')) continue;
      for (final arguments in iconButtons(file.readAsStringSync())) {
        found++;
        // A tooltip written in the code would stay English.
        if (!RegExp(r'''\btooltip:\s*[^'"\s]''').hasMatch(arguments)) {
          missing.add('${file.path}: ${arguments.trim().split('\n').first}');
        }
      }
    }
    expect(found, greaterThan(10));
    expect(missing, isEmpty);
  });
}
