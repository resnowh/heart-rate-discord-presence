"""OSC ingress and relay infrastructure."""

from typing import TYPE_CHECKING, Any

from heart_rate_presence.osc.receiver import (
    DatagramHandler,
    OscDatagramReceiver,
)
from heart_rate_presence.osc.relay import OscPacketRelay, UdpDatagramSender

if TYPE_CHECKING:
    from heart_rate_presence.osc.runtime import OscCompatibilityRuntime

__all__ = [
    "DatagramHandler",
    "OscCompatibilityRuntime",
    "OscDatagramReceiver",
    "OscPacketRelay",
    "UdpDatagramSender",
]


def __getattr__(name: str) -> Any:
    """Lazily export the runtime without creating a Provider/OSC import cycle."""

    if name == "OscCompatibilityRuntime":
        from heart_rate_presence.osc.runtime import OscCompatibilityRuntime

        return OscCompatibilityRuntime
    raise AttributeError(name)
