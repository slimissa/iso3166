"""README section 9, "The vendored ISO 4217 snapshot": its claims follow the tree.

Every path it names exists; every command in its code block names a tool
that exists and flags that tool defines; the re-vendor command is the no-op
one (the vendored tag on its vendoring date); and the counts and version it
states are the snapshot's own.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
HEADING = "### The vendored ISO 4217 snapshot"


def section() -> str:
    start = README.index(HEADING)
    return README[start:README.index("\n## ", start)]


def commands() -> list[str]:
    block = re.search(r"```bash\n(.*?)```", section(), re.S).group(1)
    return [l.strip() for l in block.splitlines() if l.strip()]


def test_it_closes_section_9():
    s9 = README.index("## 9. Countries and aggregated tables")
    s10 = README.index("## 10. Worked example")
    assert s9 < README.index(HEADING) < s10
    assert README.count(HEADING) == 1


def test_every_path_exists():
    text = section()
    paths = set(re.findall(r"`((?:tools|tests|docs|scripts|\.github)/[^`\s]+)`", text))
    paths |= set(re.findall(r"\]\(\./([^)#]+)\)", text))
    assert "tools/iso4217_snapshot.meta.json" in paths
    missing = sorted(p for p in paths if not (ROOT / p).exists())
    assert not missing, missing
    for tool in re.findall(r"`([a-z0-9_]+\.py)\b", text):
        assert (ROOT / "tools" / tool).exists() or (ROOT / "tests" / tool).exists(), tool


def test_every_command_names_a_real_tool_and_its_flags():
    cmds = commands()
    assert len(cmds) == 6
    for cmd in cmds:
        argv = cmd.split()
        assert argv[0] == "python3" and argv[1].startswith("tools/"), cmd
        source = (ROOT / argv[1]).read_text(encoding="utf-8")
        for flag in (a for a in argv[2:] if a.startswith("--")):
            assert f'"{flag}"' in source, (cmd, flag)


def test_the_revendor_command_rewrites_nothing():
    meta = json.loads((ROOT / "tools" / "iso4217_snapshot.meta.json").read_text(encoding="utf-8"))
    expected = (f"python3 tools/revendor_iso4217.py --tag v{meta['source_version']} "
                f"--today {meta['vendored_at']}")
    assert expected in commands()


def test_the_counts_are_the_snapshots():
    meta = json.loads((ROOT / "tools" / "iso4217_snapshot.json").read_text(encoding="utf-8"))["meta"]
    text = section()
    assert f"`active` ({meta['count_active']} codes)" in text
    assert f"`withdrawn` ({meta['count_withdrawn']})" in text
