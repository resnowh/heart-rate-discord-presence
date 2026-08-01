"""Discord Rich Presence output adapters."""

from heart_rate_presence.presence.base import DiscordPresenceClient
from heart_rate_presence.presence.discord_rpc import DiscordRpcPresenceClient
from heart_rate_presence.presence.mock import MockDiscordPresenceClient

__all__ = [
    "DiscordPresenceClient",
    "DiscordRpcPresenceClient",
    "MockDiscordPresenceClient",
]
