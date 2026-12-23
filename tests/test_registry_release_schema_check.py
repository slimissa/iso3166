"""gen_registry_release.py --check validates against registry_release.schema.json.

From v1.15.5 --check validates the committed registry_release.json against
the schema (draft 2020-12, with format checking) before any other check, so a
malformed manifest is reported as SCHEMA, with the failing key, rather than
as a byte difference. One test per mutation class.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import jsonschema
import pytest

from test_gen_registry_release import _copy_tree, gen

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
import gen_registry_release  # noqa: E402
import release_paths  # noqa: E402

SCHEMA = json.loads((ROOT / "registry_release.schema.json").read_text(encoding="utf-8"))
KEYS = ["registry", "version", "format_version", "schema_version", "released",
        "released_at", "commit", "tag", "tag_object", "distribution", "source",
        "files", "counts", "vendors"]


def _mutate(root: Path, fn) -> None:
    path = root / "registry_release.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    fn(doc)
    path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def test_the_schema_describes_every_key_and_nothing_else():
    jsonschema.Draft202012Validator.check_schema(SCHEMA)
    assert SCHEMA["$schema"] == "https://json-schema.org/draft/2020-12/schema"
    assert SCHEMA["additionalProperties"] is False
    assert sorted(SCHEMA["properties"]) == sorted(KEYS) == sorted(SCHEMA["required"])
    committed = json.loads((ROOT / "registry_release.json").read_text(encoding="utf-8"))
    assert list(committed) == KEYS


def test_the_committed_file_validates():
    committed = json.loads((ROOT / "registry_release.json").read_text(encoding="utf-8"))
    assert gen_registry_release.schema_problems(ROOT, committed) == []


@pytest.mark.parametrize("key, value", [
    ("released_at", None), ("released_at", "2026-12-23"),
    ("commit", None), ("commit", "a" * 40),
    ("tag", None), ("tag", "v1.15.5"),
    ("tag_object", None), ("tag_object", "b" * 40),
])
def test_nullable_keys_take_null_or_their_format(key, value):
    doc = json.loads((ROOT / "registry_release.json").read_text(encoding="utf-8"))
    doc[key] = value
    assert gen_registry_release.schema_problems(ROOT, doc) == []


MUTATIONS = {
    "missing key": (lambda d: d.pop("distribution"),
                    "(top level): 'distribution' is a required property"),
    "extra key": (lambda d: d.update(signed_by="someone"),
                  "(top level): Additional properties are not allowed ('signed_by' was unexpected)"),
    "wrong type": (lambda d: d["counts"].update(active="252"),
                   "counts/active: '252' is not of type 'integer'"),
    "bad date": (lambda d: d.update(released="2026-02-30"),
                 "released: '2026-02-30' is not a 'date'"),
}


@pytest.mark.parametrize("name", sorted(MUTATIONS))
def test_each_mutation_class_fails_as_schema(tmp_path, name):
    fn, message = MUTATIONS[name]
    root = _copy_tree(tmp_path)
    assert gen("--check", root=root).returncode == 0
    _mutate(root, fn)
    r = gen("--check", root=root)
    assert r.returncode == 1, r.stdout + r.stderr
    assert f"SCHEMA: registry_release.json: {message}" in r.stderr, r.stderr
    assert "DRIFT" not in r.stderr, "the schema is checked before the byte comparison"


def test_a_bad_released_at_and_a_bad_sha_are_schema_errors(tmp_path):
    root = _copy_tree(tmp_path)
    _mutate(root, lambda d: (d.update(released_at="2026-13-01", commit="XYZ")))
    r = gen("--check", root=root)
    assert r.returncode == 1
    assert "SCHEMA: registry_release.json: commit:" in r.stderr
    assert "SCHEMA: registry_release.json: released_at:" in r.stderr


def test_release_paths_lists_the_schema_as_the_contract():
    paths = release_paths.derive(ROOT)
    assert paths["registry_release.schema.json"].startswith("contract:")
