"""Shared domain models."""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum


class ConnectionState(StrEnum):
    """User-visible state of the selected presence client."""

    CONNECTING = "connecting"
    CONNECTED = "connected"
    DISCONNECTED = "disconnected"
    MOCK = "mock"


@dataclass(frozen=True, slots=True)
class ServiceResult:
    """Result returned across the service/UI boundary."""

    ok: bool
    message: str
    bpm: int | None = None
    connection_state: ConnectionState | None = None
