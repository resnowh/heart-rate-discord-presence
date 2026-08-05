"""Bleak transport for a standard BLE heart-rate broadcaster."""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Buffer
from threading import Event

from heart_rate_presence.providers.ble_devices import (
    HEART_RATE_SERVICE,
    BleDeviceOption,
    privacy_safe_ble_id,
)
from heart_rate_presence.providers.ble_standard import (
    XIAOMI_BAND_10_NAME,
    ConnectedCallback,
    DisconnectedCallback,
    PayloadCallback,
)

HEART_RATE_MEASUREMENT = "00002a37-0000-1000-8000-00805f9b34fb"
LOGGER = logging.getLogger(__name__)


class BleDeviceNotFoundError(RuntimeError):
    """No supported heart-rate broadcaster was found after bounded scans."""


class BleDeviceAmbiguousError(RuntimeError):
    """More than one matching broadcaster requires explicit user selection."""


class BleakHeartRateTransport:
    """Scan and subscribe through Bleak without device-specific GATT writes."""

    def __init__(
        self,
        *,
        name_prefix: str = XIAOMI_BAND_10_NAME,
        scan_attempts: int = 3,
        scan_seconds: float = 8.0,
        scan_interval: float = 2.0,
        poll_interval: float = 0.1,
        preferred_device_id: str = "",
    ) -> None:
        if scan_attempts < 1:
            raise ValueError("scan_attempts must be at least one")
        if scan_seconds <= 0 or scan_interval < 0 or poll_interval <= 0:
            raise ValueError("scan timing must be positive")
        self._name_prefix = name_prefix.casefold()
        self._scan_attempts = scan_attempts
        self._scan_seconds = scan_seconds
        self._scan_interval = scan_interval
        self._poll_interval = poll_interval
        self._preferred_device_id = preferred_device_id or None
        self._confirmed_device: BleDeviceOption | None = None

    @property
    def confirmed_device(self) -> BleDeviceOption | None:
        return self._confirmed_device

    def run(
        self,
        *,
        on_connected: ConnectedCallback,
        on_payload: PayloadCallback,
        on_disconnected: DisconnectedCallback,
        stop_event: Event,
    ) -> None:
        asyncio.run(
            self._run_async(
                on_connected=on_connected,
                on_payload=on_payload,
                on_disconnected=on_disconnected,
                stop_event=stop_event,
            )
        )

    async def _run_async(
        self,
        *,
        on_connected: ConnectedCallback,
        on_payload: PayloadCallback,
        on_disconnected: DisconnectedCallback,
        stop_event: Event,
    ) -> None:
        device = None
        for attempt in range(self._scan_attempts):
            if stop_event.is_set():
                return
            device = await self._find_device_once()
            if device is not None:
                try:
                    await self._run_device_session(
                        device=device,
                        on_connected=on_connected,
                        on_payload=on_payload,
                        on_disconnected=on_disconnected,
                        stop_event=stop_event,
                    )
                    return
                except Exception:
                    LOGGER.warning(
                        "BLE connection attempt %d of %d failed",
                        attempt + 1,
                        self._scan_attempts,
                        exc_info=True,
                    )
            if attempt + 1 < self._scan_attempts:
                await self._wait_or_stopped(stop_event, self._scan_interval)

        on_disconnected(
            f"No available {XIAOMI_BAND_10_NAME} heart-rate device found"
        )

    async def _run_device_session(
        self,
        *,
        device,
        on_connected: ConnectedCallback,
        on_payload: PayloadCallback,
        on_disconnected: DisconnectedCallback,
        stop_event: Event,
    ) -> None:
        from bleak import BleakClient

        disconnected = asyncio.Event()

        def handle_disconnect(_client: object) -> None:
            disconnected.set()
            on_disconnected("Heart-rate device disconnected")

        async with BleakClient(
            device,
            disconnected_callback=handle_disconnect,
        ) as client:
            measurement = client.services.get_characteristic(
                HEART_RATE_MEASUREMENT
            )
            if measurement is None:
                raise RuntimeError("Heart Rate Measurement 0x2A37 not found")
            option = BleDeviceOption(
                privacy_safe_ble_id(device.address),
                XIAOMI_BAND_10_NAME,
            )
            self._preferred_device_id = option.device_id
            self._confirmed_device = option
            on_connected(device.name or XIAOMI_BAND_10_NAME)

            def handle_payload(_sender: object, data: Buffer) -> None:
                on_payload(bytes(data))

            await client.start_notify(measurement, handle_payload)
            while not stop_event.is_set() and not disconnected.is_set():
                await asyncio.sleep(self._poll_interval)
            if client.is_connected:
                await client.stop_notify(measurement)

    async def _find_device_once(self):
        from bleak import BleakScanner

        discovered = await BleakScanner.discover(
            timeout=self._scan_seconds,
            return_adv=True,
        )
        matches = []
        for device, advertisement in discovered.values():
            services = {
                uuid.lower() for uuid in (advertisement.service_uuids or ())
            }
            name = advertisement.local_name or device.name or ""
            if (
                HEART_RATE_SERVICE in services
                and name.casefold().startswith(self._name_prefix)
            ):
                matches.append(device)
        return self._select_device(matches)

    def _select_device(self, matches):
        if self._preferred_device_id is not None:
            return next(
                (
                    device
                    for device in matches
                    if privacy_safe_ble_id(device.address)
                    == self._preferred_device_id
                ),
                None,
            )
        if len(matches) == 1:
            return matches[0]
        if len(matches) > 1:
            raise BleDeviceAmbiguousError(
                f"Found {len(matches)} matching heart-rate devices"
            )
        return None

    async def _wait_or_stopped(self, stop_event: Event, seconds: float) -> None:
        deadline = asyncio.get_running_loop().time() + seconds
        while not stop_event.is_set() and asyncio.get_running_loop().time() < deadline:
            await asyncio.sleep(self._poll_interval)
