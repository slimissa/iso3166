"""tools/build_withdrawal_dates.py: the one way a withdrawal_date changes.

It writes the candidate of every adopted iso_primary row of
tools/withdrawal_evidence.json into iso3166.json, adds the note line
"withdrawal_date before v1.15.0: <old>", and touches nothing else. The
committed tree has nothing left to apply.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOL = ROOT / "tools" / "build_withdrawal_dates.py"
CHANGED = {  # alpha_4: (before v1.15.0, after), as applied in v1.15.0
    "BUMM": ("1989-12-05", "1989-12-15"), "DDDE": ("1990-10-03", "1990-10-30"),
    "HVBF": ("1984-08-04", "1984-11-30"), "JTUM": ("1986-01-01", "1986-07-14"),
    "MIUM": ("1986-01-01", "1986-07-14"), "NTHH": ("1993-07-01", "1993-07-12"),
    "PCHH": ("1986-11-03", "1986-07-14"), "PUUM": (None, "1986-05-05"),
    "WKUM": ("1986-01-01", "1986-07-14"), "ZRCD": ("1997-05-17", "1997-07-14"),
}


def run(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(TOOL), "--root", str(root), *args],
                          capture_output=True, text=True)


def scratch(tmp_path: Path) -> Path:
    (tmp_path / "tools").mkdir()
    shutil.copy2(ROOT / "iso3166.json", tmp_path / "iso3166.json")
    shutil.copy2(ROOT / "tools" / "withdrawal_evidence.json", tmp_path / "tools")
    return tmp_path


def entries(root: Path) -> dict:
    reg = json.loads((root / "iso3166.json").read_text(encoding="utf-8"))
    return {e["alpha_4"]: e for e in reg["countries"]["withdrawn"]}


def revert(root: Path) -> None:
    """Put the ten pre-v1.15.0 values back, as the tree was before the builder ran."""
    reg = json.loads((root / "iso3166.json").read_text(encoding="utf-8"))
    led = json.loads((root / "tools" / "withdrawal_evidence.json").read_text(encoding="utf-8"))
    for e in reg["countries"]["withdrawn"]:
        if e["alpha_4"] in CHANGED:
            e["withdrawal_date"] = CHANGED[e["alpha_4"]][0]
            e["note"] = "\n".join(l for l in e["note"].splitlines()
                                  if not l.startswith("withdrawal_date before v1.15.0: "))
    for r in led["rows"]:
        if r["alpha_4"] in CHANGED:
            r["current"] = CHANGED[r["alpha_4"]][0]
    (root / "iso3166.json").write_text(json.dumps(reg, indent=2, ensure_ascii=False) + "\n",
                                       encoding="utf-8")
    (root / "tools" / "withdrawal_evidence.json").write_text(
        json.dumps(led, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def test_the_committed_tree_has_nothing_to_apply():
    r = subprocess.run([sys.executable, str(TOOL)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert "nothing to change" in r.stdout


def test_the_ten_changes_carry_their_old_value_in_the_note():
    now = entries(ROOT)
    for a4, (old, new) in CHANGED.items():
        assert now[a4]["withdrawal_date"] == new, a4
        assert f"withdrawal_date before v1.15.0: {old or 'null'}" in now[a4]["note"].splitlines(), a4


def test_plan_writes_nothing_and_apply_reproduces_the_tree(tmp_path):
    root = scratch(tmp_path)
    revert(root)
    before = (root / "iso3166.json").read_bytes()
    r = run(root)
    assert r.returncode == 0 and "10 change(s); run with --apply" in r.stdout, r.stdout + r.stderr
    assert (root / "iso3166.json").read_bytes() == before
    assert "PUUM: withdrawal_date null -> 1986-05-05" in r.stdout
    r = run(root, "--apply")
    assert r.returncode == 0, r.stderr
    # Byte for byte the committed registry and ledger: the builder made them.
    assert (root / "iso3166.json").read_bytes() == (ROOT / "iso3166.json").read_bytes()
    assert ((root / "tools" / "withdrawal_evidence.json").read_bytes()
            == (ROOT / "tools" / "withdrawal_evidence.json").read_bytes())
    assert "nothing to change" in run(root, "--apply").stdout   # idempotent


def test_rows_that_are_not_adopted_are_never_touched(tmp_path):
    root = scratch(tmp_path)
    led_path = root / "tools" / "withdrawal_evidence.json"
    led = json.loads(led_path.read_text(encoding="utf-8"))
    yd = next(r for r in led["rows"] if r["alpha_4"] == "YDYE")
    yd["candidate"] = "1990-08-14"           # a conflict row with a date: still not applied
    led_path.write_text(json.dumps(led, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    assert "nothing to change" in run(root, "--apply").stdout
    assert entries(root)["YDYE"]["withdrawal_date"] == "1990-05-22"


def test_an_adopted_row_without_an_entry_is_exit_1(tmp_path):
    root = scratch(tmp_path)
    led_path = root / "tools" / "withdrawal_evidence.json"
    led = json.loads(led_path.read_text(encoding="utf-8"))
    next(r for r in led["rows"] if r["verdict"] == "adopted")["alpha_4"] = "XXXX"
    led_path.write_text(json.dumps(led), encoding="utf-8")
    r = run(root, "--apply")
    assert r.returncode == 1 and "XXXX: adopted, but no withdrawn entry" in r.stderr
