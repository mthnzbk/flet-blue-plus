# flet-blue-plus

**Bluetooth Low Energy (BLE)** service extension for [Flet](https://flet.dev/docs/extend/user-extensions/) powered by [flutter_blue_plus](https://pub.dev/packages/flutter_blue_plus).

[English](#english) | [Türkçe](#türkçe)

---

## English

### Overview

`flet-blue-plus` exposes the `flutter_blue_plus` (`^2.3.17`) Flutter plugin as a native Flet `Service` (`FletBluePlus`). It supports the BLE Central role: scanning for peripherals, connecting, discovering GATT services/characteristics/descriptors, reading, writing (with/without response, long writes, chunked payloads such as JSON), and subscribing to notifications/indications.

> **License Notice:** This Flet wrapper package is licensed under the MIT License. The underlying `flutter_blue_plus` (`^2.3.17`) plugin is governed by the **FlutterBluePlus License**: free for personal, nonprofit, and educational use (`BleLicense.NONPROFIT`), while commercial/for-profit use requires a commercial license (`BleLicense.COMMERCIAL`). If you need a BSD-3-Clause version for commercial use, you can fork this package, pin `flutter_blue_plus: 1.36.8` in `src/flutter/flet_blue_plus/pubspec.yaml`, and remove the `license` argument from `device.connect(...)` in `src/flutter/flet_blue_plus/lib/src/flet_blue_plus.dart`.

### Platform Support

| Platform | Support | Notes |
| --- | --- | --- |
| Android | Full | API 21+ required; configure Bluetooth permissions in `pyproject.toml`. |
| iOS | Full | iOS 15+; add `NSBluetoothAlwaysUsageDescription` to `Info.plist` via `pyproject.toml`. |
| macOS | Full | macOS 12+; enable Bluetooth hardware capability in App Sandbox. |
| Linux | Full | Uses BlueZ. |
| Web | Partial | Limited by Web Bluetooth API (no `turn_on`, `stop_scan`, `system_devices`, `read_rssi`). |
| Windows | Not built-in | `flutter_blue_plus` does not bundle Windows support; add `flutter_blue_plus_winrt` in `pubspec.yaml` if needed. |

### Installation

Install from PyPI:

```bash
pip install flet-blue-plus
```

Or add it to your Flet app's `pyproject.toml`:

```toml
dependencies = [
    "flet>=1.0.0",
    "flet-blue-plus",
]
```

### Platform Permissions (`pyproject.toml`)

#### Android

```toml
[tool.flet.android.permission]
"android.permission.BLUETOOTH_SCAN" = true
"android.permission.BLUETOOTH_CONNECT" = true
"android.permission.ACCESS_FINE_LOCATION" = true

[tool.flet.android.feature]
"android.hardware.bluetooth_le" = false
```

- Set `"android.hardware.bluetooth_le" = true` if your app strictly requires BLE hardware (Google Play will hide it from non-BLE devices). Keep it `false` to allow installation on all devices and check support at runtime with `await ble.is_supported()`.

#### iOS

```toml
[tool.flet.ios.info]
NSBluetoothAlwaysUsageDescription = "This app needs Bluetooth access to scan and connect to BLE devices."
```

### Building Your App

Because `flet-blue-plus` bundles native Flutter/Dart code, it is not included in the prebuilt `flet run` client. Build your app with `flet build` so Flet automatically compiles the extension into the binary:

```bash
flet build apk -v      # Android APK
flet build aab -v      # Android App Bundle
flet build ios -v      # iOS
flet build macos -v    # macOS
flet build linux -v    # Linux
```

To build the bundled example app:

```bash
cd examples/flet_blue_plus_example
flet build apk -v
```

### Quick Start

```python
import json
import flet as ft
from flet_blue_plus import (
    BleAdapterStateEvent,
    BleCharacteristic,
    BleCharacteristicValueEvent,
    BleConnectionStateEvent,
    BleLicense,
    BleScanResultsEvent,
    FletBluePlus,
)


async def main(page: ft.Page):
    def on_adapter(e: BleAdapterStateEvent):
        print("Adapter state:", e.state)

    def on_scan(e: BleScanResultsEvent):
        for r in e.parsed_results:
            print(r.device.display_name, r.device.remote_id, f"{r.rssi} dBm")

    def on_conn(e: BleConnectionStateEvent):
        print("Connection:", e.device_id, e.state, e.disconnect_reason_description)

    def on_value(e: BleCharacteristicValueEvent):
        print("Notification:", e.characteristic_uuid, e.value_bytes)

    ble = FletBluePlus(
        license=BleLicense.NONPROFIT,
        on_adapter_state_change=on_adapter,
        on_scan_results=on_scan,
        on_connection_state_change=on_conn,
        on_characteristic_value=on_value,
    )
    page.services.append(ble)

    if await ble.is_supported():
        await ble.start_scan(timeout=10)


ft.run(main)
```

### Discovering Writable Characteristics & Sending JSON

If you do not know the target service/characteristic UUIDs in advance, discover them after connecting and filter by `properties.write` or `properties.write_without_response`:

```python
import json
from flet_blue_plus import BleCharacteristic, FletBluePlus


async def find_writable_characteristics(
    ble: FletBluePlus, device_id: str
) -> list[BleCharacteristic]:
    services = await ble.discover_services(device_id)
    return [
        ch
        for srv in services
        for ch in srv.characteristics
        if ch.properties.write or ch.properties.write_without_response
    ]


async def send_json(
    ble: FletBluePlus,
    device_id: str,
    ch: BleCharacteristic,
    payload: dict,
    chunk_size: int = 180,
) -> None:
    without_resp = (not ch.properties.write) and ch.properties.write_without_response
    raw = (json.dumps(payload, separators=(",", ":")) + "\n").encode("utf-8")

    for i in range(0, len(raw), chunk_size):
        await ble.write_characteristic(
            device_id=device_id,
            service_uuid=ch.service_uuid,
            characteristic_uuid=ch.uuid,
            value=raw[i : i + chunk_size],
            without_response=without_resp,
        )
```

> **Tip:** On Android, call `mtu = await ble.request_mtu(device_id, 512)` after connecting and pass `chunk_size = mtu - 3` to maximize throughput.

### API Reference

#### `FletBluePlus` Properties

| Property | Type | Default | Description |
| --- | --- | --- | --- |
| `license` | `BleLicense` | `BleLicense.NONPROFIT` | Default license passed to `connect()` (`NONPROFIT` or `COMMERCIAL`). |
| `log_level` | `BleLogLevel` | `BleLogLevel.NONE` | Native `flutter_blue_plus` log verbosity. |
| `per_device_queue` | `bool` | `False` | Enables `OperationQueueMode.perDevice` for concurrent multi-device BLE operations. |

#### Events

| Handler | Event Type | Fields / Helpers |
| --- | --- | --- |
| `on_adapter_state_change` | `BleAdapterStateEvent` | `state: str`, `.adapter_state -> BleAdapterState` |
| `on_scan_results` | `BleScanResultsEvent` | `results: list[dict]`, `.parsed_results -> list[BleScanResult]` |
| `on_is_scanning_change` | `BleIsScanningEvent` | `is_scanning: bool` |
| `on_connection_state_change` | `BleConnectionStateEvent` | `device_id`, `state`, `disconnect_reason_code`, `disconnect_reason_description`, `.connection_state -> BleConnectionState` |
| `on_characteristic_value` | `BleCharacteristicValueEvent` | `device_id`, `service_uuid`, `characteristic_uuid`, `value: list[int]`, `.value_bytes -> bytes` |
| `on_mtu_change` | `BleMtuEvent` | `device_id: str`, `mtu: int` |
| `on_bond_state_change` | `BleBondStateEvent` | `device_id: str`, `state: str`, `.bond_state -> BleBondState` |
| `on_services_reset` | `BleServicesResetEvent` | `device_id: str` |
| `on_error` | `BleErrorEvent` | `message: str`, `operation: Optional[str]` |

#### Adapter & Global Methods

- `await ble.is_supported() -> bool` — Checks whether BLE hardware is supported.
- `await ble.get_adapter_state() -> BleAdapterState` — Returns current Bluetooth adapter state.
- `await ble.get_adapter_name() -> str` — Returns the local Bluetooth adapter name.
- `await ble.turn_on(timeout: int = 60) -> None` — Requests enabling Bluetooth (Android / Linux).
- `await ble.set_log_level(level: BleLogLevel, color: bool = False) -> None` — Sets plugin log level.
- `await ble.set_options(show_power_alert: bool = True, restore_state: bool = False) -> None` — Configures platform options (iOS / macOS / Android).

#### Scanning Methods

- `await ble.start_scan(with_services=None, with_remote_ids=None, with_names=None, with_keywords=None, timeout=15, continuous_updates=False, remove_if_gone=None, android_uses_fine_location=False) -> None`
- `await ble.stop_scan() -> None`
- `await ble.is_scanning() -> bool`
- `await ble.get_last_scan_results() -> list[BleScanResult]`

#### Device & Connection Methods

- `await ble.get_connected_devices() -> list[BleDevice]` — Devices connected to this app.
- `await ble.get_system_devices(with_services: Optional[list[str]] = None) -> list[BleDevice]` — Devices connected to the OS (`with_services` required on iOS).
- `await ble.connect(device_id: str, timeout: int = 35, mtu: Optional[int] = 512, auto_connect: bool = False, license: Optional[BleLicense] = None) -> None`
- `await ble.disconnect(device_id: str, timeout: int = 35, queue: bool = True) -> None`
- `await ble.is_connected(device_id: str) -> bool`
- `await ble.read_rssi(device_id: str, timeout: int = 15) -> int`
- `await ble.request_mtu(device_id: str, desired_mtu: int, timeout: int = 15) -> int` *(Android)*
- `await ble.request_connection_priority(device_id: str, priority: BleConnectionPriority) -> None` *(Android)*
- `await ble.create_bond(device_id: str, timeout: int = 90) -> None` *(Android / Linux)*
- `await ble.remove_bond(device_id: str, timeout: int = 30) -> None` *(Android / Linux)*
- `await ble.clear_gatt_cache(device_id: str) -> None` *(Android)*

#### GATT Services, Characteristics & Descriptors

- `await ble.discover_services(device_id: str, subscribe_to_services_changed: bool = True, timeout: int = 15) -> list[BleService]`
- `await ble.read_characteristic(device_id: str, service_uuid: str, characteristic_uuid: str, timeout: int = 15) -> bytes`
- `await ble.write_characteristic(device_id: str, service_uuid: str, characteristic_uuid: str, value: Union[bytes, bytearray, list[int]], without_response: bool = False, allow_long_write: bool = False, timeout: int = 15) -> None`
  - `value`: raw bytes (`bytes`, `bytearray`, or `list[int]`).
  - `without_response`: set `True` if the characteristic only supports `write_without_response`.
  - `allow_long_write`: allows writes larger than MTU (up to 512 bytes) when `without_response=False` and supported by the peripheral.
  - Both 16-bit (`"ffe0"`) and 128-bit UUID strings are accepted.
- `await ble.set_notify_value(device_id: str, service_uuid: str, characteristic_uuid: str, notify: bool = True, timeout: int = 15) -> bool`
- `await ble.read_descriptor(device_id: str, service_uuid: str, characteristic_uuid: str, descriptor_uuid: str, timeout: int = 15) -> bytes`
- `await ble.write_descriptor(device_id: str, service_uuid: str, characteristic_uuid: str, descriptor_uuid: str, value: Union[bytes, bytearray, list[int]], timeout: int = 15) -> None`

#### Data Models & Enums

- **Enums:** `BleAdapterState`, `BleConnectionState`, `BleBondState`, `BleLogLevel`, `BleLicense`, `BleConnectionPriority`
- **Dataclasses:** `BleDevice` (`.display_name`), `BleAdvertisementData`, `BleScanResult`, `BleService`, `BleCharacteristic`, `BleCharacteristicProperties`, `BleDescriptor`

---

## Türkçe

### Genel Bakış

`flet-blue-plus`, `flutter_blue_plus` (`^2.3.17`) Flutter eklentisini Flet uygulamalarında yerel bir `Service` (`FletBluePlus`) olarak kullanmanızı sağlar. BLE Central rolünü destekler: cihaz tarama, bağlanma, GATT servis/karakteristik/descriptor keşfi, okuma, yazma (yanıtlı/yanıtsız, uzun yazma, JSON gibi parçalı veri gönderimi) ve bildirim (notify/indicate) dinleme.

> **Lisans Notu:** Bu Flet sarmalayıcı (wrapper) paketi MIT lisanslıdır. Alt katmandaki `flutter_blue_plus` (`^2.3.17`) eklentisi ise **FlutterBluePlus License** koşullarına tabidir: kişisel, kâr amacı gütmeyen ve eğitim amaçlı kullanımlar ücretsizdir (`BleLicense.NONPROFIT`); ticari/kâr amaçlı kullanımlar için ticari lisans (`BleLicense.COMMERCIAL`) gerekir. Ticari projede BSD-3 lisanslı sürüm kullanmak isterseniz paketi forklayıp `src/flutter/flet_blue_plus/pubspec.yaml` içinde `flutter_blue_plus: 1.36.8` sabitleyebilir ve `src/flutter/flet_blue_plus/lib/src/flet_blue_plus.dart` içindeki `device.connect(...)` çağrısından `license` parametresini kaldırabilirsiniz.

### Platform Desteği

| Platform | Destek | Notlar |
| --- | --- | --- |
| Android | Tam | API 21+ gerekir; Bluetooth izinlerini `pyproject.toml` içine ekleyin. |
| iOS | Tam | iOS 15+; `pyproject.toml` üzerinden `NSBluetoothAlwaysUsageDescription` tanımlayın. |
| macOS | Tam | macOS 12+; App Sandbox altında Bluetooth donanım erişimini etkinleştirin. |
| Linux | Tam | BlueZ kullanır. |
| Web | Kısmi | Web Bluetooth API sınırlarına tabidir (`turn_on`, `stop_scan`, `system_devices`, `read_rssi` yok). |
| Windows | Yerleşik değil | `flutter_blue_plus` Windows desteği içermez; gerekirse `pubspec.yaml` dosyasına `flutter_blue_plus_winrt` eklenebilir. |

### Kurulum

PyPI üzerinden kurulum:

```bash
pip install flet-blue-plus
```

Veya Flet uygulamanızın `pyproject.toml` dosyasına ekleyin:

```toml
dependencies = [
    "flet>=1.0.0",
    "flet-blue-plus",
]
```

### Platform İzinleri (`pyproject.toml`)

#### Android

```toml
[tool.flet.android.permission]
"android.permission.BLUETOOTH_SCAN" = true
"android.permission.BLUETOOTH_CONNECT" = true
"android.permission.ACCESS_FINE_LOCATION" = true

[tool.flet.android.feature]
"android.hardware.bluetooth_le" = false
```

- Uygulamanız BLE olmadan çalışmıyorsa `"android.hardware.bluetooth_le" = true` yapın (Google Play yalnızca BLE destekli cihazlara gösterir). `false` bırakırsanız BLE olmayan cihazlara da kurulabilir; çalışma zamanında `await ble.is_supported()` ile kontrol edersiniz.

#### iOS

```toml
[tool.flet.ios.info]
NSBluetoothAlwaysUsageDescription = "Bu uygulama BLE cihazlarını taramak ve bağlanmak için Bluetooth iznine ihtiyaç duyar."
```

### Derleme ve Çalıştırma

`flet-blue-plus` yerel Flutter/Dart kodu içerdiği için ön derlenmiş `flet run` istemcisinde yer almaz. Uygulamanızı `flet build` ile derlediğinizde Flet eklentiyi otomatik olarak pakete dahil eder:

```bash
flet build apk -v      # Android APK
flet build aab -v      # Android App Bundle
flet build ios -v      # iOS
flet build macos -v    # macOS
flet build linux -v    # Linux
```

Depodaki örnek uygulamayı derlemek için:

```bash
cd examples/flet_blue_plus_example
flet build apk -v
```

### Hızlı Başlangıç

```python
import flet as ft
from flet_blue_plus import (
    BleAdapterStateEvent,
    BleCharacteristicValueEvent,
    BleConnectionStateEvent,
    BleLicense,
    BleScanResultsEvent,
    FletBluePlus,
)


async def main(page: ft.Page):
    def on_adapter(e: BleAdapterStateEvent):
        print("Adaptör durumu:", e.state)

    def on_scan(e: BleScanResultsEvent):
        for r in e.parsed_results:
            print(r.device.display_name, r.device.remote_id, f"{r.rssi} dBm")

    def on_conn(e: BleConnectionStateEvent):
        print("Bağlantı:", e.device_id, e.state, e.disconnect_reason_description)

    def on_value(e: BleCharacteristicValueEvent):
        print("Bildirim:", e.characteristic_uuid, e.value_bytes)

    ble = FletBluePlus(
        license=BleLicense.NONPROFIT,
        on_adapter_state_change=on_adapter,
        on_scan_results=on_scan,
        on_connection_state_change=on_conn,
        on_characteristic_value=on_value,
    )
    page.services.append(ble)

    if await ble.is_supported():
        await ble.start_scan(timeout=10)


ft.run(main)
```

### Yazılabilir Karakteristik Keşfi ve JSON Gönderme

Hedef servis/karakteristik UUID'lerini önceden bilmiyorsanız bağlantı sonrası `discover_services` ile keşfedip `properties.write` veya `properties.write_without_response` özelliğine göre filtreleyebilirsiniz:

```python
import json
from flet_blue_plus import BleCharacteristic, FletBluePlus


async def find_writable_characteristics(
    ble: FletBluePlus, device_id: str
) -> list[BleCharacteristic]:
    services = await ble.discover_services(device_id)
    return [
        ch
        for srv in services
        for ch in srv.characteristics
        if ch.properties.write or ch.properties.write_without_response
    ]


async def send_json(
    ble: FletBluePlus,
    device_id: str,
    ch: BleCharacteristic,
    payload: dict,
    chunk_size: int = 180,
) -> None:
    without_resp = (not ch.properties.write) and ch.properties.write_without_response
    raw = (json.dumps(payload, separators=(",", ":")) + "\n").encode("utf-8")

    for i in range(0, len(raw), chunk_size):
        await ble.write_characteristic(
            device_id=device_id,
            service_uuid=ch.service_uuid,
            characteristic_uuid=ch.uuid,
            value=raw[i : i + chunk_size],
            without_response=without_resp,
        )
```

> **İpucu:** Android'de bağlantı sonrası `mtu = await ble.request_mtu(device_id, 512)` çağırıp `chunk_size = mtu - 3` kullanmak büyük JSON verilerini en az paketle göndermenizi sağlar.

### API Referansı

#### `FletBluePlus` Özellikleri

| Özellik | Tip | Varsayılan | Açıklama |
| --- | --- | --- | --- |
| `license` | `BleLicense` | `BleLicense.NONPROFIT` | `connect()` çağrısında kullanılan varsayılan lisans (`NONPROFIT` veya `COMMERCIAL`). |
| `log_level` | `BleLogLevel` | `BleLogLevel.NONE` | Yerel `flutter_blue_plus` log düzeyi. |
| `per_device_queue` | `bool` | `False` | `True` yapılırsa çoklu cihazda eşzamanlı işlemler için `OperationQueueMode.perDevice` açılır. |

#### Olaylar (Events)

| İşleyici | Olay Sınıfı | Alanlar / Yardımcılar |
| --- | --- | --- |
| `on_adapter_state_change` | `BleAdapterStateEvent` | `state: str`, `.adapter_state -> BleAdapterState` |
| `on_scan_results` | `BleScanResultsEvent` | `results: list[dict]`, `.parsed_results -> list[BleScanResult]` |
| `on_is_scanning_change` | `BleIsScanningEvent` | `is_scanning: bool` |
| `on_connection_state_change` | `BleConnectionStateEvent` | `device_id`, `state`, `disconnect_reason_code`, `disconnect_reason_description`, `.connection_state -> BleConnectionState` |
| `on_characteristic_value` | `BleCharacteristicValueEvent` | `device_id`, `service_uuid`, `characteristic_uuid`, `value: list[int]`, `.value_bytes -> bytes` |
| `on_mtu_change` | `BleMtuEvent` | `device_id: str`, `mtu: int` |
| `on_bond_state_change` | `BleBondStateEvent` | `device_id: str`, `state: str`, `.bond_state -> BleBondState` |
| `on_services_reset` | `BleServicesResetEvent` | `device_id: str` |
| `on_error` | `BleErrorEvent` | `message: str`, `operation: Optional[str]` |

#### Adaptör ve Genel Metodlar

- `await ble.is_supported() -> bool` — Cihazda BLE donanım desteğini kontrol eder.
- `await ble.get_adapter_state() -> BleAdapterState` — Güncel Bluetooth adaptör durumunu döndürür.
- `await ble.get_adapter_name() -> str` — Yerel Bluetooth adaptör adını döndürür.
- `await ble.turn_on(timeout: int = 60) -> None` — Bluetooth'u açma isteği gönderir (Android / Linux).
- `await ble.set_log_level(level: BleLogLevel, color: bool = False) -> None` — Log seviyesini ayarlar.
- `await ble.set_options(show_power_alert: bool = True, restore_state: bool = False) -> None` — Platform seçeneklerini yapılandırır (iOS / macOS / Android).

#### Tarama Metodları

- `await ble.start_scan(with_services=None, with_remote_ids=None, with_names=None, with_keywords=None, timeout=15, continuous_updates=False, remove_if_gone=None, android_uses_fine_location=False) -> None`
- `await ble.stop_scan() -> None`
- `await ble.is_scanning() -> bool`
- `await ble.get_last_scan_results() -> list[BleScanResult]`

#### Cihaz ve Bağlantı Metodları

- `await ble.get_connected_devices() -> list[BleDevice]` — Bu uygulamaya bağlı cihazları listeler.
- `await ble.get_system_devices(with_services: Optional[list[str]] = None) -> list[BleDevice]` — İşletim sistemine bağlı cihazları listeler (iOS'ta `with_services` zorunludur).
- `await ble.connect(device_id: str, timeout: int = 35, mtu: Optional[int] = 512, auto_connect: bool = False, license: Optional[BleLicense] = None) -> None`
- `await ble.disconnect(device_id: str, timeout: int = 35, queue: bool = True) -> None`
- `await ble.is_connected(device_id: str) -> bool`
- `await ble.read_rssi(device_id: str, timeout: int = 15) -> int`
- `await ble.request_mtu(device_id: str, desired_mtu: int, timeout: int = 15) -> int` *(Android)*
- `await ble.request_connection_priority(device_id: str, priority: BleConnectionPriority) -> None` *(Android)*
- `await ble.create_bond(device_id: str, timeout: int = 90) -> None` *(Android / Linux)*
- `await ble.remove_bond(device_id: str, timeout: int = 30) -> None` *(Android / Linux)*
- `await ble.clear_gatt_cache(device_id: str) -> None` *(Android)*

#### GATT Servis, Karakteristik ve Descriptor Metodları

- `await ble.discover_services(device_id: str, subscribe_to_services_changed: bool = True, timeout: int = 15) -> list[BleService]`
- `await ble.read_characteristic(device_id: str, service_uuid: str, characteristic_uuid: str, timeout: int = 15) -> bytes`
- `await ble.write_characteristic(device_id: str, service_uuid: str, characteristic_uuid: str, value: Union[bytes, bytearray, list[int]], without_response: bool = False, allow_long_write: bool = False, timeout: int = 15) -> None`
  - `value`: gönderilecek ham baytlar (`bytes`, `bytearray` veya `list[int]`).
  - `without_response`: karakteristik yalnızca `write_without_response` destekliyorsa `True` verilmelidir.
  - `allow_long_write`: `without_response=False` iken ve cihaz destekliyorsa MTU'dan büyük (512 bayta kadar) yazımlara izin verir.
  - Hem 16-bit (`"ffe0"`) hem 128-bit UUID string'leri kabul edilir.
- `await ble.set_notify_value(device_id: str, service_uuid: str, characteristic_uuid: str, notify: bool = True, timeout: int = 15) -> bool`
- `await ble.read_descriptor(device_id: str, service_uuid: str, characteristic_uuid: str, descriptor_uuid: str, timeout: int = 15) -> bytes`
- `await ble.write_descriptor(device_id: str, service_uuid: str, characteristic_uuid: str, descriptor_uuid: str, value: Union[bytes, bytearray, list[int]], timeout: int = 15) -> None`

#### Veri Modelleri ve Enum'lar

- **Enum'lar:** `BleAdapterState`, `BleConnectionState`, `BleBondState`, `BleLogLevel`, `BleLicense`, `BleConnectionPriority`
- **Dataclass'lar:** `BleDevice` (`.display_name`), `BleAdvertisementData`, `BleScanResult`, `BleService`, `BleCharacteristic`, `BleCharacteristicProperties`, `BleDescriptor`
