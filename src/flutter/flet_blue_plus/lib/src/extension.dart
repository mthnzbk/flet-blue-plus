import 'package:flet/flet.dart';

import 'flet_blue_plus.dart';

class Extension extends FletExtension {
  @override
  FletService? createService(Control control) {
    switch (control.type) {
      case "FletBluePlus":
        return FletBluePlusService(control: control);
      default:
        return null;
    }
  }
}
