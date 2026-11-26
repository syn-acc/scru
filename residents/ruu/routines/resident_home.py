"""Discord ownership for a RUUF instance, shared with its Hermes adapter."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass(frozen=True)
class ResidentHome:
    guild_id: Optional[str] = None
    channel_id: Optional[str] = None

    @classmethod
    def from_instance(cls, config_path):
        if config_path is None:
            return cls()
        try:
            config = json.loads(Path(config_path).read_bytes())
            guild, home = str(config["guild_id"]), str(config["lab_channel_id"])
            if not all(v.isascii() and v.isdecimal() and 0 < int(v) < 2**64 for v in (guild, home)):
                raise ValueError("invalid Discord ID")
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise ValueError(f"Cannot determine the resident Discord home from {config_path}") from exc
        return cls(guild, home)

    def owns(self, channel_id, parent_id, guild_id):
        return self.guild_id == str(guild_id) and self.channel_id in (str(channel_id), str(parent_id))
