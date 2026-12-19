from typing import Any, Optional, Union

import flet as ft

from flet_blue_plus.types import (
    BleAdapterState,
    BleAdapterStateEvent,
    BleBondStateEvent,
    BleCharacteristicValueEvent,
    BleConnectionPriority,
    BleConnectionStateEvent,
    BleDevice,
    BleErrorEvent,
    BleIsScanningEvent,
    BleLicense,
    BleLogLevel,
    BleMtuEvent,
    BleScanResult,
    BleScanResultsEvent,
    BleService,
    BleServicesResetEvent,
)


@ft.control("FletBluePlus")
class FletBluePlus(ft.Service):
    """
    Bluetooth Low Energy (BLE) service for Flet backed by `flutter_blue_plus`.

    Add an instance to `page.services` before invoking asynchronous BLE methods.
    """

    license: BleLicense = BleLicense.NONPROFIT
    """Default license passed to `BluetoothDevice.connect()` (flutter_blue_plus 2.x)."""

    log_level: BleLogLevel = BleLogLevel.NONE
    """Log verbosity level for `FlutterBluePlus.setLogLevel()`."""

    per_device_queue: bool = False
    """If True, configures `OperationQueueMode.perDevice` for concurrent multi-device BLE operations."""

    on_adapter_state_change: Optional[ft.EventHandler[BleAdapterStateEvent]] = None
    """Fires when the Bluetooth adapter state changes (e.g., `on`, `off`, `unauthorized`)."""

    on_scan_results: Optional[ft.EventHandler[BleScanResultsEvent]] = None
    """Fires with live scan results during BLE scanning."""

    on_is_scanning_change: Optional[ft.EventHandler[BleIsScanningEvent]] = None
    """Fires when BLE scanning starts or stops."""

    on_connection_state_change: Optional[ft.EventHandler[BleConnectionStateEvent]] = None
    """Fires when any BLE device connects or disconnects."""

    on_characteristic_value: Optional[ft.EventHandler[BleCharacteristicValueEvent]] = None
    """Fires when a characteristic value is received via notification, indication, or read."""

    on_mtu_change: Optional[ft.EventHandler[BleMtuEvent]] = None
    """Fires when a connected device's MTU changes."""

    on_bond_state_change: Optional[ft.EventHandler[BleBondStateEvent]] = None
    """Fires when a device's bond state changes (Android / Linux)."""

    on_services_reset: Optional[ft.EventHandler[BleServicesResetEvent]] = None
    """Fires when a device's GATT services change and must be rediscovered."""

    on_error: Optional[ft.EventHandler[BleErrorEvent]] = None
    """Fires when an asynchronous BLE stream reports an error."""

    # ------------------------------------------------------------------
    # Adapter & Global Settings
    # ------------------------------------------------------------------

    async def is_supported(self) -> bool:
        """Returns whether Bluetooth Low Energy is supported on this device."""
        result = await self._invoke_method("is_supported")
        return bool(result)

    async def get_adapter_state(self) -> BleAdapterState:
        """Returns the current Bluetooth adapter state."""
        result = await self._invoke_method("get_adapter_state")
        try:
            return BleAdapterState(str(result))
        except ValueError:
            return BleAdapterState.UNKNOWN

    async def get_adapter_name(self) -> str:
        """Returns the friendly name of the local Bluetooth adapter."""
        result = await self._invoke_method("get_adapter_name")
        return str(result or "")

    async def turn_on(self, timeout: int = 60) -> None:
        """Requests turning on the Bluetooth adapter (Android / Linux only)."""
        await self._invoke_method("turn_on", {"timeout": timeout})

    async def set_log_level(
        self, level: BleLogLevel, color: bool = False
    ) -> None:
        """Sets the log verbosity of `flutter_blue_plus`."""
        self.log_level = level
        await self._invoke_method(
            "set_log_level",
            {"level": level.value, "color": color},
        )

    async def set_options(
        self,
        show_power_alert: bool = True,
        restore_state: bool = False,
    ) -> None:
        """Configures platform-specific options (iOS / macOS / Android)."""
        await self._invoke_method(
            "set_options",
            {
                "show_power_alert": show_power_alert,
                "restore_state": restore_state,
            },
        )

    # ------------------------------------------------------------------
    # Scanning
    # ------------------------------------------------------------------

    async def start_scan(
        self,
        with_services: Optional[list[str]] = None,
        with_remote_ids: Optional[list[str]] = None,
        with_names: Optional[list[str]] = None,
        with_keywords: Optional[list[str]] = None,
        timeout: Optional[int] = 15,
        continuous_updates: bool = False,
        remove_if_gone: Optional[int] = None,
        android_uses_fine_location: bool = False,
    ) -> None:
        """Starts scanning for BLE peripherals."""
        args: dict[str, Any] = {
            "with_services": with_services or [],
            "with_remote_ids": with_remote_ids or [],
            "with_names": with_names or [],
            "with_keywords": with_keywords or [],
            "timeout": timeout,
            "continuous_updates": continuous_updates,
            "remove_if_gone": remove_if_gone,
            "android_uses_fine_location": android_uses_fine_location,
        }
        await self._invoke_method("start_scan", args)

    async def stop_scan(self) -> None:
        """Stops an active BLE scan."""
        await self._invoke_method("stop_scan")

    async def is_scanning(self) -> bool:
        """Returns whether a BLE scan is currently in progress."""
        result = await self._invoke_method("is_scanning")
        return bool(result)

    async def get_last_scan_results(self) -> list[BleScanResult]:
        """Returns the most recent scan results."""
        result = await self._invoke_method("get_last_scan_results")
        return [BleScanResult.from_dict(item) for item in (result or [])]

    # ------------------------------------------------------------------
    # Devices & Connections
    # ------------------------------------------------------------------

    async def get_connected_devices(self) -> list[BleDevice]:
        """Returns BLE devices currently connected to this app."""
        result = await self._invoke_method("get_connected_devices")
        return [BleDevice.from_dict(item) for item in (result or [])]

    async def get_system_devices(
        self, with_services: Optional[list[str]] = None
    ) -> list[BleDevice]:
        """Returns BLE devices connected to the OS by any app (`with_services` required on iOS)."""
        result = await self._invoke_method(
            "get_system_devices",
            {"with_services": with_services or []},
        )
        return [BleDevice.from_dict(item) for item in (result or [])]

    async def connect(
        self,
        device_id: str,
        timeout: int = 35,
        mtu: Optional[int] = 512,
        auto_connect: bool = False,
        license: Optional[BleLicense] = None,
    ) -> None:
        """Connects to a BLE device by its `remote_id`."""
        resolved_license = (license or self.license).value
        await self._invoke_method(
            "connect",
            {
                "device_id": device_id,
                "timeout": timeout,
                "mtu": None if auto_connect else mtu,
                "auto_connect": auto_connect,
                "license": resolved_license,
            },
        )

    async def disconnect(
        self,
        device_id: str,
        timeout: int = 35,
        queue: bool = True,
    ) -> None:
        """Disconnects from a BLE device or cancels a pending connection."""
        await self._invoke_method(
            "disconnect",
            {
                "device_id": device_id,
                "timeout": timeout,
                "queue": queue,
            },
        )

    async def is_connected(self, device_id: str) -> bool:
        """Returns whether the given device is currently connected to this app."""
        result = await self._invoke_method("is_connected", {"device_id": device_id})
        return bool(result)

    async def read_rssi(self, device_id: str, timeout: int = 15) -> int:
        """Reads the RSSI signal strength (in dBm) of a connected device."""
        result = await self._invoke_method(
            "read_rssi", {"device_id": device_id, "timeout": timeout}
        )
        return int(result)

    async def request_mtu(
        self, device_id: str, desired_mtu: int, timeout: int = 15
    ) -> int:
        """Requests a new MTU size (Android only; returns negotiated MTU)."""
        result = await self._invoke_method(
            "request_mtu",
            {
                "device_id": device_id,
                "desired_mtu": desired_mtu,
                "timeout": timeout,
            },
        )
        return int(result)

    async def request_connection_priority(
        self, device_id: str, priority: BleConnectionPriority
    ) -> None:
        """Requests a BLE connection priority (Android only)."""
        await self._invoke_method(
            "request_connection_priority",
            {"device_id": device_id, "priority": priority.value},
        )

    async def create_bond(self, device_id: str, timeout: int = 90) -> None:
        """Initiates Bluetooth bonding/pairing (Android / Linux only)."""
        await self._invoke_method(
            "create_bond", {"device_id": device_id, "timeout": timeout}
        )

    async def remove_bond(self, device_id: str, timeout: int = 30) -> None:
        """Removes Bluetooth bond/pairing (Android / Linux only)."""
        await self._invoke_method(
            "remove_bond", {"device_id": device_id, "timeout": timeout}
        )

    async def clear_gatt_cache(self, device_id: str) -> None:
        """Clears the Android GATT service cache for the device."""
        await self._invoke_method("clear_gatt_cache", {"device_id": device_id})

    # ------------------------------------------------------------------
    # GATT Services, Characteristics & Descriptors
    # ------------------------------------------------------------------

    async def discover_services(
        self,
        device_id: str,
        subscribe_to_services_changed: bool = True,
        timeout: int = 15,
    ) -> list[BleService]:
        """Discovers all GATT services, characteristics, and descriptors on a connected device."""
        result = await self._invoke_method(
            "discover_services",
            {
                "device_id": device_id,
                "subscribe_to_services_changed": subscribe_to_services_changed,
                "timeout": timeout,
            },
        )
        return [BleService.from_dict(item) for item in (result or [])]

    async def read_characteristic(
        self,
        device_id: str,
        service_uuid: str,
        characteristic_uuid: str,
        timeout: int = 15,
    ) -> bytes:
        """Reads the value of a GATT characteristic."""
        result = await self._invoke_method(
            "read_characteristic",
            {
                "device_id": device_id,
                "service_uuid": service_uuid,
                "characteristic_uuid": characteristic_uuid,
                "timeout": timeout,
            },
        )
        return bytes(result or [])

    async def write_characteristic(
        self,
        device_id: str,
        service_uuid: str,
        characteristic_uuid: str,
        value: Union[bytes, bytearray, list[int]],
        without_response: bool = False,
        allow_long_write: bool = False,
        timeout: int = 15,
    ) -> None:
        """Writes bytes to a GATT characteristic."""
        payload = list(value)
        await self._invoke_method(
            "write_characteristic",
            {
                "device_id": device_id,
                "service_uuid": service_uuid,
                "characteristic_uuid": characteristic_uuid,
                "value": payload,
                "without_response": without_response,
                "allow_long_write": allow_long_write,
                "timeout": timeout,
            },
        )

    async def set_notify_value(
        self,
        device_id: str,
        service_uuid: str,
        characteristic_uuid: str,
        notify: bool = True,
        timeout: int = 15,
    ) -> bool:
        """Enables or disables notifications/indications on a GATT characteristic."""
        result = await self._invoke_method(
            "set_notify_value",
            {
                "device_id": device_id,
                "service_uuid": service_uuid,
                "characteristic_uuid": characteristic_uuid,
                "notify": notify,
                "timeout": timeout,
            },
        )
        return bool(result)

    async def read_descriptor(
        self,
        device_id: str,
        service_uuid: str,
        characteristic_uuid: str,
        descriptor_uuid: str,
        timeout: int = 15,
    ) -> bytes:
        """Reads the value of a GATT descriptor."""
        result = await self._invoke_method(
            "read_descriptor",
            {
                "device_id": device_id,
                "service_uuid": service_uuid,
                "characteristic_uuid": characteristic_uuid,
                "descriptor_uuid": descriptor_uuid,
                "timeout": timeout,
            },
        )
        return bytes(result or [])

    async def write_descriptor(
        self,
        device_id: str,
        service_uuid: str,
        characteristic_uuid: str,
        descriptor_uuid: str,
        value: Union[bytes, bytearray, list[int]],
        timeout: int = 15,
    ) -> None:
        """Writes bytes to a GATT descriptor."""
        payload = list(value)
        await self._invoke_method(
            "write_descriptor",
            {
                "device_id": device_id,
                "service_uuid": service_uuid,
                "characteristic_uuid": characteristic_uuid,
                "descriptor_uuid": descriptor_uuid,
                "value": payload,
                "timeout": timeout,
            },
        )
