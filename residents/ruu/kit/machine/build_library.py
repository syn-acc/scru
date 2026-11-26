#!/usr/bin/env python3
"""Collect an agent's library: redacted, bounded copies of the documents it may read.

    build_library.py --seed DIR [--source-root PATH] [--workspace-data PATH]

The soft machine never reads source paths itself; it only ever sees what this script wrote into
DIR/library/. What goes in is listed in DIR/library.json:

    {"authored": {"key": ["Title", "project"]},            papers in DIR/library_src/key.md
     "sources":  {"key": ["Title", "project", "/path"]},   documents copied from elsewhere on the host
     "public":   ["key", ...]}                             what it may repeat, and what its hands may read

External source files must be inside an explicitly selected source root. Use only material
the resident may read. Redaction is a last check, not a confidentiality boundary.
"""
import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import seed as seeds  # noqa: E402

CHUNK, MAX_CHUNKS = 8000, 2


def redact(text):
    lines = []
    for line in text.splitlines():
        if re.search(r"token|password|passwd|secret|api[_-]?key|credential|bearer", line, re.I):
            lines.append("[line withheld]")
        else:
            lines.append(line)
    text = "\n".join(lines)
    text = re.sub(r"\b\d{1,3}(?:\.\d{1,3}){3}\b", "[address]", text)
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.]+", "[email]", text)
    text = re.sub(r"\b[A-Za-z0-9_\-]{32,}\b", "[redacted]", text)
    text = re.sub(r"(https?://[^\s)?]+)\?[^\s)]*", r"\1", text)
    text = re.sub(r"(?<![\w.:/])/(?:data|srv|opt|etc|root|usr|var|home|run)/[^\s`'\")]*", "[path]", text)
    return text


def build(folder, workspace_data=None, source_root=None):
    folder = Path(folder)
    spec = json.loads(seeds.member(folder, "library.json").read_text(encoding="utf-8"))
    public, out = set(spec.get("public") or []), seeds.member(folder, "library")
    authored, sources = spec.get("authored") or {}, spec.get("sources") or {}
    if any(not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,40}", key) for key in (*authored, *sources)):
        raise ValueError("invalid library key")
    if set(authored) & set(sources):
        raise ValueError("duplicate library key")
    materials = [(key, title, project, seeds.member(folder, f"library_src/{key}.md"))
                 for key, (title, project) in authored.items()]
    materials.extend((key, title, project, seeds.member(source_root or folder, path))
                     for key, (title, project, path) in sources.items())
    out.mkdir(exist_ok=True)
    for old in out.glob("*.md"):
        old.unlink()
    manifest = {}

    def add(key, title, project, text):
        text = redact(text).strip()
        parts = [text[i:i + CHUNK] for i in range(0, len(text), CHUNK)][:MAX_CHUNKS] or [""]
        for n, part in enumerate(parts, 1):
            k = key if len(parts) == 1 else f"{key}.{n}"
            seeds.member(out, f"{k}.md").write_text(part, encoding="utf-8")
            manifest[k] = {"title": title + (f" (part {n} of {len(parts)})" if len(parts) > 1 else ""),
                           "project": project, "chars": len(part), "truncated": len(text) > CHUNK * MAX_CHUNKS,
                           "public": key in public}

    for key, title, project, path in materials:
        add(key, title, project, path.read_text(encoding="utf-8"))
    seeds.member(out, "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    for k, v in manifest.items():
        print(f"{k:32} {v['chars']:6} {'public  ' if v['public'] else 'INTERNAL'} {v['title']}")
    # Seed the hands workspace with the public documents only, read-only.
    if workspace_data is not None:
        data = Path(workspace_data)
        data.mkdir(exist_ok=True)
        for old in data.glob("*.md"):
            old.unlink()
        for k, v in manifest.items():
            if v["public"]:
                seeds.member(data, f"{k}.md").write_text((out / f"{k}.md").read_text(encoding="utf-8"), encoding="utf-8")
                (data / f"{k}.md").chmod(0o644)
        data.chmod(0o755)
        print("seeded", sorted(p.name for p in data.glob("*.md")))
    return manifest


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", required=True, type=Path)
    parser.add_argument("--source-root", type=Path)
    parser.add_argument("--workspace-data", type=Path)
    options = parser.parse_args()
    build(options.seed, options.workspace_data, options.source_root)
