import pytest

from heart_rate_presence.localization import Translator
from heart_rate_presence.models import HeartRateReading
from heart_rate_presence.presence.discord_rpc import DiscordRpcPresenceClient


class FakeRpc:
    def __init__(self):
        self.connected = False
        self.updates = []
        self.cleared = False
        self.closed = False

    def connect(self):
        self.connected = True

    def update(self, **payload):
        self.updates.append(payload)

    def clear(self):
        self.cleared = True

    def close(self):
        self.closed = True


def test_discord_rpc_translates_presence_payload():
    rpc = FakeRpc()
    client = DiscordRpcPresenceClient(
        "123",
        presence_factory=lambda _client_id: rpc,
    )

    client.start()
    client.publish(HeartRateReading.now(78, source_id="manual"))
    client.clear()
    client.stop()

    assert rpc.connected is True
    assert rpc.updates == [
        {
            "details": "❤️ 78 BPM",
            "state": "Source: Manual input",
        }
    ]
    assert rpc.cleared is True
    assert rpc.closed is True


def test_discord_rpc_uses_independent_output_language():
    rpc = FakeRpc()
    client = DiscordRpcPresenceClient(
        "123",
        presence_factory=lambda _client_id: rpc,
        translator=Translator("ja"),
    )

    client.start()
    client.publish(HeartRateReading.now(78, source_id="manual"))

    assert rpc.updates[0]["state"] == "入力元：手動入力"


def test_discord_rpc_requires_client_id():
    with pytest.raises(ValueError, match="Client ID"):
        DiscordRpcPresenceClient("  ")


def test_discord_rpc_requires_connection_before_update():
    client = DiscordRpcPresenceClient(
        "123",
        presence_factory=lambda _client_id: FakeRpc(),
    )

    with pytest.raises(RuntimeError, match="not connected"):
        client.update_heart_rate(78)


def test_failed_connect_closes_partial_rpc():
    class FailedRpc(FakeRpc):
        def connect(self):
            raise FileNotFoundError("Discord IPC missing")

    rpc = FailedRpc()
    client = DiscordRpcPresenceClient(
        "123",
        presence_factory=lambda _client_id: rpc,
    )

    with pytest.raises(FileNotFoundError, match="IPC missing"):
        client.connect()

    assert rpc.closed is True


def test_failed_update_discards_connection_for_retry():
    class UpdateFailure(FakeRpc):
        def update(self, **payload):
            raise BrokenPipeError("simulated disconnect")

    first_rpc = UpdateFailure()
    second_rpc = FakeRpc()
    clients = iter([first_rpc, second_rpc])
    client = DiscordRpcPresenceClient(
        "123",
        presence_factory=lambda _client_id: next(clients),
    )
    client.connect()

    with pytest.raises(BrokenPipeError, match="disconnect"):
        client.update_heart_rate(78)

    assert first_rpc.closed is True
    client.connect()
    client.update_heart_rate(90)
    assert second_rpc.updates[0]["details"] == "❤️ 90 BPM"
