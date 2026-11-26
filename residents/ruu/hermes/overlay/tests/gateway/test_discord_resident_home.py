"""Exercise the resident's channel boundary at the Hermes Discord ingress points."""

import json
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import discord
import pytest

from gateway.config import PlatformConfig
from plugins.platforms.discord.adapter import DiscordAdapter


GUILD, HOME, LOG_THREAD, OUTSIDE = 100, 101, 102, 103
AUTHOR = SimpleNamespace(id=11, bot=False)
BOT = SimpleNamespace(id=22, bot=True)


@pytest.fixture
def adapter(tmp_path, monkeypatch):
    instance = tmp_path / "instance.json"
    instance.write_text(json.dumps({"guild_id": str(GUILD), "lab_channel_id": str(HOME)}))
    monkeypatch.setenv("RUUF_PLACE_CONFIG", str(instance))
    monkeypatch.setenv("HERMES_HOME", str(tmp_path))
    value = DiscordAdapter(PlatformConfig(enabled=True, token="unused"))
    value._ready_event.set()
    value._client = SimpleNamespace(user=BOT)
    value._allowed_user_ids = {str(AUTHOR.id)}
    value._allowed_role_ids = set()
    value._colour_service = SimpleNamespace(handle_message=AsyncMock(return_value=False))
    value._handle_message = AsyncMock(return_value=True)
    return value


def message(channel_id, *, reply=False, dm=False):
    guild = None if dm else SimpleNamespace(id=GUILD)
    if dm:
        channel = MagicMock(spec=discord.DMChannel)
        channel.type = discord.ChannelType.private
    elif channel_id == LOG_THREAD:
        channel = MagicMock(spec=discord.Thread)
        channel.type = discord.ChannelType.public_thread
        channel.parent = None
        channel.parent_id = HOME  # Discord may only have the parent's ID cached.
    else:
        channel = SimpleNamespace(type=discord.ChannelType.text)
    channel.id, channel.guild = channel_id, guild
    return SimpleNamespace(
        id=1234, author=AUTHOR, guild=guild, channel=channel, mentions=[BOT],
        type=discord.MessageType.reply if reply else discord.MessageType.default,
        content="Any news?" if reply else f"<@{BOT.id}> any news?",
        reference=SimpleNamespace(resolved=SimpleNamespace(author=BOT)) if reply else None,
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(("channel_id", "reply", "dm", "owned"), [
    (HOME, True, False, True),         # Reply chip mentions the bot without a typed @.
    (HOME, False, False, True),        # Even an explicit mention belongs to the resident.
    (LOG_THREAD, False, False, True),
    (OUTSIDE, False, False, False),
    (OUTSIDE, False, True, False),
])
async def test_live_dispatch(adapter, channel_id, reply, dm, owned):
    event = message(channel_id, reply=reply, dm=dm)
    assert await adapter._dispatch_discord_message(event) is (not owned)
    if owned:
        adapter._colour_service.handle_message.assert_not_awaited()
        adapter._handle_message.assert_not_awaited()
    else:
        adapter._colour_service.handle_message.assert_awaited_once_with(event)
        adapter._handle_message.assert_awaited_once_with(event, role_authorized=False)


@pytest.mark.asyncio
@pytest.mark.parametrize("channel_id", [LOG_THREAD, OUTSIDE])
async def test_recovery_and_slash_share_the_boundary(adapter, channel_id):
    event = message(channel_id)
    allowed = channel_id == OUTSIDE
    assert await adapter._dispatch_recovered_message(event) is allowed
    if allowed:
        adapter._handle_message.assert_awaited_once_with(event, role_authorized=False, recovered=True)
    else:
        adapter._handle_message.assert_not_awaited()
    interaction = SimpleNamespace(
        user=AUTHOR, guild=event.guild, guild_id=GUILD, channel=event.channel, channel_id=channel_id,
        response=SimpleNamespace(defer=AsyncMock()), delete_original_response=AsyncMock(),
    )
    adapter._reject_slash = AsyncMock()
    assert await adapter._check_slash_authorization(interaction, "/status") is allowed
    adapter._reject_slash.assert_not_awaited()
    if not allowed:
        interaction.response.defer.assert_awaited_once_with(ephemeral=True)
        interaction.delete_original_response.assert_awaited_once_with()
