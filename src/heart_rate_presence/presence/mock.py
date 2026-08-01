"""In-memory presence adapter for development and tests."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field

LOGGER = logging.getLogger(__name__)


@dataclass(slots=True)
class MockDiscordPresenceClient:
    """Record operations instead of connecting to Discord."""

    connected: bool = False
    current_bpm: int | None = None
    updates: list[int] = field(default_factory=list)
    clear_count: int = 0
    closed: bool = False

    def connect(self) -> None:
        self.connected = True
        self.closed = False
        LOGGER.info("Mock Discord presence connected")

    def update_heart_rate(self, bpm: int) -> None:
        if not self.connected:
            raise RuntimeError("Mock presence is not connected")
        self.current_bpm = bpm
        self.updates.append(bpm)
        LOGGER.info(
            "Mock presence update: details=%r state=%r",
            f"❤️ {bpm} BPM",
            "Manual heart-rate input",
        )

    def clear(self) -> None:
        if not self.connected:
            raise RuntimeError("Mock presence is not connected")
        self.current_bpm = None
        self.clear_count += 1
        LOGGER.info("Mock presence cleared")

    def close(self) -> None:
        self.connected = False
        self.closed = True
        LOGGER.info("Mock Discord presence closed")
