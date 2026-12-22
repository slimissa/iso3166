"""Every README sentence that counts `introduced` values carries the tree's numbers.

The numbers are computed here from iso3166.json, tools/introduced_evidence.json
and tools/introduced_snapshot.json: how many active entries are dated, how
many an ISO document dates (and by which kind of document), how many rest on
the 1974 list, how many rows are inference or lead_only, and the nulls. Each
README sentence that states one of them is listed below by a phrase that
finds it, with the numbers it must carry; a guard then fails on any other
"N of M `introduced`" sentence, so a new one cannot drift unpinned.
"""
from __future__ import annotations

import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")


def _load(rel: str):
    return json.loads((ROOT / rel).read_text(encoding="utf-8"))


def numbers() -> dict[str, int]:
    reg = _load("iso3166.json")["countries"]
    active = reg["active"]
    codes = {e["alpha_2"] for e in active}
    rows = _load("tools/introduced_evidence.json")["rows"]
    counts = _load("tools/introduced_snapshot.json")["meta"]["counts"]
    adopted = [r for r in rows if r["verdict"] == "adopted"]
    adopted_active = [r for r in adopted if r["code"] in codes]

    def kind(r: dict) -> str:
        title = r["doc"]["title"]
        if re.search(r"Newsletter VI-\d", title):
            return "series_vi"
        if re.search(r"Newsletter V-\d", title):
            return "series_v"
        return "early"

    kinds = Counter(kind(r) for r in adopted_active)
    classes = Counter((r["class"], r["verdict"]) for r in rows)
    n = {
        "active": len(active),
        "dated": sum(1 for e in active if e.get("introduced")),
        "null": sum(1 for e in active if not e.get("introduced")),
        "iso_active": len(adopted_active),
        "iso_all": len(adopted),
        "iso_unconfirmed": classes[("iso_primary", "unconfirmed")],
        "early": kinds["early"],
        "series_v": kinds["series_v"],
        "series_vi": kinds["series_vi"],
        "list_1974": counts["active_from_1974_list"],
        "wikipedia": counts["active_from_data"],
        "inference": sum(v for (c, _), v in classes.items() if c == "inference"),
        "lead_only": sum(v for (c, _), v in classes.items() if c == "lead_only"),
        "quarantined": counts["active_null_quarantined"],
        "silent": counts["active_null_source_silent"],
        "not_assigned": counts["active_null_not_assigned"],
    }
    # The tree's own arithmetic, so a number here cannot be wrong on its own.
    assert n["dated"] == n["iso_active"] + n["list_1974"] + n["wikipedia"]
    assert n["iso_active"] == n["early"] + n["series_v"] + n["series_vi"]
    assert n["null"] == n["quarantined"] + n["silent"] + n["not_assigned"]
    assert n["wikipedia"] == 0, "a Wikipedia date is back: the README says none comes from it"
    return n


def sentence(anchor: str) -> str:
    """The README line holding ANCHOR, which must be unique."""
    lines = [l for l in README.splitlines() if anchor in l]
    assert len(lines) == 1, (anchor, len(lines))
    return lines[0]


def expectations(n: dict[str, int]) -> dict[str, list[str]]:
    return {
        # Section 2
        "Not every field is first-party.": [
            f"{n['list_1974']} of the {n['dated']} dated `introduced` values on a maintainer-supplied 1974 list",
            f"{n['iso_active']} `introduced` dates come from ISO's own documents"],
        # Section 6: the field reference and the coverage note
        "| `introduced` | date or null |": [f"| {n['null']} |"],
        "The 47 nulls of `introduced`".replace("47", str(n["null"])): [
            f"({n['quarantined']} quarantined, {n['silent']} source-silent, {n['not_assigned']} not officially assigned)"],
        # Section 7
        "Of 252 active entries, **".replace("252", str(n["active"])): [
            f"**{n['dated']} are dated and {n['null']} are null**"],
        "| Dated from an ISO document |": [f"| {n['iso_active']} | {n['early']} codes by the pre-1997"],
        "| Dated from the 1974 list |": [f"| {n['list_1974']} |"],
        "| Null, **quarantined** |": [f"| {n['quarantined']} |"],
        "| Null, **source silent** |": [f"| {n['silent']} |"],
        "Each of the 277 snapshot keys": [
            f"{n['iso_all']} `iso_primary` adopted ({n['iso_active']} active codes and withdrawn `CS`)",
            f"{n['iso_unconfirmed']} `iso_primary` unconfirmed",
            f"{n['inference']} `inference` (the {n['list_1974']} dates of the 1974 list",
            f"{n['lead_only']} `lead_only`"],
        "| `introduced_snapshot.json` | `introduced` |": [
            f"{n['iso_active']} active codes and the withdrawn `CS`",
            f"{n['early']} by an ISO 3166 newsletter of 1984 to 1997",
            f"{n['series_v']} and `CS` by an ISO 3166-1 newsletter of series V",
            f"{n['series_vi']} by an ISO 3166-1 newsletter of series VI",
            f"{n['list_1974']} codes: a maintainer-supplied 1974 list", "dates none"],
        "Wikipedia is an explicit, documented exception": [
            f"ISO's own documents date {n['iso_active']} active codes and the withdrawn `CS`",
            f"{n['early']} are dated by the ISO 3166 newsletter that adds them",
            f"{n['series_v']}, and `CS`, by the ISO 3166-1 newsletter of series V",
            f"{n['series_vi']} by the ISO 3166-1 newsletter of series VI that assigns them",
            f"The other {n['list_1974']} dated codes rest on the maintainer-supplied 1974 list",
            "no date comes from Wikipedia",
            "historical newsletters (its reply of 2026-12-01)",
            "INNORPI was asked on 2026-11-30"],
        "- `introduced` is null for": [f"null for {n['null']} active entries"],
        # Section 19, 20 and the FAQ
        "**Source discipline.**": [f"({n['list_1974']} of {n['dated']}; [Section 7]"],
        "**`introduced` is null for": [
            f"null for {n['null']} of {n['active']} active entries",
            f"{n['quarantined']} quarantined", f"{n['silent']} source-silent",
            f"{n['not_assigned']} not officially assigned"],
        "- **The club data and": [
            f"{n['list_1974']} of the {n['dated']} `introduced` dates are not first-party",
            f"{n['iso_active']} `introduced` dates come from ISO's own documents"],
        "No source gave a date the registry can defend.": [
            f"{n['quarantined']} are quarantined", f"{n['silent']} are source-silent",
            f"{n['not_assigned']} (`EU`, `UK`, `XK`)"],
    }


def test_each_counting_sentence_carries_the_trees_numbers():
    n = numbers()
    problems = []
    for anchor, wanted in expectations(n).items():
        line = sentence(anchor)
        problems += [f"{anchor!r} lacks {w!r}" for w in wanted if w not in line]
    assert not problems, "\n".join(problems)


def test_no_other_n_of_m_introduced_sentence():
    """Every "N of M `introduced`" or "N of M dated" in the README is N=1974 list, M=dated."""
    n = numbers()
    pairs = re.findall(r"(\d+) of (?:the )?(\d+)(?: dated)? `introduced`", README)
    pairs += re.findall(r"confirms \((\d+) of (\d+);", README)
    assert pairs, "the guard found nothing to check"
    assert set(pairs) == {(str(n["list_1974"]), str(n["dated"]))}, pairs


def test_no_retired_figure_remains():
    for stale in ("of the 176", "170 of 176", "Fourteen `introduced`",
                  "fourteen `introduced`", "date 14 active codes", "which ISO has been asked for"):
        assert stale not in README, stale
