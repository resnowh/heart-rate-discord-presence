"""Lifecycle composition for OSC input, Discord output, and optional relay."""

from __future__ import annotations

import logging
from collections.abc import Callable
from threading import RLock

from heart_rate_presence.models import ConnectionState, ProviderState, ServiceResult
from heart_rate_presence.osc.receiver import OscDatagramReceiver
from heart_rate_presence.osc.relay import OscPacketRelay
from heart_rate_presence.providers.osc_heart_rate import OscHeartRateProvider
from heart_rate_presence.services.heart_rate_service import HeartRateService

LOGGER = logging.getLogger(__name__)


class OscCompatibilityRuntime:
    """Start and stop the OSC compatibility components in a safe order."""

    def __init__(
        self,
        receiver: OscDatagramReceiver,
        provider: OscHeartRateProvider,
        service: HeartRateService,
        *,
        relay: OscPacketRelay | None = None,
    ) -> None:
        self._receiver = receiver
        self._provider = provider
        self._service = service
        self._relay = relay
        self._relay_unsubscribe: Callable[[], None] | None = None
        self._started = False
        self._closed = False
        self._lock = RLock()

    @property
    def receiver(self) -> OscDatagramReceiver:
        return self._receiver

    @property
    def provider(self) -> OscHeartRateProvider:
        return self._provider

    @property
    def service(self) -> HeartRateService:
        return self._service

    @property
    def relay(self) -> OscPacketRelay | None:
        return self._relay

    @property
    def is_started(self) -> bool:
        with self._lock:
            return self._started

    def start(self) -> ServiceResult:
        """Bind ingress, connect the Service, and leave no partial startup."""

        with self._lock:
            if self._closed:
                return self._failure("OSC compatibility runtime is closed")
            if self._started:
                return self._failure("OSC compatibility runtime is already started")
            if self._relay is not None and self._relay_unsubscribe is None:
                self._relay_unsubscribe = self._receiver.subscribe(
                    self._relay.handle_datagram
                )

        result = self._service.connect()
        if not result.ok:
            self._unsubscribe_relay()
            return result
        provider_status = self._provider.get_status()
        if provider_status.state is ProviderState.ERROR:
            self._service.close(clear_presence=True)
            self._unsubscribe_relay()
            return self._failure(
                f"Could not start OSC provider: {provider_status.message}"
            )

        try:
            self._receiver.start()
        except Exception as exc:
            self._service.close(clear_presence=True)
            self._unsubscribe_relay()
            LOGGER.exception("Could not start OSC compatibility receiver")
            return self._failure(f"Could not start OSC receiver: {exc}")

        with self._lock:
            self._started = True
        return result

    def prepare(self) -> None:
        """Reserve the configured ingress port before replacing another runtime."""

        with self._lock:
            if self._closed:
                raise RuntimeError("OSC compatibility runtime is closed")
            if self._started:
                raise RuntimeError("OSC compatibility runtime is already started")
        self._receiver.prepare()

    def stop(self, *, clear_presence: bool = True) -> None:
        """Stop Provider/output before releasing receiver and relay resources."""

        with self._lock:
            if self._closed:
                return
            started = self._started
            self._started = False
            self._closed = True

        if started:
            self._service.close(clear_presence=clear_presence)
        self._receiver.stop()
        self._unsubscribe_relay()
        if self._relay is not None:
            self._relay.close()

    def _unsubscribe_relay(self) -> None:
        with self._lock:
            unsubscribe = self._relay_unsubscribe
            self._relay_unsubscribe = None
        if unsubscribe is not None:
            unsubscribe()

    @staticmethod
    def _failure(message: str) -> ServiceResult:
        return ServiceResult(
            False,
            message,
            connection_state=ConnectionState.DISCONNECTED,
        )
