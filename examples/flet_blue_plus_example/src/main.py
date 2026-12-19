import flet as ft
from flet_blue_plus import (
    BleAdapterStateEvent,
    BleCharacteristicValueEvent,
    BleConnectionState,
    BleConnectionStateEvent,
    BleErrorEvent,
    BleIsScanningEvent,
    BleLicense,
    BleLogLevel,
    BleScanResult,
    BleScanResultsEvent,
    BleService,
    FletBluePlus,
)


async def main(page: ft.Page):
    page.title = "Flet Blue Plus — BLE Explorer"
    page.scroll = ft.ScrollMode.AUTO
    page.padding = 16

    scan_map: dict[str, BleScanResult] = {}
    connected_device_id: str | None = None
    discovered_services: list[BleService] = []

    adapter_text = ft.Text("Bluetooth: bilinmiyor", weight=ft.FontWeight.BOLD)
    scan_spinner = ft.ProgressRing(width=18, height=18, stroke_width=2, visible=False)
    devices_column = ft.Column(spacing=8)
    services_column = ft.Column(spacing=8)
    log_column = ft.Column(spacing=4, scroll=ft.ScrollMode.AUTO, height=180)

    def add_log(msg: str):
        log_column.controls.insert(0, ft.Text(msg, size=12, selectable=True))
        if len(log_column.controls) > 100:
            log_column.controls.pop()
        page.update()

    def on_adapter_state_change(e: BleAdapterStateEvent):
        adapter_text.value = f"Bluetooth: {e.state}"
        add_log(f"[Adapter] Durum: {e.state}")
        page.update()

    def on_is_scanning_change(e: BleIsScanningEvent):
        scan_spinner.visible = e.is_scanning
        scan_btn.content = "Taramayı Durdur" if e.is_scanning else "Taramayı Başlat"
        page.update()

    def on_scan_results(e: BleScanResultsEvent):
        for result in e.parsed_results:
            scan_map[result.device.remote_id] = result
        render_devices()

    def on_connection_state_change(e: BleConnectionStateEvent):
        nonlocal connected_device_id, discovered_services
        add_log(
            f"[Bağlantı] {e.device_id} -> {e.state}"
            + (
                f" ({e.disconnect_reason_code}: {e.disconnect_reason_description})"
                if e.disconnect_reason_description
                else ""
            )
        )
        if e.connection_state == BleConnectionState.DISCONNECTED and connected_device_id == e.device_id:
            connected_device_id = None
            discovered_services = []
            render_services()
        render_devices()

    def on_characteristic_value(e: BleCharacteristicValueEvent):
        hex_str = e.value_bytes.hex(" ")
        add_log(f"[Veri] {e.characteristic_uuid}: {hex_str}")

    def on_error(e: BleErrorEvent):
        add_log(f"[Hata:{e.operation}] {e.message}")

    ble = FletBluePlus(
        license=BleLicense.NONPROFIT,
        log_level=BleLogLevel.WARNING,
        on_adapter_state_change=on_adapter_state_change,
        on_is_scanning_change=on_is_scanning_change,
        on_scan_results=on_scan_results,
        on_connection_state_change=on_connection_state_change,
        on_characteristic_value=on_characteristic_value,
        on_error=on_error,
    )
    page.services.append(ble)

    async def toggle_scan(_):
        try:
            if await ble.is_scanning():
                await ble.stop_scan()
            else:
                scan_map.clear()
                render_devices()
                await ble.start_scan(timeout=15)
        except Exception as ex:
            add_log(f"[Hata] Tarama: {ex}")

    async def turn_on_bt(_):
        try:
            await ble.turn_on()
        except Exception as ex:
            add_log(f"[Hata] Bluetooth açma: {ex}")

    async def connect_device(device_id: str):
        nonlocal connected_device_id, discovered_services
        try:
            if await ble.is_scanning():
                await ble.stop_scan()
            add_log(f"Bağlanılıyor: {device_id}...")
            await ble.connect(device_id)
            connected_device_id = device_id
            discovered_services = await ble.discover_services(device_id)
            add_log(f"{len(discovered_services)} GATT servisi bulundu.")
            render_devices()
            render_services()
        except Exception as ex:
            add_log(f"[Hata] Bağlantı: {ex}")

    async def disconnect_device(device_id: str):
        try:
            await ble.disconnect(device_id)
        except Exception as ex:
            add_log(f"[Hata] Bağlantı kesme: {ex}")

    async def read_char(device_id: str, service_uuid: str, char_uuid: str):
        try:
            data = await ble.read_characteristic(device_id, service_uuid, char_uuid)
            add_log(f"[Oku] {char_uuid}: {data.hex(' ')}")
        except Exception as ex:
            add_log(f"[Hata] Okuma: {ex}")

    async def toggle_notify(device_id: str, service_uuid: str, char_uuid: str, enable: bool):
        try:
            ok = await ble.set_notify_value(device_id, service_uuid, char_uuid, notify=enable)
            add_log(f"[Notify] {char_uuid} -> {enable} (sonuç: {ok})")
        except Exception as ex:
            add_log(f"[Hata] Notify: {ex}")

    async def write_char_hex(device_id: str, service_uuid: str, char_uuid: str, hex_input: ft.TextField):
        try:
            raw = bytes.fromhex((hex_input.value or "").strip())
            await ble.write_characteristic(device_id, service_uuid, char_uuid, raw)
            add_log(f"[Yaz] {char_uuid}: {raw.hex(' ')}")
        except Exception as ex:
            add_log(f"[Hata] Yazma: {ex}")

    def render_devices():
        devices_column.controls.clear()
        sorted_results = sorted(scan_map.values(), key=lambda r: r.rssi, reverse=True)
        for item in sorted_results:
            dev = item.device
            is_conn = connected_device_id == dev.remote_id
            devices_column.controls.append(
                ft.Card(
                    content=ft.Container(
                        padding=12,
                        content=ft.Row(
                            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
                            controls=[
                                ft.Column(
                                    spacing=2,
                                    controls=[
                                        ft.Text(dev.display_name, weight=ft.FontWeight.W_600),
                                        ft.Text(
                                            f"{dev.remote_id}  •  {item.rssi} dBm",
                                            size=12,
                                            color=ft.Colors.GREY_600,
                                        ),
                                    ],
                                ),
                                ft.Button(
                                    "Bağlantıyı Kes" if is_conn else "Bağlan",
                                    on_click=(
                                        (lambda _, did=dev.remote_id: page.run_task(disconnect_device, did))
                                        if is_conn
                                        else (lambda _, did=dev.remote_id: page.run_task(connect_device, did))
                                    ),
                                ),
                            ],
                        ),
                    )
                )
            )
        page.update()

    def render_services():
        services_column.controls.clear()
        if not connected_device_id:
            page.update()
            return

        for srv in discovered_services:
            char_controls: list[ft.Control] = []
            for ch in srv.characteristics:
                actions: list[ft.Control] = []
                if ch.properties.read:
                    actions.append(
                        ft.TextButton(
                            "Oku",
                            on_click=lambda _, s=srv.uuid, c=ch.uuid: page.run_task(
                                read_char, connected_device_id, s, c
                            ),
                        )
                    )
                if ch.properties.notify or ch.properties.indicate:
                    actions.append(
                        ft.TextButton(
                            "Notify Aç",
                            on_click=lambda _, s=srv.uuid, c=ch.uuid: page.run_task(
                                toggle_notify, connected_device_id, s, c, True
                            ),
                        )
                    )
                if ch.properties.write or ch.properties.write_without_response:
                    hex_field = ft.TextField(
                        label="Hex (örn: 01 02)",
                        width=150,
                        dense=True,
                    )
                    actions.extend(
                        [
                            hex_field,
                            ft.TextButton(
                                "Yaz",
                                on_click=lambda _, s=srv.uuid, c=ch.uuid, f=hex_field: page.run_task(
                                    write_char_hex, connected_device_id, s, c, f
                                ),
                            ),
                        ]
                    )

                char_controls.append(
                    ft.Container(
                        padding=ft.Padding.only(left=8, top=4, bottom=4),
                        content=ft.Column(
                            spacing=4,
                            controls=[
                                ft.Text(f"Char: {ch.uuid}", size=12, weight=ft.FontWeight.W_500),
                                ft.Row(controls=actions, wrap=True),
                            ],
                        ),
                    )
                )

            services_column.controls.append(
                ft.ExpansionTile(
                    title=ft.Text(f"Servis: {srv.uuid}", size=13, weight=ft.FontWeight.BOLD),
                    controls=char_controls,
                )
            )
        page.update()

    scan_btn = ft.Button("Taramayı Başlat", on_click=toggle_scan)
    turn_on_btn = ft.OutlinedButton("Bluetooth'u Aç", on_click=turn_on_bt)

    page.add(
        ft.Row(
            alignment=ft.MainAxisAlignment.SPACE_BETWEEN,
            controls=[
                ft.Row([adapter_text, scan_spinner], spacing=8),
                ft.Row([turn_on_btn, scan_btn], spacing=8),
            ],
            wrap=True,
        ),
        ft.Text("Bulunan Cihazlar", size=16, weight=ft.FontWeight.BOLD),
        devices_column,
        ft.Text("GATT Servisleri", size=16, weight=ft.FontWeight.BOLD),
        services_column,
        ft.Text("Olay Günlüğü", size=16, weight=ft.FontWeight.BOLD),
        ft.Container(
            border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT),
            border_radius=8,
            padding=8,
            content=log_column,
        ),
    )

    try:
        supported = await ble.is_supported()
        state = await ble.get_adapter_state()
        adapter_text.value = f"Bluetooth: {state.value} (Destek: {'Evet' if supported else 'Hayır'})"
        page.update()
    except Exception as ex:
        add_log(f"[Başlatma] {ex}")


ft.run(main)
