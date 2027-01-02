/// The serial numbers in [text], one on each line or between commas. Written as the server keeps them:
/// capital letters, no spaces, each one once. Bangla digits count.
List<String> readSerials(String text) => text
    .replaceAllMapped(RegExp('[০-৯]'), (m) => '${m[0]!.codeUnitAt(0) - 0x09E6}')
    .split(RegExp('[,;\n]'))
    .map((number) => number.replaceAll(RegExp(r'\s'), '').toUpperCase())
    .where((number) => number.isNotEmpty)
    .toSet()
    .toList();
