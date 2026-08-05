"""Standard BLE Heart Rate Service provider."""

from __future__ import annotations

import logging
from collections.abc import Buffer, Callable
from threading import Event, RLock, Thread, current_thread
from typing import Protocol

from heart_rate_presence.models import (
    HeartRateReading,
    ProviderState,
    ProviderStatus,
)
from heart_rate_presence.providers.base import ReadingCallback, StatusCallback

LOGGER = logging.getLogger(__name__)

STANDARD_BLE_SOURCE_ID = "ble-standard"
XIAOMI_BAND_10_NAME = "Xiaomi Smart Band 10"

ConnectedCallback = Callable[[str], None]
PayloadCallback = Callable[[bytes], None]
DisconnectedCallback = Callable[[str], None]


class BleHeartRateTransport(Protocol):
    """Blocking transport boundary executed on the provider worker thread."""

    def run(
        self,
        *,
        on_connected: ConnectedCallback,
        on_payload: PayloadCallback,
        on_disconnected: DisconnectedCallback,
        stop_event: Event,
    ) -> None:
        """Scan, connect, and deliver Heart Rate Measurement payloads."""
        ...


def parse_heart_rate_measurement(payload: Buffer) -> int:
    """Parse the BPM field from a Bluetooth Heart Rate Measurement."""

    data = bytes(payload)
    if len(data) < 2:
        raise ValueError("Heart-rate payload is too short")
    is_uint16 = bool(data[0] & 0x01)
    required_length = 3 if is_uint16 else 2
    if len(data) < required_length:
        raise ValueError("Heart-rate payload is truncated")
    return int.from_bytes(data[1:required_length], byteorder="little")


class StandardBleHeartRateProvider:
    """Emit readings from a standard BLE Heart Rate Service transport."""

    def __init__(
        self,
        transport: BleHeartRateTransport,
        *,
        source_id: str = STANDARD_BLE_SOURCE_ID,
        source_name: str = XIAOMI_BAND_10_NAME,
        stop_timeout: float = 5.0,
        reconnect_interval: float = 60.0,
    ) -> None:
        if not source_id.strip():
            raise ValueError("source_id must not be empty")
        if stop_timeout <= 0 or reconnect_interval <= 0:
            raise ValueError("provider timing must be positive")
        self._transport = transport
        self._source_id = source_id
        self._source_name = source_name
        self._stop_timeout = stop_timeout
        self._reconnect_interval = reconnect_interval
        self._state = ProviderState.STOPPED
        self._status_message = ""
        self._latest: HeartRateReading | None = None
        self._callback: ReadingCallback | None = None
        self._status_callback: StatusCallback | None = None
        self._connected_in_attempt = False
        self._stop_event = Event()
        self._thread: Thread | None = None
        self._lock = RLock()

    @property
    def source_id(self) -> str:
        return self._source_id

    def start(self, on_reading: ReadingCallback) -> None:
        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                raise RuntimeError("BLE provider is already started")
            self._callback = on_reading
            self._stop_event.clear()
            self._connected_in_attempt = False
            self._set_status_locked(
                ProviderState.STARTING,
                "Scanning for heart-rate broadcaster",
            )
            self._thread = Thread(
                target=self._run_transport,
                name="ble-heart-rate",
                daemon=True,
            )
            self._thread.start()
            status = self._status_locked()
        self._emit_status(status)

    def stop(self) -> None:
        with self._lock:
            thread = self._thread
            self._stop_event.set()
        if thread is not None and thread is not current_thread():
            thread.join(timeout=self._stop_timeout)
        with self._lock:
            if thread is not None and thread.is_alive():
                message = "BLE worker did not stop before timeout"
                self._set_status_locked(ProviderState.ERROR, message)
                status = self._status_locked()
                LOGGER.error(message)
                self._emit_status(status)
                return
            self._thread = None
            self._callback = None
            self._set_status_locked(ProviderState.STOPPED, "")
            status = self._status_locked()
        self._emit_status(status)

    def get_latest(self) -> HeartRateReading | None:
        with self._lock:
            return self._latest

    def get_status(self) -> ProviderStatus:
        with self._lock:
            return self._status_locked()

    def set_status_callback(self, callback: StatusCallback | None) -> None:
        with self._lock:
            self._status_callback = callback

    def get_ble_device(self):
        """Return a display-safe confirmed device when the transport provides it."""

        return getattr(self._transport, "confirmed_device", None)

    def _run_transport(self) -> None:
        while not self._stop_event.is_set():
            with self._lock:
                self._connected_in_attempt = False
            try:
                self._transport.run(
                    on_connected=self._on_connected,
                    on_payload=self._on_payload,
                    on_disconnected=self._on_disconnected,
                    stop_event=self._stop_event,
                )
            except Exception as exc:
                if self._stop_event.is_set():
                    return
                with self._lock:
                    self._set_status_locked(ProviderState.ERROR, str(exc))
                    status = self._status_locked()
                self._emit_status(status)
                LOGGER.exception("BLE heart-rate transport failed")
                return

            with self._lock:
                connected_in_attempt = self._connected_in_attempt
                state = self._state
            if self._stop_event.is_set():
                return
            if state is not ProviderState.DISCONNECTED or not connected_in_attempt:
                return
            if self._stop_event.wait(self._reconnect_interval):
                return
            with self._lock:
                self._set_status_locked(
                    ProviderState.STARTING,
                    "Reconnecting to saved heart-rate device",
                )
                status = self._status_locked()
            self._emit_status(status)

    def _on_connected(self, device_name: str) -> None:
        with self._lock:
            self._connected_in_attempt = True
            self._set_status_locked(
                ProviderState.CONNECTED,
                f"Connected to {device_name}",
            )
            status = self._status_locked()
        self._emit_status(status)

    def _on_payload(self, payload: bytes) -> None:
        try:
            bpm = parse_heart_rate_measurement(payload)
        except ValueError:
            LOGGER.warning("Rejected malformed BLE heart-rate payload")
            return
        reading = HeartRateReading.now(
            bpm,
            source_id=self.source_id,
            source_name=self._source_name,
        )
        with self._lock:
            if self._state is not ProviderState.CONNECTED:
                return
            self._latest = reading
            callback = self._callback
        if callback is not None:
            callback(reading)

    def _on_disconnected(self, message: str) -> None:
        with self._lock:
            if not self._stop_event.is_set():
                self._latest = None
                self._set_status_locked(ProviderState.DISCONNECTED, message)
                status = self._status_locked()
            else:
                return
        self._emit_status(status)

    def _set_status_locked(self, state: ProviderState, message: str) -> None:
        self._state = state
        self._status_message = message

    def _status_locked(self) -> ProviderStatus:
        return ProviderStatus(
            self.source_id,
            self._state,
            self._status_message,
        )

    def _emit_status(self, status: ProviderStatus) -> None:
        with self._lock:
            callback = self._status_callback
        if callback is not None:
            callback(status)
