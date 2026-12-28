#!/usr/bin/env python3
"""
tools/check_docs_match_tree.py

Verify that specific claims in the prose docs match the tree, so the
next release cannot drift them silently.

Checks:
  (a) README.md "N checks run in sequence" == release gate size
      (non-blank lines of the gate subshell in scripts/release.sh).
  (b) README.md "N CI jobs" (every occurrence) and CONTRIBUTING.md
      "runs N jobs" == jobs in .github/workflows/validate.yml.
  (c) docs/ENRICHMENT.md "<number> enriched fields" == 1 (official_name)
      + the fields in tools/enrich_field.py FIELDS; and the doc has a
      section for each of those fields.
  (d) docs/PROVENANCE.md "current as of vX.Y" matches VERSION (major.minor).
  (e) CONTRIBUTING.md "As of vX.Y" matches VERSION (major.minor).
  (f) docs/LAYERS.md mentions every top-level *.parquet file.
  (g) CONTRIBUTING.md names every CI job id.
  (i) README.md "N auxiliary checks" == rows of its auxiliary-check table,
      and every tools/check_*.py is a row of that table.
  (h) LAYERS.md names every generator that release.sh step 2 runs.
  (j) ENRICHMENT.md names every entry whose subregion is null.
  (o) v1.12.6: the validator's layer count. validate.py's LAYER_NAMES, its
      `def layer_*` functions, the README layer table and the README's
      "Summary: N OK" line all give the same N.
  (p) v1.15.11: the entry counts, computed from iso3166.json. The README's
      at-a-glance active and withdrawn rows, the structure sentence, the JSON
      example's count_active/count_withdrawn, the export "Rows are ... (A + W)"
      sentence, the null-`introduced` sentences and the fields per entry.
      "Withdrawn entries" (30) and "withdrawn-only codes" (25, the withdrawn
      codes that are not also active) are different numbers.
  (q) v1.15.11: every "N withdrawn-only codes" and "N withdrawn codes that
      are not also active" in README, QUERIES.md, PROVENANCE.md and the four
      wrapper docstrings, and "K of the N withdrawn-only codes" (null
      `introduced`), against iso3166.json.
  (r) v1.15.11: the version-site counts, computed from
      tools/version_axes.json: the README at-a-glance row (sites, bumped by
      release.sh, regenerated), Section 16 ("held by N files", "writes the N
      sites with `bumped: true` (1, 2, 4 to 8)", "The other N"), and the
      ISO 3166 figures of docs/RELEASE_PATTERN.md.
  (s) v1.15.11: README "Known traps". Each row's codes, values and files
      against the tree (the currency_at example, the CS entry, the
      dual-status codes, the null-region codes, the ledger verdict
      columns), and no number in the section that these checks do not
      verify.

"Matches VERSION" means: major.minor equal to VERSION's, or to the newest
CHANGELOG heading's when that is newer (staged release, as in
check_state_doc.py).

Usage:
    python3 tools/check_docs_match_tree.py [--root DIR]

Exit codes: 0 all checks pass; 1 any mismatch; 2 unreadable input.
"""
from __future__ import annotations

import argparse
import ast
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
WORDS = {w: i for i, w in enumerate(
    "zero one two three four five six seven eight nine ten eleven twelve "
    "thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split())}


class Fatal(Exception):
    pass


def read(root: Path, rel: str) -> str:
    try:
        return (root / rel).read_text(encoding="utf-8")
    except OSError as exc:
        raise Fatal(f"cannot read {rel}: {exc}")


def vt(v: str):
    return tuple(int(x) for x in v.split("."))


def gate_size(root: Path) -> int:
    s = read(root, "scripts/release.sh")
    try:
        gate = s.split("set -e\n", 1)[1].split(') > "$GATE_LOG"', 1)[0]
    except IndexError:
        raise Fatal("cannot locate the gate subshell in scripts/release.sh")
    return len([ln for ln in gate.splitlines() if ln.strip()])


def ci_jobs(root: Path) -> list[str]:
    y = read(root, ".github/workflows/validate.yml")
    try:
        body = y.split("\njobs:\n", 1)[1]
    except IndexError:
        raise Fatal("no jobs: section in validate.yml")
    return re.findall(r"^  ([A-Za-z0-9_-]+):\s*$", body, re.M)


def enriched_fields(root: Path) -> list[str]:
    tree = ast.parse(read(root, "tools/enrich_field.py"))
    for node in ast.walk(tree):
        tgt = None
        if isinstance(node, ast.AnnAssign):
            tgt, val = node.target, node.value
        elif isinstance(node, ast.Assign) and len(node.targets) == 1:
            tgt, val = node.targets[0], node.value
        if isinstance(tgt, ast.Name) and tgt.id == "FIELDS" and isinstance(val, ast.Dict):
            keys = [k.value for k in val.keys if isinstance(k, ast.Constant)]
            return ["official_name"] + keys
    raise Fatal("no FIELDS dict in tools/enrich_field.py")


def current_versions(root: Path) -> set[str]:
    ver = read(root, "VERSION").strip()
    mm = lambda v: ".".join(v.split(".")[:2])
    ok = {mm(ver)}
    m = re.search(r"^## \[(\d+\.\d+\.\d+)\]", read(root, "CHANGELOG.md"), re.M)
    if m and vt(m.group(1)) > vt(ver):
        ok.add(mm(m.group(1)))
    return ok


def reports(root: Path) -> list[str]:
    """Versions that have a docs/vX.Y.Z-verification.md, oldest first."""
    vs = [m.group(1) for p in (root / "docs").glob("v*-verification.md")
          if (m := re.fullmatch(r"v(\d+\.\d+\.\d+)-verification\.md", p.name))]
    return sorted(vs, key=vt)


def words_to_int(w: str):
    """'forty-four' -> 44, '44' -> 44, for 0..99; None if not a number."""
    w = w.lower()
    if w.isdigit():
        return int(w)
    tens = {"twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
            "seventy": 70, "eighty": 80, "ninety": 90}
    if w in WORDS:
        return WORDS[w]
    head, _, tail = w.partition("-")
    if head in tens and (not tail or tail in WORDS and 0 < WORDS[tail] < 10):
        return tens[head] + (WORDS[tail] if tail else 0)
    return None


def entry_counts(root: Path) -> dict:
    """The numbers the README's count sentences must carry (check p)."""
    data = json.loads(read(root, "iso3166.json"))
    act, wd = data["countries"]["active"], data["countries"]["withdrawn"]
    a2 = {e["alpha_2"] for e in act}
    dual = sorted({e["alpha_2"] for e in wd} & a2)
    return {
        "meta_active": data["meta"].get("count_active"),
        "meta_withdrawn": data["meta"].get("count_withdrawn"),
        "active": len(act),
        "withdrawn": len(wd),
        "withdrawn_only": len({e["alpha_2"] for e in wd} - a2),
        "dual": dual,
        "active_null_introduced": sum(1 for e in act if e.get("introduced") is None),
        "withdrawn_null_introduced": sum(1 for e in wd if e.get("introduced") is None),
        "withdrawn_only_null_introduced": sum(
            1 for e in wd if e["alpha_2"] not in a2 and e.get("introduced") is None),
        "withdrawn_dated": sorted(e["alpha_2"] for e in wd if e.get("introduced") is not None),
        "fields_active": sorted({len(e) for e in act}),
        "fields_withdrawn": sorted({len(e) for e in wd}),
    }


def check_entry_counts(readme: str, c: dict, rec) -> None:
    """(p): each README count site against entry_counts()."""
    A, W = c["active"], c["withdrawn"]
    # the at-a-glance rows
    m = re.findall(r"^\| \*\*Active entries\*\* \| (\d+)\b", readme, re.M)
    rec(bool(m) and all(int(x) == A for x in m),
        "README at-a-glance active row matches iso3166.json", m or "no active row", A)
    m = re.search(r"^\| \*\*Withdrawn entries\*\* \| (\d+) \(((?:`[A-Z]{2}`, )*`[A-Z]{2}`) "
                  r"and (\d+) more; [^\n]*?\): (\d+) withdrawn-only codes and the (\d+) "
                  r"dual-status codes", readme, re.M)
    got = None if not m else (int(m.group(1)), len(re.findall(r"`[A-Z]{2}`", m.group(2)))
                              + int(m.group(3)), int(m.group(4)), int(m.group(5)))
    want = (W, W, c["withdrawn_only"], len(c["dual"]))
    rec(got == want, "README at-a-glance withdrawn row matches iso3166.json",
        got or "no withdrawn row", want)
    # the structure sentence
    m = re.findall(r"`active` \((\d+)\) and `withdrawn` \((\d+)\)", readme)
    rec(bool(m) and all((int(x), int(y)) == (A, W) for x, y in m),
        "README structure sentence matches iso3166.json", m or "no structure sentence", (A, W))
    # the JSON example of meta
    ma = re.findall(r'"count_active": (\d+)', readme)
    mw = re.findall(r'"count_withdrawn": (\d+)', readme)
    want = (c["meta_active"], c["meta_withdrawn"])
    ok = (bool(ma) and bool(mw) and want == (A, W)
          and all(int(x) == A for x in ma) and all(int(x) == W for x in mw))
    rec(ok, "README JSON example counts match iso3166.json meta",
        (ma, mw) if ma or mw else "no count_active/count_withdrawn", want)
    # the export rows sentence
    m = re.findall(r"Rows are active and withdrawn entries together \((\d+) \+ (\d+)\)", readme)
    rec(bool(m) and all((int(x), int(y)) == (A, W) for x, y in m),
        "README export rows sentence matches iso3166.json", m or "no 'Rows are ... (A + W)'",
        (A, W))
    # the null-introduced sentences
    an, wn = c["active_null_introduced"], c["withdrawn_null_introduced"]
    found = []
    for x in re.findall(r"The (\d+) nulls of `introduced`", readme):
        found.append(("active nulls", int(x), an))
    for x, y in re.findall(r"(\d+) of the (\d+) withdrawn entries are null too", readme):
        found.append(("withdrawn nulls", (int(x), int(y)), (wn, W)))
    for x, y, z in re.findall(r"`introduced` is null for (\d+) (?:of \d+ )?active entries "
                              r"and (\d+) of the (\d+) withdrawn ones", readme):
        found.append(("both", (int(x), int(y), int(z)), (an, wn, W)))
    m = re.findall(r"withdrawn entries are null too \(`([A-Z]{2})` has one\)", readme)
    found += [("dated withdrawn", [x], c["withdrawn_dated"]) for x in m]
    kinds = {k for k, _, _ in found}
    bad = [(k, d, t) for k, d, t in found if d != t]
    rec(not bad and {"active nulls", "withdrawn nulls", "both", "dated withdrawn"} <= kinds,
        "README null-introduced sentences match iso3166.json",
        bad or f"sentences found: {sorted(kinds)}", (an, wn, W, c["withdrawn_dated"]))
    # fields per entry
    fa, fw = c["fields_active"], c["fields_withdrawn"]
    found = re.findall(r"each with (\d+) fields \((\d+) on withdrawn entries\)", readme)
    found += re.findall(r"^\| \*\*Fields per active entry\*\* \| (\d+) \((\d+) on withdrawn "
                        r"entries", readme, re.M)
    found += re.findall(r"Every active entry carries (\d+) fields; every withdrawn entry "
                        r"carries (\d+)\b", readme)
    want = (fa[0], fw[0]) if len(fa) == 1 and len(fw) == 1 else (fa, fw)
    rec(len(found) == 3 and all((int(x), int(y)) == want for x, y in found),
        "README fields-per-entry counts match iso3166.json", found or "no field counts", want)


WITHDRAWN_ONLY_SITES = (
    "README.md", "docs/QUERIES.md", "docs/PROVENANCE.md",
    "wrappers/python/iso3166/derived.py", "wrappers/javascript/derived.js",
    "wrappers/go/registry.go", "wrappers/rust/src/lib.rs",
)


def flat(text: str) -> str:
    """Text with comment markers stripped and lines joined, so a sentence
    that wraps inside a doc comment reads as one line."""
    lines = [re.sub(r"^\s*(?:///|//|#|\*|/\*\*)\s?", "", ln) for ln in text.splitlines()]
    return re.sub(r"\s+", " ", " ".join(lines))


def check_withdrawn_only(root: Path, c: dict, rec) -> None:
    """(q): the withdrawn-only count, wherever a doc or docstring states it."""
    wo, won = c["withdrawn_only"], c["withdrawn_only_null_introduced"]
    bad, seen = [], 0
    for rel in WITHDRAWN_ONLY_SITES:
        text = flat(read(root, rel))
        for x in re.findall(r"\b(\d+) withdrawn(?:-only codes| codes that are not also active)",
                            text):
            seen += 1
            if int(x) != wo:
                bad.append(f"{rel}: {x}")
        for k, n in re.findall(r"\b(\d+) of the (\d+) withdrawn-only codes", text):
            if (int(k), int(n)) != (won, wo):
                bad.append(f"{rel}: {k} of {n}")
    rec(seen > 0 and not bad, "withdrawn-only code counts match iso3166.json",
        bad or "no withdrawn-only count found", f"{wo} withdrawn-only, {won} with null introduced")


def version_sites(root: Path) -> dict:
    """Counts of tools/version_axes.json (check r)."""
    try:
        sites = json.loads(read(root, "tools/version_axes.json"))["sites"]
    except (ValueError, KeyError) as exc:
        raise Fatal(f"tools/version_axes.json: {exc}")
    return {
        "sites": len(sites),
        "bumped": [i for i, s in enumerate(sites, 1) if s.get("bumped")],
        "generated": len([s for s in sites if s.get("generated_by")]),
    }


def expand(spec: str) -> list[int]:
    """'1, 2, 4 to 8' -> [1, 2, 4, 5, 6, 7, 8]; [] if it is not such a list."""
    out = []
    for part in (x.strip() for x in spec.split(",")):
        m = re.fullmatch(r"(\d+)(?: to (\d+))?", part)
        if not m:
            return []
        a, b = int(m.group(1)), int(m.group(2) or m.group(1))
        out.extend(range(a, b + 1))
    return out


def check_version_sites(root: Path, readme: str, rec) -> None:
    """(r): every version-site count against tools/version_axes.json."""
    v = version_sites(root)
    n, bumped, gen = v["sites"], v["bumped"], v["generated"]
    m = re.findall(r"^\| \*\*Version sites\*\* \| (\d+) files carry the version\b[^|]*?"
                   r"bumps (\d+) of them and (\d+) more follow from regeneration", readme, re.M)
    want = (n, len(bumped), gen)
    rec(bool(m) and all(tuple(int(x) for x in t) == want for t in m),
        "README at-a-glance version-site row matches tools/version_axes.json",
        m or "no '| **Version sites** |' row", want)
    sect = readme.split("## 16. Versioning", 1)[-1].split("\n## 17.", 1)[0]
    held = [words_to_int(w) for w in re.findall(r"held by (\w+) files", sect)]
    writes = re.findall(r"writes the (\w+) sites with `bumped: true` \(([^)]*)\)", sect)
    other = [words_to_int(w) for w in re.findall(r"The other (\w+) are not bumped by hand", sect)]
    got = (held, [(words_to_int(w), expand(lst)) for w, lst in writes], other)
    ok = (bool(held) and all(x == n for x in held)
          and bool(writes) and all(c == len(bumped) and lst == bumped for c, lst in got[1])
          and bool(other) and all(x == n - len(bumped) for x in other))
    rec(ok, "README Section 16 version-site counts match tools/version_axes.json",
        got, (n, (len(bumped), bumped), n - len(bumped)))
    rp = read(root, "docs/RELEASE_PATTERN.md")
    m = [words_to_int(w) for w in re.findall(
        r"ISO 3166 \(`scripts/release\.sh`, one axis, (\w+) version sites\)", rp)]
    m += [words_to_int(w) for w in re.findall(r"the (\w+) that\s+ISO 3166 tracks", rp)]
    rec(len(m) == 2 and all(x == n for x in m),
        "RELEASE_PATTERN.md ISO 3166 version-site counts match tools/version_axes.json",
        m or "no ISO 3166 version-site count", n)


def known_traps(readme: str) -> str:
    """The README "Known traps" section, or "" when there is none."""
    if "\n### Known traps\n" not in readme:
        return ""
    return readme.split("\n### Known traps\n", 1)[1].split("\n---", 1)[0]


def active_currency_at(e, date):
    """currency_at for an active entry, as wrappers/python/iso3166/derived.py
    answers it (v1.15.12). tests/test_known_traps.py asserts the two agree."""
    if not e or not e.get("introduced") or date < e["introduced"]:
        return None
    cc = e.get("currency_codes")
    if cc is None:
        return None
    euro = e.get("eurozone_membership") or []
    if "EUR" in cc and euro and date < min(r["from"] for r in euro):
        return None
    return list(cc)


def check_known_traps(root: Path, readme: str, rec) -> None:
    """(s): every fact the Known traps table states, from the tree."""
    sect = known_traps(readme)
    data = json.loads(read(root, "iso3166.json"))["countries"]
    act = {e["alpha_2"]: e for e in data["active"]}
    wd = data["withdrawn"]
    rows = {}
    for ln in sect.splitlines():
        m = re.match(r"^\| \*\*(.+?)\*\*", ln)
        if m:
            rows[m.group(1)] = ln
    pick = lambda key: next((ln for t, ln in rows.items() if key in t), "")  # noqa: E731

    # currency_at: every example, evaluated as derived.py does for an active
    # entry (v1.15.12: EUR is None before the first eurozone_membership from)
    ln = pick("`currency_at` is not historical")
    examples = re.findall(r'`currency_at\("([A-Z]{2})", "(\d{4}-\d{2}-\d{2})"\)` returns '
                          r'`(None|\[[^\]]*\])`', ln)
    bad = []
    for code, date, shown in examples:
        got = None if shown == "None" else re.findall(r'"([A-Z]{3})"', shown)
        want = active_currency_at(act.get(code), date)
        if got != want:
            bad.append(f"{code} {date}: README {got}, tree {want}")
    kinds = {("none" if g == "None" else "list") for _c, _d, g in examples}
    eur = {c for c, _d, _g in examples
           if "EUR" in ((act.get(c) or {}).get("currency_codes") or [])}
    members = {c for c in eur if (act.get(c) or {}).get("eurozone_membership")}
    rec(bool(examples) and not bad and kinds == {"none", "list"} and members and eur - members,
        "README Known traps: the currency_at examples hold",
        bad or [e[:2] for e in examples] or "no currency_at example",
        "a None example, a list example, a euro-area member and a non-member EUR user")

    # CS
    ln = pick("`CS` is Serbia and Montenegro")
    cs = [e for e in wd if e["alpha_2"] == "CS"]
    note = (cs[0].get("note") or "") if len(cs) == 1 else ""
    facts = {
        "one withdrawn CS": len(cs) == 1,
        "CS not active": "CS" not in act,
        "name": bool(cs) and cs[0].get("name") == "Serbia and Montenegro",
        "alpha_4 in the row": bool(cs) and f"(`{cs[0].get('alpha_4')}`)" in ln,
        "Czechoslovakia in the note": "Czechoslovakia" in note,
        "CZ and SK in the note": "CZ and SK" in note and "`CZ` and `SK`" in ln,
        "row states it": "Serbia and Montenegro" in ln and "`CSHH`" in ln,
    }
    rec(all(facts.values()), "README Known traps: the CS row matches the CS entry",
        [k for k, v in facts.items() if not v], "all facts hold")

    # dual-status codes
    ln = pick("Dual-status codes")
    named = re.findall(r"`([A-Z]{2})`", ln.split("|")[1] if ln.count("|") > 2 else ln)
    dual = sorted({e["alpha_2"] for e in wd} & set(act))
    pk = re.search(r"PRIMARY KEY \(alpha_2, status\)", read(root, "iso3166.sql"))
    rec(bool(named) and sorted(named) == dual and "`(alpha_2, status)`" in ln and bool(pk),
        "README Known traps: the dual-status codes match iso3166.json", named, dual)

    # null region
    ln = pick("Null `region`")
    named = re.findall(r"`([A-Z]{2})`", ln)
    allents = list(act.values()) + wd
    bad = [c for c in named if not any(e["alpha_2"] == c for e in allents)
           or any(e["alpha_2"] == c and e.get("region") is not None for e in allents)]
    rec(bool(named) and not bad and "IS NOT DISTINCT FROM" in ln,
        "README Known traps: the null-region codes have a null region",
        bad or named or "no codes named", "region null")

    # ledgers
    ln = pick("first-party backed")
    hdr = read(root, "club_memberships.csv").splitlines()[:1]
    cols = hdr[0].split(",") if hdr else []
    clubs = [ln2.split(",") for ln2 in read(root, "club_memberships.csv").splitlines()[1:]]
    try:
        ev = json.loads(read(root, "tools/introduced_evidence.json"))["rows"]
    except (ValueError, KeyError):
        ev = []
    vi = cols.index("from_verdict") if "from_verdict" in cols else None
    facts = {
        "csv columns": {"from_verdict", "to_verdict"} <= set(cols)
        and "`from_verdict`" in ln and "`to_verdict`" in ln,
        "csv has adopted": vi is not None and any(r[vi] == "adopted" for r in clubs if len(r) > vi),
        "evidence verdict": bool(ev) and all("verdict" in r for r in ev) and "`verdict`" in ln,
        "evidence has adopted": any(r.get("verdict") == "adopted" for r in ev),
        "files named": "`club_memberships.csv`" in ln and "`tools/introduced_evidence.json`" in ln,
        "adopted named": "`adopted`" in ln,
    }
    rec(all(facts.values()), "README Known traps: the ledger row names real columns and verdicts",
        [k for k, v in facts.items() if not v], "all facts hold")

    # no unverified number: digits only in the currency_at example and in
    # field names of iso3166.json entries
    fields = {k for e in allents for k in e}
    rest = re.sub(r'`currency_at\("[A-Z]{2}", "\d{4}-\d{2}-\d{2}"\)`', "", sect)
    rest = re.sub(r"`([a-z_0-9]+)`", lambda m: "" if m.group(1) in fields else m.group(0), rest)
    rest = re.sub(r"\(alpha_2, (?:status|alpha_4)\)", "", rest)
    nums = re.findall(r"\S*\d\S*", rest)
    rec(bool(sect) and len(rows) == 5 and not nums,
        "README Known traps: five rows, no number a check does not verify",
        nums or f"{len(rows)} rows", "5 rows, no unverified number")


def run(root: Path) -> list[tuple[bool, str]]:
    out: list[tuple[bool, str]] = []

    def rec(ok: bool, desc: str, doc, tree):
        out.append((ok, desc if ok else f"{desc} (doc says {doc}, tree says {tree})"))

    readme = read(root, "README.md")
    contrib = read(root, "CONTRIBUTING.md")
    enr = read(root, "docs/ENRICHMENT.md")
    prov = read(root, "docs/PROVENANCE.md")
    layers = read(root, "docs/LAYERS.md")

    # (a)
    n = gate_size(root)
    m = re.findall(r"(\d+) checks run in sequence", readme)
    rec(bool(m) and all(int(x) == n for x in m),
        "README gate count matches scripts/release.sh", m or "no 'N checks run in sequence'", n)

    # (b)
    jobs = ci_jobs(root)
    m = re.findall(r"(\d+) CI jobs", readme)
    rec(bool(m) and all(int(x) == len(jobs) for x in m),
        "README CI job count matches validate.yml", m or "no 'N CI jobs'", len(jobs))
    m = re.findall(r"runs (\d+) jobs", contrib)
    rec(bool(m) and all(int(x) == len(jobs) for x in m),
        "CONTRIBUTING CI job count matches validate.yml", m or "no 'runs N jobs'", len(jobs))

    # (c)
    fields = enriched_fields(root)
    m = re.findall(r"\b(\w+) enriched fields", enr)
    nums = [WORDS.get(x.lower(), int(x) if x.isdigit() else -1) for x in m]
    rec(bool(nums) and all(x == len(fields) for x in nums),
        "ENRICHMENT.md enriched-field count matches tools", m or "no 'N enriched fields'",
        len(fields))
    missing = [f for f in fields if f"## `{f}`" not in enr]
    rec(not missing, "ENRICHMENT.md has a section for every enriched field",
        f"no section for {missing}", "sections expected for " + ", ".join(fields))

    # (d), (e)
    ok_versions = current_versions(root)
    for desc, text, pat in (("PROVENANCE.md 'current as of' version", prov,
                             r"[Cc]urrent as of v(\d+\.\d+)(?!\.?\d)"),
                            ("CONTRIBUTING.md 'As of' version", contrib,
                             r"\bAs of v(\d+\.\d+)(?!\.?\d)")):
        m = re.findall(pat, text)
        rec(bool(m) and all(x in ok_versions for x in m), f"{desc} matches VERSION",
            m or "nothing", "/".join(sorted(ok_versions)))

    # (f)
    pq = sorted(p.name for p in root.glob("*.parquet"))
    miss = [p for p in pq if p not in layers]
    rec(not miss, "LAYERS.md lists every top-level parquet artifact",
        f"missing {miss}", pq)

    # (g)
    miss = [j for j in jobs if f"`{j}`" not in contrib]
    rec(not miss, "CONTRIBUTING.md names every CI job", f"missing {miss}",
        f"{len(jobs)} jobs")
    # (i)
    m = re.search(r"carries (\w+) auxiliary checks", readme)
    sect = readme.split("### Additional checks", 1)[-1].split("\n---", 1)[0]
    rows = re.findall(r"^\| `tools/(check_[A-Za-z0-9_]+\.(?:py|sh))` \|", sect, re.M)
    claimed = None
    if m:
        w = m.group(1).lower()
        claimed = WORDS.get(w, int(w) if w.isdigit() else None)
    rec(claimed == len(rows), "README auxiliary-check count matches its table",
        m.group(1) if m else "no 'N auxiliary checks'", len(rows))
    names = sorted(p.name for p in (root / "tools").glob("check_*"))
    miss = [n for n in names if n not in rows and n not in readme]
    miss += [n for n in names if n.endswith(".py") and n not in rows and n not in miss]
    rec(not miss, "README table lists every tools/check_*.py and names every check tool",
        f"missing {sorted(set(miss))}", f"{len(names)} check tools")
    # (h)
    rs = read(root, "scripts/release.sh")
    seg = rs.split("    python3 tools/export_sql.py\n", 1)
    gens = ["tools/export_sql.py"] + (
        re.findall(r"^    python3 (tools/[A-Za-z0-9_]+\.py)\s*$",
                   seg[1].split("GATE_LOG=", 1)[0], re.M) if len(seg) == 2 else [])
    miss = [g for g in gens if g not in layers]
    rec(not miss, "LAYERS.md names every generator release.sh step 2 runs",
        f"missing {miss}", f"{len(gens)} generators")
    # (j)
    reg = json.loads(read(root, "iso3166.json"))["countries"]
    sec = enr.split("## `subregion`", 1)[-1].split("## `intermediate_region`", 1)[0]
    nulls = [e["alpha_2"] for k in ("active", "withdrawn") for e in reg[k]
             if e.get("subregion") is None]
    miss = [c for c in nulls if not re.search(rf"\b{c}\b", sec)]
    rec(not miss, "ENRICHMENT.md names every entry with a null subregion",
        f"missing {miss}", f"{len(nulls)} null entries")

    # (k)-(n) v1.12.5: the README sites that carry the release version. The
    # first four releases that drifted here (PROVENANCE.md, CONTRIBUTING.md,
    # the CHANGELOG heading, the badge) were each fixed alone; these four
    # are the rest. release.sh bumps the first three with VERSION.
    ver = read(root, "VERSION").strip()
    m = re.findall(r"^\| \*\*Version\*\* \| (\d+\.\d+\.\d+)\b", readme, re.M)
    rec(bool(m) and all(x == ver for x in m),
        "README version row matches VERSION", m or "no '| **Version** |' row", ver)
    m = re.findall(r'"version": "(\d+\.\d+\.\d+)"', readme)
    rec(bool(m) and all(x == ver for x in m),
        "README JSON sample version matches VERSION", m or "no '\"version\": \"X.Y.Z\"'", ver)
    m = re.findall(r"b'(\d+\.\d+\.\d+)'", readme)
    rec(bool(m) and all(x == ver for x in m),
        "README Parquet example version matches VERSION", m or "no b'X.Y.Z'", ver)
    # The report count. release.sh writes the report for VERSION after the
    # gate, so on the release commit there is one report more than the README
    # counts: allow exactly that one (the report for VERSION itself).
    have = reports(root)
    claims = [(words_to_int(w), w) for w in re.findall(
        r"\b([A-Za-z]+(?:-[A-Za-z]+)?|\d+) (?:verification reports exist|release gate records)\b",
        readme)]
    claims += [(words_to_int(w), w) for w in re.findall(
        r"# (\d+) release gate records", readme)]
    claims += [(words_to_int(w), w) for w in re.findall(
        r"\bThe (\d+) verification reports\b", readme)]
    allowed = {len(have)}
    if have and have[-1] == ver:
        allowed.add(len(have) - 1)
    through = re.findall(r"through \[`docs/v(\d+\.\d+\.\d+)-verification\.md`\]", readme)
    counted = [x for x in (c for c, _ in claims) if x is not None]
    # Every site must give the same number, and it must agree with 'through vX'.
    ok = bool(counted) and len(set(counted)) == 1 and all(x in allowed for x in counted)
    ok = ok and all(len(have) >= x and have[x - 1] == t
                    for x in counted[:1] for t in through[:1])
    rec(ok, "README report count matches docs/v*-verification.md",
        f"{[w for _, w in claims]} through {through}",
        f"{len(have)} reports, newest v{have[-1] if have else '-'}")
    # (o) v1.12.6: the validator layer count. Four sources, one number.
    vsrc = read(root, "tools/validate.py")
    tree = ast.parse(vsrc)
    names: list[str] = []
    for node in tree.body:
        if (isinstance(node, ast.Assign) and len(node.targets) == 1
                and isinstance(node.targets[0], ast.Name)
                and node.targets[0].id == "LAYER_NAMES"):
            names = [e.value for e in node.value.elts]
    funcs = [n.name for n in tree.body
             if isinstance(n, ast.FunctionDef) and n.name.startswith("layer_")]
    tbl = readme.split("| Layer | What it checks |", 1)[-1].split("\n\n", 1)[0]
    rows = re.findall(r"^\| \d+\. ", tbl, re.M)
    summ = re.findall(r"clean run prints `Summary: (\d+) OK", readme)
    counts = {"LAYER_NAMES": len(names), "layer_ functions": len(funcs),
              "README layer table rows": len(rows)}
    counts.update({"README clean-run Summary": int(x) for x in summ[:1]})
    rec(len(set(counts.values())) == 1 and len(counts) == 4,
        "validator layer count agrees across validate.py and README",
        counts, len(names))
    # (p) v1.15.11: entry counts, computed from iso3166.json.
    counts = entry_counts(root)
    check_entry_counts(readme, counts, rec)
    # (q) v1.15.11: the withdrawn-only count across docs and docstrings.
    check_withdrawn_only(root, counts, rec)
    # (r) v1.15.11: the version-site counts.
    check_version_sites(root, readme, rec)
    # (s) v1.15.11: the Known traps section.
    check_known_traps(root, readme, rec)
    return out


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", type=Path, default=ROOT)
    a = ap.parse_args(argv)
    try:
        results = run(a.root.resolve())
    except Fatal as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    for ok, msg in results:
        print(("OK: " if ok else "FAIL: ") + msg)
    bad = sum(1 for ok, _ in results if not ok)
    if bad:
        print(f"{bad} doc claim(s) do not match the tree", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
