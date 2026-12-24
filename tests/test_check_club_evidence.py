"""tools/check_club_evidence.py: the club-membership evidence ledger.

One record per range boundary of the four club snapshots; values equal the
snapshots; an adopted record is first-party with a passage and an identifier
and a document that states the date; a lead record is unconfirmed; no
first-party record cites Wikipedia. One mutation per rule makes the checker
exit 1; a missing file makes it exit 2. Offline: it reads committed files.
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
TOOL = ROOT / "tools" / "check_club_evidence.py"
LEDGER = "tools/club_evidence.json"
SNAPSHOTS = ["tools/eu_membership_snapshot.json", "tools/eea_membership_snapshot.json",
             "tools/eurozone_membership_snapshot.json", "tools/customs_union_snapshot.json"]
sys.path.insert(0, str(ROOT / "tools"))
import check_club_evidence as cce  # noqa: E402

DOC = {"title": "Treaty of Accession", "issuing_body": "Council of the European Union",
       "identifier": "CELEX 00000X0000", "url": "https://eur-lex.europa.eu/eli/treaty/x",
       "passage": "This Treaty shall enter into force on 1 May 2004.",
       "date_stated": "2004-05-01", "read_date": "2026-12-24"}


def ledger() -> dict:
    return json.loads((ROOT / LEDGER).read_text(encoding="utf-8"))


def tree(tmp_path: Path, mutate=None, mutate_snapshot=None) -> Path:
    root = tmp_path / "tree"
    (root / "tools").mkdir(parents=True)
    for rel in SNAPSHOTS:
        shutil.copy2(ROOT / rel, root / rel)
    doc = ledger()
    if mutate:
        mutate(doc)
    (root / LEDGER).write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n")
    if mutate_snapshot:
        rel, fn = mutate_snapshot
        snap = json.loads((root / rel).read_text(encoding="utf-8"))
        fn(snap)
        (root / rel).write_text(json.dumps(snap, indent=2) + "\n")
    return root


def run(root: Path):
    return subprocess.run([sys.executable, str(TOOL), "--root", str(root)],
                          capture_output=True, text=True)


def rec(doc, club, alpha_2, boundary):
    return next(r for r in doc["records"]
                if (r["club"], r["alpha_2"], r["boundary"]) == (club, alpha_2, boundary))


def test_the_committed_ledger_passes_and_prints_counts():
    r = subprocess.run([sys.executable, str(TOOL)], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    assert r.stdout.startswith("OK: tools/club_evidence.json: one record per club boundary")
    for club in ("eu", "eea", "eurozone", "customs_union", "total"):
        assert f"  {club}" in r.stdout


def test_one_record_per_boundary_and_the_counts():
    records = ledger()["records"]
    snap = cce.boundaries(ROOT)
    assert len(records) == len(snap) == 115
    by_club = {c: sum(1 for r in records if r["club"] == c) for c in cce.CLUBS}
    assert by_club == {"eu": 29, "eea": 32, "eurozone": 21, "customs_union": 33}
    assert {(r["club"], r["alpha_2"], r["boundary"]): r["value"] for r in records} == snap


def test_every_record_has_the_schema():
    for r in ledger()["records"]:
        assert tuple(r) == cce.KEYS
        assert r["class"] in cce.CLASSES and r["verdict"] in cce.VERDICTS
        for d in r["documents"]:
            assert tuple(d) == cce.DOC_KEYS


def test_a_first_party_record_is_never_wikipedia():
    for r in ledger()["records"]:
        if r["class"] == "first_party":
            assert r["documents"]
            assert not any("wikipedia.org" in d["url"] for d in r["documents"])


def _adopt(doc, club="eu", alpha_2="PL", boundary="from", **doc_changes):
    r = rec(doc, club, alpha_2, boundary)
    r["class"], r["verdict"] = "first_party", "adopted"
    r["documents"] = [dict(DOC, date_stated=r["value"], **doc_changes)]


def test_a_well_formed_adopted_record_passes(tmp_path):
    assert run(tree(tmp_path, mutate=_adopt)).returncode == 0


MUTATIONS = {
    "changed snapshot value": (None, ("tools/eu_membership_snapshot.json",
                                      lambda s: s["data"]["PL"][0].update({"from": "2004-05-02"})),
                               "eu/PL/from: value 2004-05-01 but the snapshot says 2004-05-02"),
    "missing boundary": (lambda d: d["records"].remove(rec(d, "eea", "NO", "from")), None,
                         "eea/NO/from: snapshot boundary 1994-01-01 has no record"),
    "duplicate record": (lambda d: d["records"].insert(0, copy.deepcopy(d["records"][0])), None,
                         "2 records; exactly one per boundary"),
    "extra boundary": (lambda d: d["records"].append(dict(copy.deepcopy(rec(d, "eu", "PL", "from")),
                                                          boundary="to")), None,
                       "eu/PL/to: record for a boundary no snapshot has"),
    "adopted without a passage": (lambda d: _adopt(d, passage=""), None,
                                  "eu/PL/from document 0: document has no passage"),
    "adopted without an identifier": (lambda d: _adopt(d, identifier=" "), None,
                                      "eu/PL/from document 0: document has no identifier"),
    "adopted on a document stating another date": (lambda d: _adopt(d) or rec(d, "eu", "PL", "from")["documents"][0].update(date_stated="2004-04-30"), None,
                                                   "eu/PL/from: adopted, but no document states 2004-05-01"),
    "adopted without a document": (lambda d: _adopt(d) or rec(d, "eu", "PL", "from").update(documents=[]), None,
                                   "eu/PL/from: adopted without a document"),
    "adopted as a lead": (lambda d: _adopt(d) or rec(d, "eu", "PL", "from").update({"class": "lead"}), None,
                          "eu/PL/from: adopted needs class first_party"),
    "Wikipedia as first party": (lambda d: _adopt(d, url="https://en.wikipedia.org/wiki/Euro_area"), None,
                                 "eu/PL/from: a first_party record cites Wikipedia"),
    "conflict stating the snapshot's date": (lambda d: _adopt(d) or rec(d, "eu", "PL", "from").update(verdict="conflict"), None,
                                             "eu/PL/from: conflict, but a document states the snapshot's 2004-05-01"),
    "unknown verdict": (lambda d: rec(d, "eu", "PL", "from").update(verdict="likely"), None,
                        "eu/PL/from: verdict not one of"),
    "extra key": (lambda d: rec(d, "eu", "PL", "from").update(source="x"), None,
                  "must have exactly the keys"),
    "unsorted": (lambda d: d["records"].reverse(), None,
                 "records are not sorted by club, alpha_2, boundary"),
}


@pytest.mark.parametrize("name", sorted(MUTATIONS))
def test_each_rule_fails_with_exit_1(tmp_path, name):
    mutate, mutate_snapshot, message = MUTATIONS[name]
    r = run(tree(tmp_path, mutate=mutate, mutate_snapshot=mutate_snapshot))
    assert r.returncode == 1, r.stdout + r.stderr
    assert message in r.stderr, r.stderr


def test_a_conflict_keeps_both_dates_and_passes(tmp_path):
    def conflict(d):
        _adopt(d)
        r = rec(d, "eu", "PL", "from")
        r["verdict"] = "conflict"
        r["documents"][0]["date_stated"] = "2004-04-30"
    assert run(tree(tmp_path, mutate=conflict)).returncode == 0


@pytest.mark.parametrize("missing", [LEDGER, "tools/eea_membership_snapshot.json"])
def test_a_missing_file_is_exit_2(tmp_path, missing):
    root = tree(tmp_path)
    (root / missing).unlink()
    r = run(root)
    assert r.returncode == 2 and r.stderr.startswith(f"error: {missing}:")


def test_bad_json_is_exit_2(tmp_path):
    root = tree(tmp_path)
    (root / LEDGER).write_text("{")
    assert run(root).returncode == 2


def test_readme_provenance_and_the_adr_state_the_ledger_counts():
    records = ledger()["records"]
    adopted = sum(r["verdict"] == "adopted" for r in records)
    unconfirmed = sum(r["verdict"] == "unconfirmed" for r in records)
    total = len(records)
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    prov = (ROOT / "docs" / "PROVENANCE.md").read_text(encoding="utf-8")
    adr = (ROOT / "docs" / "decisions" / "club-memberships.md").read_text(encoding="utf-8")
    assert f"now backs {adopted} of the {total} range boundaries of the four club snapshots" in readme
    assert f"the other {unconfirmed} are `unconfirmed`" in readme
    assert f"now backs {adopted} of the {total} range boundaries" in " ".join(prov.split())
    assert "## Amendment (2026-12-24): a first-party evidence ledger" in adr
