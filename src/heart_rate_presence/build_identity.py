"""Build-time public Discord application identity."""

from __future__ import annotations

# Public Discord Application IDs are not secrets. This is the official
# Heart Rate Monitor application identity used by release builds.
OFFICIAL_DISCORD_CLIENT_ID = "1532957410380087346"


def official_discord_client_id() -> str:
    """Return a validated numeric official ID, or empty for source checkouts."""

    value = OFFICIAL_DISCORD_CLIENT_ID.strip()
    return value if value.isdigit() else ""
