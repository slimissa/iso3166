"""snapshot_sha256 pins the vendored ISO 4217 snapshot's own bytes (v1.15.5).

source_sha256 pins the upstream file; until v1.15.5 nothing pinned the bytes
of tools/iso4217_snapshot.json itself. The sibling meta now carries a
top-level snapshot_sha256, tools/gen_registry_release.py (write and --check)
fails when it differs from the file, naming both hashes, and
tools/check_iso4217_snapshot.py checks its format.
"""
from __future__ import annotations

import hashlib
import json
import sys
from pathlib import Path

import pytest

from test_gen_registry_release import _copy_tree, gen

ROOT = Path(__file__).resolve().parent.parent
SNAPSHOT = "tools/iso4217_snapshot.json"
META = "tools/iso4217_snapshot.meta.json"
sys.path.insert(0, str(ROOT / "tools"))
import check_iso4217_snapshot  # noqa: E402
import gen_registry_release  # noqa: E402

OTHER = "0" * 64


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _set_meta(root: Path, **changes) -> None:
    path = root / META
    doc = json.loads(path.read_text(encoding="utf-8"))
    for key, value in changes.items():
        if value is None:
            doc.pop(key, None)
        else:
            doc[key] = value
    path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def test_the_committed_meta_pins_the_committed_snapshot():
    meta = json.loads((ROOT / META).read_text(encoding="utf-8"))
    assert meta["snapshot_sha256"] == _sha(ROOT / SNAPSHOT)
    keys = list(meta)
    assert keys.index("snapshot_sha256") == keys.index("source_sha256") + 1
    assert "snapshot_sha256" not in meta["meta"]   # top level only (Sentinel CC-2)
    assert gen_registry_release.snapshot_pin_problems(ROOT) == []


@pytest.mark.parametrize("mode", [("--check",), ()], ids=["check", "write"])
def test_a_wrong_pin_fails_and_names_both_hashes(tmp_path, mode):
    root = _copy_tree(tmp_path)
    before = (root / "registry_release.json").read_bytes()
    _set_meta(root, snapshot_sha256=OTHER)
    r = gen(*mode, root=root)
    assert r.returncode == 1, r.stdout + r.stderr
    assert OTHER in r.stderr and _sha(root / SNAPSHOT) in r.stderr
    assert "DRIFT: tools/iso4217_snapshot.meta.json: snapshot_sha256" in r.stderr
    assert (root / "registry_release.json").read_bytes() == before, "nothing is written"


def test_an_edited_snapshot_fails_against_its_pin(tmp_path):
    root = _copy_tree(tmp_path)
    pinned = _sha(root / SNAPSHOT)
    with open(root / SNAPSHOT, "ab") as fh:
        fh.write(b"\n")
    r = gen("--check", root=root)
    assert r.returncode == 1
    assert pinned in r.stderr and _sha(root / SNAPSHOT) in r.stderr


def test_a_missing_pin_fails(tmp_path):
    root = _copy_tree(tmp_path)
    _set_meta(root, snapshot_sha256=None)
    r = gen("--check", root=root)
    assert r.returncode == 1
    assert "snapshot_sha256 is missing" in r.stderr


@pytest.mark.parametrize("value, message", [
    (None, "snapshot_sha256 is missing at the top level"),
    ("ABC", "snapshot_sha256 'ABC' is not 64 lowercase hex"),
    ("A" * 64, "is not 64 lowercase hex"),
])
def test_check_iso4217_snapshot_checks_the_format(tmp_path, value, message):
    root = tmp_path
    (root / "tools").mkdir()
    (root / META).write_bytes((ROOT / META).read_bytes())
    _set_meta(root, snapshot_sha256=value)
    problems = check_iso4217_snapshot.meta_pin_problems(root / META)
    assert any(message in p for p in problems), problems


def test_check_iso4217_snapshot_passes_the_tree():
    assert check_iso4217_snapshot.meta_pin_problems() == []
