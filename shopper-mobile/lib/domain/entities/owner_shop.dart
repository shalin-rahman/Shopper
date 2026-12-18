import 'package:equatable/equatable.dart';

class OwnerShop extends Equatable {
  final String code;
  final String name;
  final String status;

  const OwnerShop({required this.code, required this.name, required this.status});

  @override
  List<Object?> get props => [code, name, status];
}
