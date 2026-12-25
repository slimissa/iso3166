"""released_at is null in every tagged tree (v1.15.0).

Before v1.15.0, write mode kept whatever released_at the committed manifest
held. The verification-report commit of one release stamps it with that tag's
date; the next release's step 2 regenerated the manifest and kept that stamp,
so every tagged tree from v1.12.8 to v1.14.5 carried the previous tag's date
(95b020a, v1.14.5, holds 2026-12-08, the date of v1.14.4). Now write mode
keeps a stamp only for the version it was made for, and the step-2 gate
(--check --release) requires null.

Each test plays releases through the tool on a copy of the tree: bump VERSION,
regenerate (step 2), check with --release (the gate), keep the bytes (the tag),
stamp (step 7), check (the report commit).
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GEN = ROOT / "tools" / "gen_registry_release.py"
NAMES = ["VERSION", "README.md", "scripts/release.sh", "tools/release_claims.json",
         "tools/iso4217_snapshot.json", "tools/iso4217_snapshot.meta.json",
         "registry_release.schema.json", "registry_release.json", "iso3166.json",
         "schema.json", "iso3166.sql", "iso3166.postgresql.sql", "iso3166.mysql.sql",
         "iso3166.sqlite.sql", "iso3166.csv", "iso3166.excel.csv",
         "iso3166.european.csv", "iso3166.tsv", "iso3166.parquet",
         "countries_by_region.parquet", "club_memberships.csv",
         "wrappers/python/iso3166/iso3166.json",
         "wrappers/javascript/iso3166.json", "wrappers/go/iso3166.json",
         "wrappers/rust/iso3166.json", "datapackage.json", "tableschema.json"]


def gen(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(GEN), *args, "--root", str(root)],
                          capture_output=True, text=True)


def tree(tmp_path: Path) -> Path:
    for rel in NAMES:
        dst = tmp_path / rel
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, dst)
    return tmp_path


def manifest(root: Path) -> dict:
    return json.loads((root / "registry_release.json").read_text(encoding="utf-8"))


def release(root: Path, version: str, day: str) -> tuple[bytes, bytes]:
    """One release of VERSION on DAY: (the tagged manifest, the report commit's)."""
    (root / "VERSION").write_text(version + "\n", encoding="utf-8")
    claims_path = root / "tools" / "release_claims.json"
    claims = json.loads(claims_path.read_text(encoding="utf-8"))
    if version not in claims:
        claims[version] = next(iter(claims.values()))
        claims_path.write_text(json.dumps(claims, indent=2) + "\n", encoding="utf-8")
    r = gen(root)                                            # step 2: regenerate
    assert r.returncode == 0, r.stderr
    r = gen(root, "--check", "--release", "--version", version)  # step 2: the gate
    assert r.returncode == 0, r.stderr
    tagged = (root / "registry_release.json").read_bytes()   # step 5: the tag
    r = gen(root, "--stamp-released-at", day)                # step 7: the stamp
    assert r.returncode == 0, r.stderr
    r = gen(root, "--check", "--version", version)           # step 7: its check
    assert r.returncode == 0, r.stderr
    return tagged, (root / "registry_release.json").read_bytes()


def test_two_releases_on_different_days(tmp_path):
    root = tree(tmp_path)
    tagged_a, report_a = release(root, "9.0.0", "2027-01-10")
    tagged_b, report_b = release(root, "9.0.1", "2027-01-12")
    for tagged in (tagged_a, tagged_b):
        assert json.loads(tagged)["released_at"] is None
    assert json.loads(report_a)["released_at"] == "2027-01-10"
    assert json.loads(report_b)["released_at"] == "2027-01-12"
    assert tagged_a != report_a and tagged_b != report_b


def test_two_releases_on_the_same_day(tmp_path):
    root = tree(tmp_path)
    tagged_a, report_a = release(root, "9.0.0", "2027-01-10")
    tagged_b, report_b = release(root, "9.0.1", "2027-01-10")
    assert json.loads(tagged_a)["released_at"] is None
    assert json.loads(tagged_b)["released_at"] is None
    assert json.loads(report_b)["released_at"] == "2027-01-10"
    # The report commit always changes the manifest: null -> the tag date.
    assert tagged_b != report_b


def test_regression_95b020a(tmp_path):
    """v1.14.4's report stamped 2026-12-08; v1.14.5 was tagged the same day.

    The committed manifest of a1a4f74 (v1.14.4's report commit) held
    released_at 2026-12-08. Step 2 of v1.14.5 kept it, so the tagged tree
    95b020a held v1.14.4's date, and the report commit's stamp changed
    nothing in the file (it touched two files instead of three).
    """
    root = tree(tmp_path)
    doc = manifest(root)
    # The state after v1.14.4's report commit.
    (root / "VERSION").write_text("1.14.4\n", encoding="utf-8")
    claims_path = root / "tools" / "release_claims.json"
    claims = json.loads(claims_path.read_text(encoding="utf-8"))
    claims.setdefault("1.14.4", next(iter(claims.values())))
    claims_path.write_text(json.dumps(claims, indent=2) + "\n", encoding="utf-8")
    assert gen(root).returncode == 0
    assert gen(root, "--stamp-released-at", "2026-12-08").returncode == 0
    assert manifest(root)["released_at"] == "2026-12-08"
    assert manifest(root)["version"] == "1.14.4"
    # v1.14.5, the same day.
    tagged, report = release(root, "1.14.5", "2026-12-08")
    assert json.loads(tagged)["released_at"] is None, "the tagged tree inherited v1.14.4's stamp"
    assert json.loads(report)["released_at"] == "2026-12-08"
    assert tagged != report, "the report commit must change registry_release.json"
    assert doc["registry"] == "iso3166"


def test_the_release_gate_refuses_a_stamp(tmp_path):
    root = tree(tmp_path)
    version = (root / "VERSION").read_text(encoding="utf-8").strip()
    assert gen(root, "--stamp-released-at", "2026-12-08").returncode == 0
    r = gen(root, "--check", "--release", "--version", version)
    assert r.returncode == 1
    assert "released_at is '2026-12-08'; the tree a release tags carries null" in r.stderr
    # Outside the release gate the stamp is fine.
    assert gen(root, "--check", "--version", version).returncode == 0


def test_write_mode_keeps_a_stamp_for_the_same_version(tmp_path):
    """Regenerating between releases (counts moved) keeps the report's stamp."""
    root = tree(tmp_path)
    assert gen(root, "--stamp-released-at", "2026-12-08").returncode == 0
    assert gen(root).returncode == 0
    assert manifest(root)["released_at"] == "2026-12-08"


def test_release_needs_check(tmp_path):
    root = tree(tmp_path)
    r = gen(root, "--release")
    assert r.returncode == 2 and "--release needs --check" in r.stderr


def test_release_sh_gate_runs_check_release():
    text = (ROOT / "scripts" / "release.sh").read_text(encoding="utf-8")
    assert 'gate python3 tools/gen_registry_release.py --check --release --version "$VERSION"' in text
    # Step 7 checks without --release: the stamp is expected there.
    assert ('python3 tools/gen_registry_release.py --check --version "$VERSION" \\\n'
            '        || die "registry_release.json does not match the tree after stamping released_at"'
            ) in text
