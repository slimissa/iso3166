"""Every currency_codes entry is a code of ISO 4217 List One (v1.14.1).

tests/iso4217_list_one.json holds two facts derived from SIX's List One XML
by tools/gen_iso4217_list_one.py: the publication date and the set of alpha
codes. The XML is not committed. A currency_codes entry that is not in the
fixture fails, unless EXCEPTIONS names it with a reason and an expiry date;
an expired or unused exception fails too.

v1.14.0 held ANG for CW and SX. List One (published 2026-09-17) has XCG for
CURAÇAO and SINT MAARTEN (DUTCH PART) and no ANG; List Three (published
2026-01-01) withdrew ANG for both in 2025-03.
"""
from __future__ import annotations

import copy
import importlib.util
import json
import re
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
FACTS = json.loads((ROOT / "tests" / "iso4217_list_one.json").read_text(encoding="utf-8"))
REG = json.loads((ROOT / "iso3166.json").read_text(encoding="utf-8"))
SNAPSHOT = json.loads((ROOT / "tools" / "iso4217_snapshot.json").read_text(encoding="utf-8"))

# (alpha_2, code) -> {"expires": "YYYY-MM-DD", "reason": "..."}. A finding
# that cannot be fixed yet goes here, never into the fixture. None today.
EXCEPTIONS: dict[tuple[str, str], dict] = {}

_spec = importlib.util.spec_from_file_location(
    "gen_iso4217_list_one", ROOT / "tools" / "gen_iso4217_list_one.py")
gen = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gen)


def violations(registry: dict, facts: dict, exceptions: dict, today: date) -> list[str]:
    """Every problem the guard reports, in a stable order."""
    codes = set(facts["codes"])
    out: list[str] = []
    seen: set[tuple[str, str]] = set()
    for entry in registry["countries"]["active"]:
        for code in entry.get("currency_codes") or []:
            if code in codes:
                continue
            key = (entry["alpha_2"], code)
            exc = exceptions.get(key)
            if exc is None:
                out.append(f"{key[0]}: {code} is not in ISO 4217 List One ({facts['published']})")
                continue
            seen.add(key)
            if date.fromisoformat(exc["expires"]) < today:
                out.append(f"{key[0]}: exception for {code} expired on {exc['expires']}")
    for key, exc in exceptions.items():
        if not (isinstance(exc.get("reason"), str) and exc["reason"].strip()):
            out.append(f"{key[0]}: exception for {key[1]} has no reason")
        if key not in seen:
            out.append(f"{key[0]}: exception for {key[1]} is unused; remove it")
    return out


def _active(registry: dict, alpha_2: str) -> dict:
    return next(e for e in registry["countries"]["active"] if e["alpha_2"] == alpha_2)


# --- the fixture -------------------------------------------------------------

def test_the_fixture_is_list_one_of_2026_09_17():
    assert set(FACTS) == {"published", "codes"}
    assert FACTS["published"] == "2026-09-17"
    assert FACTS["codes"] == sorted(set(FACTS["codes"]))
    assert all(re.fullmatch(r"[A-Z]{3}", c) for c in FACTS["codes"])
    assert "XCG" in FACTS["codes"]
    for withdrawn in ("ANG", "CUC", "USS", "BGN"):  # all in List Three
        assert withdrawn not in FACTS["codes"], withdrawn


# --- the guard ---------------------------------------------------------------

def test_every_currency_code_is_in_list_one():
    assert violations(REG, FACTS, EXCEPTIONS, date.today()) == []


def test_the_guard_fails_on_the_v1_14_0_data():
    old = copy.deepcopy(REG)
    for a2 in ("CW", "SX"):
        _active(old, a2)["currency_codes"] = ["ANG"]
    assert violations(old, FACTS, EXCEPTIONS, date.today()) == [
        "CW: ANG is not in ISO 4217 List One (2026-09-17)",
        "SX: ANG is not in ISO 4217 List One (2026-09-17)",
    ]


def test_an_exception_holds_until_it_expires():
    old = copy.deepcopy(REG)
    _active(old, "CW")["currency_codes"] = ["ANG"]
    exc = {("CW", "ANG"): {"expires": "2027-03-31", "reason": "pending a List One refresh"}}
    assert violations(old, FACTS, exc, date(2027, 3, 31)) == []
    assert violations(old, FACTS, exc, date(2027, 4, 1)) == [
        "CW: exception for ANG expired on 2027-03-31"]


def test_an_exception_needs_a_reason_and_a_use():
    exc = {("CW", "ANG"): {"expires": "2027-03-31", "reason": " "}}
    assert violations(REG, FACTS, exc, date(2027, 1, 1)) == [
        "CW: exception for ANG has no reason",
        "CW: exception for ANG is unused; remove it",
    ]


# --- the data of v1.14.1 -----------------------------------------------------

@pytest.mark.parametrize("alpha_2", ["CW", "SX"])
def test_cw_and_sx_use_xcg_and_cite_list_one(alpha_2):
    e = _active(REG, alpha_2)
    assert e["currency_codes"] == ["XCG"]
    lines = [l for l in e["note"].splitlines() if l.startswith("currency_codes source: ")]
    assert lines == ["currency_codes source: ISO 4217 List One (SIX, ISO 4217 "
                     "Maintenance Agency), published 2026-09-17"]


def test_the_iso4217_snapshot_has_xcg_active_and_ang_withdrawn():
    assert "XCG" in SNAPSHOT["active"] and "ANG" not in SNAPSHOT["active"]
    assert "ANG" in SNAPSHOT["withdrawn"]
    assert SNAPSHOT["meta"]["iso4217_version"] == "1.9.7"


# --- the generator -----------------------------------------------------------

LIST_ONE = """<?xml version="1.0" encoding="UTF-8"?>
<ISO_4217 Pblshd="2026-09-17"><CcyTbl>
<CcyNtry><CtryNm>CURAÇAO</CtryNm><CcyNm>Caribbean Guilder</CcyNm><Ccy>XCG</Ccy></CcyNtry>
<CcyNtry><CtryNm>ANTARCTICA</CtryNm><CcyNm>No universal currency</CcyNm></CcyNtry>
<CcyNtry><CtryNm>ARUBA</CtryNm><CcyNm>Aruban Florin</CcyNm><Ccy>AWG</Ccy></CcyNtry>
<CcyNtry><CtryNm>SINT MAARTEN (DUTCH PART)</CtryNm><CcyNm>Caribbean Guilder</CcyNm><Ccy>XCG</Ccy></CcyNtry>
</CcyTbl></ISO_4217>
"""
LIST_THREE = """<?xml version="1.0" encoding="UTF-8"?>
<ISO_4217 Pblshd="2026-01-01"><HstrcCcyTbl>
<HstrcCcyNtry><CtryNm>CURAÇAO</CtryNm><Ccy>ANG</Ccy><WthdrwlDt>2025-03</WthdrwlDt></HstrcCcyNtry>
</HstrcCcyTbl></ISO_4217>
"""


def test_the_generator_keeps_the_date_and_the_codes_only(tmp_path):
    src = tmp_path / "one.xml"
    src.write_text(LIST_ONE, encoding="utf-8")
    assert gen.facts_from_xml(src) == {"published": "2026-09-17", "codes": ["AWG", "XCG"]}


def test_the_generator_refuses_list_three(tmp_path):
    src = tmp_path / "three.xml"
    src.write_text(LIST_THREE, encoding="utf-8")
    with pytest.raises(gen.UsageError, match="not ISO 4217 List One"):
        gen.facts_from_xml(src)
    assert gen.main(["--check", "--source", str(src), "--output", str(tmp_path / "f.json")]) == 2


def test_the_generator_check_mode(tmp_path):
    src, out = tmp_path / "one.xml", tmp_path / "facts.json"
    src.write_text(LIST_ONE, encoding="utf-8")
    assert gen.main(["--check", "--source", str(src), "--output", str(out)]) == 1  # missing
    assert gen.main(["--source", str(src), "--output", str(out)]) == 0
    assert gen.main(["--check", "--source", str(src), "--output", str(out)]) == 0
    out.write_text(out.read_text(encoding="utf-8").replace("AWG", "ANG"), encoding="utf-8")
    assert gen.main(["--check", "--source", str(src), "--output", str(out)]) == 1
