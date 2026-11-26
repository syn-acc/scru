import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from resident_home import ResidentHome


class TestResidentHome(unittest.TestCase):
    def test_home_follows_the_instance_config(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "instance.json"
            for channel in (200, 300):
                path.write_text(json.dumps({"guild_id": "100", "lab_channel_id": channel}))
                home = ResidentHome.from_instance(path)
                self.assertTrue(home.owns(channel, None, 100))
                self.assertTrue(home.owns(999, channel, 100))
                self.assertFalse(home.owns(200 if channel == 300 else 300, None, 100))
                self.assertFalse(home.owns(999, channel, 101))
                self.assertFalse(home.owns(channel, None, None))

    def test_configured_home_must_be_resolvable(self):
        self.assertFalse(ResidentHome.from_instance(None).owns(200, None, 100))
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "missing.json"
            with self.assertRaises(ValueError):
                ResidentHome.from_instance(path)
            path.write_text('{"guild_id": "100", "lab_channel_id": "not a Discord ID"}')
            with self.assertRaises(ValueError):
                ResidentHome.from_instance(path)
