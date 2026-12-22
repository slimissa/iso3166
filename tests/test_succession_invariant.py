"""The succession invariant (v1.15.0, docs/decisions/withdrawal-date.md).

When a withdrawn entry and a `replaced_by` successor are dated by the same
ISO document, the old code's `withdrawal_date` equals the successor's
`introduced`: one sheet, one boundary. tools/check_withdrawal_evidence.py
enforces it; docs/withdrawn-completeness.md carries the generated table of
every boundary that is not so dated.
"""
from __future__ import annotations

import copy
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import check_withdrawal_evidence as cwe  # noqa: E402

REG = json.loads((ROOT / "iso3166.json").read_text(encoding="utf-8"))
WLED = json.loads((ROOT / "tools" / "withdrawal_evidence.json").read_text(encoding="utf-8"))
ILED = json.loads((ROOT / "tools" / "introduced_evidence.json").read_text(encoding="utf-8"))
# (withdrawn, successor, the document that dates both ends)
SAME_DOCUMENT = {("BU", "MM", "III-1"), ("CS", "RS", "V-12"), ("CS", "ME", "V-12"),
                 ("HV", "BF", "No. 26"), ("TP", "TL", "V-5"), ("YU", "CS", "V-8"),
                 ("ZR", "CD", "IV-2"),
                 # v1.15.3: BQ, CW and SX cite VI-8, the newsletter that deletes AN.
                 ("AN", "BQ", "VI-8"), ("AN", "CW", "VI-8"), ("AN", "SX", "VI-8")}


def pairs():
    active = {e["alpha_2"]: e for e in REG["countries"]["active"]}
    withdrawn = {e["alpha_2"]: e for e in REG["countries"]["withdrawn"]}
    wrows = {r["alpha_4"]: r for r in WLED["rows"]}
    irows = {r["code"]: r for r in ILED["rows"]}
    for e in REG["countries"]["withdrawn"]:
        w = wrows[e["alpha_4"]]
        for s in e.get("replaced_by") or []:
            i = irows.get(s)
            succ = active.get(s) or withdrawn[s]
            yield e, w, s, succ, i


def test_every_same_document_boundary_coincides():
    found = set()
    for e, w, s, succ, i in pairs():
        if w["verdict"] == "adopted" and i and i["verdict"] == "adopted" \
                and w["document"]["number"] == (i.get("doc") or {}).get("number"):
            found.add((e["alpha_2"], s, w["document"]["number"]))
            assert e["withdrawal_date"] == succ["introduced"], (e["alpha_2"], s)
    assert found == SAME_DOCUMENT


def test_the_checker_catches_a_broken_boundary(tmp_path):
    (tmp_path / "tools").mkdir()
    shutil.copy2(ROOT / "tools" / "withdrawal_evidence.json", tmp_path / "tools")
    shutil.copy2(ROOT / "tools" / "introduced_evidence.json", tmp_path / "tools")
    reg = copy.deepcopy(REG)
    next(e for e in reg["countries"]["active"] if e["alpha_2"] == "CD")["introduced"] = "1997-07-15"
    (tmp_path / "iso3166.json").write_text(json.dumps(reg), encoding="utf-8")
    out = "\n".join(cwe.check(tmp_path))
    assert ("ZRCD: withdrawn 1997-07-14 by IV-2, but the successor CD is introduced "
            "1997-07-15 by the same document") in out


def test_the_generated_section_is_current():
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "gen_withdrawn_doc.py"), "--check"],
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "succession boundaries): OK" in r.stdout


def test_the_section_lists_what_remains():
    text = (ROOT / "docs" / "withdrawn-completeness.md").read_text(encoding="utf-8")
    section = text.split("<!-- BEGIN generated: succession boundaries", 1)[1]
    assert "10 boundaries coincide because one ISO document dates both ends" in section
    # The one gap with ISO documents on both ends: No. 41 prints one date, No. 37 two.
    assert "| `PU` → `UM` | 1986-05-05 (adopted, No. 41) | 1986-07-14 (adopted, No. 37) | gap of 70 days |" \
        in section
    for gone in ("`HV` → `BF`", "`ZR` → `CD`", "`BU` → `MM`", "`PC` → `FM`"):
        assert gone not in section, gone


def test_the_dated_report_above_is_untouched():
    """The 2026-11-30 table stays as written: only the generated section is new."""
    text = (ROOT / "docs" / "withdrawn-completeness.md").read_text(encoding="utf-8")
    report = text.split("## Withdrawal dates against the deleting newsletters", 1)[1].split("## Page hashes")[0]
    assert "| HV | 1984-08-04 | Newsletter No. 26, 1984-11-30 (HV becomes BF) | no: 118 days later |" in report
