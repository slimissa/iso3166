"""Mutants for the v1.14.1 XCG change and its guard; every one must be killed.

Each case copies the files tests/test_currency_codes_in_list_one.py reads
(iso3166.json, tools/iso4217_snapshot.json, tests/iso4217_list_one.json,
tools/gen_iso4217_list_one.py and the test itself) into a temporary tree,
applies ONE mutation, runs that test file there, and requires it to fail.
The unmutated copy must pass, so a kill is never a broken copy. A mutation
whose target is missing fails the case loudly instead of passing vacuously
(the pattern of tests/test_changelog_unreleased.py).

D* mutate the data of the change (fix 1); G* mutate the guard (fix 2).
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
GUARD = "tests/test_currency_codes_in_list_one.py"
FILES = ("iso3166.json", "tools/iso4217_snapshot.json", "tests/iso4217_list_one.json",
         "tools/gen_iso4217_list_one.py", GUARD)


def _copy(tmp: Path) -> Path:
    for rel in FILES:
        (tmp / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / rel, tmp / rel)
    return tmp


def _run(tree: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", "-x",
         str(tree / GUARD)], capture_output=True, text=True, cwd=tree)


# --- mutation helpers ----------------------------------------------------------

def _text(rel: str, old: str, new: str):
    def apply(tree: Path) -> None:
        p = tree / rel
        src = p.read_text(encoding="utf-8")
        assert src.count(old) == 1, f"mutant target not found once in {rel}: {old[:80]!r}"
        p.write_text(src.replace(old, new), encoding="utf-8")
    return apply


def _json(rel: str, change):
    def apply(tree: Path) -> None:
        p = tree / rel
        doc = json.loads(p.read_text(encoding="utf-8"))
        change(doc)
        p.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return apply


def _entry(doc: dict, alpha_2: str) -> dict:
    return next(e for e in doc["countries"]["active"] if e["alpha_2"] == alpha_2)


def _set_cc(alpha_2: str, codes: list[str]):
    def change(doc: dict) -> None:
        e = _entry(doc, alpha_2)
        assert e["currency_codes"] == ["XCG"], "mutant target moved"
        e["currency_codes"] = codes
    return _json("iso3166.json", change)


def _note_back_to_obp(doc: dict) -> None:
    e = _entry(doc, "SX")
    old = "currency_codes source: ISO 4217 List One (SIX, ISO 4217 Maintenance Agency), published 2026-09-17"
    assert old in e["note"], "mutant target moved"
    e["note"] = e["note"].replace(old, "currency_codes source: https://www.iso.org/obp/ui/#iso:code:3166:SX")


def _drop_xcg_from_snapshot(doc: dict) -> None:
    assert "XCG" in doc["active"], "mutant target moved"
    doc["active"].remove("XCG")


def _snapshot_version(doc: dict) -> None:
    assert doc["meta"]["iso4217_version"] == "1.9.7", "mutant target moved"
    doc["meta"]["iso4217_version"] = "1.9.5"


def _poison_fixture(doc: dict) -> None:
    assert "ANG" not in doc["codes"], "mutant target moved"
    doc["codes"] = sorted(doc["codes"] + ["ANG"])


def _fixture_date(doc: dict) -> None:
    assert doc["published"] == "2026-09-17", "mutant target moved"
    doc["published"] = "2026-01-01"


MUTANTS = {
    # fix 1: the data
    "D1-cw-back-to-ANG": _set_cc("CW", ["ANG"]),
    "D2-sx-back-to-ANG": _set_cc("SX", ["ANG"]),
    "D3-cw-ANG-and-XCG": _set_cc("CW", ["ANG", "XCG"]),
    "D4-cw-no-currency": _set_cc("CW", []),
    "D5-sx-source-back-to-OBP": _json("iso3166.json", _note_back_to_obp),
    "D6-snapshot-without-XCG": _json("tools/iso4217_snapshot.json", _drop_xcg_from_snapshot),
    "D7-snapshot-still-1.9.5": _json("tools/iso4217_snapshot.json", _snapshot_version),
    # fix 2: the fixture, the guard, the generator
    "G1-fixture-gains-ANG": _json("tests/iso4217_list_one.json", _poison_fixture),
    "G2-fixture-wrong-date": _json("tests/iso4217_list_one.json", _fixture_date),
    "G3-guard-accepts-everything": _text(
        GUARD, "            if code in codes:\n", "            if True:\n"),
    "G4-expiry-off-by-one": _text(
        GUARD, 'if date.fromisoformat(exc["expires"]) < today:',
        'if date.fromisoformat(exc["expires"]) <= today:'),
    "G5-exceptions-never-expire": _text(
        GUARD, 'if date.fromisoformat(exc["expires"]) < today:', "if False:"),
    "G6-unused-exception-ignored": _text(GUARD, "if key not in seen:", "if False:"),
    "G7-reason-not-required": _text(
        GUARD, 'if not (isinstance(exc.get("reason"), str) and exc["reason"].strip()):',
        "if False:"),
    "G8-generator-reads-list-three": _text(
        "tools/gen_iso4217_list_one.py", '    table = root.find("CcyTbl")\n',
        '    table = root.find("CcyTbl")\n'
        '    table = table if table is not None else root.find("HstrcCcyTbl")\n'),
    "G9-generator-drops-the-date": _text(
        "tools/gen_iso4217_list_one.py", 'return {"published": published, "codes": sorted(codes)}',
        'return {"published": "", "codes": sorted(codes)}'),
    "G10-check-mode-always-ok": _text(
        "tools/gen_iso4217_list_one.py", "        if current != text:\n", "        if False:\n"),
}


def test_the_unmutated_copy_passes(tmp_path):
    r = _run(_copy(tmp_path))
    assert r.returncode == 0, r.stdout[-2000:] + r.stderr[-2000:]


@pytest.mark.parametrize("name", sorted(MUTANTS))
def test_every_mutant_is_killed(tmp_path, name):
    tree = _copy(tmp_path)
    MUTANTS[name](tree)
    r = _run(tree)
    assert r.returncode == 1, f"mutant {name} survived (exit {r.returncode}):\n{r.stdout[-2000:]}"
