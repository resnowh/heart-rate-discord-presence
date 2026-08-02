"""Byte-preserving UDP relay for VRCUtil and VRChat coexistence."""

from __future__ import annotations

import logging
import socket
from threading import RLock
from typing import Protocol

from heart_rate_presence.osc.receiver import UdpEndpoint

LOGGER = logging.getLogger(__name__)


class DatagramSender(Protocol):
    """Injectable outbound UDP boundary."""

    def sendto(self, datagram: bytes, destination: UdpEndpoint) -> None:
        """Send one datagram unchanged."""
        ...

    def close(self) -> None:
        """Release sender resources."""
        ...


class UdpDatagramSender:
    """Production UDP sender."""

    def __init__(self) -> None:
        self._socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

    def sendto(self, datagram: bytes, destination: UdpEndpoint) -> None:
        self._socket.sendto(datagram, destination)

    def close(self) -> None:
        self._socket.close()


class OscPacketRelay:
    """Forward every received datagram without parsing or re-encoding it."""

    def __init__(
        self,
        *,
        destination_host: str = "127.0.0.1",
        destination_port: int = 9000,
        sender: DatagramSender | None = None,
    ) -> None:
        if not destination_host.strip():
            raise ValueError("destination_host must not be empty")
        if not 1 <= destination_port <= 65_535:
            raise ValueError("destination_port must be between 1 and 65535")
        self._destination = (destination_host, destination_port)
        self._sender = sender or UdpDatagramSender()
        self._last_error: str | None = None
        self._closed = False
        self._lock = RLock()

    @property
    def destination(self) -> UdpEndpoint:
        return self._destination

    @property
    def last_error(self) -> str | None:
        with self._lock:
            return self._last_error

    def handle_datagram(self, datagram: bytes, _source: UdpEndpoint) -> None:
        """Receiver subscription callback."""

        self.forward(datagram)

    def forward(self, datagram: bytes) -> bool:
        """Forward one datagram and contain transport errors."""

        payload = bytes(datagram)
        with self._lock:
            if self._closed:
                self._last_error = "OSC packet relay is closed"
                return False
            try:
                self._sender.sendto(payload, self._destination)
            except Exception as exc:
                self._last_error = str(exc)
                LOGGER.exception("OSC packet relay failed")
                return False
            self._last_error = None
            return True

    def close(self) -> None:
        with self._lock:
            if self._closed:
                return
            self._closed = True
            self._sender.close()
