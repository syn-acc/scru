"""The operator stages each project's public sources under its own revision."""

import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import framework_change as sources


class StagedSources(unittest.TestCase):
    def test_stage_resident_and_framework_sources_from_the_correct_origin(self):
        expected = {
            "ruuf": {"README.md", "launcher/README.md", "launcher/ruufd.py"},
            "scru": {"residents/ruu/ruu-lab/library_src/atlas.md",
                     "residents/ruu/ruu-lab/library_src/openrsi-brief.md",
                     "residents/ruu/plugins/discord/voice/idle/variation.py"},
            "rcc": {"README.md", "PROVIDERS.md", "rcc"},
        }
        with tempfile.TemporaryDirectory() as tmp:
            checkout = Path(tmp).resolve() / "checkout"
            workspace = checkout.parent / "workspace"
            checkout.mkdir()
            workspace.mkdir()
            def git(*args):
                return subprocess.run(["git", "-C", str(checkout), *args], capture_output=True, check=True)
            git("init", "-q")
            for name in set.union(*expected.values()):
                path = checkout / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(name + "\n", encoding="utf-8")
            git("add", ".")
            git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", "commit", "-qm", "Fixture")
            git("update-ref", "refs/remotes/origin/main", "HEAD")
            git("remote", "add", "origin", "https://github.com/syn-acc/rcc.git")
            self.assertEqual(sources.checkout_root("scru", checkout / "residents" / "ruu"), checkout)
            with self.assertRaises(ValueError):
                sources.public_sources("ruuf", checkout)
            fd = os.open(workspace, sources.DIR)
            try:
                for repo, names in expected.items():
                    git("remote", "set-url", "origin", f"https://github.com/syn-acc/{repo}.git")
                    sha, files = sources.public_sources(repo, checkout)
                    self.assertEqual(set(files), names)
                    sources.stage(fd, repo, sha, files)
                    source = workspace / "data" / "framework" / repo
                    self.assertEqual((source / "CURRENT").read_text().strip(), sha)
                    for name in names:
                        self.assertEqual((source / sha / name).read_text(), name + "\n")
            finally:
                os.close(fd)
