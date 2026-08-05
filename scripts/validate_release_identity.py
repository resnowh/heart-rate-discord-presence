"""Fail a formal build when the official Discord Application ID is absent."""

from __future__ import annotations

import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT / "src"))

from heart_rate_presence.build_identity import official_discord_client_id  # noqa: E402


def main() -> int:
    client_id = official_discord_client_id()
    if not client_id:
        print(
            "Release build blocked: set OFFICIAL_DISCORD_CLIENT_ID in "
            "src/heart_rate_presence/build_identity.py."
        )
        return 1
    print("Release identity validated.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
