from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional, TYPE_CHECKING

import flet as ft

if TYPE_CHECKING:
    from flet_blue_plus.flet_blue_plus import FletBluePlus


class BleAdapterState(Enum):
    UNKNOWN = "unknown"
    UNAVAILABLE = "unavailable"
    UNAUTHORIZED = "unauthorized"
    TURNING_ON = "turningOn"
    ON = "on"
    TURNING_OFF = "turningOff"
    OFF = "off"


class BleConnectionState(Enum):
    DISCONNECTED = "disconnected"
    CONNECTED = "connected"


class BleBondState(Enum):
    NONE = "none"
    BONDING = "bonding"
    BONDED = "bonded"


class BleLogLevel(Enum):
    NONE = "none"
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"
    DEBUG = "debug"
    VERBOSE = "verbose"


class BleLicense(Enum):
    NONPROFIT = "nonprofit"
    COMMERCIAL = "commercial"


class BleConnectionPriority(Enum):
    BALANCED = "balanced"
    HIGH = "high"
    LOW_POWER = "lowPower"


@dataclass
class BleAdvertisementData:
    adv_name: str = ""
    tx_power_level: Optional[int] = None
    appearance: Optional[int] = None
    connectable: bool = False
    manufacturer_data: dict[int, list[int]] = field(default_factory=dict)
    service_data: dict[str, list[int]] = field(default_factory=dict)
    service_uuids: list[str] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: Optional[dict[str, Any]]) -> "BleAdvertisementData":
        if not data:
            return cls()
        raw_mfg = data.get("manufacturer_data") or {}
        mfg = {int(k): list(v) for k, v in raw_mfg.items()}
        raw_srv = data.get("service_data") or {}
        srv = {str(k): list(v) for k, v in raw_srv.items()}
        return cls(
            adv_name=str(data.get("adv_name") or ""),
            tx_power_level=data.get("tx_power_level"),
            appearance=data.get("appearance"),
            connectable=bool(data.get("connectable", False)),
            manufacturer_data=mfg,
            service_data=srv,
            service_uuids=[str(u) for u in (data.get("service_uuids") or [])],
        )


@dataclass
class BleDevice:
    remote_id: str
    platform_name: str = ""
    adv_name: str = ""
    is_connected: bool = False
    mtu_now: int = 23

    @property
    def display_name(self) -> str:
        return self.platform_name or self.adv_name or self.remote_id

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "BleDevice":
        return cls(
            remote_id=str(data.get("remote_id", "")),
            platform_name=str(data.get("platform_name") or ""),
            adv_name=str(data.get("adv_name") or ""),
            is_connected=bool(data.get("is_connected", False)),
            mtu_now=int(data.get("mtu_now", 23)),
        )


@dataclass
class BleScanResult:
    device: BleDevice
    advertisement_data: BleAdvertisementData
    rssi: int
    timestamp: str = ""

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "BleScanResult":
        return cls(
            device=BleDevice.from_dict(data.get("device") or {}),
            advertisement_data=BleAdvertisementData.from_dict(
                data.get("advertisement_data")
            ),
            rssi=int(data.get("rssi", 0)),
            timestamp=str(data.get("timestamp") or ""),
        )


@dataclass
class BleCharacteristicProperties:
    broadcast: bool = False
    read: bool = False
    write_without_response: bool = False
    write: bool = False
    notify: bool = False
    indicate: bool = False
    authenticated_signed_writes: bool = False
    extended_properties: bool = False
    notify_encryption_required: bool = False
    indicate_encryption_required: bool = False

    @classmethod
    def from_dict(cls, data: Optional[dict[str, Any]]) -> "BleCharacteristicProperties":
        if not data:
            return cls()
        return cls(
            broadcast=bool(data.get("broadcast", False)),
            read=bool(data.get("read", False)),
            write_without_response=bool(data.get("write_without_response", False)),
            write=bool(data.get("write", False)),
            notify=bool(data.get("notify", False)),
            indicate=bool(data.get("indicate", False)),
            authenticated_signed_writes=bool(
                data.get("authenticated_signed_writes", False)
            ),
            extended_properties=bool(data.get("extended_properties", False)),
            notify_encryption_required=bool(
                data.get("notify_encryption_required", False)
            ),
            indicate_encryption_required=bool(
                data.get("indicate_encryption_required", False)
            ),
        )


@dataclass
class BleDescriptor:
    uuid: str
    device_id: str
    service_uuid: str
    characteristic_uuid: str
    last_value: bytes = b""

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "BleDescriptor":
        raw_val = data.get("last_value") or []
        return cls(
            uuid=str(data.get("uuid", "")),
            device_id=str(data.get("device_id", "")),
            service_uuid=str(data.get("service_uuid", "")),
            characteristic_uuid=str(data.get("characteristic_uuid", "")),
            last_value=bytes(raw_val),
        )


@dataclass
class BleCharacteristic:
    uuid: str
    device_id: str
    service_uuid: str
    properties: BleCharacteristicProperties = field(
        default_factory=BleCharacteristicProperties
    )
    is_notifying: bool = False
    last_value: bytes = b""
    descriptors: list[BleDescriptor] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "BleCharacteristic":
        raw_val = data.get("last_value") or []
        return cls(
            uuid=str(data.get("uuid", "")),
            device_id=str(data.get("device_id", "")),
            service_uuid=str(data.get("service_uuid", "")),
            properties=BleCharacteristicProperties.from_dict(data.get("properties")),
            is_notifying=bool(data.get("is_notifying", False)),
            last_value=bytes(raw_val),
            descriptors=[
                BleDescriptor.from_dict(d) for d in (data.get("descriptors") or [])
            ],
        )


@dataclass
class BleService:
    uuid: str
    device_id: str
    is_primary: bool = True
    characteristics: list[BleCharacteristic] = field(default_factory=list)
    included_services: list["BleService"] = field(default_factory=list)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "BleService":
        return cls(
            uuid=str(data.get("uuid", "")),
            device_id=str(data.get("device_id", "")),
            is_primary=bool(data.get("is_primary", True)),
            characteristics=[
                BleCharacteristic.from_dict(c)
                for c in (data.get("characteristics") or [])
            ],
            included_services=[
                BleService.from_dict(s)
                for s in (data.get("included_services") or [])
            ],
        )


@dataclass
class BleAdapterStateEvent(ft.Event["FletBluePlus"]):
    state: str = "unknown"

    @property
    def adapter_state(self) -> BleAdapterState:
        try:
            return BleAdapterState(self.state)
        except ValueError:
            return BleAdapterState.UNKNOWN


@dataclass
class BleScanResultsEvent(ft.Event["FletBluePlus"]):
    results: list[dict[str, Any]] = field(default_factory=list)

    @property
    def parsed_results(self) -> list[BleScanResult]:
        return [BleScanResult.from_dict(item) for item in (self.results or [])]


@dataclass
class BleIsScanningEvent(ft.Event["FletBluePlus"]):
    is_scanning: bool = False


@dataclass
class BleConnectionStateEvent(ft.Event["FletBluePlus"]):
    device_id: str = ""
    state: str = "disconnected"
    disconnect_reason_code: Optional[int] = None
    disconnect_reason_description: Optional[str] = None

    @property
    def connection_state(self) -> BleConnectionState:
        try:
            return BleConnectionState(self.state)
        except ValueError:
            return BleConnectionState.DISCONNECTED


@dataclass
class BleCharacteristicValueEvent(ft.Event["FletBluePlus"]):
    device_id: str = ""
    service_uuid: str = ""
    characteristic_uuid: str = ""
    value: list[int] = field(default_factory=list)

    @property
    def value_bytes(self) -> bytes:
        return bytes(self.value or [])


@dataclass
class BleMtuEvent(ft.Event["FletBluePlus"]):
    device_id: str = ""
    mtu: int = 23


@dataclass
class BleBondStateEvent(ft.Event["FletBluePlus"]):
    device_id: str = ""
    state: str = "none"

    @property
    def bond_state(self) -> BleBondState:
        try:
            return BleBondState(self.state)
        except ValueError:
            return BleBondState.NONE


@dataclass
class BleServicesResetEvent(ft.Event["FletBluePlus"]):
    device_id: str = ""


@dataclass
class BleErrorEvent(ft.Event["FletBluePlus"]):
    message: str = ""
    operation: Optional[str] = None
