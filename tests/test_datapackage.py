"""datapackage.json and tableschema.json, offline.

tools/gen_datapackage.py writes a Data Package (v2) descriptor of the
exports and the JSON, and the one Table Schema the four delimited exports
share. This file checks that both match the tree, that every resource's
bytes and hash are the file's, that the schema's fields are the header of all
four tabular files, and that every cell of iso3166.csv satisfies its declared
type, pattern, enum and required (a small validator here, not a library).
"""
from __future__ import annotations

import csv
import datetime
import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
from collections import Counter
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
GEN = ROOT / "tools" / "gen_datapackage.py"
DESCRIPTOR = json.loads((ROOT / "datapackage.json").read_text(encoding="utf-8"))
SCHEMA = json.loads((ROOT / "tableschema.json").read_text(encoding="utf-8"))

RESOURCES = [
    ("iso3166-csv", "iso3166.csv"),
    ("iso3166-european-csv", "iso3166.european.csv"),
    ("iso3166-excel-csv", "iso3166.excel.csv"),
    ("iso3166-tsv", "iso3166.tsv"),
    ("club-memberships-csv", "club_memberships.csv"),
    ("iso3166-json", "iso3166.json"),
    ("iso3166-parquet", "iso3166.parquet"),
    ("countries-by-region-parquet", "countries_by_region.parquet"),
]


def run(*args, root=None):
    cmd = [sys.executable, str(GEN), *args]
    if root is not None:
        cmd += ["--root", str(root)]
    return subprocess.run(cmd, capture_output=True, text=True)


def _rows(path: str) -> list[list[str]]:
    res = next(r for r in DESCRIPTOR["resources"] if r["path"] == path)
    text = (ROOT / path).read_bytes().decode("utf-8")
    if text.startswith("\ufeff"):
        text = text[1:]
    return list(csv.reader(io.StringIO(text, newline=""), delimiter=res["dialect"]["delimiter"]))


# ---- the files match the tree -----------------------------------------------

def test_check_passes_on_the_tree():
    r = run("--check")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "OK: datapackage.json, tableschema.json match the tree" in r.stdout


def test_the_package():
    assert DESCRIPTOR["$schema"] == "https://datapackage.org/profiles/2.0/datapackage.json"
    assert DESCRIPTOR["name"] == "iso3166"
    assert DESCRIPTOR["version"] == (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    [lic] = DESCRIPTOR["licenses"]
    assert (lic["name"], lic["path"]) == ("Apache-2.0", "LICENSE")
    assert lic["title"].startswith("Apache License 2.0: the repository's code, documentation, tests")
    assert "remain subject to those sources' terms (ATTRIBUTION.md)" in lic["title"]
    assert (ROOT / "LICENSE").is_file()
    assert DESCRIPTOR["homepage"] == "https://github.com/slimissa/iso3166"
    assert "contributors" not in DESCRIPTOR


def test_the_resource_names_and_paths():
    assert [(r["name"], r["path"]) for r in DESCRIPTOR["resources"]] == RESOURCES
    assert not any(r["path"].endswith(".sql") for r in DESCRIPTOR["resources"])


@pytest.mark.parametrize("name, path", RESOURCES)
def test_bytes_and_hash_are_the_files(name, path):
    res = next(r for r in DESCRIPTOR["resources"] if r["name"] == name)
    data = (ROOT / path).read_bytes()
    assert res["bytes"] == len(data)
    assert res["hash"] == "sha256:" + hashlib.sha256(data).hexdigest()


def test_tabular_resources_share_one_schema_by_path_with_their_own_dialect():
    tabular = [r for r in DESCRIPTOR["resources"]
               if r.get("type") == "table" and r["path"] != "club_memberships.csv"]
    assert [r["path"] for r in tabular] == [p for _, p in RESOURCES[:4]]
    assert {r["schema"] for r in tabular} == {"tableschema.json"}
    assert [r["dialect"]["delimiter"] for r in tabular] == [",", ";", ",", "\t"]
    assert all(r["dialect"]["lineTerminator"] == "\n" and r["encoding"] == "utf-8"
               for r in tabular)
    excel = tabular[2]
    assert (ROOT / excel["path"]).read_bytes()[:3] == b"\xef\xbb\xbf"
    assert "byte order mark" in excel["description"]
    for r in DESCRIPTOR["resources"][5:]:
        assert "schema" not in r and "type" not in r
    assert "schema.json" in DESCRIPTOR["resources"][5]["description"]


def test_the_output_is_deterministic(tmp_path):
    first = (ROOT / "datapackage.json").read_bytes()
    assert first.endswith(b"\n") and b"\r" not in first
    assert json.dumps(DESCRIPTOR, indent=2, ensure_ascii=False, sort_keys=True) + "\n" == first.decode()


# ---- the Table Schema against the data --------------------------------------

def test_the_fields_are_the_header_of_all_four_tabular_files():
    names = [f["name"] for f in SCHEMA["fields"]]
    assert len(names) == 26
    for _, path in RESOURCES[:4]:
        assert _rows(path)[0] == names, path


def test_the_schema_shape():
    assert SCHEMA["missingValues"] == [""]
    assert "primaryKey" not in SCHEMA
    assert SCHEMA["uniqueKeys"] == [["alpha_2", "alpha_4"]]
    types = {f["name"]: f["type"] for f in SCHEMA["fields"]}
    assert set(types.values()) == {"string", "boolean", "date"}
    numeric = next(f for f in SCHEMA["fields"] if f["name"] == "numeric")
    assert numeric["type"] == "string" and numeric["constraints"]["pattern"] == "^[0-9]{3}$"
    status = next(f for f in SCHEMA["fields"] if f["name"] == "status")
    assert status["constraints"]["enum"] == ["officially-assigned", "withdrawn",
                                             "exceptionally-reserved", "user-assigned"]
    for name in ("currency_codes", "calling_codes", "tlds", "languages", "borders",
                 "replaced_by", "eu_membership", "eea_membership", "eurozone_membership",
                 "customs_union"):
        field = next(f for f in SCHEMA["fields"] if f["name"] == name)
        assert field["type"] == "string" and "`|`" in field["description"], name


TRUE, FALSE = {"true", "True", "TRUE", "1"}, {"false", "False", "FALSE", "0"}


def cell_problems(field: dict, value: str) -> list[str]:
    """Table Schema semantics for the types and constraints this schema uses."""
    out = []
    c = field.get("constraints", {})
    if value in SCHEMA["missingValues"]:
        return ["required but missing"] if c.get("required") else []
    t = field["type"]
    if t == "boolean" and value not in TRUE | FALSE:
        out.append(f"{value!r} is not a boolean")
    if t == "date":
        try:
            datetime.date.fromisoformat(value)
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
                raise ValueError
        except ValueError:
            out.append(f"{value!r} is not a yyyy-mm-dd date")
    if "pattern" in c and not re.fullmatch(c["pattern"].strip("^$"), value):
        out.append(f"{value!r} does not match {c['pattern']}")
    if "enum" in c and value not in c["enum"]:
        out.append(f"{value!r} is not in the enum")
    return out


def test_every_cell_of_iso3166_csv_satisfies_its_field():
    rows = _rows("iso3166.csv")
    header, body = rows[0], rows[1:]
    assert len(body) == 282
    fields = {f["name"]: f for f in SCHEMA["fields"]}
    problems = [f"row {i} {name}: {p}" for i, row in enumerate(body, 2)
                for name, value in zip(header, row) for p in cell_problems(fields[name], value)]
    assert problems == []


def test_required_is_set_exactly_where_no_cell_is_empty():
    rows = _rows("iso3166.csv")
    header, body = rows[0], rows[1:]
    for i, name in enumerate(header):
        field = next(f for f in SCHEMA["fields"] if f["name"] == name)
        no_empty = all(row[i] != "" for row in body)
        assert bool(field.get("constraints", {}).get("required")) == no_empty, name


def test_the_unique_key_holds_with_and_without_null_exclusion():
    rows = _rows("iso3166.csv")
    header, body = rows[0], rows[1:]
    a2, a4 = header.index("alpha_2"), header.index("alpha_4")
    with_nulls = Counter((r[a2], r[a4]) for r in body)
    assert max(with_nulls.values()) == 1
    non_null = Counter((r[a2], r[a4]) for r in body if r[a4])
    assert len(non_null) == 30 and max(non_null.values()) == 1
    assert len({r[a2] for r in body}) < len(body), "alpha_2 alone is not a key"


def test_the_validator_catches_bad_cells():
    fields = {f["name"]: f for f in SCHEMA["fields"]}
    assert cell_problems(fields["numeric"], "20") == ["'20' does not match ^[0-9]{3}$"]
    assert cell_problems(fields["status"], "assigned") == ["'assigned' is not in the enum"]
    assert cell_problems(fields["independent"], "yes") == ["'yes' is not a boolean"]
    assert cell_problems(fields["last_verified"], "2026-13-01")
    assert cell_problems(fields["name"], "") == ["required but missing"]
    assert cell_problems(fields["note"], "") == []


# ---- stale and cannot-run ---------------------------------------------------

def _scratch(tmp_path: Path) -> Path:
    root = tmp_path / "tree"
    root.mkdir()
    for rel in ["VERSION", "datapackage.json", "tableschema.json"] + [p for _, p in RESOURCES]:
        shutil.copy2(ROOT / rel, root / rel)
    return root


def test_check_passes_on_a_scratch_copy(tmp_path):
    assert run("--check", root=_scratch(tmp_path)).returncode == 0


def test_changing_one_exported_byte_makes_check_exit_1(tmp_path):
    root = _scratch(tmp_path)
    data = bytearray((root / "iso3166.tsv").read_bytes())
    data[-2] ^= 0x01
    (root / "iso3166.tsv").write_bytes(bytes(data))
    r = run("--check", root=root)
    assert r.returncode == 1
    assert "STALE: datapackage.json" in r.stderr
    assert "tableschema.json" not in r.stderr


def test_a_missing_described_file_is_exit_2_not_stale(tmp_path):
    root = _scratch(tmp_path)
    (root / "iso3166.parquet").unlink()
    r = run("--check", root=root)
    assert r.returncode == 2
    assert r.stderr.startswith("error: iso3166.parquet:") and "STALE" not in r.stderr


def test_write_mode_reproduces_the_committed_bytes(tmp_path):
    root = _scratch(tmp_path)
    for rel in ("datapackage.json", "tableschema.json"):
        (root / rel).unlink()
    assert run(root=root).returncode == 0
    for rel in ("datapackage.json", "tableschema.json"):
        assert (root / rel).read_bytes() == (ROOT / rel).read_bytes(), rel
