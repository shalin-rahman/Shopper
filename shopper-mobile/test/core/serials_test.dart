import 'package:flutter_test/flutter_test.dart';
import 'package:shopper_mobile/core/serials.dart';

void main() {
  test('numbers are read one to a line or between commas, as the server keeps them', () {
    expect(readSerials('35 678 901\nsn-7a, sn-8b;\n\n৩৫৬\nSN-7A\r\n'), ['35678901', 'SN-7A', 'SN-8B', '356']);
    expect(readSerials(' \n , '), isEmpty);
  });
}
