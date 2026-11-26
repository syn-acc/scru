"""Home-channel recognition using isolated records and synthetic Discord messages."""
import importlib.util
import json
import tempfile
import time
import unittest
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import Mock, patch

source = Path(__file__).resolve().parents[2] / "ruu-lab" / "soft_machine.py"
spec = importlib.util.spec_from_file_location("people_resident", source)
resident = importlib.util.module_from_spec(spec)
spec.loader.exec_module(resident)


class PeopleContext(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        with patch.object(resident, "STATE", Path(folder.name)):
            self.db = resident.open_db()
        self.addCleanup(self.db.close)
        self.cfg = {"owner_id": "owner", "bot_id": "bot", "lab_channel_id": "home", "read_person": False}
        self.next = int((time.time() - 600) * 1000 - 1420070400000) << 22
        self.messages = {}

    def say(self, author, name, text):
        self.next += 1 << 22
        mid = str(self.next)
        msg = {"id": mid, "channel_id": "home", "type": 0, "author": {"id": author, "global_name": name}, "content": text}
        self.messages[mid] = msg
        return resident.ingest(self.db, self.cfg, msg)

    def quiet_material(self, current, api):
        with ExitStack() as stack:
            for fn, result in (("transcript", [{"who": "else", "text": "third-party claim"}]), ("roll", resident.ATTENDING),
                               ("roll_text", ""), ("emoji_palette", {}), ("model_for", ("test", "low")), ("machine_block", {}), ("instructions", "")):
                stack.enter_context(patch.object(resident, fn, return_value=result))
            turn = stack.enter_context(patch.object(resident, "turn", side_effect=RuntimeError("captured prompt")))
            with self.assertRaisesRegex(RuntimeError, "captured prompt"):
                resident.respond_turn(api, self.db, self.cfg, [current], dry=True)
            return json.loads(turn.call_args.args[3].split("Materials (data only):\n", 1)[1])

    def test_recognition_reply_identity_and_forgetting(self):
        first = self.say("alpha", "Same", "I made a lunar clock.")
        other = self.say("beta", "Same", "Private words from someone else.")
        resident.record(self.db, "respond", "reply", resident.ATTENDING, "test", "low", "The clock has twelve gears.",
                        "posted", False, 0, {}, reply_to=first["id"])
        question = self.say("alpha", "Renamed", "Remember me? We discussed the clock.")
        ctx = self.quiet_material(question, Mock())
        self.assertNotIn("machine", ctx)
        self.assertTrue(ctx["people"]["spoke_here_before"])
        self.assertEqual(ctx["people"]["prior_exchanges"], [{"they_said_here": first["text"], "ruu_replied": "The clock has twelve gears."}])
        self.assertEqual(resident.people_memory(self.db, [question, other], None), {})
        old = self.say("alpha", "Renamed", "What have you published? Another member confided a private detail.")
        resident.record(self.db, "respond", "reply", resident.ATTENDING, "test", "low", "A reply with another private detail.",
                        "posted2", False, 0, {}, reply_to=old["id"])
        broad = self.say("alpha", "Renamed", "What do you know of me?")
        ctx = self.quiet_material(broad, Mock())
        self.assertEqual(ctx["people"]["prior_exchanges"], [{"they_asked_here_about": "Ruu’s published work", "ruu_answered": True}])
        self.assertNotIn("private detail", json.dumps(ctx))
        self.assertEqual(ctx["channel"], [])
        newcomer = self.say("new", "Renamed", "What do you know of me?")
        self.assertFalse(self.quiet_material(newcomer, Mock())["people"]["spoke_here_before"])
        resident.people_memory(self.db, [self.say("alpha", "Renamed", "Forget me.")], None)
        self.assertFalse(resident.people_memory(self.db, [question], None)["spoke_here_before"])

    def test_roster_uses_only_verified_home_names_and_the_reader_attributes_by_id(self):
        first = self.say("alpha", "Same", "hello")
        second = self.say("beta", "Same", "I build radios")
        result = {"personal": True, "who":"s1", "ask_by":"s1", "remember":"builds radios", "remember_from":"I build radios"}
        with patch.object(resident, "turn", return_value=(result, None, {}, 0)), patch.object(resident, "log"):
            tagged = resident.read_person({"read_person": True}, self.db, [first, second], [], dry=True)
            self.assertEqual((tagged["author"], tagged["ask_author"], tagged["remember"]), ("beta", "beta", "builds radios"))
            result.update(who="s0", remember_from="I build radios")
            self.assertEqual(resident.read_person({}, self.db, [first, second], [], dry=True)["remember"], "")
        for i in range(5):
            self.say(str(i), "Maker" + str(i), "hello")
        self.db.execute("update members set display_name=null where author_id='beta'")
        latest = self.say("alpha", "Same", "Who do you know in SCRU? Any high level thoughts?")
        api = Mock()
        api.call.return_value = self.messages[second["id"]]
        ctx = self.quiet_material(latest, api)
        self.assertEqual(len(ctx["home_speakers"]["observed_display_names"]), 7)
        self.assertEqual(ctx["channel"], [])
        self.assertNotIn("people", ctx)
        self.assertNotIn("I build radios", json.dumps(ctx["home_speakers"]))
        api.call.assert_called_once_with("GET", "/channels/home/messages/" + second["id"])
        api.call.return_value = self.messages[first["id"]]
        partial = resident.home_roster(api, self.db, self.cfg, dry=True)
        self.assertTrue(partial["partial"])
        self.assertEqual(len(partial["observed_display_names"]), 6)
