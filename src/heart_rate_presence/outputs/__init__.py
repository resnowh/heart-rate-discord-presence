"""Heart-rate output adapters."""

from heart_rate_presence.outputs.base import HeartRateOutput
from heart_rate_presence.outputs.serialized import SerializedHeartRateOutput

__all__ = ["HeartRateOutput", "SerializedHeartRateOutput"]
