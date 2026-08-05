"""Shared UDP receiver for OSC compatibility inputs and relays."""

from __future__ import annotations

import logging
import socket
from collections.abc import Callable
from threading import Event, RLock, Thread, current_thread

LOGGER = logging.getLogger(__name__)

UdpEndpoint = tuple[str, int]
DatagramHandler = Callable[[bytes, UdpEndpoint], None]
Unsubscribe = Callable[[], None]


class OscDatagramReceiver:
    """Own one UDP socket and fan each datagram out to independent consumers."""

    def __init__(
        self,
        *,
        listen_host: str = "127.0.0.1",
        listen_port: int = 9011,
        receive_timeout: float = 0.1,
        stop_timeout: float = 2.0,
        max_datagram_size: int = 65_535,
    ) -> None:
        if not listen_host.strip():
            raise ValueError("listen_host must not be empty")
        if not 0 <= listen_port <= 65_535:
            raise ValueError("listen_port must be between 0 and 65535")
        if receive_timeout <= 0 or stop_timeout <= 0:
            raise ValueError("receiver timing must be positive")
        if not 1 <= max_datagram_size <= 65_535:
            raise ValueError("max_datagram_size must be between 1 and 65535")

        self._listen_host = listen_host
        self._listen_port = listen_port
        self._receive_timeout = receive_timeout
        self._stop_timeout = stop_timeout
        self._max_datagram_size = max_datagram_size
        self._handlers: list[DatagramHandler] = []
        self._socket: socket.socket | None = None
        self._bound_endpoint: UdpEndpoint | None = None
        self._thread: Thread | None = None
        self._stop_event = Event()
        self._lock = RLock()

    def subscribe(self, handler: DatagramHandler) -> Unsubscribe:
        """Register a consumer and return an idempotent unsubscribe callback."""

        with self._lock:
            if handler not in self._handlers:
                self._handlers.append(handler)

        def unsubscribe() -> None:
            with self._lock:
                if handler in self._handlers:
                    self._handlers.remove(handler)

        return unsubscribe

    def start(self) -> None:
        """Bind the UDP endpoint and start the receiver worker."""

        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                raise RuntimeError("OSC datagram receiver is already started")
            if self._socket is None:
                self._bind_locked()
            self._stop_event.clear()
            self._thread = Thread(
                target=self._run,
                name="osc-datagram-receiver",
                daemon=True,
            )
            self._thread.start()

    def prepare(self) -> None:
        """Bind the endpoint without receiving, for transactional switching."""

        with self._lock:
            if self._thread is not None and self._thread.is_alive():
                raise RuntimeError("OSC datagram receiver is already started")
            if self._socket is None:
                self._bind_locked()

    def stop(self) -> None:
        """Stop the worker and release the UDP endpoint."""

        with self._lock:
            thread = self._thread
            udp_socket = self._socket
            self._stop_event.set()
            self._socket = None
            self._bound_endpoint = None

        if udp_socket is not None:
            udp_socket.close()
        if thread is not None and thread is not current_thread():
            thread.join(timeout=self._stop_timeout)

        with self._lock:
            if thread is not None and thread.is_alive():
                LOGGER.error("OSC receiver worker did not stop before timeout")
                return
            self._thread = None

    @property
    def local_endpoint(self) -> UdpEndpoint | None:
        """Return the bound endpoint, including an OS-selected test port."""

        with self._lock:
            return self._bound_endpoint

    @property
    def is_running(self) -> bool:
        with self._lock:
            return self._thread is not None and self._thread.is_alive()

    def _run(self) -> None:
        while not self._stop_event.is_set():
            with self._lock:
                udp_socket = self._socket
            if udp_socket is None:
                return
            try:
                datagram, source = udp_socket.recvfrom(self._max_datagram_size)
            except TimeoutError:
                continue
            except OSError:
                if not self._stop_event.is_set():
                    LOGGER.exception("OSC receiver socket failed")
                return

            with self._lock:
                handlers = tuple(self._handlers)
            endpoint = (str(source[0]), int(source[1]))
            for handler in handlers:
                try:
                    handler(datagram, endpoint)
                except Exception:
                    LOGGER.exception("OSC datagram consumer failed")

    def _bind_locked(self) -> None:
        udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        try:
            udp_socket.bind((self._listen_host, self._listen_port))
            udp_socket.settimeout(self._receive_timeout)
        except Exception:
            udp_socket.close()
            raise
        host, port = udp_socket.getsockname()
        self._socket = udp_socket
        self._bound_endpoint = (str(host), int(port))
