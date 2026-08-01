"""Real Discord Rich Presence adapter backed by pypresence."""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from heart_rate_presence.localization import Translator
from heart_rate_presence.models import HeartRateReading

LOGGER = logging.getLogger(__name__)
PresenceFactory = Callable[[str], Any]


def _default_presence_factory(client_id: str) -> Any:
    # Lazy import is intentional: Mock mode must run without this optional
    # external adapter being importable.
    from pypresence import Presence

    return Presence(client_id)


class DiscordRpcPresenceClient:
    """Translate heart-rate output operations to pypresence."""

    def __init__(
        self,
        client_id: str,
        *,
        presence_factory: PresenceFactory | None = None,
        translator: Translator | None = None,
    ) -> None:
        if not client_id.strip():
            raise ValueError("A Discord Client ID is required for Real Mode")
        self._client_id = client_id.strip()
        self._presence_factory = presence_factory or _default_presence_factory
        self._translator = translator or Translator("en")
        self._rpc: Any | None = None

    def start(self) -> None:
        self.connect()

    def connect(self) -> None:
        if self._rpc is not None:
            return
        rpc = self._presence_factory(self._client_id)
        try:
            rpc.connect()
        except Exception:
            try:
                rpc.close()
            except Exception:
                LOGGER.debug("Could not close failed RPC connection", exc_info=True)
            raise
        self._rpc = rpc
        LOGGER.info("Connected to local Discord Rich Presence IPC")

    def publish(self, reading: HeartRateReading) -> None:
        rpc = self._require_connection()
        source_key = (
            "presence.source_manual"
            if reading.source_id == "manual"
            else "presence.source_device"
        )
        source_name = reading.source_name or self._translator.text(source_key)
        try:
            rpc.update(
                details=self._translator.text(
                    "presence.heart_rate",
                    bpm=reading.bpm,
                ),
                state=self._translator.text(
                    "presence.source",
                    source=source_name,
                ),
            )
        except Exception:
            self._discard_failed_connection()
            raise
        LOGGER.info(
            "Discord presence updated with BPM=%d source_id=%s",
            reading.bpm,
            reading.source_id,
        )

    def update_heart_rate(self, bpm: int) -> None:
        """Compatibility method for v0.1 callers."""

        self.publish(
            HeartRateReading.now(
                bpm,
                source_id="manual",
                source_name=self._translator.text("presence.source_manual"),
            )
        )

    def clear(self) -> None:
        rpc = self._require_connection()
        try:
            rpc.clear()
        except Exception:
            self._discard_failed_connection()
            raise
        LOGGER.info("Discord presence cleared")

    def stop(self) -> None:
        self.close()

    def close(self) -> None:
        rpc, self._rpc = self._rpc, None
        if rpc is not None:
            rpc.close()
            LOGGER.info("Discord Rich Presence IPC closed")

    def _require_connection(self) -> Any:
        if self._rpc is None:
            raise RuntimeError("Discord presence is not connected")
        return self._rpc

    def _discard_failed_connection(self) -> None:
        rpc, self._rpc = self._rpc, None
        if rpc is not None:
            try:
                rpc.close()
            except Exception:
                LOGGER.debug("Could not close failed RPC connection", exc_info=True)
