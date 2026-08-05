"""Privacy-safe BLE device discovery boundaries."""

from __future__ import annotations

import asyncio
from collections.abc import Callable
from dataclasses import dataclass
from hashlib import sha256
from threading import Event
from typing import Protocol

from heart_rate_presence.providers.ble_standard import XIAOMI_BAND_10_NAME

HEART_RATE_SERVICE = "0000180d-0000-1000-8000-00805f9b34fb"


@dataclass(frozen=True, slots=True)
class BleDeviceOption:
    """One display-safe selectable BLE heart-rate broadcaster."""

    device_id: str
    label: str


@dataclass(frozen=True, slots=True)
class BleDeviceScanResult:
    """Bounded scan outcome returned to a controller."""

    devices: tuple[BleDeviceOption, ...]
    cancelled: bool = False


class BleDeviceScanner(Protocol):
    """Discover supported devices without changing the active Provider."""

    def scan(
        self,
        stop_event: Event,
        *,
        timeout_seconds: float = 8.0,
    ) -> BleDeviceScanResult:
        """Run one bounded, cancelable discovery round."""


def privacy_safe_ble_id(address: object) -> str:
    """Hash a platform device address so ordinary config does not expose it."""

    normalized = str(address).strip().casefold()
    if not normalized:
        raise ValueError("BLE device address must not be empty")
    return sha256(normalized.encode()).hexdigest()


class BleakDeviceScanner:
    """One-round Bleak scanner for standard Xiaomi heart-rate broadcasts."""

    def __init__(
        self,
        *,
        name_prefix: str = XIAOMI_BAND_10_NAME,
        poll_interval: float = 0.1,
        scanner_factory: Callable[..., object] | None = None,
    ) -> None:
        if poll_interval <= 0:
            raise ValueError("poll_interval must be positive")
        self._name_prefix = name_prefix.casefold()
        self._poll_interval = poll_interval
        self._scanner_factory = scanner_factory

    def scan(
        self,
        stop_event: Event,
        *,
        timeout_seconds: float = 8.0,
    ) -> BleDeviceScanResult:
        if timeout_seconds <= 0:
            raise ValueError("timeout_seconds must be positive")
        return asyncio.run(self._scan_async(stop_event, timeout_seconds))

    async def _scan_async(
        self,
        stop_event: Event,
        timeout_seconds: float,
    ) -> BleDeviceScanResult:
        if self._scanner_factory is None:
            from bleak import BleakScanner

            scanner_factory = BleakScanner
        else:
            scanner_factory = self._scanner_factory

        options: dict[str, BleDeviceOption] = {}

        def detection_callback(device, advertisement) -> None:
            services = {
                uuid.lower() for uuid in (advertisement.service_uuids or ())
            }
            name = advertisement.local_name or device.name or ""
            if (
                HEART_RATE_SERVICE not in services
                or not name.casefold().startswith(self._name_prefix)
            ):
                return
            option = BleDeviceOption(
                privacy_safe_ble_id(device.address),
                XIAOMI_BAND_10_NAME,
            )
            options[option.device_id] = option

        scanner = scanner_factory(detection_callback=detection_callback)
        await scanner.start()
        try:
            deadline = asyncio.get_running_loop().time() + timeout_seconds
            while (
                not stop_event.is_set()
                and asyncio.get_running_loop().time() < deadline
            ):
                await asyncio.sleep(self._poll_interval)
        finally:
            await scanner.stop()
        return BleDeviceScanResult(
            tuple(sorted(options.values(), key=lambda item: item.device_id)),
            cancelled=stop_event.is_set(),
        )
