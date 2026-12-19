import 'dart:async';

import 'package:flet/flet.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter_blue_plus/flutter_blue_plus.dart';

import 'utils/ble_utils.dart';

class FletBluePlusService extends FletService {
  FletBluePlusService({required super.control});

  StreamSubscription<BluetoothAdapterState>? _adapterStateSub;
  StreamSubscription<List<ScanResult>>? _scanResultsSub;
  StreamSubscription<bool>? _isScanningSub;
  StreamSubscription<OnConnectionStateChangedEvent>? _connectionStateSub;
  StreamSubscription<OnCharacteristicReceivedEvent>? _characteristicSub;
  StreamSubscription<OnMtuChangedEvent>? _mtuSub;
  StreamSubscription<OnBondStateChangedEvent>? _bondStateSub;
  StreamSubscription<OnServicesResetEvent>? _servicesResetSub;

  String? _lastLogLevel;
  bool? _lastPerDeviceQueue;

  @override
  void init() {
    super.init();
    debugPrint("FletBluePlus(${control.id}).init: ${control.properties}");

    control.addInvokeMethodListener(_invokeMethod);
    _applySettings();

    _adapterStateSub = FlutterBluePlus.adapterState.listen(
      (BluetoothAdapterState state) {
        control.triggerEvent("adapter_state_change", {
          "state": state.name,
        });
      },
      onError: (Object error) => _emitError("adapter_state", error),
    );

    _scanResultsSub = FlutterBluePlus.onScanResults.listen(
      (List<ScanResult> results) {
        control.triggerEvent("scan_results", {
          "results": results.map(scanResultToMap).toList(),
        });
      },
      onError: (Object error) => _emitError("scan", error),
    );

    _isScanningSub = FlutterBluePlus.isScanning.listen(
      (bool scanning) {
        control.triggerEvent("is_scanning_change", {
          "is_scanning": scanning,
        });
      },
      onError: (Object error) => _emitError("is_scanning", error),
    );

    _connectionStateSub = FlutterBluePlus.events.onConnectionStateChanged.listen(
      (OnConnectionStateChangedEvent event) {
        final reason = event.device.disconnectReason;
        control.triggerEvent("connection_state_change", {
          "device_id": event.device.remoteId.str,
          "state": event.connectionState.name,
          "disconnect_reason_code": reason?.code,
          "disconnect_reason_description": reason?.description,
        });
      },
      onError: (Object error) => _emitError("connection_state", error),
    );

    _characteristicSub =
        FlutterBluePlus.events.onCharacteristicReceived.listen(
      (OnCharacteristicReceivedEvent event) {
        control.triggerEvent("characteristic_value", {
          "device_id": event.device.remoteId.str,
          "service_uuid": event.characteristic.serviceUuid.str,
          "characteristic_uuid": event.characteristic.uuid.str,
          "value": List<int>.from(event.value),
        });
      },
      onError: (Object error) => _emitError("characteristic_value", error),
    );

    _mtuSub = FlutterBluePlus.events.onMtuChanged.listen(
      (OnMtuChangedEvent event) {
        control.triggerEvent("mtu_change", {
          "device_id": event.device.remoteId.str,
          "mtu": event.mtu,
        });
      },
      onError: (Object error) => _emitError("mtu_change", error),
    );

    _bondStateSub = FlutterBluePlus.events.onBondStateChanged.listen(
      (OnBondStateChangedEvent event) {
        control.triggerEvent("bond_state_change", {
          "device_id": event.device.remoteId.str,
          "state": event.bondState.name,
        });
      },
      onError: (Object error) => _emitError("bond_state", error),
    );

    _servicesResetSub = FlutterBluePlus.events.onServicesReset.listen(
      (OnServicesResetEvent event) {
        control.triggerEvent("services_reset", {
          "device_id": event.device.remoteId.str,
        });
      },
      onError: (Object error) => _emitError("services_reset", error),
    );
  }

  @override
  void update() {
    debugPrint("FletBluePlus(${control.id}).update: ${control.properties}");
    _applySettings();
  }

  void _applySettings() {
    final logLevelStr = control.getString("log_level", "none")!;
    if (logLevelStr != _lastLogLevel) {
      _lastLogLevel = logLevelStr;
      FlutterBluePlus.setLogLevel(parseBleLogLevel(logLevelStr), color: false);
    }

    final perDevice = control.getBool("per_device_queue", false)!;
    if (perDevice != _lastPerDeviceQueue) {
      _lastPerDeviceQueue = perDevice;
      FlutterBluePlus.setOperationQueueMode(
        perDevice ? OperationQueueMode.perDevice : OperationQueueMode.global,
      );
    }
  }

  void _emitError(String operation, Object error) {
    debugPrint("FletBluePlus error ($operation): $error");
    control.triggerEvent("error", {
      "operation": operation,
      "message": error.toString(),
    });
  }

  BluetoothDevice _requireDevice(Map<String, dynamic> args) {
    final deviceId = args["device_id"]?.toString();
    if (deviceId == null || deviceId.isEmpty) {
      throw ArgumentError("device_id is required");
    }
    return BluetoothDevice.fromId(deviceId);
  }

  Future<BluetoothCharacteristic> _findCharacteristic(
    BluetoothDevice device,
    String serviceUuidStr,
    String characteristicUuidStr,
  ) async {
    List<BluetoothService> services = device.servicesList;
    if (services.isEmpty) {
      services = await device.discoverServices();
    }

    final targetService = Guid(serviceUuidStr.trim());
    final targetChar = Guid(characteristicUuidStr.trim());

    for (final service in services) {
      if (service.uuid == targetService) {
        for (final c in service.characteristics) {
          if (c.uuid == targetChar) {
            return c;
          }
        }
      }
    }

    throw StateError(
      "Characteristic $characteristicUuidStr not found in service $serviceUuidStr on device ${device.remoteId.str}",
    );
  }

  Future<BluetoothDescriptor> _findDescriptor(
    BluetoothDevice device,
    String serviceUuidStr,
    String characteristicUuidStr,
    String descriptorUuidStr,
  ) async {
    final characteristic = await _findCharacteristic(
      device,
      serviceUuidStr,
      characteristicUuidStr,
    );
    final targetDesc = Guid(descriptorUuidStr.trim());
    for (final d in characteristic.descriptors) {
      if (d.uuid == targetDesc) {
        return d;
      }
    }
    throw StateError(
      "Descriptor $descriptorUuidStr not found in characteristic $characteristicUuidStr",
    );
  }

  Future<dynamic> _invokeMethod(String name, dynamic rawArgs) async {
    debugPrint("FletBluePlus.$name($rawArgs)");
    final Map<String, dynamic> args = rawArgs is Map
        ? Map<String, dynamic>.from(rawArgs)
        : <String, dynamic>{};

    switch (name) {
      // ----------------------------------------------------------------
      // Adapter & Global Settings
      // ----------------------------------------------------------------
      case "is_supported":
        return await FlutterBluePlus.isSupported;

      case "get_adapter_state":
        return FlutterBluePlus.adapterStateNow.name;

      case "get_adapter_name":
        return await FlutterBluePlus.adapterName;

      case "turn_on":
        final timeoutSec = (args["timeout"] as num?)?.toInt() ?? 60;
        await FlutterBluePlus.turnOn(timeout: timeoutSec);
        return null;

      case "set_log_level":
        final level = parseBleLogLevel(args["level"]?.toString());
        final color = args["color"] == true;
        await FlutterBluePlus.setLogLevel(level, color: color);
        return null;

      case "set_options":
        await FlutterBluePlus.setOptions(
          showPowerAlert: args["show_power_alert"] != false,
          restoreState: args["restore_state"] == true,
        );
        return null;

      // ----------------------------------------------------------------
      // Scanning
      // ----------------------------------------------------------------
      case "start_scan":
        final timeoutSec = (args["timeout"] as num?)?.toInt();
        final removeIfGoneSec = (args["remove_if_gone"] as num?)?.toInt();
        await FlutterBluePlus.startScan(
          withServices: parseGuidList(args["with_services"]),
          withRemoteIds: parseStringList(args["with_remote_ids"]),
          withNames: parseStringList(args["with_names"]),
          withKeywords: parseStringList(args["with_keywords"]),
          timeout: timeoutSec != null ? Duration(seconds: timeoutSec) : null,
          continuousUpdates: args["continuous_updates"] == true,
          removeIfGone: removeIfGoneSec != null
              ? Duration(seconds: removeIfGoneSec)
              : null,
          androidUsesFineLocation: args["android_uses_fine_location"] == true,
        );
        return null;

      case "stop_scan":
        await FlutterBluePlus.stopScan();
        return null;

      case "is_scanning":
        return FlutterBluePlus.isScanningNow;

      case "get_last_scan_results":
        return FlutterBluePlus.lastScanResults.map(scanResultToMap).toList();

      // ----------------------------------------------------------------
      // Devices & Connections
      // ----------------------------------------------------------------
      case "get_connected_devices":
        return FlutterBluePlus.connectedDevices.map(deviceToMap).toList();

      case "get_system_devices":
        final devices = await FlutterBluePlus.systemDevices(
          parseGuidList(args["with_services"]),
        );
        return devices.map(deviceToMap).toList();

      case "connect":
        final device = _requireDevice(args);
        final timeoutSec = (args["timeout"] as num?)?.toInt() ?? 35;
        final autoConnect = args["auto_connect"] == true;
        final int? mtu = autoConnect ? null : (args["mtu"] as num?)?.toInt();
        final defaultLicense = control.getString("license", "nonprofit");
        final license = parseBleLicense(
          args["license"]?.toString() ?? defaultLicense,
        );
        await device.connect(
          license: license,
          timeout: Duration(seconds: timeoutSec),
          mtu: mtu,
          autoConnect: autoConnect,
        );
        return null;

      case "disconnect":
        final device = _requireDevice(args);
        final timeoutSec = (args["timeout"] as num?)?.toInt() ?? 35;
        final queue = args["queue"] != false;
        await device.disconnect(timeout: timeoutSec, queue: queue);
        return null;

      case "is_connected":
        final device = _requireDevice(args);
        return device.isConnected;

      case "read_rssi":
        final device = _requireDevice(args);
        final timeoutSec = (args["timeout"] as num?)?.toInt() ?? 15;
        return await device.readRssi(timeout: timeoutSec);

      case "request_mtu":
        final device = _requireDevice(args);
        final desiredMtu = (args["desired_mtu"] as num?)?.toInt() ?? 512;
        final timeoutSec = (args["timeout"] as num?)?.toInt() ?? 15;
        return await device.requestMtu(desiredMtu, timeout: timeoutSec);

      case "request_connection_priority":
        final device = _requireDevice(args);
        final priority =
            parseConnectionPriority(args["priority"]?.toString());
        await device.requestConnectionPriority(
          connectionPriorityRequest: priority,
        );
        return null;

      case "create_bond":
        final device = _requireDevice(args);
        final timeoutSec = (args["timeout"] as num?)?.toInt() ?? 90;
        await device.createBond(timeout: timeoutSec);
        return null;

      case "remove_bond":
        final device = _requireDevice(args);
        final timeoutSec = (args["timeout"] as num?)?.toInt() ?? 30;
        await device.removeBond(timeout: timeoutSec);
        return null;

      case "clear_gatt_cache":
        final device = _requireDevice(args);
        await device.clearGattCache();
        return null;

      // ----------------------------------------------------------------
      // GATT Services, Characteristics & Descriptors
      // ----------------------------------------------------------------
      case "discover_services":
        final device = _requireDevice(args);
        final subscribe = args["subscribe_to_services_changed"] != false;
        final timeoutSec = (args["timeout"] as num?)?.toInt() ?? 15;
        final services = await device.discoverServices(
          subscribeToServicesChanged: subscribe,
          timeout: timeoutSec,
        );
        return services.map(serviceToMap).toList();

      case "read_characteristic":
        final device = _requireDevice(args);
        final c = await _findCharacteristic(
          device,
          args["service_uuid"].toString(),
          args["characteristic_uuid"].toString(),
        );
        final timeoutSec = (args["timeout"] as num?)?.toInt() ?? 15;
        return await c.read(timeout: timeoutSec);

      case "write_characteristic":
        final device = _requireDevice(args);
        final c = await _findCharacteristic(
          device,
          args["service_uuid"].toString(),
          args["characteristic_uuid"].toString(),
        );
        final value = parseByteList(args["value"]);
        final withoutResponse = args["without_response"] == true;
        final allowLongWrite = args["allow_long_write"] == true;
        final timeoutSec = (args["timeout"] as num?)?.toInt() ?? 15;
        await c.write(
          value,
          withoutResponse: withoutResponse,
          allowLongWrite: allowLongWrite,
          timeout: timeoutSec,
        );
        return null;

      case "set_notify_value":
        final device = _requireDevice(args);
        final c = await _findCharacteristic(
          device,
          args["service_uuid"].toString(),
          args["characteristic_uuid"].toString(),
        );
        final notify = args["notify"] != false;
        final timeoutSec = (args["timeout"] as num?)?.toInt() ?? 15;
        return await c.setNotifyValue(notify, timeout: timeoutSec);

      case "read_descriptor":
        final device = _requireDevice(args);
        final d = await _findDescriptor(
          device,
          args["service_uuid"].toString(),
          args["characteristic_uuid"].toString(),
          args["descriptor_uuid"].toString(),
        );
        final timeoutSec = (args["timeout"] as num?)?.toInt() ?? 15;
        return await d.read(timeout: timeoutSec);

      case "write_descriptor":
        final device = _requireDevice(args);
        final d = await _findDescriptor(
          device,
          args["service_uuid"].toString(),
          args["characteristic_uuid"].toString(),
          args["descriptor_uuid"].toString(),
        );
        final value = parseByteList(args["value"]);
        final timeoutSec = (args["timeout"] as num?)?.toInt() ?? 15;
        await d.write(value, timeout: timeoutSec);
        return null;

      default:
        throw UnsupportedError("Unknown FletBluePlus method: $name");
    }
  }

  @override
  void dispose() {
    debugPrint("FletBluePlus(${control.id}).dispose()");
    control.removeInvokeMethodListener(_invokeMethod);
    _adapterStateSub?.cancel();
    _scanResultsSub?.cancel();
    _isScanningSub?.cancel();
    _connectionStateSub?.cancel();
    _characteristicSub?.cancel();
    _mtuSub?.cancel();
    _bondStateSub?.cancel();
    _servicesResetSub?.cancel();
    super.dispose();
  }
}
