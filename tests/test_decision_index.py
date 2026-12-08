"""docs/decisions/README.md indexes exactly the files of docs/decisions/.

Each row's title is the file's own "# " line, its status is the one the
file's header states (or "none stated"), and its date is the first full
date in the header, or the date of the commit that added the file when the
header states none. README section 18 states the number of decision records
(decisions plus records); it must equal the index.
"""
from __future__ import annotations

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DECISIONS = ROOT / "docs" / "decisions"
INDEX = DECISIONS / "README.md"
KINDS = ("decision", "record", "draft")
DATE = re.compile(r"\b(?:19|20)\d{2}-\d{2}-\d{2}\b")
HEADER_LINES = 12


def rows() -> list[dict[str, str]]:
    out = []
    for line in INDEX.read_text(encoding="utf-8").splitlines():
        m = re.match(r"^\| \[`([^`]+)`\]\(\./([^)]+)\) \| (.*)$", line)
        if not m:
            continue
        cells = [c.strip() for c in m.group(3).rstrip("|").split(" | ")]
        assert len(cells) == 6, line
        assert m.group(1) == m.group(2), line
        out.append(dict(zip(("file", "title", "kind", "status", "date", "date_from", "decides"),
                            [m.group(1)] + cells)))
    return out


def files() -> list[str]:
    return sorted(p.name for p in DECISIONS.iterdir() if p.is_file() and p.name != "README.md")


def header(name: str) -> list[str]:
    return (DECISIONS / name).read_text(encoding="utf-8").splitlines()[:HEADER_LINES]


def title(name: str) -> str:
    return next(l[2:].strip() for l in header(name) if l.startswith("# "))


def stated_status(name: str) -> str | None:
    lines = header(name)
    for i, line in enumerate(lines):
        if line.startswith("Status:"):
            return line[len("Status:"):].replace("*", "").strip().lower()
        if line.strip() == "## Status":
            following = [l for l in lines[i + 1:] if l.strip()]
            return following[0].replace("*", "").strip().lower() if following else None
    return None


def stated_date(name: str) -> str | None:
    for line in header(name):
        if line.startswith("# ") or re.match(r"(Status|Date|Accepted)\b", line):
            m = DATE.search(line)
            if m:
                return m.group(0)
    return None


def first_commit_date(name: str) -> str | None:
    """The date of the commit that added the file; None without full history."""
    try:
        shallow = subprocess.run(["git", "rev-parse", "--is-shallow-repository"], cwd=ROOT,
                                 capture_output=True, text=True, check=True).stdout.strip()
        if shallow != "false":
            return None
        out = subprocess.run(["git", "log", "--diff-filter=A", "--format=%ad", "--date=short",
                              "--", f"docs/decisions/{name}"], cwd=ROOT,
                             capture_output=True, text=True, check=True).stdout.split()
    except (OSError, subprocess.CalledProcessError):
        return None
    return out[-1] if out else None


def test_the_index_lists_exactly_the_files_present():
    assert [r["file"] for r in rows()] == files()


def test_titles_are_each_files_own_title():
    for r in rows():
        assert r["title"] == title(r["file"]), r["file"]


def test_kinds_and_the_intro_count():
    rs = rows()
    assert all(r["kind"] in KINDS for r in rs)
    for r in rs:
        if r["title"].startswith("Draft") or (stated_status(r["file"]) or "").startswith("not filed"):
            assert r["kind"] == "draft", r["file"]
    counts = {k: sum(r["kind"] == k for r in rs) for k in KINDS}
    intro = " ".join(INDEX.read_text(encoding="utf-8").split())
    assert (f"{counts['decision']} decisions, {counts['record']} records and "
            f"{counts['draft']} draft") in intro


def test_status_is_the_one_the_header_states():
    for r in rows():
        stated = stated_status(r["file"])
        if stated is None:
            assert r["status"] == "none stated", r["file"]
        else:
            assert r["status"] and r["status"].lower() in stated, (r["file"], stated)


def test_dates_are_stated_or_the_first_commit():
    for r in rows():
        assert DATE.fullmatch(r["date"]), r
        stated = stated_date(r["file"])
        if stated:
            assert (r["date"], r["date_from"]) == (stated, "stated"), r["file"]
        else:
            assert r["date_from"] == "first commit", r["file"]
            committed = first_commit_date(r["file"])
            if committed is not None:  # a shallow clone (CI) has no history to read
                assert r["date"] == committed, r["file"]


def test_every_row_says_what_it_decides():
    for r in rows():
        assert len(r["decides"]) > 20, r["file"]


def test_readme_section_18_counts_the_decision_records():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    start = readme.index("## 18. Documentation index")
    section = readme[start:readme.index("\n## ", start + 1)]
    row = next(l for l in section.splitlines() if l.startswith("| [`docs/decisions/`]"))
    rs = rows()
    records = sum(r["kind"] in ("decision", "record") for r in rs)
    drafts = sum(r["kind"] == "draft" for r in rs)
    m = re.search(r"(\d+) decision records \((\d+) decisions, (\d+) records\) "
                  r"and (one|\d+) unfiled (?:issue )?drafts?", row)
    assert m, row
    assert int(m.group(1)) == records
    assert (int(m.group(2)), int(m.group(3))) == (
        sum(r["kind"] == "decision" for r in rs), sum(r["kind"] == "record" for r in rs))
    assert (1 if m.group(4) == "one" else int(m.group(4))) == drafts
    assert "](./docs/decisions/README.md)" in row
