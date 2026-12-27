"""currency_codes must be circulating currencies.

Since slimissa/iso4217 v2.0.0 its `active` list is exactly List One: it also
holds funds (BOV), the X-codes of precious metals (XAU), supranational and
bond-market units, the test code XTS and XXX ("no currency"). The vendored
snapshot keeps each active code's `classification`, and tools/validate.py
layer 4 accepts a currency_codes value only when it is `circulating`.

- the snapshot's map names exactly the active codes, with values of the
  schema's enum, the same tuple in the generator and the checker;
- every currency_codes value in iso3166.json is circulating (no data change);
- one mutation per non-circulating class present in iso4217 v2.0.0 (BOV fund,
  XAU precious_metal, XTS testing, XXX no_currency, XBA bond_market_unit,
  XDR supranational_unit, VED indexation) is rejected by layer 4, naming the
  code and its class;
- fail closed: a snapshot without the map, a code in use missing from it, or
  a value outside the enum ("foo") fails layer 4 and the checker, never a
  pass; "circulating" is the only accepted value;
- check_iso4217_snapshot.py refuses a partial, extended or unknown-valued map;
- the generator refuses a source active entry without a classification (exit 2);
- --at-latest's content_diff names a changed classification.
"""
import copy
import json
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import check_iso4217_snapshot as chk  # noqa: E402
import gen_iso4217_snapshot as gen  # noqa: E402
import validate  # noqa: E402

SNAPSHOT_PATH = ROOT / "tools" / "iso4217_snapshot.json"
SNAPSHOT = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
REGISTRY = json.loads((ROOT / "iso3166.json").read_text(encoding="utf-8"))


def _codes_used(reg) -> set[str]:
    return {c for section in ("active", "withdrawn")
            for e in reg["countries"].get(section, []) for c in e.get("currency_codes") or []}


def _layer4(reg, snapshot_path=SNAPSHOT_PATH):
    return validate.layer_cross_reference(reg, snapshot_path=snapshot_path)


def test_the_map_names_exactly_the_active_codes():
    cls = SNAPSHOT["classification"]
    assert set(cls) == set(SNAPSHOT["active"]) and len(cls) == SNAPSHOT["meta"]["count_active"]
    assert set(cls.values()) <= set(gen.CLASSIFICATIONS)
    assert gen.CLASSIFICATIONS == chk.CLASSIFICATIONS == validate.ISO4217_CLASSIFICATIONS
    assert chk.classification_problems(SNAPSHOT) == []


def test_every_code_in_use_is_circulating():
    cls = SNAPSHOT["classification"]
    used = _codes_used(REGISTRY)
    assert len(used) == 153
    assert {c: cls[c] for c in used if cls[c] != "circulating"} == {}
    r = _layer4(REGISTRY)
    assert r.errors == [] and any("circulating" in n for n in r.notes)


# slimissa/iso4217 v2.0.0 schema.json,
# definitions.activeCurrency.properties.classification.enum
ENUM_AT_V2_0_0 = ("circulating", "fund", "settlement", "indexation", "precious_metal",
                  "supranational_unit", "bond_market_unit", "testing", "no_currency")

# One code per non-circulating class present in iso4217 v2.0.0 (`settlement`
# is in the enum but no v2.0.0 code carries it).
MUTANTS = [("BOV", "fund"), ("XAU", "precious_metal"), ("XTS", "testing"),
           ("XXX", "no_currency"), ("XBA", "bond_market_unit"),
           ("XDR", "supranational_unit"), ("VED", "indexation")]


def test_the_tuple_is_the_v2_0_0_enum():
    assert validate.ISO4217_CLASSIFICATIONS == ENUM_AT_V2_0_0
    assert SNAPSHOT["meta"]["iso4217_version"] == "2.0.0", "re-vendored: re-read the enum"


def test_the_mutants_cover_every_non_circulating_class_present():
    present = set(SNAPSHOT["classification"].values()) - {"circulating"}
    assert {k for _, k in MUTANTS} == present and len(MUTANTS) == 7


def _with_code(code):
    reg = copy.deepcopy(REGISTRY)
    entry = next(e for e in reg["countries"]["active"] if e.get("currency_codes"))
    entry["currency_codes"] = list(entry["currency_codes"]) + [code]
    return reg


@pytest.mark.parametrize("code, klass", MUTANTS)
def test_a_non_circulating_code_is_rejected(code, klass):
    assert SNAPSHOT["classification"][code] == klass, "mutant target moved"
    r = _layer4(_with_code(code))
    assert any(f"not circulating" in e and f"{code} ({klass})" in e for e in r.errors), r.errors


def test_the_validator_cli_rejects_it(tmp_path):
    reg = copy.deepcopy(REGISTRY)
    entry = next(e for e in reg["countries"]["active"] if e.get("currency_codes"))
    entry["currency_codes"] = list(entry["currency_codes"]) + ["XTS"]
    path = tmp_path / "iso3166.json"
    path.write_text(json.dumps(reg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    r = subprocess.run([sys.executable, str(ROOT / "tools" / "validate.py"), str(path)],
                       capture_output=True, text=True)
    assert r.returncode != 0
    assert "XTS (testing)" in r.stdout + r.stderr


def test_a_snapshot_without_the_map_fails(tmp_path):
    snap = copy.deepcopy(SNAPSHOT)
    del snap["classification"]
    path = tmp_path / "iso4217_snapshot.json"
    path.write_text(json.dumps(snap), encoding="utf-8")
    r = _layer4(REGISTRY, snapshot_path=path)
    assert any("no classification map" in e for e in r.errors), r.errors


def _snapshot_file(tmp_path, mutate):
    snap = copy.deepcopy(SNAPSHOT)
    mutate(snap)
    path = tmp_path / "iso4217_snapshot.json"
    path.write_text(json.dumps(snap), encoding="utf-8")
    return path


def test_a_code_in_use_missing_from_the_map_fails_closed(tmp_path):
    used = sorted(_codes_used(REGISTRY))[0]
    path = _snapshot_file(tmp_path, lambda s: s["classification"].pop(used))
    r = _layer4(REGISTRY, snapshot_path=path)
    assert any("not circulating" in e and f"{used} (no classification)" in e
               for e in r.errors), r.errors
    assert not any("all present in snapshot and circulating" in n for n in r.notes)
    snap = json.loads(path.read_text(encoding="utf-8"))
    assert any(f"lacks active codes: {used}" in p for p in chk.classification_problems(snap))


def test_an_unknown_value_fails_closed(tmp_path):
    used = sorted(_codes_used(REGISTRY))[0]
    path = _snapshot_file(tmp_path, lambda s: s["classification"].update({used: "foo"}))
    r = _layer4(REGISTRY, snapshot_path=path)
    assert any("outside the ISO 4217 enum" in e and f"{used} ('foo')" in e for e in r.errors), r.errors
    assert any(f"{used} (foo)" in e and "not circulating" in e for e in r.errors), r.errors
    snap = json.loads(path.read_text(encoding="utf-8"))
    assert any(f"{used} ('foo')" in p for p in chk.classification_problems(snap))


def test_an_unknown_value_on_a_code_not_in_use_still_fails(tmp_path):
    path = _snapshot_file(tmp_path, lambda s: s["classification"].update(XAU="foo"))
    r = _layer4(REGISTRY, snapshot_path=path)
    assert any("XAU ('foo')" in e for e in r.errors), r.errors


@pytest.mark.parametrize("mutate, expect", [
    (lambda s: s["classification"].pop("EUR"), "classification lacks active codes: EUR"),
    (lambda s: s["classification"].update(QQQ="circulating"), "names codes not in active: QQQ"),
    (lambda s: s["classification"].update(EUR="currency"), "EUR ('currency')"),
    (lambda s: s.update(classification=["EUR"]), "missing or not an object"),
])
def test_the_checker_refuses_a_bad_map(mutate, expect):
    snap = copy.deepcopy(SNAPSHOT)
    mutate(snap)
    problems = chk.classification_problems(snap)
    assert any(expect in p for p in problems), problems


def test_the_generator_refuses_a_source_without_classification(tmp_path):
    source = {"meta": {"version": SNAPSHOT["meta"]["iso4217_version"],
                       "updated": SNAPSHOT["meta"]["iso4217_updated"]},
              "currencies": {"active": [{"code": c, "classification": SNAPSHOT["classification"][c]}
                                        for c in SNAPSHOT["active"]],
                             "withdrawn": [{"code": c} for c in SNAPSHOT["withdrawn"]]}}
    del source["currencies"]["active"][0]["classification"]
    path = tmp_path / "iso4217.json"
    path.write_text(json.dumps(source), encoding="utf-8")
    with pytest.raises(SystemExit) as exc:
        gen.build_snapshot(path)
    assert exc.value.code == 2


def test_content_diff_names_a_changed_classification():
    new = copy.deepcopy(SNAPSHOT)
    new["classification"]["XAU"] = "circulating"
    assert gen.content_diff(SNAPSHOT, new) == ["  classification: XAU precious_metal -> circulating"]
