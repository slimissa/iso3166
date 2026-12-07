"""The List One fixture has a review date (tests/iso4217_list_one.meta.json).

tests/iso4217_list_one.json keeps exactly {"published", "codes"}; its
review date lives in the sibling meta file, which
tools/check_snapshot_freshness.py reads from an explicit list of extra
files, outside the tools/*_snapshot.json glob that qlf-sentinel reads.
"""
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
from cadence import review_by  # noqa: E402

FIXTURE = ROOT / "tests" / "iso4217_list_one.json"
META = ROOT / "tests" / "iso4217_list_one.meta.json"
FRESHNESS = ROOT / "tools" / "check_snapshot_freshness.py"


def _meta():
    return json.loads(META.read_text(encoding="utf-8"))


def test_the_meta_file_values():
    doc = _meta()
    assert set(doc) == {"$comment", "source", "source_published", "vendored_at", "meta"}
    assert (doc["source"], doc["source_published"], doc["vendored_at"]) == (
        "SIX ISO 4217 List One", "2026-09-17", "2026-11-29")
    assert doc["meta"] == {"refresh_cadence": "quarterly", "review_by": "2027-02-28"}


def test_review_by_is_vendored_at_plus_one_cadence_period():
    doc = _meta()
    assert doc["meta"]["review_by"] == review_by(doc["vendored_at"], doc["meta"]["refresh_cadence"])


def test_source_published_is_the_fixture_publication_date():
    assert _meta()["source_published"] == json.loads(FIXTURE.read_text(encoding="utf-8"))["published"]


def test_the_fixture_keeps_its_two_keys():
    assert set(json.loads(FIXTURE.read_text(encoding="utf-8"))) == {"published", "codes"}


def test_the_fixture_is_outside_the_sentinel_glob():
    assert not list((ROOT / "tools").glob("iso4217_list_one*"))
    assert FIXTURE not in set((ROOT / "tools").parent.glob("tools/*_snapshot.json"))


def _run(root, *args):
    return subprocess.run([sys.executable, str(FRESHNESS), "--root", str(root), *args],
                          capture_output=True, text=True)


def test_the_freshness_check_reads_the_list_one_meta():
    r = _run(ROOT, "--today", "2027-02-28")
    assert "[OK  ] tests/iso4217_list_one.json: review_by 2027-02-28 (sibling)" in r.stdout


def _scratch(tmp_path, meta):
    root = tmp_path / "root"
    (root / "tools").mkdir(parents=True)
    (root / "tests").mkdir()
    (root / "tools" / "x_snapshot.json").write_text(
        json.dumps({"meta": {"review_by": "closed"}}), encoding="utf-8")
    (root / "tests" / "iso4217_list_one.json").write_text(
        json.dumps({"published": "2026-09-17", "codes": []}), encoding="utf-8")
    if meta is not None:
        (root / "tests" / "iso4217_list_one.meta.json").write_text(
            json.dumps({"meta": meta}), encoding="utf-8")
    return root


@pytest.mark.parametrize("meta, rc, line", [
    ({"review_by": "2027-02-28"}, 0, "[OK  ] tests/iso4217_list_one.json: review_by 2027-02-28 (sibling)"),
    ({"review_by": "2027-02-27"}, 1, "[FAIL] tests/iso4217_list_one.json: review_by 2027-02-27 is past due (sibling)"),
    ({"review_by": "closed"}, 0, "[SKIP] tests/iso4217_list_one.json: static snapshot, no review required (sibling)"),
    ({"refresh_cadence": "quarterly"}, 0, "[WARN] tests/iso4217_list_one.json: review_by is not set (sibling)"),
    (None, 0, "[WARN] tests/iso4217_list_one.json: meta is missing or not an object"),
], ids=["date-fresh", "date-past", "closed", "unset", "no-meta-file"])
def test_the_three_states_apply_to_the_fixture(tmp_path, meta, rc, line):
    r = _run(_scratch(tmp_path, meta), "--today", "2027-02-28")
    assert r.returncode == rc, r.stdout + r.stderr
    assert line in r.stdout


def test_an_absent_extra_file_is_skipped(tmp_path):
    root = _scratch(tmp_path, None)
    (root / "tests" / "iso4217_list_one.json").unlink()
    r = _run(root, "--today", "2027-02-28")
    assert r.returncode == 0 and "iso4217_list_one" not in r.stdout
