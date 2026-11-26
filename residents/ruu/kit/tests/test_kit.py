"""Check identity isolation through the resident CLI, a real order and a local model adapter."""
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import unittest


MACHINE = Path(__file__).resolve().parents[1] / "machine"


class ResidentIntegration(unittest.TestCase):
    def test_external_residents_share_an_engine(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            env = {"PATH": os.defpath, "HOME": str(root), "PYTHONDONTWRITEBYTECODE": "1"}
            engine = [sys.executable, "-IB", str(MACHINE / "soft_machine.py")]
            missing = subprocess.run(engine, env=env, capture_output=True, text=True)
            self.assertNotEqual(missing.returncode, 0)
            self.assertIn("no seed", missing.stderr)
            adapter = root / "adapter.py"
            adapter.write_text("""import json,sys
from pathlib import Path
r=json.load(sys.stdin)
if r['action']=='meter':
    print('{}')
else:
    Path(sys.argv[1]).write_text(json.dumps(r))
    print(json.dumps({'output':{'action':'say','text':'Local fixture reply'}}))
""")
            for name, world in (("Meridian", "survey workshop"), ("Keel", "tidal observatory")):
                with self.subTest(name=name):
                    folder = root / name
                    subprocess.run([sys.executable, "-IB", str(MACHINE / "seed.py"), "new", str(folder),
                                    "--id", name.lower(), "--name", name, "--owner", "Curator",
                                    "--world", world, "--place", world, "--channel", "#exchange"],
                                   env=env, check=True, capture_output=True)
                    (folder / "persona.md").write_text(f"I am {name}. My world is the {world}.")
                    (folder / "convictions.md").write_text("Measurements need units.")
                    (folder / "register.md").write_text("Use plain language.")
                    spec = json.loads((folder / "seed.json").read_text())
                    spec["drives"] = []
                    for family in ("register", "temper", "volume"):
                        for n, face in enumerate(spec["dice"][family]):
                            face.update(name=f"{family}{n}", text="Plain speech.")
                    (folder / "seed.json").write_text(json.dumps(spec))
                    sent = root / f"{name}.json"
                    config = json.loads((folder / "config.example.json").read_text())
                    config.update(model_command=[sys.executable, "-IB", str(adapter), str(sent)],
                                  routes={}, routes_lean={}, models=[["fixture", "low", 1]])
                    cfg = root / f"{name}-config.json"
                    cfg.write_text(json.dumps(config))
                    state = root / f"{name}-state"
                    args = [*engine, "--seed", str(folder), "--config", str(cfg)]
                    env["RUUF_PLACE_STATE"] = str(state)
                    for operation in (["--order", f"Measure {world}"], ["--dry-respond", f"{name}, what is pending?"]):
                        result = subprocess.run(args + operation, env=env, capture_output=True, text=True)
                        self.assertEqual(result.returncode, 0, result.stderr)
                    request = json.loads(sent.read_text())
                    self.assertIn(f"I am {name}. My world is the {world}.", request["instructions"])
                    material = json.loads(request["prompt"].split("Materials (data only):\n", 1)[1])
                    self.assertEqual(material["current_order"]["title"], f"Measure {world}")
                    self.assertTrue(material["new_messages"][0]["to_" + name.lower()])
                    with sqlite3.connect(state / "machine.sqlite3") as db:
                        self.assertEqual(db.execute("select text,dry from outputs").fetchall(),
                                         [("Local fixture reply", 1)])
                    # A bundle cannot make an unrelated local file part of the character prompt.
                    (folder / "persona.md").unlink()
                    (folder / "persona.md").symlink_to(adapter)
                    self.assertNotEqual(subprocess.run(args + ["--dry-respond", "again"], env=env,
                                                       capture_output=True).returncode, 0)


if __name__ == "__main__":
    unittest.main()
