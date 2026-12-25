"""ATTRIBUTION.md covers every source the registry names.

- every source in the Source column of docs/ENRICHMENT.md's refresh-policy
  table is named in an ATTRIBUTION.md section heading;
- every snapshot file in the Snapshot column of ENRICHMENT.md's field table
  is named in ATTRIBUTION.md;
- every tools/*.meta.json has meta.terms_url, and that URL and the
  snapshot's file name both appear in ATTRIBUTION.md;
- datapackage.json's sources and ATTRIBUTION.md's sections agree one to one,
  in order, and every resource description points to ATTRIBUTION.md;
- the licence entry states its scope, and the scope statement opens both
  ATTRIBUTION.md and README section 23;
- the generators keep terms_url: build_club_snapshots.py writes it,
  revendor_iso4217.py's new_meta carries it over.
"""
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

ATTRIBUTION = (ROOT / "ATTRIBUTION.md").read_text(encoding="utf-8")
ENRICHMENT = (ROOT / "docs" / "ENRICHMENT.md").read_text(encoding="utf-8")
DESCRIPTOR = json.loads((ROOT / "datapackage.json").read_text(encoding="utf-8"))
HEADINGS = re.findall(r"^## (.+)$", ATTRIBUTION, flags=re.M)
SCOPE = ("covers this repository's code,\ndocumentation and tests, and its own compilation work")


def _table(after: str) -> list[list[str]]:
    """The rows of the first Markdown table after the line `after`."""
    lines = ENRICHMENT[ENRICHMENT.index(after):].splitlines()
    start = next(i for i, l in enumerate(lines) if l.startswith("|"))
    rows = []
    for line in lines[start + 2:]:
        if not line.startswith("|"):
            break
        rows.append([c.strip() for c in line.strip("|").split("|")])
    return rows


def test_every_enrichment_source_has_a_section():
    sources = {row[1] for row in _table("## Refresh policy")}
    assert sources == {"ISO 3166-1", "ISO 4217", "ITU-T E.164", "IANA",
                       "CIA World Factbook", "UN M49"}
    for s in sources:
        assert any(s in h for h in HEADINGS), f"no ATTRIBUTION.md section names {s!r}"


def test_every_enrichment_snapshot_is_named():
    snapshots = set()
    for row in _table("| Field | Tool | Snapshot |"):
        snapshots |= set(re.findall(r"`(tools/[a-z0-9_]+\.json)`", row[2]))
    assert len(snapshots) == 6
    for path in sorted(snapshots):
        assert f"`{path}`" in ATTRIBUTION, f"{path} is not named in ATTRIBUTION.md"


def test_every_snapshot_meta_names_its_terms_page():
    metas = sorted((ROOT / "tools").glob("*.meta.json"))
    assert len(metas) == 6
    for path in metas:
        meta = json.loads(path.read_text(encoding="utf-8"))["meta"]
        url = meta.get("terms_url")
        assert isinstance(url, str) and url.startswith("https://"), f"{path.name}: no terms_url"
        assert url.split("#")[0] in ATTRIBUTION, f"{path.name}: {url} not in ATTRIBUTION.md"
        snapshot = path.name.replace(".meta.json", ".json")
        assert f"`tools/{snapshot}`" in ATTRIBUTION, f"{snapshot} is not named in ATTRIBUTION.md"
        assert "ATTRIBUTION.md" in meta.get("terms_note", ""), f"{path.name}: terms_note"


def test_datapackage_sources_match_the_sections():
    titles = [s["title"] for s in DESCRIPTOR["sources"]]
    assert titles == HEADINGS
    for s in DESCRIPTOR["sources"]:
        assert set(s) <= {"title", "path", "email", "version"}, s
        assert s["path"].startswith("https://")


def test_every_resource_points_to_attribution():
    for res in DESCRIPTOR["resources"]:
        assert res["description"].endswith("Sources and their terms of use: ATTRIBUTION.md."), res["name"]
        assert "licenses" not in res and "sources" not in res


def test_every_section_has_the_four_items():
    sections = re.split(r"^## .+$", ATTRIBUTION, flags=re.M)[1:]
    assert len(sections) == len(HEADINGS)
    for head, body in zip(HEADINGS, sections):
        for item in ("**Feeds:**", "**Source:**", "**Terms:**", "**Attribution asked for:**"):
            assert item in body, f"section {head!r} lacks {item}"


def test_the_scope_statement():
    [lic] = DESCRIPTOR["licenses"]
    assert lic["name"] == "Apache-2.0"
    assert "values taken from upstream sources remain subject to those sources' terms" in lic["title"]
    assert SCOPE in ATTRIBUTION
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    section = readme[readme.index("## 23. License and author"):readme.index("## 24. What's next")]
    assert "[`ATTRIBUTION.md`](./ATTRIBUTION.md)" in section
    assert "remain subject to those sources' terms" in section


def test_the_club_builder_writes_terms_url():
    import build_club_snapshots as b
    for stem, spec in b.SNAPSHOTS.items():
        _, sibling = b.render(stem, spec, b.load_active())
        meta = json.loads(sibling)["meta"]
        assert meta["terms_url"] == b.TERMS_URL
        assert "ATTRIBUTION.md" in meta["terms_note"]


def test_revendor_keeps_terms_url():
    import revendor_iso4217 as r
    old = json.loads((ROOT / "tools" / "iso4217_snapshot.meta.json").read_text(encoding="utf-8"))
    new = r.new_meta(old, version="9.9.9", today="2027-01-01", repo="slimissa/iso4217",
                     tag="v9.9.9", commit="0" * 40, sha256="1" * 64, review="2027-04-01",
                     snapshot_sha256="2" * 64)
    assert new["meta"]["terms_url"] == old["meta"]["terms_url"]
    assert new["meta"]["terms_note"] == old["meta"]["terms_note"]
