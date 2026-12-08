"""SECURITY.md: where to report, and every path it names exists.

The policy is only as good as its claims about this tree: the advisory URL
must name this repository, every repository path it puts in backticks must
exist, and the two parser properties it relies on for SIX's List One
(no external entities, an entity-amplification limit) must hold for the
Python that runs the tests.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
POLICY = ROOT / "SECURITY.md"
TEXT = POLICY.read_text(encoding="utf-8")
ADVISORY = "https://github.com/slimissa/iso3166/security/advisories/new"

sys.path.insert(0, str(ROOT / "tools"))
from gen_iso4217_list_one import UsageError, facts_from_xml  # noqa: E402

# A backticked token is a repository path when it has a slash or a file
# extension; flags (`--check`), variables (`ISO3166_REGISTRY`) and field
# names (`source_commit`) are not.
PATH_RE = re.compile(r"^[A-Za-z0-9_.][A-Za-z0-9_./-]*(/|\.(py|json|md|yml|yaml|sh|toml|lock|txt))$"
                     r"|^[A-Za-z0-9_.][A-Za-z0-9_./-]*/[A-Za-z0-9_./-]+$")


def backticked_paths(text: str) -> list[str]:
    out = []
    for token in re.findall(r"`([^`\n]+)`", text):
        first = token.split()[0]
        if PATH_RE.match(first) and "://" not in first:
            out.append(first)
    return out


def test_the_file_exists_and_names_this_repository():
    assert POLICY.is_file()
    assert ADVISORY in TEXT
    assert set(re.findall(r"https://github\.com/[^/\s]+/[^/\s]+/security/advisories/new", TEXT)) \
        == {ADVISORY}


def test_the_commitments():
    flat = " ".join(TEXT.split())
    assert "acknowledge a report within 72 hours" in flat
    assert "within 30 days" in flat
    assert "ship in the next tagged release; tags are never moved" in flat


def test_every_backticked_path_exists():
    paths = backticked_paths(TEXT)
    assert "tools/iso3166_cli.py" in paths and "scripts/release.sh" in paths
    missing = [p for p in paths if not (ROOT / p).exists()]
    assert not missing, f"SECURITY.md names paths that do not exist: {missing}"


def test_every_markdown_link_resolves():
    for target in re.findall(r"\]\((\./[^)#]+)", TEXT):
        assert (ROOT / target).exists(), target


def test_the_readme_and_contributing_link_it():
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    contributing = (ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
    for section in ("## 18. Documentation index", "## 19. Contributing"):
        start = readme.index(section)
        body = readme[start:readme.index("\n## ", start + 1)]
        assert "](./SECURITY.md)" in body, section
    assert "](./SECURITY.md)" in contributing


def _xml(dtd: str, body: str) -> str:
    return (f'<?xml version="1.0"?>\n<!DOCTYPE ISO_4217 [{dtd}]>\n'
            f'<ISO_4217 Pblshd="2026-01-01"><CcyTbl><CcyNtry><Ccy>{body}</Ccy>'
            f'</CcyNtry></CcyTbl></ISO_4217>\n')


def test_list_one_parser_loads_no_external_entity(tmp_path):
    secret = tmp_path / "secret.txt"
    secret.write_text("EUR", encoding="utf-8")
    path = tmp_path / "xxe.xml"
    path.write_text(_xml(f'<!ENTITY x SYSTEM "{secret.as_uri()}">', "&x;"), encoding="utf-8")
    with pytest.raises(UsageError, match="cannot read XML"):
        facts_from_xml(path)


def test_list_one_parser_refuses_entity_amplification(tmp_path):
    dtd = '<!ENTITY a "aaaaaaaaaa">' + "".join(
        f'<!ENTITY {chr(98 + i)} "{("&" + chr(97 + i) + ";") * 10}">' for i in range(9))
    path = tmp_path / "laughs.xml"
    path.write_text(_xml(dtd, "&j;"), encoding="utf-8")
    with pytest.raises(UsageError, match="cannot read XML"):
        facts_from_xml(path)
