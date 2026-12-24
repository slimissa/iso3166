"""datapackage.json and tableschema.json against the official v2.0 profiles.

tools/schemas/ vendors the Data Package v2.0 profiles (JSON Schema draft-07)
byte for byte from the specification's repository at tag v2.0; each has a
.meta.json with its source URL, commit, retrieval date and sha256. The
specification repository is released under the Unlicense. jsonschema is
already a dev dependency. Offline.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import jsonschema
import pytest

ROOT = Path(__file__).resolve().parent.parent
SCHEMAS = ROOT / "tools" / "schemas"
PROFILES = {
    "datapackage": ("datapackage.json", "https://datapackage.org/profiles/2.0/datapackage.json"),
    "tableschema": ("tableschema.json", "https://datapackage.org/profiles/2.0/tableschema.json"),
}


def _profile(name: str) -> dict:
    return json.loads((SCHEMAS / f"{name}-2.0.json").read_text(encoding="utf-8"))


def _validator(name: str) -> jsonschema.Draft7Validator:
    schema = _profile(name)
    jsonschema.Draft7Validator.check_schema(schema)
    return jsonschema.Draft7Validator(schema, format_checker=jsonschema.FormatChecker())


@pytest.mark.parametrize("name", sorted(PROFILES))
def test_the_vendored_profile_matches_its_meta(name):
    meta = json.loads((SCHEMAS / f"{name}-2.0.meta.json").read_text(encoding="utf-8"))
    data = (SCHEMAS / f"{name}-2.0.json").read_bytes()
    assert meta["sha256"] == hashlib.sha256(data).hexdigest()
    assert meta["profile"] == PROFILES[name][1]
    assert meta["source_version"] == "v2.0" and len(meta["source_commit"]) == 40
    assert meta["source_url"] == ("https://raw.githubusercontent.com/frictionlessdata/datapackage/"
                                  f"v2.0/profiles/target/2.0/{name}.json")
    assert meta["license"] == "Unlicense"
    assert meta["retrieved"] == "2026-12-23"
    assert _profile(name)["$schema"] == "http://json-schema.org/draft-07/schema#"


@pytest.mark.parametrize("name", sorted(PROFILES))
def test_the_generated_file_validates_against_its_profile(name):
    doc = json.loads((ROOT / PROFILES[name][0]).read_text(encoding="utf-8"))
    errors = [f"{e.json_path}: {e.message[:120]}" for e in _validator(name).iter_errors(doc)]
    assert errors == []


def test_the_descriptor_names_the_profiles_it_validates_against():
    assert json.loads((ROOT / "datapackage.json").read_text())["$schema"] == PROFILES["datapackage"][1]
    assert json.loads((ROOT / "tableschema.json").read_text())["$schema"] == PROFILES["tableschema"][1]


def test_the_profile_rejects_a_broken_descriptor():
    doc = json.loads((ROOT / "datapackage.json").read_text(encoding="utf-8"))
    doc["resources"][0]["hash"] = 123
    del doc["resources"][1]["path"]
    assert len(list(_validator("datapackage").iter_errors(doc))) >= 2
    doc = json.loads((ROOT / "datapackage.json").read_text(encoding="utf-8"))
    doc["resources"] = []
    assert list(_validator("datapackage").iter_errors(doc))


def test_the_v2_profile_does_not_accept_the_list_field_type():
    """Why the list columns are typed string (see tableschema.json's descriptions):
    the specification's text defines a `list` type with a delimiter, but its own
    v2.0 Table Schema profile has no `list` branch in the field definition."""
    schema = json.loads((ROOT / "tableschema.json").read_text(encoding="utf-8"))
    schema["fields"][10] = {"name": "currency_codes", "type": "list", "delimiter": "|",
                            "itemType": "string"}
    assert list(_validator("tableschema").iter_errors(schema))
