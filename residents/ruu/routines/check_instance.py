"""Verify this resident's checked-in units and settings with an external RUUF installation."""

import argparse
import json
from pathlib import Path
import re
import subprocess
import sys


INSTANCE = Path(__file__).resolve().parents[1]
SERVICES = {
    "soft-machine": "ruu-soft-machine.service", "idle-poster": "discord-idle.service",
    "frontier-scan": "ruu-frontier-scan.service", "hands": "ruu-hands@.service",
    "score": "ruu-score@.service", "legs": "ruu-legs@.service", "child-reap": "ruu-child-reap.service",
    "gateway": "bot-syn-gl.service",
}
PLACE_USERS = {
    "soft-machine": ("ruu-lab/soft_machine.py",),
    "idle-poster": ("plugins/discord/voice/idle/run.py", "plugins/discord/voice/idle/generate.py"),
    "frontier-scan": ("ruu-lab/frontier_scan.py",),
}


def check(framework, host):
    launcher = framework.resolve(strict=True) / "launcher" / "ruufd.py"
    manifest = INSTANCE / "ruuf.toml"

    def run(*args):
        done = subprocess.run([sys.executable, str(launcher), "--manifest", str(manifest), *args],
                              capture_output=True, text=True, timeout=30)
        if done.returncode:
            raise ValueError(done.stdout.strip() or done.stderr.strip())
        return done.stdout

    try:
        import tomllib
    except ModuleNotFoundError:
        import tomli as tomllib
    with manifest.open("rb") as handle:
        config = tomllib.load(handle)
    run("check", *(["--host"] if host else []))
    status = json.loads(run("status", "--json"))
    parts = {part["part"]: part for part in status["parts"]}
    if config["agent"]["id"] != "ruu" or set(parts) != set(SERVICES):
        raise ValueError("Ruu's identity or service inventory differs from its deployment")
    places = json.loads(run("where", "--json"))
    if Path(places["origin"]).is_relative_to(INSTANCE):
        raise ValueError("the operator's origin must remain outside the resident source tree")
    for name, part in config["parts"].items():
        if "origin" in [*part.get("reads", []), *part.get("writes", [])]:
            raise ValueError(f"{name}: the operator's origin is private to the launcher")
    units = INSTANCE / "deploy" / "units"
    for name, service in SERVICES.items():
        part = parts[name]
        if not part["run_by"] or not (units / part["run_by"]).is_file():
            raise ValueError(f"{name}: missing owning unit")
        lines = (units / service).read_text(encoding="utf-8").splitlines()
        for setting in ("ExecStart=" + " ".join(part["run"]), "User=" + part["user"]):
            if setting not in lines:
                raise ValueError(f"{name}: manifest and {service} disagree on {setting.split('=', 1)[0]}")
    for name, files in PLACE_USERS.items():
        code = "\n".join((INSTANCE / filename).read_text(encoding="utf-8") for filename in files)
        asked = {n.lower() for n in re.findall(r'RUUF_PLACE_([A-Z_]+)"', code)}
        asked.update(re.findall(r'\bplace\("([a-z_]+)"', code))
        part = config["parts"][name]
        missing = asked.difference(part.get("reads", []), part.get("writes", []))
        if not asked or missing:
            raise ValueError(f"{name}: verify place declarations, missing {sorted(missing)}")
    gateway = (units / SERVICES["gateway"]).read_text(encoding="utf-8").splitlines()
    config_path = places["config"]
    if ("config" not in config["parts"]["gateway"]["reads"]
            or f"Environment=RUUF_PLACE_CONFIG={config_path}" not in gateway):
        raise ValueError("Hermes must receive the same resident config from its unit and launcher")
    print(f"Verified Ruu's {len(parts)} parts, service commands, Unix users and declared places.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--framework", required=True, type=Path, help="path to the installed RUUF checkout")
    parser.add_argument("--host", action="store_true", help="also inspect the installed host paths and Unix accounts")
    args = parser.parse_args()
    try:
        check(args.framework, args.host)
    except (OSError, ValueError, subprocess.TimeoutExpired) as exc:
        parser.exit(1, f"instance check: {exc}\n")
