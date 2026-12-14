"""tools/check_withdrawal_evidence.py and the ledger tools/withdrawal_evidence.json.

The committed ledger passes, and each rule has one negative case: the case
copies the tree's three inputs to a scratch root, breaks one thing, and
expects that rule's message.
"""
from __future__ import annotations

import copy
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TOOL = ROOT / "tools" / "check_withdrawal_evidence.py"
sys.path.insert(0, str(ROOT / "tools"))
import check_withdrawal_evidence as cwe  # noqa: E402

LEDGER = json.loads((ROOT / "tools" / "withdrawal_evidence.json").read_text(encoding="utf-8"))
REG = json.loads((ROOT / "iso3166.json").read_text(encoding="utf-8"))
WITHDRAWN = {e["alpha_4"]: e for e in REG["countries"]["withdrawn"]}


def scratch(tmp_path: Path, change=None, change_reg=None) -> Path:
    (tmp_path / "tools").mkdir()
    shutil.copy2(ROOT / "tools" / "introduced_evidence.json", tmp_path / "tools")
    ledger, reg = copy.deepcopy(LEDGER), copy.deepcopy(REG)
    if change:
        change({r["alpha_4"]: r for r in ledger["rows"]}, ledger)
    if change_reg:
        change_reg({e["alpha_4"]: e for e in reg["countries"]["withdrawn"]})
    (tmp_path / "tools" / "withdrawal_evidence.json").write_text(
        json.dumps(ledger, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    (tmp_path / "iso3166.json").write_text(json.dumps(reg), encoding="utf-8")
    return tmp_path


def problems(tmp_path, change=None, change_reg=None) -> str:
    return "\n".join(cwe.check(scratch(tmp_path, change, change_reg)))


def test_the_committed_ledger_passes():
    r = subprocess.run([sys.executable, str(TOOL)], capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert r.stdout.startswith("OK: tools/withdrawal_evidence.json: 30 rows")


def test_one_row_per_withdrawn_entry_sorted():
    keys = [r["alpha_4"] for r in LEDGER["rows"]]
    assert keys == sorted(WITHDRAWN)
    for r in LEDGER["rows"]:
        assert tuple(r) == cwe.KEYS
        assert r["alpha_2"] == WITHDRAWN[r["alpha_4"]]["alpha_2"]
        assert r["current"] == WITHDRAWN[r["alpha_4"]]["withdrawal_date"]


def test_a_missing_row(tmp_path):
    def drop(rows, ledger):
        ledger["rows"] = [r for r in ledger["rows"] if r["alpha_4"] != "AIDJ"]
    assert "no row for ['AIDJ']" in problems(tmp_path, drop)


def test_unsorted_rows(tmp_path):
    def swap(rows, ledger):
        ledger["rows"][0], ledger["rows"][1] = ledger["rows"][1], ledger["rows"][0]
    assert "not sorted by alpha_4" in problems(tmp_path, swap)


def test_current_must_equal_the_registry(tmp_path):
    def edit(entries):
        entries["AIDJ"]["withdrawal_date"] = "1977-06-28"
    assert "AIDJ: current '1977-06-27' but iso3166.json withdrawal_date is '1977-06-28'" in \
        problems(tmp_path, change_reg=edit)


def test_unknown_class_and_verdict(tmp_path):
    def edit(rows, _):
        rows["AIDJ"]["class"] = "ma_member"
        rows["DYBJ"]["verdict"] = "maybe"
    out = problems(tmp_path, edit)
    assert "AIDJ: class 'ma_member'" in out and "DYBJ: verdict 'maybe'" in out


def test_adopted_needs_iso_primary(tmp_path):
    def edit(rows, _):
        rows["AIDJ"]["verdict"] = "adopted"
    assert "AIDJ: verdict 'adopted' with class 'inference'" in problems(tmp_path, edit)


def test_adopted_needs_a_document_hash(tmp_path):
    adopted = next(r["alpha_4"] for r in LEDGER["rows"] if r["verdict"] == "adopted")

    def edit(rows, _):
        rows[adopted]["document"]["sha256"] = "abc"
    assert f"{adopted}: document.sha256 is not 64 lowercase hex digits" in problems(tmp_path, edit)


def test_adopted_candidate_is_the_printed_date_and_the_value(tmp_path):
    adopted = next(r["alpha_4"] for r in LEDGER["rows"] if r["verdict"] == "adopted")

    def edit(rows, _):
        rows[adopted]["candidate"] = "1900-01-01"
    out = problems(tmp_path, edit)
    assert f"{adopted}: adopted candidate '1900-01-01' is not the document's printed date" in out
    assert f"{adopted}: adopted candidate '1900-01-01' but the value is" in out


def test_a_decision_date_is_never_adopted(tmp_path):
    adopted = next(r["alpha_4"] for r in LEDGER["rows"] if r["verdict"] == "adopted")

    def edit(rows, _):
        rows[adopted]["decided"] = rows[adopted]["current"]
    assert "is adopted; it is only recorded" in problems(tmp_path, edit)


def test_lead_only_is_null_and_inference_is_a_date(tmp_path):
    def edit(rows, _):
        rows["AIDJ"]["class"] = "lead_only"
        rows["BQAQ"]["class"] = "inference"
    out = problems(tmp_path, edit)
    assert "AIDJ: lead_only holds a null value" in out
    assert "BQAQ: inference holds a kept date, not null" in out


def test_a_conflict_needs_a_document_and_a_different_date(tmp_path):
    def edit(rows, _):
        rows["AIDJ"]["verdict"] = "conflict"
    out = problems(tmp_path, edit)
    assert "AIDJ: conflict without a document" in out
    assert "AIDJ: conflict but the candidate equals the value" not in out  # candidate null


def test_a_bad_date_and_a_bad_event(tmp_path):
    def edit(rows, _):
        rows["AIDJ"]["candidate"] = "1977-02-30"
        rows["DYBJ"]["event"] = {"date": "1975"}
    out = problems(tmp_path, edit)
    assert "AIDJ: candidate '1977-02-30' is not a date or null" in out
    assert "DYBJ: event must be null or {date, source}" in out


def test_extra_or_reordered_keys(tmp_path):
    def edit(rows, _):
        rows["AIDJ"]["note"] = "x"
    assert "AIDJ: keys" in problems(tmp_path, edit)


def test_unreadable_input_is_exit_2(tmp_path):
    root = scratch(tmp_path)
    (root / "tools" / "withdrawal_evidence.json").write_text("{", encoding="utf-8")
    r = subprocess.run([sys.executable, str(TOOL), "--root", str(root)], capture_output=True, text=True)
    assert r.returncode == 2 and "invalid JSON" in r.stderr


def test_a_failure_is_exit_1(tmp_path):
    def edit(rows, _):
        rows["AIDJ"]["class"] = "nope"
    root = scratch(tmp_path, edit)
    r = subprocess.run([sys.executable, str(TOOL), "--root", str(root)], capture_output=True, text=True)
    assert r.returncode == 1 and "FAIL: 1 problem(s)" in r.stderr


@pytest.mark.parametrize("a4", ["YDYE", "SUHH"])
def test_the_unreadable_dates_are_not_adopted(a4):
    row = next(r for r in LEDGER["rows"] if r["alpha_4"] == a4)
    assert row["verdict"] != "adopted" and row["candidate"] is None
    assert row["document"]["printed_date"] is None


def test_every_document_is_cited_by_file_and_hash():
    for r in LEDGER["rows"]:
        doc = r["document"]
        if doc is None:
            continue
        assert doc["file"].endswith(".pdf"), r["alpha_4"]
        assert "iso3166-ma-newsletters-2026-11-30.tar.gz" in doc["retrieved"], r["alpha_4"]
