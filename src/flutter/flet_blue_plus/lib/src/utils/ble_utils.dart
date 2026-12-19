import 'package:flutter_blue_plus/flutter_blue_plus.dart';

License parseBleLicense(String? value) {
  switch (value?.toLowerCase()) {
    case "commercial":
      return License.commercial;
    case "nonprofit":
    default:
      return License.nonprofit;
  }
}

LogLevel parseBleLogLevel(String? value) {
  switch (value?.toLowerCase()) {
    case "error":
      return LogLevel.error;
    case "warning":
      return LogLevel.warning;
    case "info":
      return LogLevel.info;
    case "debug":
      return LogLevel.debug;
    case "verbose":
      return LogLevel.verbose;
    case "none":
    default:
      return LogLevel.none;
  }
}

ConnectionPriority parseConnectionPriority(String? value) {
  switch (value?.toLowerCase()) {
    case "high":
      return ConnectionPriority.high;
    case "lowpower":
    case "low_power":
      return ConnectionPriority.lowPower;
    case "balanced":
    default:
      return ConnectionPriority.balanced;
  }
}

List<Guid> parseGuidList(dynamic raw) {
  if (raw is! List) return const [];
  return raw
      .where((e) => e != null && e.toString().trim().isNotEmpty)
      .map((e) => Guid(e.toString().trim()))
      .toList();
}

List<String> parseStringList(dynamic raw) {
  if (raw is! List) return const [];
  return raw
      .where((e) => e != null && e.toString().isNotEmpty)
      .map((e) => e.toString())
      .toList();
}

List<int> parseByteList(dynamic raw) {
  if (raw is List) {
    return raw.map((e) => (e as num).toInt() & 0xFF).toList();
  }
  return const [];
}

Map<String, dynamic> deviceToMap(BluetoothDevice device) {
  return {
    "remote_id": device.remoteId.str,
    "platform_name": device.platformName,
    "adv_name": device.advName,
    "is_connected": device.isConnected,
    "mtu_now": device.mtuNow,
  };
}

Map<String, dynamic> advertisementDataToMap(AdvertisementData data) {
  return {
    "adv_name": data.advName,
    "tx_power_level": data.txPowerLevel,
    "appearance": data.appearance,
    "connectable": data.connectable,
    "manufacturer_data": data.manufacturerData.map(
      (k, v) => MapEntry(k.toString(), List<int>.from(v)),
    ),
    "service_data": data.serviceData.map(
      (k, v) => MapEntry(k.str, List<int>.from(v)),
    ),
    "service_uuids": data.serviceUuids.map((u) => u.str).toList(),
  };
}

Map<String, dynamic> scanResultToMap(ScanResult result) {
  return {
    "device": deviceToMap(result.device),
    "advertisement_data": advertisementDataToMap(result.advertisementData),
    "rssi": result.rssi,
    "timestamp": result.timeStamp.toIso8601String(),
  };
}

Map<String, dynamic> descriptorToMap(BluetoothDescriptor descriptor) {
  return {
    "uuid": descriptor.uuid.str,
    "device_id": descriptor.remoteId.str,
    "service_uuid": descriptor.serviceUuid.str,
    "characteristic_uuid": descriptor.characteristicUuid.str,
    "last_value": List<int>.from(descriptor.lastValue),
  };
}

Map<String, dynamic> characteristicToMap(BluetoothCharacteristic c) {
  final p = c.properties;
  return {
    "uuid": c.uuid.str,
    "device_id": c.remoteId.str,
    "service_uuid": c.serviceUuid.str,
    "properties": {
      "broadcast": p.broadcast,
      "read": p.read,
      "write_without_response": p.writeWithoutResponse,
      "write": p.write,
      "notify": p.notify,
      "indicate": p.indicate,
      "authenticated_signed_writes": p.authenticatedSignedWrites,
      "extended_properties": p.extendedProperties,
      "notify_encryption_required": p.notifyEncryptionRequired,
      "indicate_encryption_required": p.indicateEncryptionRequired,
    },
    "is_notifying": c.isNotifying,
    "last_value": List<int>.from(c.lastValue),
    "descriptors": c.descriptors.map(descriptorToMap).toList(),
  };
}

Map<String, dynamic> serviceToMap(BluetoothService service) {
  return {
    "uuid": service.uuid.str,
    "device_id": service.remoteId.str,
    "is_primary": service.isPrimary,
    "characteristics":
        service.characteristics.map(characteristicToMap).toList(),
    "included_services":
        service.includedServices.map(serviceToMap).toList(),
  };
}
