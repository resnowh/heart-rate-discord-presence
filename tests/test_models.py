from datetime import UTC, datetime

import pytest

from heart_rate_presence.models import HeartRateReading


def test_heart_rate_reading_holds_source_and_timestamp():
    timestamp = datetime(2026, 8, 1, tzinfo=UTC)

    reading = HeartRateReading(
        bpm=78,
        source_id="manual",
        timestamp=timestamp,
    )

    assert reading.bpm == 78
    assert reading.source_id == "manual"
    assert reading.timestamp == timestamp
    assert reading.rr_intervals == ()
    assert reading.battery_percent is None


def test_heart_rate_reading_rejects_naive_timestamp():
    with pytest.raises(ValueError, match="timezone-aware"):
        HeartRateReading(
            bpm=78,
            source_id="manual",
            timestamp=datetime(2026, 8, 1),
        )


def test_heart_rate_reading_validates_battery_percentage():
    with pytest.raises(ValueError, match="battery_percent"):
        HeartRateReading(
            bpm=78,
            source_id="device",
            timestamp=datetime.now(UTC),
            battery_percent=101,
        )
