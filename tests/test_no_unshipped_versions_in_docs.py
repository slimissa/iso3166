"""No tracked document gives unshipped work a version number.

Planned work is described by its content and source, never by a release
number: a number is given by the release that ships it (README section 24).
Until v1.15.4 the README, docs/SCOPE.md, docs/QUERIES-DECISIONS.md and
docs/sanctions-reconnaissance.md called sanctions v1.15.0 (it shipped as the
`withdrawal_date` release) and geography v1.16.0, and section 24 opened with
"v1.14.0 is prepared, not released".

A line fails when it
  1. names a registry version above VERSION: `vX.Y.Z`, or `vX.Y` above
     VERSION's minor;
  2. says a shipped version (at or below VERSION) has not shipped or is not
     released; or
  3. puts sanctions and v1.15.0 on one line (the pre-v1.15.4 wording).

Registry versions are written with a leading `v`. Bare numbers such as a
dependency pin (`pyarrow==26.0.0`, expat 2.4.0) are not registry versions and
are not read. One sibling registry's tag is not this registry's version
either: `v<source_version>` of the vendored ISO 4217 snapshot
(tools/iso4217_snapshot.meta.json), on a line that names ISO 4217 ("4217"),
names slimissa/iso4217's release, so rule 1 does not read it there. Any
other number on that line, and that number on any other line, is read.

Scanned: every tracked `.md` except records of their own time, which keep the
numbers they had: CHANGELOG.md, docs/v*-verification.md, tools/archive/, the
dated session record docs/SPEC-v*.md, and the bodies of the decision records
under docs/decisions/ (a new record supersedes; it does not rewrite). The
decision index, docs/decisions/README.md, is scanned.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent

EXCLUDED = re.compile(
    r"^(CHANGELOG\.md"
    r"|docs/v[^/]*-verification\.md"
    r"|tools/archive/.*"
    r"|docs/SPEC-v[^/]*\.md"
    r"|docs/decisions/(?!README\.md$)[^/]+\.md)$")

VERSION_RE = re.compile(r"(?<![\w.])v(\d+)\.(\d+)(?:\.(\d+))?(?![\w.]*\d)")
NOT_SHIPPED = re.compile(
    r"(?:(?:not|n't) (?:yet )?(?:been )?(?:shipped|released)|is prepared)", re.I)
SANCTIONS = (re.compile(r"sanction.*\bv?1\.15\.0\b", re.I),
             re.compile(r"\bv?1\.15\.0\b.*sanction", re.I))


def current_version() -> tuple[int, int, int]:
    text = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    major, minor, patch = (int(x) for x in text.split("."))
    return major, minor, patch


def vendored_iso4217_tag() -> str:
    import json
    meta = json.loads((ROOT / "tools" / "iso4217_snapshot.meta.json").read_text(encoding="utf-8"))
    return f"v{meta['source_version']}"


VENDORED_ISO4217 = vendored_iso4217_tag()


def problems(line: str, version: tuple[int, int, int]) -> list[str]:
    found = []
    for m in VERSION_RE.finditer(line):
        if m.group(0) == VENDORED_ISO4217 and "4217" in line:
            continue
        major, minor = int(m.group(1)), int(m.group(2))
        if m.group(3) is None:
            if (major, minor) > version[:2]:
                found.append(f"{m.group(0)} is above v{'.'.join(map(str, version))}")
            continue
        number = (major, minor, int(m.group(3)))
        if number > version:
            found.append(f"{m.group(0)} is above v{'.'.join(map(str, version))}")
        elif NOT_SHIPPED.search(line[m.end():].split(". ")[0]):
            found.append(f"{m.group(0)} has shipped but is called unshipped")
    if any(rx.search(line) for rx in SANCTIONS):
        found.append("sanctions called v1.15.0")
    return found


def tracked_docs() -> list[str]:
    out = subprocess.run(["git", "ls-files", "-z", "*.md"], cwd=ROOT,
                         capture_output=True, check=True).stdout.decode()
    return sorted(p for p in out.split("\0") if p and not EXCLUDED.match(p))


def readme_section_24() -> str:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    start = text.index("\n## 24. ")
    end = text.find("\n## ", start + 1)
    return text[start:end if end != -1 else len(text)]


def test_no_tracked_document_numbers_unshipped_work():
    version = current_version()
    docs = tracked_docs()
    assert {"README.md", "docs/SCOPE.md", "docs/QUERIES-DECISIONS.md",
            "docs/decisions/README.md"} <= set(docs)
    hits = [f"{p}:{n}: {why}: {line.strip()[:100]}"
            for p in docs
            for n, line in enumerate((ROOT / p).read_text(encoding="utf-8").splitlines(), 1)
            for why in problems(line, version)]
    assert not hits, "unshipped version numbers:\n" + "\n".join(hits)


def test_section_24_carries_no_version_above_VERSION():
    version = current_version()
    section = readme_section_24()
    assert "1. **Club memberships from first-party sources:**" in section
    above = [m.group(0) for m in VERSION_RE.finditer(section)
             if (int(m.group(1)), int(m.group(2)), int(m.group(3) or 0)) > version]
    assert not above, f"README section 24 numbers unshipped work: {above}"


V = (1, 15, 3)  # VERSION when these lines were found


@pytest.mark.parametrize("line", [
    # README, before v1.15.4
    "There is no sanctions workflow. `sanctions-freshness.yml` does not exist: "
    "v1.15.0, the sanctions release, has not shipped.",
    "- **The sanctions release (v1.15.0) has not shipped.** No `sanctions_regime` field",
    "- **The geography release (v1.16.0) is deferred.** There is no `regions.json` and no `timezones[]`.",
    "**v1.14.0 is prepared, not released:** the withdrawn list against ISO 3166-3.",
    "| **v1.15.0, sanctions:** `sanctions_regime`, `is_sanctioned_at(code, regime, date)` |",
    "| **v1.16.0, geography:** `regions.json`, `timezones[]` |",
    "| **v1.17.0, ecosystem documentation:** a release that documents the six registries |",
    "| **v1.18.0, subdivisions:** ISO 3166-2 as a `subdivisions.json` companion |",
    "| **v2.0.0, the withdrawn key:** the withdrawn list is keyed by `(alpha_2, alpha_4)` |",
    "It joins in v2.0.0, when the withdrawn key becomes `(alpha_2, alpha_4)`",
    # docs/QUERIES-DECISIONS.md
    "| `is_sanctioned_at(code, regime, date)` | v1.15.0 | Needs a `sanctions_regime[]` field |",
    "| `timezone_of(code)` | v1.16.0 | Needs a `timezones[]` field |",
    "| `subdivisions_of(code)` | v1.18.0 | Needs a `subdivisions.json` companion |",
    "| `is_landlocked(code)` | v1.16.0 or never | Not derivable from `borders` |",
    # docs/SCOPE.md
    "| Sanctions | v1.15.0 | out-of-scope until the trigger |",
    "## Sanctions (v1.15.0)",
    "## Geography (v1.16.0)",
    "- **Status:** out-of-scope. Deferred to v1.18.0.",
    # docs/sanctions-reconnaissance.md, docs/withdrawn-completeness.md
    "| The sanctions release, v1.15.0, has not shipped. No `sanctions_regime` field |",
    "| ISO entries not in the registry | 1: CSHH (Czechoslovakia), deferred to v2.0.0 |",
    # what the same mistake would look like next
    "Geography is planned for v1.16.",
])
def test_the_pre_v1_15_4_wording_is_caught(line):
    assert problems(line, V)


@pytest.mark.parametrize("line", [
    "Since v1.15.0 `withdrawal_date` is the printed issue date of the ISO document",
    "**A stamp belongs to the release it was made for** (v1.15.0 amendment).",
    "The first attempt, planned then as v1.13.0, stopped; it was not refused.",
    "- **Geography is planned (IANA tzdb), not shipped.** There is no `timezones[]`.",
    "constraints.txt  # pip constraint: pyarrow==26.0.0 (Parquet bytes depend on it)",
    "and expat 2.4.0 limits entity amplification",
    "6. **CSHH and the `(alpha_2, alpha_4)` withdrawn key (the next major version):**",
    "Doc-minor claims say v1.15 until the release-day commit.",
])
def test_current_wording_passes(line):
    assert not problems(line, V)


def test_exclusions():
    for p in ("CHANGELOG.md", "docs/v1.15.0-verification.md", "tools/archive/x.md",
              "docs/SPEC-v1.12.1-readme.md", "docs/decisions/withdrawn-alpha4.md"):
        assert EXCLUDED.match(p), p
    for p in ("README.md", "docs/SCOPE.md", "docs/decisions/README.md",
              "docs/v1.15.0-notes.md"):
        assert not EXCLUDED.match(p), p


def test_the_vendored_iso4217_tag_is_not_read_as_this_registrys_version():
    """Exempt only on a line naming ISO 4217, and only the vendored tag itself."""
    version = current_version()
    above = tuple(int(x) for x in VENDORED_ISO4217[1:].split("."))
    tag = VENDORED_ISO4217
    assert problems(f"# Snapshot: ISO 4217 codes, {tag}", version) == []
    if above > version:
        assert problems(f"geography ships in {tag}", version) != [], "the same tag elsewhere is read"
    major = version[0] + 1
    assert problems(f"ISO 4217 snapshot {tag}; this registry v{major}.1.0", version) != []
