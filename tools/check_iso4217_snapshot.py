#!/usr/bin/env python3
"""
tools/check_iso4217_snapshot.py

Well-formedness check for tools/iso4217_snapshot.json. Advisory in
v1.0.0. Verifies the file parses, has no duplicate codes, all codes
match ^[A-Z]{3}$, and meta counts agree with the actual arrays. Also
checks, offline, the pins of the sibling tools/iso4217_snapshot.meta.json:
source_commit (40 lowercase hex), source_sha256 and snapshot_sha256 (64
lowercase hex each) at its top level; the release gate's --check --at-tag
compares the first two with the upstream, and tools/gen_registry_release.py
compares snapshot_sha256 with the snapshot's bytes.

The source-vs-snapshot check is tools/gen_iso4217_snapshot.py:
    tools/gen_iso4217_snapshot.py --check --at-tag        # release gate
    tools/gen_iso4217_snapshot.py --check --source PATH   # a local file

Exit codes:
    0  Well-formed.
    1  Malformed.
    2  File missing.
"""
from __future__ import annotations

import json
import re
import sys
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent.parent
if not (PROJECT_ROOT / "iso3166.json").is_file():
    print(
        f"error: {PROJECT_ROOT / 'iso3166.json'} not found; "
        "this tool must run from a repository checkout.",
        file=sys.stderr,
    )
    sys.exit(2)


SNAPSHOT = PROJECT_ROOT / "tools/iso4217_snapshot.json"
META = PROJECT_ROOT / "tools/iso4217_snapshot.meta.json"
CODE_RE = re.compile(r"^[A-Z]{3}$")
COMMIT_RE = re.compile(r"^[0-9a-f]{40}$")
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def meta_pin_problems(path: Path = META) -> list[str]:
    """source_commit, source_sha256 and snapshot_sha256 at the meta file's top level."""
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        return [f"{path.name}: cannot read: {exc}"]
    if not isinstance(doc, dict):
        return [f"{path.name}: not a JSON object"]
    out = []
    for key, pattern, what in (("source_commit", COMMIT_RE, "40 lowercase hex"),
                               ("source_sha256", SHA256_RE, "64 lowercase hex"),
                               ("snapshot_sha256", SHA256_RE, "64 lowercase hex")):
        value = doc.get(key)
        if value is None:
            out.append(f"{path.name}: {key} is missing at the top level")
        elif not isinstance(value, str) or not pattern.match(value):
            out.append(f"{path.name}: {key} {value!r} is not {what}")
    return out


def main() -> int:
    if not SNAPSHOT.exists():
        print(f"error: {SNAPSHOT} missing", file=sys.stderr)
        return 2

    try:
        data = json.loads(SNAPSHOT.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        print(f"error: {SNAPSHOT}: invalid JSON: {exc}", file=sys.stderr)
        return 1

    active = data.get("active", [])
    withdrawn = data.get("withdrawn", [])
    meta = data.get("meta", {})

    problems: list[str] = []
    if meta.get("count_active") != len(active):
        problems.append(
            f"meta.count_active is {meta.get('count_active')}, "
            f"len(active) is {len(active)}"
        )
    if meta.get("count_withdrawn") != len(withdrawn):
        problems.append(
            f"meta.count_withdrawn is {meta.get('count_withdrawn')}, "
            f"len(withdrawn) is {len(withdrawn)}"
        )
    for code in active + withdrawn:
        if not CODE_RE.match(code):
            problems.append(f"bad currency code: {code!r}")
    if len(set(active)) != len(active):
        problems.append("duplicate entries in active")
    if len(set(withdrawn)) != len(withdrawn):
        problems.append("duplicate entries in withdrawn")
    problems += meta_pin_problems()

    if problems:
        for p in problems:
            print(f"FAIL: {p}", file=sys.stderr)
        return 1

    print(f"OK: {len(active)} active, {len(withdrawn)} withdrawn, all well-formed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
