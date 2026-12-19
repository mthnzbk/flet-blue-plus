# flet-blue-plus

`flutter_blue_plus` Flutter eklentisini Flet uygulamalarında kullanmak için hazırlanmış **Bluetooth Low Energy (BLE)** servis modülü.

> **Lisans Notu:** Bu sarmalayıcı (wrapper) paket MIT lisanslıdır. Ancak alt katmanda kullanılan `flutter_blue_plus` (`^2.3.17`) kendi **FlutterBluePlus License** koşullarına tabidir: kişisel, kâr amacı gütmeyen ve eğitim amaçlı kullanımlar ücretsizdir (`BleLicense.NONPROFIT`); ticari/kâr amaçlı kullanımlar için ticari lisans (`BleLicense.COMMERCIAL`) gerekir. Alternatif olarak ticari projelerde BSD-3 lisanslı son sürüm olan `flutter_blue_plus: 1.36.8` kullanılabilir (bu durumda Dart tarafındaki `license` parametresi kaldırılmalıdır).

## Özellikler

- Adaptör durumu izleme, destek kontrolü ve Android/Linux için Bluetooth açma (`turn_on`)
- Servis UUID, cihaz adı, anahtar kelime ve uzak ID filtreli BLE tarama (`start_scan`, `stop_scan`)
- Cihaz bağlantısı (`connect`, `disconnect`, `auto_connect`), MTU ve RSSI okuma/ayarlama
- GATT servis ve karakteristik keşfi (`discover_services`)
- Karakteristik okuma, yazma (yanıtlı/yanıtsız/uzun yazma) ve bildirim/notify aboneliği (`read_characteristic`, `write_characteristic`, `set_notify_value`)
- Descriptor okuma ve yazma (`read_descriptor`, `write_descriptor`)
- Android eşleştirme (`create_bond`, `remove_bond`) ve GATT önbelleği temizleme (`clear_gatt_cache`)
- Tüm cihaz olayları için Flet servis event'leri (`on_adapter_state_change`, `on_scan_results`, `on_connection_state_change`, `on_characteristic_value`, `on_mtu_change`, `on_bond_state_change`, `on_services_reset`, `on_error`)

## Platform Desteği

- **Android** (API 21+), **iOS** (15+), **macOS** (12+), **Linux**, **Web** (kısıtlı Web Bluetooth API)
- **Windows:** `flutter_blue_plus` yerleşik Windows desteğine sahip değildir; Windows desteği gerekiyorsa `src/flutter/flet_blue_plus/pubspec.yaml` dosyasına `flutter_blue_plus_winrt` eklenebilir.

## Kurulum ve Derleme

Özel Flet eklentileri yerel Flutter kodu içerdiği için doğrudan prebuilt `flet run` yerine önce `flet build` ile derlenmelidir:

```bash
cd examples/flet_blue_plus_example
flet build apk -v        # Android APK
# veya:
flet build ios -v        # iOS
flet build macos -v      # macOS
flet build linux -v      # Linux
```

Kendi Flet projenizde kullanmak için `pyproject.toml` dosyanıza yerel yol ile ekleyin:

```toml
dependencies = [
    "flet>=1.0.0",
    "flet-blue-plus @ file:///X:/Flet/flet-blue-plus",
]
```

### Android İzinleri (`pyproject.toml`)

```toml
[tool.flet.android.permission]
"android.permission.BLUETOOTH_SCAN" = true
"android.permission.BLUETOOTH_CONNECT" = true
"android.permission.ACCESS_FINE_LOCATION" = true

[tool.flet.android.feature]
"android.hardware.bluetooth_le" = false
```

### iOS İzinleri (`pyproject.toml`)

```toml
[tool.flet.ios.info]
NSBluetoothAlwaysUsageDescription = "Bu uygulama BLE cihazlara bağlanmak için Bluetooth iznine ihtiyaç duyar."
```

## Hızlı Kullanım

```python
import flet as ft
from flet_blue_plus import BleAdapterStateEvent, BleScanResultsEvent, FletBluePlus


async def main(page: ft.Page):
    def on_adapter(e: BleAdapterStateEvent):
        print("Bluetooth durumu:", e.state)

    def on_scan(e: BleScanResultsEvent):
        for r in e.parsed_results:
            print(r.device.display_name, r.device.remote_id, f"{r.rssi} dBm")

    ble = FletBluePlus(
        on_adapter_state_change=on_adapter,
        on_scan_results=on_scan,
    )
    page.services.append(ble)

    if await ble.is_supported():
        await ble.start_scan(timeout=10)


ft.run(main)
```
