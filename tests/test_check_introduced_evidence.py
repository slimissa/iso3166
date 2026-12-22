"""tools/check_introduced_evidence.py and the ledger tools/introduced_evidence.json.

The ledger has one row per key of tools/introduced_snapshot.json. Only an
iso_primary row may be adopted, and an adopted date must equal iso3166.json
(docs/decisions/introduced-evidence.md). Each rule has a negative test on a
copy of the real ledger.
"""
import copy
import json
import re
import sys
from collections import Counter
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import check_introduced_evidence as cie  # noqa: E402

TODAY = date(2026, 11, 25)
LEDGER = json.loads((ROOT / "tools/introduced_evidence.json").read_text(encoding="utf-8"))
SNAPSHOT = json.loads((ROOT / "tools/introduced_snapshot.json").read_text(encoding="utf-8"))
TREE = json.loads((ROOT / "iso3166.json").read_text(encoding="utf-8"))
LIST_REASON = "maintainer list; ISO 3166:1974 text not yet obtained"
SHA = "a" * 64


def _list_1974() -> set:
    src = (ROOT / "tools/build_introduced_snapshot.py").read_text(encoding="utf-8")
    i = src.index("LIST_1974 = [")
    return set(re.findall(r'"([A-Z]{2})"', src[i:src.index("]", i)]))


def _row(ledger, code):
    return next(r for r in ledger["rows"] if r["code"] == code)


def _problems(ledger=LEDGER, tree=TREE, today=TODAY):
    return cie.problems(ledger, SNAPSHOT, tree, today)


def test_the_ledger_passes():
    assert _problems() == []
    assert cie.main(["--root", str(ROOT), "--today", date.today().isoformat()]) == 0


def test_one_row_per_snapshot_code():
    assert [r["code"] for r in LEDGER["rows"]] == sorted(SNAPSHOT["data"])
    assert len(LEDGER["rows"]) == 277


def test_every_1974_list_date_is_an_inference_with_its_reason():
    """D5: none of the 161 LIST_1974 dates hides behind the 1974 date."""
    listed = [r for r in LEDGER["rows"] if r["current"] == "1974-09-15"]
    assert len(listed) == 161
    assert {r["code"] for r in listed} <= _list_1974()
    for r in listed:
        assert (r["class"], r["verdict"], r["reason"]) == ("inference", "unconfirmed", LIST_REASON), r["code"]


def test_only_iso_primary_rows_are_adopted():
    for r in LEDGER["rows"]:
        if r["verdict"] == "adopted":
            assert r["class"] == "iso_primary", r["code"]


def test_every_dated_value_has_a_row_that_says_where_it_came_from():
    for r in LEDGER["rows"]:
        if r["current"] is not None:
            assert r["candidate"] == r["current"], r["code"]
            assert r["class"] in ("iso_primary", "inference", "lead_only"), r["code"]


def test_ledger_counts():
    c = Counter((r["class"], r["verdict"]) for r in LEDGER["rows"])
    assert sum(c.values()) == 277
    assert c[("ma_member", "adopted")] == 0


def _broken(change):
    led = copy.deepcopy(LEDGER)
    change(led)
    return _problems(led)


def _primary(led, code="SS", date_="2011-08-09"):
    r = _row(led, code)
    r.update({"class": "iso_primary", "verdict": "adopted", "candidate": date_,
              "doc": {"title": "ISO OBP code page", "number": None, "date": date_,
                      "urls": ["https://www.iso.org/obp/ui/#iso:code:3166:" + code],
                      "locator": "Change history", "sha256": SHA, "retrieved": "test"}})
    return r


@pytest.mark.parametrize("change, expect", [
    (lambda led: led.pop("rows"), "ledger has no `rows` list"),
    (lambda led: led["rows"].pop(0), "missing ['AD']"),
    (lambda led: led["rows"].insert(1, copy.deepcopy(led["rows"][0])), "duplicated ['AD']"),
    (lambda led: led["rows"].reverse(), "not one per snapshot code in sorted order"),
    (lambda led: _row(led, "AD").pop("reason"), "AD: keys"),
    (lambda led: _row(led, "AD").update(extra=1), "AD: keys"),
    (lambda led: _row(led, "AD").update(candidate="1974-9-15"), "AD: candidate '1974-9-15' is not null or YYYY-MM-DD"),
    (lambda led: _row(led, "AD").update({"class": "primary"}), "AD: class 'primary' not in"),
    (lambda led: _row(led, "AD").update(verdict="ok"), "AD: verdict 'ok' not in"),
    (lambda led: _row(led, "AD").update(reason=" "), "AD: reason is empty"),
    (lambda led: _row(led, "BA").update(doc={"title": "x"}), "BA: doc keys are not"),
    (lambda led: _row(led, "AD").update(current="1974-09-16"), "AD: current '1974-09-16' != snapshot '1974-09-15'"),
    (lambda led: _row(led, "AD").update(verdict="adopted"), "AD: adopted with class inference"),
    (lambda led: _row(led, "SS").update(verdict="adopted", **{"class": "ma_member"}), "SS: adopted with class ma_member"),
    (lambda led: _row(led, "NU").update(verdict="adopted"), "NU: adopted with class lead_only"),
    (lambda led: _primary(led)["doc"].update(sha256=None), "SS: iso_primary needs doc"),
    (lambda led: _primary(led)["doc"].update(urls=[]), "SS: iso_primary needs doc"),
    (lambda led: _primary(led, "SS", "2011-07-09"), "SS: adopted 2011-07-09 != iso3166.json introduced '2011-08-09'"),
    (lambda led: _primary(led, "SU", "1974-09-15"), "SU: adopted 1974-09-15 != iso3166.json introduced None"),
    (lambda led: _primary(led).update(candidate=None), "SS: adopted with no candidate"),
    (lambda led: _row(led, "AD").update(verdict="conflict"), "AD: conflict, but candidate equals current"),
    (lambda led: _row(led, "AD").update(recheck_date="2026-11-24"), "AD: recheck_date 2026-11-24 has passed"),
    (lambda led: _row(led, "AD").update(recheck_date="soon"), "AD: recheck_date 'soon' is not YYYY-MM-DD"),
    (lambda led: _primary(led)["doc"].update(urls=["https://web.archive.org/web/20030726171200/http://www.iso.org/x.html", "http://www.iso.org/x.html"]),
     "is not an id_ capture of an iso.org URL"),
    (lambda led: _primary(led)["doc"].update(urls=["https://web.archive.org/web/20030726171200id_/http://www.iso.org/x.html"]),
     "without the iso.org URL it captured"),
    (lambda led: _row(led, "SS").update(more_docs=[]), "SS: more_docs is not a non-empty list"),
    (lambda led: _row(led, "SS").update(more_docs=[{"title": "x"}]), "SS: more_docs[0] doc keys are not"),
    (lambda led: _row(led, "RU").update(bound={"not_before": "1992"}), "RU: bound is not"),
    (lambda led: _row(led, "RU").update(bound={"not_before": "about 1992", "doc": {}}), "RU: bound is not"),
    (lambda led: _row(led, "RU").update(bound={"not_before": "1992", "doc": {"title": "x"}}), "RU: bound doc keys are not"),
    (lambda led: _row(led, "PS").update(bound={"not_before": "2000", "doc": _row(led, "PS")["doc"]}),
     "PS: adopted 1999-10-01 is before its bound 2000"),
    (lambda led: _row(led, "AW")["doc"].update(decided="1986-5-5"), "AW: iso_primary decided '1986-5-5' is not YYYY-MM-DD"),
    (lambda led: _row(led, "AW")["doc"].update(decided="1986-08-01"), "AW: iso_primary decided 1986-08-01 is after the document's date 1986-07-14"),
    (lambda led: _row(led, "AW")["doc"].update(decision="1986-05-05"), "AW: doc keys are not"),
], ids=["no-rows", "missing-row", "duplicate-row", "unsorted", "missing-key", "extra-key", "bad-date",
        "bad-class", "bad-verdict", "empty-reason", "bad-doc", "current-drift", "adopted-inference",
        "adopted-ma-member", "adopted-lead", "primary-no-sha", "primary-no-url", "adopted-differs-from-tree",
        "adopted-withdrawn-differs", "adopted-no-candidate", "conflict-equal", "recheck-passed", "recheck-malformed",
        "archive-not-id_", "archive-without-original", "more-docs-empty", "more-docs-bad",
        "bound-no-doc", "bound-bad-date", "bound-bad-doc", "adopted-before-bound",
        "decided-malformed", "decided-after-date", "doc-unknown-key"])
def test_each_rule_is_enforced(change, expect):
    found = _broken(change)
    assert any(expect in p for p in found), found


def test_a_well_formed_primary_adoption_that_matches_the_tree_passes():
    led = copy.deepcopy(LEDGER)
    _primary(led)
    assert _problems(led) == []


def test_main_exit_codes(tmp_path):
    for name in ("tools/introduced_snapshot.json", "iso3166.json"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_bytes((ROOT / name).read_bytes())
    assert cie.main(["--root", str(tmp_path), "--today", "2026-11-25"]) == 2
    led = copy.deepcopy(LEDGER)
    _row(led, "AD").update(verdict="adopted")
    (tmp_path / "tools/introduced_evidence.json").write_text(json.dumps(led), encoding="utf-8")
    assert cie.main(["--root", str(tmp_path), "--today", "2026-11-25"]) == 1


def test_the_generator_takes_exactly_the_adopted_iso_primary_rows():
    """build_introduced_snapshot.py step 2 reads adopted iso_primary rows and nothing else."""
    adopted = {r["code"]: r["candidate"] for r in LEDGER["rows"]
               if r["class"] == "iso_primary" and r["verdict"] == "adopted"}
    meta = SNAPSHOT["meta"]
    assert meta["iso_primary_codes"] == sorted(adopted)
    counts = meta["counts"]
    assert counts["active_from_iso_primary"] + counts["withdrawn_from_iso_primary"] == len(adopted)
    for code, d in adopted.items():
        assert SNAPSHOT["data"][code] == d, code


def test_every_adoption_cites_an_assignment():
    """Only a document that assigns the code dates it.

    OBP rows cite an assignment entry of the code's own page, never the
    2011-12-13 alignment entry. Newsletter rows cite the alpha-2 cell whose
    new entry is the code and are dated by the issue date. Series V and VI
    are Internet Archive captures of iso.org; the pre-1997 series (No. 25 to
    49, III, IV) are scans from the ISO/TC 46 documents page, read on the page
    image (D4 of the 2026-11-30 session), never from OCR alone."""
    for r in LEDGER["rows"]:
        if r["class"] != "iso_primary":
            continue
        c, doc = r["code"], r["doc"]
        assert "align ISO 3166-1 and ISO 3166-2" not in doc["locator"], c
        if doc["urls"][0].startswith("https://www.iso.org/obp/"):
            assert r["quote_ref"].split(" ", 1)[1].split(";")[0] in ("Assign code elements", "Add new entry"), c
            assert doc["urls"] == [f"https://www.iso.org/obp/ui/#iso:code:3166:{c}"]
        elif doc["number"].startswith("VI-"):
            # Series VI (v1.15.3): the overview table's row for the code,
            # read on the page image of the documents-page scan.
            assert c in doc["locator"] and any(
                a in doc["locator"] for a in ("Add new entry", "Assign code elements")), c
            assert r["candidate"] == doc["date"], c
            assert doc["urls"][0] in ("https://www.iso.org/committee/48750.html",
                                      "http://www.iso.org/iso/nl_vi-10_south_sudan.pdf"), c
            assert "page image" in doc["locator"], c
            assert [d["urls"][0] for d in r["more_docs"]] == [f"https://www.iso.org/obp/ui/#iso:code:3166:{c}"], c
        else:
            assert f'new entry "{c}"' in doc["locator"], c
            assert r["candidate"] == doc["date"], c
            if doc["number"].startswith("V-"):
                assert any(u.startswith("https://web.archive.org/web/") and "id_/" in u for u in doc["urls"]), c
            else:
                assert doc["number"].startswith(("No. ", "III-", "IV-")), c
                assert doc["urls"] == ["https://www.iso.org/committee/48750.html"], c
                assert doc["locator"].endswith("(verified on the page image)"), c


PRE_1997 = {
    # Country Code Newsletters (1984-1986): BF by No. 26; the 1986 sheets print
    # "Date 1986-05-05" and "issued 1986-07-14", and the issue date dates the code.
    "BF": ("No. 26", "1984-11-30"), "AW": ("No. 28", "1986-07-14"), "MP": ("No. 32", "1986-07-14"),
    "FM": ("No. 33", "1986-07-14"), "MH": ("No. 34", "1986-07-14"), "PW": ("No. 35", "1986-07-14"),
    "UM": ("No. 37", "1986-07-14"),
    # Series III (3rd edition, 1988) and IV (4th edition, 1993).
    "MM": ("III-1", "1989-12-15"), "EE": ("III-16", "1992-06-15"), "LV": ("III-17", "1992-06-15"),
    "LT": ("III-18", "1992-06-15"), "HR": ("III-26", "1992-06-15"), "AM": ("III-27", "1992-06-15"),
    "GE": ("III-28", "1992-08-28"), "RU": ("III-29", "1992-06-15"), "TM": ("III-30", "1992-06-15"),
    "KZ": ("III-31", "1992-06-15"), "TJ": ("III-33", "1992-06-15"), "UZ": ("III-34", "1992-06-15"),
    "AZ": ("III-35 REV", "1992-06-15"), "MD": ("III-36", "1992-06-15"),
    "BA": ("III-38 or III-39", "1992-09-30"), "SI": ("III-38", "1993-06-15"),
    "SK": ("III-49", "1993-06-15"), "CZ": ("III-50", "1993-06-15"), "YT": ("III-48", "1993-07-12"),
    "GS": ("III-54", "1993-07-23"), "ER": ("III-56", "1993-07-16"), "MK": ("III-57", "1993-07-16"),
    "CD": ("IV-2", "1997-07-14"),
}


def test_the_newsletter_adoptions():
    """Series V: nine codes; the pre-1997 series: 30, each dated by the newsletter that assigns it."""
    got = {r["code"]: (r["doc"]["number"], r["candidate"]) for r in LEDGER["rows"]
           if r["class"] == "iso_primary" and r["verdict"] == "adopted" and r["doc"]["number"]}
    assert got == {"PS": ("V-2", "1999-10-01"), "TL": ("V-5", "2002-05-20"),
                   "CS": ("V-8", "2003-07-23"), "AX": ("V-9", "2004-02-13"),
                   "GG": ("V-11", "2006-03-29"), "IM": ("V-11", "2006-03-29"),
                   "JE": ("V-11", "2006-03-29"), "ME": ("V-12", "2006-09-26"),
                   "RS": ("V-12", "2006-09-26"),
                   # v1.15.3: the series VI newsletter, no longer the OBP.
                   "BL": ("VI-1", "2007-09-21"), "MF": ("VI-1", "2007-09-21"),
                   "BQ": ("VI-8", "2010-12-15"), "CW": ("VI-8", "2010-12-15"),
                   "SX": ("VI-8", "2010-12-15"), "SS": ("VI-10", "2011-08-09"),
                   **PRE_1997}
    ss = _row(LEDGER, "SS")
    assert ss["doc"]["number"] == "VI-10"
    assert ss["more_docs"][0]["date"] == ss["candidate"] == "2011-08-09"


def test_the_withdrawn_cs_entry_takes_its_v8_date():
    """D4: V-8 assigned the new code CS (YU -> CS); the withdrawn CS row is dated by it."""
    cs = [e for e in TREE["countries"]["withdrawn"] if e["alpha_2"] == "CS"][0]
    assert cs["introduced"] == "2003-07-23" == SNAPSHOT["data"]["CS"]


def test_predecessor_bounds_are_inference_only():
    """D7: a bound from a predecessor's ISO page never dates a code."""
    bounded = {r["code"]: r["bound"]["not_before"] for r in LEDGER["rows"] if "bound" in r}
    assert bounded == {**{c: "1992" for c in "AM AZ EE GE KG KZ LT LV MD RU TJ TM UZ".split()},
                       "MM": "1989-12", "CD": "1997-07"}
    for r in LEDGER["rows"]:
        if "bound" not in r:
            continue
        if r["verdict"] == "adopted":
            # The newsletter dates the code; the bound only had to hold (rule 6).
            assert r["class"] == "iso_primary" and r["candidate"] == r["doc"]["date"], r["code"]
            assert r["candidate"][:len(r["bound"]["not_before"])] >= r["bound"]["not_before"], r["code"]
        else:
            assert (r["verdict"], r["current"]) == ("unconfirmed", None), r["code"]
            assert f"not before {r['bound']['not_before']}" in r["reason"], r["code"]


def test_a_decision_date_is_recorded_never_adopted():
    """introduced is the publication date. A decision or release date an ISO
    document states (the 1993-03-19 User Memo's 1992-03-24 meeting; the 1986
    sheets' "Date" beside "issued") is kept as `decided` and never adopted."""
    decided = {}
    for r in LEDGER["rows"]:
        for d in [r["doc"]] + r.get("more_docs", []):
            if d and "decided" in d:
                decided.setdefault(r["code"], set()).add(d["decided"])
                if r["verdict"] == "adopted":
                    assert r["candidate"] != d["decided"], r["code"]
    assert {c for c, s in decided.items() if "1992-03-24" in s} == set("AM AZ GE KG KZ MD RU TJ TM UZ".split())
    assert {c for c, s in decided.items() if "1986-05-05" in s} == set("AW FM MH MP PW UM".split())


def test_kg_is_not_adopted_because_its_newsletter_was_cancelled():
    kg = _row(LEDGER, "KG")
    assert (kg["class"], kg["verdict"], kg["current"]) == ("iso_primary", "unconfirmed", None)
    assert [d["number"] for d in kg["more_docs"]][:1] == ["III-32 Rev."]
