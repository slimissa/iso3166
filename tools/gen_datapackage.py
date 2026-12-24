#!/usr/bin/env python3
"""
tools/gen_datapackage.py

Writes datapackage.json, a Frictionless Data Package (v2) descriptor of the
registry's files, and tableschema.json, the one Table Schema the four
delimited exports share by path.

    datapackage.json   $schema, name, title, description, version (= VERSION),
                       homepage, licenses, sources, and one resource per
                       described file, each with bytes and hash ("sha256:<hex>")
                       of the file as committed
    tableschema.json   the Table Schema of iso3166.csv, iso3166.european.csv,
                       iso3166.excel.csv and iso3166.tsv: one field per column
                       in CSV order, missingValues [""], no primaryKey,
                       uniqueKeys [["alpha_2", "alpha_4"]]

Resources: the four delimited exports (type "table", each with its own
dialect), iso3166.json (its JSON Schema, schema.json, is named in the
description: a Data Package resource's `schema` is a Table Schema), and the
two Parquet files (format "parquet", no hand-written schema). The SQL exports
are not described.

release.sh step 2 runs it after the exports, sync_wrappers.py and
gen_state_doc.py and before gen_registry_release.py, which lists both files;
attest-release.yml attests both (release_paths.py ATTESTED_PRODUCERS).
datapackage.json's version is the site "datapackage-version" in
tools/version_axes.json.

Deterministic: keys sorted, resources and fields in a fixed order, two-space
indent, a trailing newline, no timestamps.

Usage:
    python3 tools/gen_datapackage.py            # write both files
    python3 tools/gen_datapackage.py --check    # compare with the committed files

Exit codes (D6):
    0  written / both committed files match
    1  a committed file is stale or missing (--check)
    2  cannot run: a described file, VERSION or the registry is missing or
       unreadable; nothing was compared
"""
from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path
from typing import Any

PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT = "datapackage.json"
TABLESCHEMA = "tableschema.json"
TARGETS = (OUTPUT, TABLESCHEMA)

PACKAGE_PROFILE = "https://datapackage.org/profiles/2.0/datapackage.json"
TABLESCHEMA_PROFILE = "https://datapackage.org/profiles/2.0/tableschema.json"
REPOSITORY = "https://github.com/slimissa/iso3166"
STATUSES = ["officially-assigned", "withdrawn", "exceptionally-reserved", "user-assigned"]

LIST_NOTE = ("A list: items separated by `|` in one cell; an empty cell is an empty list. "
             "Typed `string`: the specification's `list` type (delimiter `|`) is not accepted "
             "by its own v2.0 Table Schema profile.")
CLUB_NOTE = ("Membership periods, `start:end` (ISO dates; an empty end means still a member), "
             "several separated by `|` in one cell. Empty: never a member, and every withdrawn "
             "entry.")

# name, type, required, extra properties, description. CSV column order.
FIELDS: tuple[tuple[str, str, bool, dict[str, Any], str], ...] = (
    ("alpha_2", "string", True, {},
     "ISO 3166-1 alpha-2 code. Not unique on its own: a withdrawn code can repeat an assigned one."),
    ("alpha_3", "string", True, {}, "ISO 3166-1 alpha-3 code. Not unique on its own."),
    ("numeric", "string", True, {"constraints_extra": {"pattern": "^[0-9]{3}$"}},
     "ISO 3166-1 numeric code as three digits with leading zeros (`020`); a string, not an "
     "integer, so the zeros survive. Not unique on its own."),
    ("name", "string", True, {}, "English short name."),
    ("status", "string", True, {"constraints_extra": {"enum": STATUSES}},
     "Assignment status of the code."),
    ("independent", "boolean", True, {}, "Whether the territory is an independent state."),
    ("official_name", "string", False, {}, "English full (official) name."),
    ("region", "string", False, {}, "UN M49 region."),
    ("subregion", "string", False, {}, "UN M49 subregion."),
    ("intermediate_region", "string", False, {}, "UN M49 intermediate region."),
    ("currency_codes", "string", False, {}, "ISO 4217 currency codes in circulation. " + LIST_NOTE),
    ("calling_codes", "string", False, {}, "International calling codes. " + LIST_NOTE),
    ("tlds", "string", False, {}, "Country-code top-level domains. " + LIST_NOTE),
    ("languages", "string", False, {}, "ISO 639-3 language codes. " + LIST_NOTE),
    ("borders", "string", False, {}, "alpha-2 codes of land neighbours. " + LIST_NOTE),
    ("note", "string", False, {}, "Free-text note; may contain line breaks."),
    ("last_verified", "date", True, {}, "Date the entry was last checked against its sources."),
    ("withdrawal_date", "date", False, {}, "Date ISO withdrew the code; withdrawn entries only."),
    ("replaced_by", "string", False, {}, "alpha-2 codes that succeeded a withdrawn code. " + LIST_NOTE),
    ("introduced", "date", False, {}, "Date ISO 3166-1 added the code, where a source dates it."),
    ("eu_membership", "string", False, {}, "European Union. " + CLUB_NOTE),
    ("eea_membership", "string", False, {}, "European Economic Area. " + CLUB_NOTE),
    ("eurozone_membership", "string", False, {}, "Euro area. " + CLUB_NOTE),
    ("customs_union", "string", False, {}, "EU customs union. " + CLUB_NOTE),
    ("alpha_4", "string", False, {},
     "ISO 3166-3 alpha-4 code; set on withdrawn entries only. With alpha_2 it forms the "
     "table's one unique key; there is no primary key, because no column is unique and "
     "alpha_4 is empty on every active entry (Table Schema excludes null values from a "
     "unique-key check)."),
    ("reservation", "string", False, {}, "Reservation kind, for reserved codes."),
)

TABULAR = (
    # name, path, title, delimiter, BOM
    ("iso3166-csv", "iso3166.csv", "Registry rows, comma-separated (RFC 4180)", ",", False),
    ("iso3166-european-csv", "iso3166.european.csv", "Registry rows, semicolon-separated", ";", False),
    ("iso3166-excel-csv", "iso3166.excel.csv", "Registry rows, comma-separated, with a UTF-8 BOM", ",", True),
    ("iso3166-tsv", "iso3166.tsv", "Registry rows, tab-separated", "\t", False),
)


class InputError(Exception):
    """A described file or an input is missing or unreadable: exit 2."""


def _read(root: Path, rel: str) -> bytes:
    try:
        return (root / rel).read_bytes()
    except OSError as exc:
        raise InputError(f"{rel}: {exc.strerror or exc}") from exc


def _stat(root: Path, rel: str) -> dict[str, Any]:
    data = _read(root, rel)
    return {"bytes": len(data), "hash": "sha256:" + hashlib.sha256(data).hexdigest()}


def table_schema() -> dict[str, Any]:
    fields = []
    for name, typ, required, extra, description in FIELDS:
        field: dict[str, Any] = {"name": name, "type": typ, "description": description}
        constraints = dict(extra.get("constraints_extra", {}))
        if required:
            constraints["required"] = True
        if constraints:
            field["constraints"] = constraints
        fields.append(field)
    return {
        "$schema": TABLESCHEMA_PROFILE,
        "fields": fields,
        "missingValues": [""],
        "uniqueKeys": [["alpha_2", "alpha_4"]],
    }


def descriptor(root: Path) -> dict[str, Any]:
    try:
        version = (root / "VERSION").read_text(encoding="utf-8").strip()
    except OSError as exc:
        raise InputError(f"VERSION: {exc.strerror or exc}") from exc
    if not version:
        raise InputError("VERSION is empty")
    resources: list[dict[str, Any]] = []
    for name, path, title, delimiter, bom in TABULAR:
        res: dict[str, Any] = {
            "name": name, "path": path, "type": "table", "title": title,
            "format": "tsv" if delimiter == "\t" else "csv",
            "mediatype": "text/tab-separated-values" if delimiter == "\t" else "text/csv",
            "encoding": "utf-8",
            "dialect": {"delimiter": delimiter, "header": True, "lineTerminator": "\n",
                        "quoteChar": "\"", "doubleQuote": True},
            "schema": TABLESCHEMA,
            **_stat(root, path),
        }
        if bom:
            res["description"] = ("The same rows as iso3166.csv. The file begins with a UTF-8 "
                                  "byte order mark (EF BB BF) so that Windows Excel opens it "
                                  "as UTF-8; a reader that does not strip it sees it before the "
                                  "first header.")
        resources.append(res)
    resources.append({
        "name": "iso3166-json", "path": "iso3166.json",
        "title": "The registry (source of truth)", "format": "json",
        "mediatype": "application/json", "encoding": "utf-8",
        "description": ("Every entry with every field, and the registry's meta block. Its "
                        "structure is described by the JSON Schema schema.json in the "
                        "repository; a Data Package resource's `schema` is a Table Schema, "
                        "so it is named here rather than referenced."),
        **_stat(root, "iso3166.json"),
    })
    resources.append({
        "name": "iso3166-parquet", "path": "iso3166.parquet",
        "title": "Registry rows, Parquet", "format": "parquet",
        "description": "The registry rows as Apache Parquet; the schema is in the file's footer.",
        **_stat(root, "iso3166.parquet"),
    })
    resources.append({
        "name": "countries-by-region-parquet", "path": "countries_by_region.parquet",
        "title": "Country counts by region and subregion, Parquet", "format": "parquet",
        "description": "An aggregate derived from iso3166.parquet; the schema is in the file's footer.",
        **_stat(root, "countries_by_region.parquet"),
    })
    return {
        "$schema": PACKAGE_PROFILE,
        "name": "iso3166",
        "title": "ISO 3166 country registry",
        "description": ("ISO 3166-1 country codes with ISO 3166-3 withdrawn codes, currencies, "
                        "calling codes, top-level domains, languages, borders, UN M49 regions "
                        "and dated EU, EEA, euro area and customs-union membership. The SQL "
                        "exports are not described here."),
        "version": version,
        "homepage": REPOSITORY,
        "licenses": [{"name": "Apache-2.0", "path": "LICENSE", "title": "Apache License 2.0"}],
        "sources": [{"title": "slimissa/iso3166", "path": REPOSITORY}],
        "resources": resources,
    }


def render(doc: dict[str, Any]) -> str:
    return json.dumps(doc, indent=2, ensure_ascii=False, sort_keys=True) + "\n"


def outputs(root: Path) -> dict[str, str]:
    return {OUTPUT: render(descriptor(root)), TABLESCHEMA: render(table_schema())}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Write or check datapackage.json and tableschema.json.")
    ap.add_argument("--check", action="store_true", help="Compare with the committed files.")
    ap.add_argument("--root", type=Path, default=PROJECT_ROOT, help=argparse.SUPPRESS)
    args = ap.parse_args(argv)
    root = args.root.resolve()
    try:
        texts = outputs(root)
    except InputError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    if args.check:
        stale = []
        for rel, text in texts.items():
            path = root / rel
            if not path.is_file() or path.read_bytes() != text.encode("utf-8"):
                stale.append(rel)
        if stale:
            for rel in stale:
                print(f"STALE: {rel}; run python3 tools/gen_datapackage.py", file=sys.stderr)
            return 1
        print(f"OK: {', '.join(texts)} match the tree")
        return 0
    for rel, text in texts.items():
        (root / rel).write_text(text, encoding="utf-8", newline="\n")
    print(f"wrote {', '.join(texts)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
