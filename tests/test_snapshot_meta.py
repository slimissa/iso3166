"""Vendoring metadata of the ISO 4217 snapshot (qlf-sentinel client contract CC-2).

tools/iso4217_snapshot.meta.json carries, in its "meta" object, source,
source_version, vendored_at, review_by and refresh_cadence; review_by is
vendored_at plus one cadence period (tools/cadence.py); every key present
both at the top level and in "meta" has the same value in both; every key
shared by the sibling "meta" and the snapshot's embedded "meta" has the same
value in both; and the sibling's source_version is the embedded
iso4217_version; and (g) the top level pins the upstream: source_commit is
40 lowercase hex and source_sha256 64 lowercase hex, and neither is copied
into "meta". Every tools/*.meta.json, the club and introduced files
included, uses the same cadence vocabulary and the same review_by rule.

Modelled on tests/test_snapshot_meta.py of slimissa/iso10383 at tag v1.1.9
(857cc31). Rules (e) and (f) differ from that model: this snapshot is an
extract with its own embedded meta, not a byte-for-byte copy, so the
sibling is compared with the embedded meta instead of a top-level
source_version.
"""
import json
import re
import shutil
import sys
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TOOLS = ROOT / "tools"
sys.path.insert(0, str(TOOLS))
from cadence import CADENCE_MONTHS, add_months, review_by  # noqa: E402

META = "iso4217_snapshot.meta.json"
SNAPSHOT = "iso4217_snapshot.json"
FIVE = ("source", "source_version", "vendored_at", "review_by", "refresh_cadence")
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")
PINS = (("source_commit", re.compile(r"^[0-9a-f]{40}$"), "40 lowercase hex"),
        ("source_sha256", re.compile(r"^[0-9a-f]{64}$"), "64 lowercase hex"),
        ("snapshot_sha256", re.compile(r"^[0-9a-f]{64}$"), "64 lowercase hex"))


def _iso_date(v):
    if not isinstance(v, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
        return None
    try:
        return date.fromisoformat(v)
    except ValueError:
        return None


def cadence_problems(meta: dict) -> list[str]:
    """Rules (b) and (c): the cadence word and the review_by date."""
    out = []
    cad = meta.get("refresh_cadence")
    if "refresh_cadence" in meta and cad not in CADENCE_MONTHS:
        out.append(f"meta.refresh_cadence {cad!r} not in {sorted(CADENCE_MONTHS)}")
    va, rb = _iso_date(meta.get("vendored_at")), _iso_date(meta.get("review_by"))
    if va and rb and cad in CADENCE_MONTHS:
        want = add_months(va, CADENCE_MONTHS[cad])
        if rb != want:
            out.append(f"meta.review_by {rb} != vendored_at + 1 {cad} period ({want})")
    return out


def problems(meta_path: Path, snapshot_path: Path) -> list[str]:
    """Every rule the sibling meta file breaks; empty when it is valid."""
    doc = json.loads(meta_path.read_text(encoding="utf-8"))
    meta = doc.get("meta")
    if not isinstance(meta, dict):
        return ["no meta object"]
    out = []
    # (a) the five keys and their types
    for k in FIVE:
        if k not in meta:
            out.append(f"meta lacks {k}")
    if "source" in meta and not isinstance(meta["source"], str):
        out.append("meta.source is not a string")
    if "source_version" in meta and not (isinstance(meta["source_version"], str)
                                         and SEMVER.match(meta["source_version"])):
        out.append("meta.source_version is not SemVer")
    for k in ("vendored_at", "review_by"):
        if k in meta and _iso_date(meta[k]) is None:
            out.append(f"meta.{k} is not a YYYY-MM-DD date")
    # (b) cadence vocabulary, (c) review_by = vendored_at + 1 period
    out += cadence_problems(meta)
    # (d) top-level and "meta" copies agree
    for k in sorted(set(meta) & (set(doc) - {"meta"})):
        if doc[k] != meta[k]:
            out.append(f"{k}: top level {doc[k]!r} != meta {meta[k]!r}")
    # (e) sibling "meta" and the snapshot's embedded "meta" agree
    embedded = json.loads(snapshot_path.read_text(encoding="utf-8")).get("meta")
    if not isinstance(embedded, dict):
        return out + ["snapshot has no embedded meta object"]
    for k in sorted(set(meta) & set(embedded)):
        if meta[k] != embedded[k]:
            out.append(f"{k}: sibling meta {meta[k]!r} != embedded meta {embedded[k]!r}")
    # (f) the sibling names the vendored version
    if meta.get("source_version") != embedded.get("iso4217_version"):
        out.append(f"meta.source_version {meta.get('source_version')!r} != "
                   f"embedded iso4217_version {embedded.get('iso4217_version')!r}")
    # (g) the upstream pins, top level only
    for key, pattern, what in PINS:
        if key not in doc:
            out.append(f"{key} is missing at the top level")
        elif not (isinstance(doc[key], str) and pattern.match(doc[key])):
            out.append(f"{key} {doc[key]!r} is not {what}")
        if key in meta:
            out.append(f"{key} belongs at the top level, not in meta (Sentinel CC-2)")
    return out


def test_iso4217_sibling_meta_satisfies_cc2_and_the_cadence_rule():
    assert problems(TOOLS / META, TOOLS / SNAPSHOT) == []


def test_iso4217_sibling_meta_values():
    meta = json.loads((TOOLS / META).read_text(encoding="utf-8"))["meta"]
    assert (meta["refresh_cadence"], meta["vendored_at"], meta["review_by"]) == \
        ("quarterly", "2026-12-26", "2027-03-26")


ALL_META = sorted(p.name for p in TOOLS.glob("*.meta.json"))


def test_every_sibling_meta_file_is_found():
    assert ALL_META == [
        "customs_union_snapshot.meta.json", "eea_membership_snapshot.meta.json",
        "eu_membership_snapshot.meta.json", "eurozone_membership_snapshot.meta.json",
        "introduced_snapshot.meta.json", "iso4217_snapshot.meta.json",
    ]


@pytest.mark.parametrize("name", ALL_META)
def test_every_sibling_meta_file_follows_the_cadence_rule(name):
    """One vocabulary for every tools/*.meta.json, and review_by = vendored_at + 1 period."""
    meta = json.loads((TOOLS / name).read_text(encoding="utf-8"))["meta"]
    for k in ("vendored_at", "review_by", "refresh_cadence"):
        assert k in meta, f"{name}: meta lacks {k}"
    assert cadence_problems(meta) == [], name


@pytest.mark.parametrize("start, n, end", [
    ("2026-11-21", 3, "2027-02-21"),
    ("2026-11-23", 12, "2027-11-23"),
    ("2026-11-30", 3, "2027-02-28"),   # clamped
    ("2027-11-30", 3, "2028-02-29"),   # clamped, leap year
    ("2026-01-31", 1, "2026-02-28"),   # clamped
    ("2026-12-15", 1, "2027-01-15"),   # year rollover
])
def test_add_months(start, n, end):
    assert add_months(date.fromisoformat(start), n) == date.fromisoformat(end)


def test_review_by_refuses_a_word_outside_the_vocabulary():
    assert review_by("2026-11-21", "quarterly") == "2027-02-21"
    with pytest.raises(ValueError, match="not in"):
        review_by("2026-11-21", "annual")


# --- negative tests: each rule on a broken copy of the real files ------------

def _copy(tmp_path):
    m, s = tmp_path / META, tmp_path / SNAPSHOT
    shutil.copy2(TOOLS / META, m)
    shutil.copy2(TOOLS / SNAPSHOT, s)
    return m, s


def _edit(path, change):
    doc = json.loads(path.read_text(encoding="utf-8"))
    change(doc)
    path.write_text(json.dumps(doc, indent=2), encoding="utf-8")


def test_unbroken_copy_passes(tmp_path):
    assert problems(*_copy(tmp_path)) == []


# The committed dates the messages below quote, read from the meta file so a
# re-vendor moves them (the pin is test_iso4217_sibling_meta_values above).
_VA = json.loads((TOOLS / META).read_text(encoding="utf-8"))["meta"]["vendored_at"]
_RB = json.loads((TOOLS / META).read_text(encoding="utf-8"))["meta"]["review_by"]


@pytest.mark.parametrize("target, change, expect", [
    ("meta", lambda d: d.pop("meta"), "no meta object"),
    ("meta", lambda d: d["meta"].pop("vendored_at"), "meta lacks vendored_at"),
    ("meta", lambda d: d["meta"].update(source=7), "meta.source is not a string"),
    ("meta", lambda d: d["meta"].update(source_version="1.9"), "meta.source_version is not SemVer"),
    ("meta", lambda d: d["meta"].update(review_by="2027-02-30"), "meta.review_by is not a YYYY-MM-DD date"),
    ("meta", lambda d: d["meta"].update(refresh_cadence="annual"), "not in ['monthly', 'quarterly', 'yearly']"),
    ("meta", lambda d: d["meta"].update(review_by="2027-10-25"), f"!= vendored_at + 1 quarterly period ({_RB})"),
    ("meta", lambda d: d.update(vendored_at="2026-11-20"), f"vendored_at: top level '2026-11-20' != meta '{_VA}'"),
    ("snapshot", lambda d: d["meta"].update(review_by="2027-10-25"),
     f"review_by: sibling meta '{_RB}' != embedded meta '2027-10-25'"),
    ("snapshot", lambda d: d["meta"].update(iso4217_version="1.9.4"),
     "!= embedded iso4217_version '1.9.4'"),
    ("meta", lambda d: d.pop("source_commit"), "source_commit is missing at the top level"),
    ("meta", lambda d: d.update(source_sha256="3834BE76"), "source_sha256 '3834BE76' is not 64 lowercase hex"),
    ("meta", lambda d: d["meta"].update(source_commit=d["source_commit"]),
     "source_commit belongs at the top level, not in meta"),
], ids=["a-no-meta", "a-missing-key", "a-source-type", "a-semver", "a-date",
        "b-cadence", "c-review-by", "d-copies-differ", "e-embedded-drift", "f-version",
        "g-no-commit", "g-sha256-format", "g-pin-in-meta"])
def test_each_rule_is_enforced(tmp_path, target, change, expect):
    m, s = _copy(tmp_path)
    _edit(m if target == "meta" else s, change)
    found = problems(m, s)
    assert any(expect in p for p in found), found


@pytest.mark.parametrize("change, expect", [
    (lambda m: m.update(refresh_cadence="annual"), "not in ['monthly', 'quarterly', 'yearly']"),
    (lambda m: m.update(review_by="2027-10-30"), "!= vendored_at + 1 yearly period (2027-10-29)"),
], ids=["b-annual-refused", "c-yearly-date"])
def test_the_cadence_rule_is_enforced_on_a_club_meta_copy(tmp_path, change, expect):
    m = tmp_path / "eu_membership_snapshot.meta.json"
    shutil.copy2(TOOLS / m.name, m)
    _edit(m, lambda d: change(d["meta"]))
    meta = json.loads(m.read_text(encoding="utf-8"))["meta"]
    assert any(expect in p for p in cadence_problems(meta)), cadence_problems(meta)


# --- every tools/*_snapshot.json: one cadence vocabulary ---------------------
#
# The cadence comes from the sibling .meta.json when there is one, else from
# the snapshot's embedded meta; when both carry it they must agree. A cadence
# in CADENCE_MONTHS needs review_by = vendored date + 1 period. "closed" is
# the one other value: it needs review_by "closed" and a closed_reason.

ALL_SNAPSHOTS = sorted(p.name for p in TOOLS.glob("*_snapshot.json"))
VENDORED_KEYS = ("vendored_at", "accessed_at", "generated", "extracted_at")


def effective_meta(snapshot: Path) -> dict:
    """cadence, review_by, vendored date and closed_reason of one snapshot."""
    embedded = json.loads(snapshot.read_text(encoding="utf-8")).get("meta") or {}
    sib_path = snapshot.with_name(snapshot.name.replace(".json", ".meta.json"))
    sibling = json.loads(sib_path.read_text(encoding="utf-8")).get("meta", {}) if sib_path.exists() else {}
    src = sibling or embedded
    vendored = next((str(src[k])[:10] for k in VENDORED_KEYS if src.get(k)), None)
    disagree = [k for k in ("refresh_cadence", "review_by")
                if k in sibling and k in embedded and sibling[k] != embedded[k]]
    return {"refresh_cadence": src.get("refresh_cadence"), "review_by": src.get("review_by"),
            "vendored": vendored, "closed_reason": src.get("closed_reason"), "disagree": disagree}


def snapshot_cadence_problems(m: dict) -> list[str]:
    out = [f"sibling and embedded meta disagree on {k}" for k in m["disagree"]]
    cad, rb = m["refresh_cadence"], m["review_by"]
    if cad == "closed":
        if rb != "closed":
            out.append(f"refresh_cadence closed needs review_by 'closed', not {rb!r}")
        if not (isinstance(m["closed_reason"], str) and m["closed_reason"].strip()):
            out.append("refresh_cadence closed needs a closed_reason")
        return out
    if cad not in CADENCE_MONTHS:
        return out + [f"refresh_cadence {cad!r} not in {sorted(CADENCE_MONTHS)} or 'closed'"]
    va, rbd = _iso_date(m["vendored"]), _iso_date(rb)
    if va is None:
        return out + ["no vendored date (" + ", ".join(VENDORED_KEYS) + ")"]
    want = add_months(va, CADENCE_MONTHS[cad])
    if rbd != want:
        out.append(f"review_by {rb} != vendored {va} + 1 {cad} period ({want})")
    return out


def test_every_snapshot_is_found():
    assert len(ALL_SNAPSHOTS) == 12, ALL_SNAPSHOTS


@pytest.mark.parametrize("name", ALL_SNAPSHOTS)
def test_every_snapshot_uses_the_cadence_vocabulary(name):
    assert snapshot_cadence_problems(effective_meta(TOOLS / name)) == [], name


@pytest.mark.parametrize("change, expect", [
    (lambda m: m.pop("closed_reason"), "needs a closed_reason"),
    (lambda m: m.update(closed_reason="  "), "needs a closed_reason"),
    (lambda m: m.update(review_by="2027-09-23"), "needs review_by 'closed'"),
    (lambda m: m.update(refresh_cadence="rare", review_by="2027-09-23"), "'rare' not in"),
    (lambda m: m.update(refresh_cadence="annual", review_by="2027-09-23"), "'annual' not in"),
    (lambda m: m.update(refresh_cadence="yearly", review_by="2027-09-27"),
     "review_by 2027-09-27 != vendored 2026-09-23 + 1 yearly period (2027-09-23)"),
], ids=["closed-no-reason", "closed-blank-reason", "closed-dated", "rare", "annual", "yearly-wrong-date"])
def test_the_snapshot_rule_is_enforced_on_an_m49_copy(tmp_path, change, expect):
    s = tmp_path / "m49_subregion_snapshot.json"
    shutil.copy2(TOOLS / s.name, s)
    assert snapshot_cadence_problems(effective_meta(s)) == []
    _edit(s, lambda d: change(d["meta"]))
    found = snapshot_cadence_problems(effective_meta(s))
    assert any(expect in p for p in found), found


def test_sibling_and_embedded_cadence_must_agree(tmp_path):
    for n in ("eu_membership_snapshot.json", "eu_membership_snapshot.meta.json"):
        shutil.copy2(TOOLS / n, tmp_path / n)
    s = tmp_path / "eu_membership_snapshot.json"
    assert snapshot_cadence_problems(effective_meta(s)) == []
    _edit(s, lambda d: d["meta"].update(refresh_cadence="quarterly"))
    assert "sibling and embedded meta disagree on refresh_cadence" in snapshot_cadence_problems(effective_meta(s))
