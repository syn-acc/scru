"""Exercise historical orders, a real turn's prompt and the IDs recorded for its reply."""
import importlib.util
import json
import sys
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import Mock, patch


LAB = Path(__file__).resolve().parents[2] / "ruu-lab"


class OrderContextTest(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.object(sys, "path", [str(LAB), *sys.path]))
        spec = importlib.util.spec_from_file_location("order_resident", LAB / "soft_machine.py")
        self.resident = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.resident)
        tmp = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.enterContext(patch.object(self.resident, "STATE", tmp))
        self.db = self.enterContext(closing(self.resident.open_db()))
        self.cfg = json.loads((LAB / "config.json").read_text())
        self.cfg.update(lab_channel_id="home", bot_id="bot", owner_id="owner")

    def add(self, n, title, source="ruu", brief="", parent=None, docs=(), status="done"):
        plan = {"why": f"Question {n}", "steps": [{"goal": "Compare", "check": "Measure"}], "offset": 0}
        self.db.execute("insert into orders(id,ts,source,title,brief,docs,status,step,closed_ts,plan,parent_order_id) "
                        "values(?,?,?,?,?,?,?,1,?,?,?)", (n, n * 10, source, title, brief, json.dumps(docs),
                        status, (n + 1) * 10 - 0.1 if status == "done" else None, json.dumps(plan), parent))

    def test_conversation_benchmark_uses_this_split_and_first_best(self):
        target = self.resident.STATE / "bench.json"
        target.write_text(json.dumps({"version": "local", "labels": [2, 0, 1],
                                      "reference": {"linear_softmax": .5}}))
        self.enterContext(patch.object(self.resident, "OPENRSI_TARGETS", target))
        self.db.executemany("insert into jobs(id,ts,score,score_note) values(?,?,?,?)",
                            [(1, 10, .99, "older"), (2, 20, .75, "local"), (3, 30, .75, "local")])
        message = [{"who": "member", "text": "Where did you get those from?"}]
        context = [{"who": "ruu", "text": "I need the dataset and split."}, *message]
        self.assertTrue(self.resident.discussing_bench(message, context, work=False))
        self.assertFalse(self.resident.discussing_bench(message, [], work=False))
        facts = self.resident.benchmark_evidence(self.db)
        self.assertEqual(facts["first_personal_best"], {"run": 2, "held_out_accuracy": .75,
                                                       "at_utc": "1970-01-01 00:00:20"})
        self.assertEqual(facts["latest"]["run"], 3)
        self.assertEqual(facts["task_card"], "data/openrsi/TASK.md")
        self.assertNotIn("labels", facts)

    def test_legacy_lineage_and_bounded_receipts(self):
        self.add(80, "Drive", "drive", "Obsolete motive")
        self.add(92, "Drive", "drive", "Find the smallest improvement")
        for n in range(93, 106):
            previous = "Drive" if n == 93 else f"Trial {n-1}"
            self.add(n, f"Trial {n}", brief=f"Set by Ruu after finishing: {previous}")
        self.db.execute("insert into jobs(id,order_id,files,ok,exit,timed_out,stdout) "
                        "values(101,97,?,1,1,0,'internal stdout')",
                        (json.dumps(["work/probe.py", "/etc/example", "../private", "dir/.private"]),))
        data = self.resident.order_evidence(self.db, 97)
        self.assertEqual([p["id"] for p in data["continued_from"]], [96, 95, 94, 93, 92])
        self.assertEqual(data["continued_from"][-1]["standing_brief"], "Find the smallest improvement")
        self.assertEqual(data["last_attempt"], {"run": 101, "exit": 1, "timed_out": False,
                                               "succeeded": False, "submitted_files": ["work/probe.py"]})
        long = self.resident.order_evidence(self.db, 105)
        self.assertEqual(len(long["continued_from"]), 5)
        self.assertEqual(long["continued_from"][-1]["id"], 92)
        self.assertEqual(long["intervening_orders_omitted"], 8)
        self.add(106, "Protected title", docs=["private-doc"])
        self.add(107, "Public follow-up", parent=106, brief="Set by Ruu after finishing: Protected title")
        self.assertIsNone(self.resident.order_evidence(self.db, 106))
        self.assertNotIn("Protected", json.dumps(self.resident.order_evidence(self.db, 107)))

    def test_build_and_reply_to_finished_work_after_switch(self):
        self.add(1, "First plan", "drive", "Try a simpler method")
        self.add(2, "Current plan", "ruu", parent=1, status="open")
        resident, db = self.resident, self.db
        resident.record(db, "work", "say", resident.ATTENDING, "a", "low", "First result",
                        "previous-post", False, 0, {}, order_id=1)
        self.enterContext(patch.object(resident, "Typing"))
        self.enterContext(patch.object(resident, "log"))
        self.enterContext(patch.object(resident, "emoji_palette", return_value={}))
        self.enterContext(patch.object(resident, "instructions", return_value="fixture"))
        self.enterContext(patch.object(resident, "transcript", return_value=[]))
        api = Mock()
        api.call.return_value = {"id": "delivered-reply"}
        turn = self.enterContext(patch.object(resident, "turn", return_value=({"action": "skip"}, 0, {}, 0)))
        material = lambda: json.loads(turn.call_args.args[3].split("Materials (data only):\n", 1)[1])
        resident.own_turn(api, db, self.cfg, form="work", dry=True)
        self.assertEqual(material()["order"]["continued_from"][0]["standing_brief"], "Try a simpler method")

        batch = [{"kind": "message", "id": "question", "to_ruu": True, "who": "A", "author_id": "member",
                  "weight": 0.2, "text": "Why did you do that?", "reply_to": "previous-post"}]
        reading = {"personal": False, "work": False, "about": "", "why": "", "who": "A", "forget": False}
        self.enterContext(patch.object(resident, "read_person", return_value=reading))
        turn.return_value = ({"action": "reply", "text": "I tried the simpler method."}, 0, {}, 0)
        resident.respond_turn(api, db, self.cfg, batch)
        self.assertEqual((material()["current_order"]["id"], material()["replied_to_order"]["id"]), (2, 1))
        self.assertEqual(db.execute("select reply_to,order_id from outputs where message_id='delivered-reply'").fetchone(),
                         ("question", 1))
        reading.update(personal=True, work=False, about="their_life", why="A personal exchange")
        resident.respond_turn(api, db, self.cfg, batch, dry=True)
        self.assertFalse({"current_order", "replied_to_order", "last_posted_work"} & material().keys())


if __name__ == "__main__":
    unittest.main()
