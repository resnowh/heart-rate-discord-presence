"""Toolkit-independent lifecycle boundary for a composed application runtime."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Protocol

from heart_rate_presence.models import ServiceResult
from heart_rate_presence.providers.base import HeartRateProvider
from heart_rate_presence.services.heart_rate_service import HeartRateService


class HeartRateRuntime(Protocol):
    """Expose one selected Provider/Service composition to a presentation layer."""

    @property
    def provider(self) -> HeartRateProvider:
        """Return the selected input Provider."""
        ...

    @property
    def service(self) -> HeartRateService:
        """Return the business Service used for commands and snapshots."""
        ...

    def start(self) -> ServiceResult:
        """Start all resources required by the selected source."""
        ...

    def stop(self, *, clear_presence: bool = True) -> None:
        """Stop the composition and release its resources."""
        ...


@dataclass(frozen=True, slots=True)
class RuntimeBundle:
    """One complete runtime plus its effective Discord mode."""

    runtime: HeartRateRuntime
    effective_mock_mode: bool


class ServiceHeartRateRuntime:
    """Runtime for Providers whose lifecycle is already owned by the Service."""

    def __init__(
        self,
        provider: HeartRateProvider,
        service: HeartRateService,
    ) -> None:
        self._provider = provider
        self._service = service

    @property
    def provider(self) -> HeartRateProvider:
        return self._provider

    @property
    def service(self) -> HeartRateService:
        return self._service

    def start(self) -> ServiceResult:
        return self._service.connect()

    def stop(self, *, clear_presence: bool = True) -> None:
        self._service.close(clear_presence=clear_presence)
