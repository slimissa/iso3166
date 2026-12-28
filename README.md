# ISO 3166 Country Registry

**A canonical, versioned, machine-readable registry of ISO 3166 country codes: 252 active entries and 30 withdrawn ones, each with 24 fields (22 on withdrawn entries), and four date-scoped club-membership arrays (EU, EEA, eurozone, customs union).**

One JSON file is the source of truth. Everything else (SQL, CSV, TSV, Parquet, one aggregated table, four language wrappers, a command-line tool, five temporal snapshots) is regenerated from it or checked against it, and re-verified on every push.

[![Validate](https://github.com/slimissa/iso3166/actions/workflows/validate.yml/badge.svg)](https://github.com/slimissa/iso3166/actions/workflows/validate.yml)
[![License](https://img.shields.io/badge/License-Apache_2.0-blue.svg)](./LICENSE)
[![Schema](https://img.shields.io/badge/schema-1.0.0-green.svg)](./schema.json)
[![Registry](https://img.shields.io/badge/registry-1.15.12-orange.svg)](./iso3166.json)

---

## Contents

1. [At a glance](#1-at-a-glance)
2. [Why this exists](#2-why-this-exists)
3. [Where to start](#3-where-to-start)
4. [Quick start](#4-quick-start)
   - 4b. [API contract](#4b-api-contract)
5. [The data model: three layers](#5-the-data-model-three-layers)
6. [The registry file](#6-the-registry-file)
7. [The temporal identity layer](#7-the-temporal-identity-layer)
8. [Flat exports: SQL, CSV, TSV, Parquet](#8-flat-exports-sql-csv-tsv-parquet)
9. [Countries and aggregated tables](#9-countries-and-aggregated-tables)
10. [Worked example: a strategy across four dates](#10-worked-example-a-strategy-across-four-dates)
11. [Command-line interface](#11-command-line-interface)
12. [Language wrappers](#12-language-wrappers)
13. [Validation](#13-validation)
14. [Continuous integration](#14-continuous-integration)
15. [Release pipeline](#15-release-pipeline)
16. [Versioning](#16-versioning)
17. [Project structure](#17-project-structure)
18. [Documentation index](#18-documentation-index)
19. [Contributing](#19-contributing)
20. [Known limitations](#20-known-limitations)
21. [FAQ](#21-faq)
22. [Consumed by](#22-consumed-by)
23. [License and author](#23-license-and-author)
24. [What's next](#24-whats-next)

---

## 1. At a glance

| | |
|---|---|
| **Active entries** | 252: 249 `officially-assigned`, 2 `exceptionally-reserved` (`EU`, `UK`), 1 `user-assigned` (`XK`) |
| **Withdrawn entries** | 30 (`AN`, `BU`, `CS`, `DD`, `SU`, `YU` and 24 more; see [`docs/WITHDRAWN.md`](./docs/WITHDRAWN.md)): 25 withdrawn-only codes and the 5 dual-status codes below |
| **Total** | 282. `AI`, `BQ`, `BY`, `GE` and `SK` are in both arrays: an active code reused for a different entity than the withdrawn one (Anguilla, Bonaire, Belarus, Georgia and Slovakia, against the withdrawn French Afars and Issas, British Antarctic Territory, Byelorussian SSR, Gilbert and Ellice Islands and Sikkim; see [Section 6](#a-dual-status-code)). |
| **Fields per active entry** | 24 (22 on withdrawn entries: the four club arrays are active-only, `alpha_4` and `reservation` are withdrawn-only). 8 are enrichable, 1 is temporal, 4 are club arrays. |
| **Derived queries** | 17: 13 in the Python `derived.py` mixin and 4 dated club queries in `clubs.py`, specified in [`docs/QUERIES.md`](./docs/QUERIES.md) |
| **Surfaces** | 5: four language wrappers (Python, JavaScript, Rust, Go) and one command line with 26 subcommands |
| **Club memberships** | 4: `eu_membership`, `eea_membership`, `eurozone_membership`, `customs_union`, as inclusive `{from, to}` ranges |
| **Snapshots** | 5 temporal snapshots (`introduced`, EU, EEA, eurozone, customs union); 12 `*_snapshot.json` files in `tools/` in all |
| **Flat exports** | 9: 4 SQL, 4 CSV/TSV, 1 Parquet. One more Parquet file is the aggregated layer. |
| **Gate checks** | 37 checks run in sequence in the release gate; CI runs 23 jobs; the test suites hold 1311 tests ([Section 13](#13-validation)) |
| **Cross-language cases** | 129 derived-query cases in one shared fixture, plus the lookup and field cases around them |
| **Version** | 1.15.12 (schema 1.1.0) |
| **Version sites** | 12 files carry the version ([`tools/version_axes.json`](./tools/version_axes.json)); `scripts/release.sh` bumps 7 of them and 3 more follow from regeneration ([Section 16](#16-versioning)) |
| **Dependencies** | The JSON needs none. The Python, JavaScript and Go wrappers need none; the Rust crate needs `serde` and `serde_json`. Tool time: `jsonschema`, `pyarrow==26.0.0`, `pandas`, `pytest`. |

If a number on this page disagrees with the tree, the tree wins; `tools/check_docs_match_tree.py` checks the counts, versions and lists it can.

### Known traps

Each row is a mistake the data invites, and the pattern that avoids it. `tools/check_docs_match_tree.py` checks every code, value and file this table names against the tree.

| Trap | Safe pattern |
|------|--------------|
| **`currency_at` is not historical, except for EUR.** `currency_at("VE", "2000-01-01")` returns `["VES"]`: the entry's current currency, bounded by its lifetime. For EUR only, a euro-area member answers `None` before it joined, counted from euro adoption as currency (currency of account), not from euro cash: `currency_at("DE", "1990-01-01")` returns `None`, not the Deutsche Mark. An entry that uses EUR without being a member still answers it: `currency_at("AD", "1990-01-01")` returns `["EUR"]`. | Use it to bound a date to an entry's lifetime. Take a historical currency from a dated currency source; this registry stores none. |
| **`CS` is Serbia and Montenegro, not Czechoslovakia.** The withdrawn `CS` is Serbia and Montenegro (`CSXX`); Czechoslovakia (`CSHH`) appears only in that entry's `note`. | Do not map Czechoslovak `CS` data to this entry; resolve it to `CZ` and `SK` yourself. The next major version keys withdrawn entries by `(alpha_2, alpha_4)`. |
| **Dual-status codes.** `AI`, `BQ`, `BY`, `GE` and `SK` are both an active and a withdrawn entry, for different entities. | Key on `(alpha_2, status)`, as the SQL `countries` table does. A join on `alpha_2` alone matches both entries. |
| **Null `region`.** Some entries, among them `XK` and `TW`, have no `region`, and `NULL = NULL` is not true in SQL. | Group or join on `region` with `IS NOT DISTINCT FROM` (or another null-safe equality), or handle the null rows explicitly. |
| **Not every club or `introduced` value is first-party backed.** | Read the ledgers' verdicts before relying on a date: `from_verdict` and `to_verdict` in `club_memberships.csv`, `verdict` in `tools/introduced_evidence.json`. Treat anything not `adopted` as unconfirmed. |

---

## 2. Why this exists

Every system that touches international finance, trade, shipping or identity keeps its own country list, and the lists drift. Some use alpha-2, some alpha-3, some the numeric code. Some include territories, some merge them, some include Kosovo and some do not.

**Country codes are a join dimension.** Every fact table needs them and none should own them. But identity is not enough. A fact table that carries only `alpha_2` also needs three more facts about it:

- **Time.** When did the code exist? `is_active_on("DE", "1960-01-01")` is `false`; `is_active_on("XK", "2000-01-01")` is `null`, because the source is silent and the registry says so instead of guessing.
- **Currency.** What does the country use? The registry carries the *current* currencies of an entry and bounds the answer to the entry's lifetime. It does not carry historical currencies (see [Known limitations](#20-known-limitations)).
- **Clubs.** Was the country in the EU, the EEA, the eurozone or the EU customs union on a given day? `is_eu_member_at("GB", "2010-01-01")` is `true`; `is_eu("GB")` is `false`.

This registry provides all of these as first-class, date-scoped facts in one versioned, schema-validated file. The answers are tri-state (`true`, `false`, `null`) where the source can be silent (`is_active_on`) and binary where the source is a complete range list (the four club queries). The JSON is the contract; the SQL, CSV, Parquet, wrapper and CLI forms are ways to consume it without writing a parser.

Not every field is first-party. Most enrichable fields come from ISO, the UN Statistics Division, IANA, the ITU, ISO 639-3 or the CIA World Factbook, but the four club arrays rest on Wikipedia, and 161 of the 205 dated `introduced` values on a maintainer-supplied 1974 list, under a documented, explicit exception ([`docs/decisions/introduced-field.md`](./docs/decisions/introduced-field.md), [`docs/decisions/club-memberships.md`](./docs/decisions/club-memberships.md)). 44 `introduced` dates come from ISO's own documents (ISO 3166 newsletters of 1984 to 2011), and every code's evidence is a row of [`tools/introduced_evidence.json`](./tools/introduced_evidence.json) ([`docs/decisions/introduced-evidence.md`](./docs/decisions/introduced-evidence.md)). [Section 7](#7-the-temporal-identity-layer) says exactly which, and when each snapshot is next reviewed.

---

## 3. Where to start

| If you are... | Start with |
|---------------|------------|
| A programmer who wants a library | [Language wrappers](#12-language-wrappers) |
| A database engineer | [`iso3166.postgresql.sql`](./iso3166.postgresql.sql) and the other dialects; see [Flat exports](#8-flat-exports-sql-csv-tsv-parquet) |
| An analyst in Excel, Sheets, pandas or DuckDB | [`iso3166.csv`](./iso3166.csv) or [`iso3166.parquet`](./iso3166.parquet), then the [worked example](#10-worked-example-a-strategy-across-four-dates) |
| A shell user | [Command-line interface](#11-command-line-interface) |
| Asking "was X in the EU in 2010?" | [The temporal identity layer](#7-the-temporal-identity-layer): `is_eu_member_at` |
| Asking "what currency did Y use in 1990?" | `currency_at`, and read its limits first: it returns the *current* currency, not the historical one ([Section 7](#7-the-temporal-identity-layer)) |
| Evaluating whether to trust the data | [`docs/PROVENANCE.md`](./docs/PROVENANCE.md) and [Known limitations](#20-known-limitations) |
| Contributing a correction | [Contributing](#19-contributing) and [`CONTRIBUTING.md`](./CONTRIBUTING.md) |
| Building a registry with the same discipline | [`docs/RELEASE_PATTERN.md`](./docs/RELEASE_PATTERN.md) |
| Validating a column of country codes that spans decades | [`examples/historical-entity-resolution`](./examples/historical-entity-resolution) and `is_active_on` ([Section 7](#7-the-temporal-identity-layer)) |
| Guarding a shell pipeline on a dated fact | [Command-line interface](#11-command-line-interface): `is-active-on` exits 0, 1 or 4, and a malformed date exits 2 |
| Joining another registry to this one | [Consumed by](#22-consumed-by) and [`docs/JOINS.md`](./docs/JOINS.md) |

---

## 4. Quick start

### Direct download

```bash
curl -O https://raw.githubusercontent.com/slimissa/iso3166/main/iso3166.json
```

For anything reproducible, pin a release tag instead of `main`. The versions are listed in [`CHANGELOG.md`](./CHANGELOG.md).

### Python (3.9+)

```bash
pip install -e wrappers/python
```

```python
from iso3166 import CountryRegistry

reg = CountryRegistry()
us = reg.active("US")
print(us.alpha_3, us.name)                    # USA United States of America
print(us.currency_codes, us.calling_codes)    # ('USD',) ('1',)
print(reg.by_numeric("840").alpha_2)          # US

# The temporal layer
print(reg.is_eu_member_at("GB", "2010-01-01"))   # True   (the UK left on 2020-01-31)
print(reg.is_eu("GB"))                           # False  (current status only)
print(reg.is_active_on("XK", "2000-01-01"))      # None   (source silent)
```

### JavaScript (Node 18+)

```bash
npm install ./wrappers/javascript
```

```javascript
const { CountryRegistry } = require("iso3166-registry");

const reg = new CountryRegistry();
console.log(reg.active("US").alpha_3);            // USA
console.log(reg.isEuMemberAt("GB", "2010-01-01")); // true
```

### Rust (edition 2021)

```toml
[dependencies]
iso3166-registry = { path = "wrappers/rust" }
```

```rust
use iso3166_registry::CountryRegistry;

let reg = CountryRegistry::load().unwrap();
if let Some(us) = reg.active("US") {
    println!("{} {} {:?}", us.alpha_3, us.name, us.currency_codes);
}
// A Result: Err(InvalidDate) for a malformed date, never a silent false.
println!("{}", reg.is_eu_member_at("GB", "2010-01-01").unwrap()); // true
```

### Go (1.21+)

The module path is `github.com/slimissa/iso3166-go`; its source is [`wrappers/go`](./wrappers/go). From a clone, point a `replace` directive at it.

```go
import iso3166 "github.com/slimissa/iso3166-go"

reg, _ := iso3166.Load()
if us := reg.Active("US"); us.Exists() {
    fmt.Println(us.Alpha3, us.Name, us.CurrencyCodes)
}
// err is non-nil only for a malformed date, never a silent false.
in, err := reg.IsEUMemberAt("GB", "2010-01-01")
fmt.Println(in, err) // true <nil>
```

### Any SQL database

```bash
psql -f iso3166.postgresql.sql              # PostgreSQL 12+
mysql < iso3166.mysql.sql                   # MySQL 8+ / MariaDB 10.4+
sqlite3 registry.db < iso3166.sqlite.sql    # SQLite 3.37+
psql -f iso3166.sql                         # ANSI SQL-92 (portable)
```

```sql
-- Club cells are one string per club: 'from:to|from:to', an empty end means "still a member".
SELECT alpha_2, eu_membership FROM countries WHERE alpha_2 = 'GB';
-- GB | 1973-01-01:2020-01-31
```

### pandas and DuckDB

```python
import pandas as pd
df = pd.read_parquet("iso3166.parquet")
print(df.shape)                                       # (282, 25)
print(df.loc[df.alpha_2 == "GB", "eu_membership"].iloc[0])   # 1973-01-01:2020-01-31
```

### Command line

```bash
bin/iso3166 is-eu DE                          # true
bin/iso3166 is-eu-member-at GB 2010-01-01     # true
bin/iso3166 successors YU --raw alpha_2       # CS, ME, RS (one per line)
```

---

## 4b. API contract

What each surface does with input it cannot use. An unknown code is an ordinary answer; a malformed date is an error (v1.12.5). Every row is a test in each wrapper (`test_unknown_code_contract.py`, `unknown_code.test.js`, `unknown_code_test.go`, and `unknown_code_contract` in `lib.rs`) and in `tools/cross_language_derived.py`.

| Input | Python | JavaScript | Rust | Go | CLI |
|-------|--------|------------|------|----|-----|
| `active("us")` (lowercase) | the `US` entry | the `US` entry | the `US` entry | the `US` entry | `lookup us` finds it |
| `active(" us ")` (whitespace) | `None`: lookups do not strip | `null` | `None` | zero `Country`, `Exists()` is false | not found, exit 1 |
| `active("USA")` (alpha-3) | `None`; use `by_alpha3` | `null` | `None` | zero `Country` | not found, exit 1 |
| `active("")`, `active(None)` | `None` | `null` | `None` (empty string) | zero `Country` | not found, exit 1 |
| `active("XX")` (unknown) | `None` | `null` | `None` | zero `Country` | not found, exit 1 |
| `active(840)` (not a string) | `TypeError` ("use by_numeric") | `null` | does not compile | does not compile | `lookup 840`: not found |
| `currencies("XX")` | `[]` | `[]` | empty slice | empty slice | not found, exit 1 |
| `currency_at("XX", d)` | `None` | `null` | `None` | `(nil, false)` | not found, exit 1 |
| `is_active_on("XX", d)` | `False` | `false` | `Ok(Some(false))` | `(*false, nil)` | `false`, exit 1 |
| `is_eu_member_at("XX", d)` | `False` | `false` | `Ok(false)` | `(false, nil)` | `false`, exit 1 |
| `is_eu_member_at(" de ", d)` | `True`: derived queries strip | `true` | `Ok(true)` | `(true, nil)` | `true` |
| `is_eu_member_at("DE", "2010-13-45")` | `ValueError` | `TypeError` | `Err(InvalidDate)` | `*InvalidDateError` | exit 2 |
| `is_eu_member_at("DE", date_obj)` | converted to its ISO date | `TypeError` | does not compile | does not compile | n/a |
| an extra or missing argument | `TypeError` | `TypeError` (v1.12.5; it was ignored) | does not compile | does not compile | exit 2 |

Three things the table does not let you tell apart, so do not try:

- **An unknown code and a country with no currency.** `currencies("XX")` and `currencies("AQ")` are both empty. `AQ` is a real entry with no currency. Ask `active(code)` first if the difference matters.
- **`false` for an unknown code and `false` for a known one that never joined.** `is_eu_member_at("XX", d)` and `is_eu_member_at("CH", d)` are both `false`. Check `active(code)` if you need to know the code exists.
- **An unknown country and an unknown date.** `is_active_on("XX", d)` is `false`; `is_active_on("BJ", d)` is `None` because the source is silent. `false` means "known not to be active".

---

## 5. The data model: three layers

The repository follows a three-layer model, documented in [`docs/LAYERS.md`](./docs/LAYERS.md). The layering rule is **a layer reads only the layer immediately below it**, and for the one place where it matters most, a test enforces it.

| Layer | What lives here | Rule |
|-------|-----------------|------|
| **RAW** | [`iso3166.json`](./iso3166.json) | The authoritative data, committed. Changes are reviewed by a human and cite a source. After v1.0.0 the JSON is edited directly or through an enrichment tool, never regenerated from scratch. |
| **CURATED** | 9 flat exports; 4 wrapper copies of the JSON; the cross-language fixture; `docs/WITHDRAWN.md`; `docs/STATE.md` | Regenerated from RAW by deterministic tools. Every generator has a `--check` mode that fails the build on a stale artifact. |
| **AGGREGATED** | [`countries_by_region.parquet`](./countries_by_region.parquet) | An analytical rollup. Reads only the CURATED `iso3166.parquet`, never the RAW JSON. |

**Where the rule is enforced by a tool, not by convention.** `tests/test_architecture.py` parses the syntax tree of `tools/export_aggregated.py` with Python's `ast` module and fails on any `import json`, any `from json import ...`, and any string literal that ends in `.json`. The aggregator cannot reach the RAW layer without that test failing. The enforcement covers this one edge: the other edges (for example, the exporters reading RAW and the wrappers embedding it) are enforced by the `--check` modes, which catch drift but not the choice of input.

**Two comparison semantics, on purpose.** CURATED `--check` modes compare bytes, so a library upgrade that changes the output bytes fails the check and the tool version must be pinned (`requirements-dev.txt` pins `pyarrow==26.0.0`). The AGGREGATED `--check` compares logical content with `pd.testing.assert_frame_equal`, because an aggregate is a query over CURATED, not a source of truth. [`docs/LAYERS.md`](./docs/LAYERS.md) gives the reasoning.

| Artifact | Layer | Generator | `--check` |
|----------|-------|-----------|-----------|
| `iso3166.sql`, `.postgresql.sql`, `.mysql.sql`, `.sqlite.sql` | CURATED | `tools/export_sql.py` | yes |
| `iso3166.csv`, `.excel.csv`, `.european.csv`, `.tsv` | CURATED | `tools/export_csv.py` | yes |
| `iso3166.parquet` | CURATED | `tools/export_parquet.py` | yes |
| `wrappers/{python/iso3166,javascript,go,rust}/iso3166.json` | CURATED | `tools/sync_wrappers.py` | yes |
| `tests/cross_language_consistency.json` | CURATED | `tools/gen_consistency_fixture.py` | yes |
| `docs/WITHDRAWN.md` | CURATED | `tools/gen_withdrawn_doc.py` | yes |
| `docs/STATE.md` | CURATED | `tools/gen_state_doc.py` | `tools/check_state_doc.py` (numbers, not bytes) |
| `countries_by_region.parquet` | AGGREGATED | `tools/export_aggregated.py` | yes (logical content) |
| `club_memberships.csv` | AGGREGATED | `tools/gen_club_memberships.py` (from the club snapshots and `tools/club_evidence.json`) | yes |

The release script regenerates in layer order: SQL, CSV, Parquet, aggregated, wrapper copies, fixture, `WITHDRAWN.md`, `STATE.md`, `club_memberships.csv`.

---

## 6. The registry file

[`iso3166.json`](./iso3166.json) has two top-level keys, `meta` and `countries`. `countries` holds two arrays, `active` (252) and `withdrawn` (30).

```json
{
  "meta": {
    "count_active": 252,
    "count_withdrawn": 30,
    "schema_version": "1.1.0",
    "source": "ISO 3166-1:2020 (cross-checked against UN M49)",
    "updated": "2026-11-23",
    "version": "1.15.12"
  },
  "countries": { "active": [ "..." ], "withdrawn": [ "..." ] }
}
```

### An active entry

`US`, with the multi-line `note` shortened here to its first two lines (every populated field adds one `<field> source:` line to it):

```json
{
  "alpha_2": "US",
  "alpha_3": "USA",
  "numeric": "840",
  "name": "United States of America",
  "official_name": "United States of America",
  "status": "officially-assigned",
  "independent": true,
  "region": "Americas",
  "subregion": "Northern America",
  "intermediate_region": null,
  "currency_codes": ["USD"],
  "calling_codes": ["1"],
  "tlds": [".us"],
  "languages": ["eng"],
  "borders": ["CA", "MX"],
  "introduced": "1974-09-15",
  "eu_membership": [],
  "eea_membership": [],
  "eurozone_membership": [],
  "customs_union": [],
  "withdrawal_date": null,
  "replaced_by": null,
  "last_verified": "2026-10-21",
  "note": "currency_codes source: https://www.iso.org/obp/ui/#iso:code:3166:US\ncalling_codes source: https://www.itu.int/oth/T02020000E8/en\n..."
}
```

### A club member

`GB`, which was in the EU from 1973 to 2020 and in the EEA until the end of 2020:

```json
{
  "alpha_2": "GB",
  "eu_membership": [{"from": "1973-01-01", "to": "2020-01-31"}],
  "eea_membership": [{"from": "1994-01-01", "to": "2020-12-31"}]
}
```

(Other keys omitted.) A range's `to` is the last day, inclusive; `null` means the country is still a member; `[]` means it never was.

### A withdrawn entry

`DD`, the German Democratic Republic, withdrawn 1990-10-30 (Newsletter III-13) and replaced by `DE`. A withdrawn entry has 21 fields, among them `alpha_4`, its ISO 3166-3 code; most enrichable fields are `null`:

```json
{
  "alpha_2": "DD",
  "alpha_3": "DDR",
  "alpha_4": "DDDE",
  "numeric": "278",
  "name": "German Democratic Republic",
  "status": "withdrawn",
  "independent": true,
  "official_name": null,
  "region": null,
  "subregion": "Western Europe",
  "intermediate_region": null,
  "currency_codes": null,
  "calling_codes": null,
  "tlds": null,
  "languages": null,
  "borders": null,
  "introduced": null,
  "withdrawal_date": "1990-10-30",
  "replaced_by": ["DE"],
  "last_verified": "2026-09-23",
  "note": "source: https://unstats.un.org/unsd/methodology/m49/\nname before v1.14.0: East Germany\nwithdrawal_date before v1.15.0: 1990-10-03"
}
```

### A dual-status code

Five codes are in both arrays. **`SK`** is active Slovakia (`officially-assigned`, `introduced: null`, quarantined) and withdrawn Sikkim (`alpha_3: SKM`, `alpha_4: SKIN`, withdrawn 1975-05-16, `replaced_by: ["IN"]`). **`AI`** is active Anguilla and a withdrawn entry for the French Territory of the Afars and Issas (`AIDJ`). Since v1.14.0, **`GE`** (Georgia; Gilbert and Ellice Islands, `GEHH`), **`BQ`** (Bonaire, Sint Eustatius and Saba; British Antarctic Territory, `BQAQ`) and **`BY`** (Belarus; Byelorussian SSR, `BYAA`, the same alpha-2 under a new name and alpha-3) work the same way. A consumer must therefore key on `(alpha_2, status)`: the SQL `countries` table does, and the derived queries that take a code alone let the active entry win ([`docs/QUERIES.md`](./docs/QUERIES.md)). A `replaced_by` that names such a code means its active entry: `AN`'s `BQ` is Bonaire, so the succession queries stop there. The aggregated table counts both entries.

`CS` is the one ISO 3166-3 code the registry cannot hold twice: Serbia and Montenegro (`CSXX`) is the withdrawn `CS`, and Czechoslovakia (`CSHH`) is in its `note`. It joins in the next major version, when the withdrawn key becomes `(alpha_2, alpha_4)` ([`withdrawn-alpha4.md`](./docs/decisions/withdrawn-alpha4.md)).

### Field reference

Every active entry carries 24 fields; every withdrawn entry carries 22 (no club arrays; `alpha_4` and `reservation` instead). The counts below are over the 252 active entries. A list field counts as populated when it is non-empty.

| Field | Type | Null | Empty `[]` | Meaning |
|-------|------|-----:|-----------:|---------|
| `alpha_2` | string | 0 | | ISO 3166-1 alpha-2 code; `^[A-Z]{2}$` |
| `alpha_3` | string | 0 | | ISO 3166-1 alpha-3 code |
| `numeric` | string | 0 | | Three-digit numeric code as a string, leading zeros preserved (`"020"`). Named `numeric_code` in the SQL and Parquet exports. |
| `name` | string | 0 | | Short English name |
| `status` | string | 0 | | See [Enums](#enums) |
| `independent` | boolean | 0 | | `true` for 195 of 252 entries |
| `official_name` | string or null | 3 | | Populated for every `officially-assigned` entry (249 of 249); null for `EU`, `UK`, `XK` |
| `region` | string or null | 5 | | UN M49 region; null for `AQ`, `EU`, `TW`, `UK`, `XK` |
| `subregion` | string or null | 5 | | UN M49 subregion; null for the same five |
| `intermediate_region` | string or null | 147 | | Defined by M49 only under Sub-Saharan Africa and Latin America and the Caribbean (105 populated) |
| `currency_codes` | list or null | 3 | 1 | Current ISO 4217 codes; null for `EU`, `UK`, `XK`, empty for `AQ` |
| `calling_codes` | list or null | 3 | 0 | ITU country calling codes, digits only |
| `tlds` | list or null | 3 | 5 | IANA ccTLDs, with the leading dot |
| `languages` | list or null | 3 | 1 | ISO 639-3 codes |
| `borders` | list or null | 2 | 88 | Land neighbours as alpha-2 codes; `[]` for islands and enclaves |
| `introduced` | date or null | 47 | | The date the ISO 3166-1 standard added the code ([Section 7](#7-the-temporal-identity-layer)) |
| `eu_membership` | list of ranges | 0 | 224 | 28 entries have at least one range |
| `eea_membership` | list of ranges | 0 | 221 | 31 entries |
| `eurozone_membership` | list of ranges | 0 | 231 | 21 entries |
| `customs_union` | list of ranges | 0 | 220 | 32 entries |
| `withdrawal_date` | date or null | 252 | | Null on every active entry. On a withdrawn entry, the printed date of the ISO document that deletes the code where one is read, else a kept second-hand date or null ([Section 7](#7-the-temporal-identity-layer)) |
| `replaced_by` | list or null | 252 | | Null on every active entry; set on withdrawn entries |
| `last_verified` | date | 0 | | Last date a human or tool verified the entry |
| `note` | string | 0 | | One `<field> source:` line per populated field |

The 47 nulls of `introduced` (10 quarantined, 34 source-silent, 3 not officially assigned) are the counts in `tools/introduced_snapshot.json` (`meta.counts`); [Section 7](#7-the-temporal-identity-layer) says what each class means. 29 of the 30 withdrawn entries are null too (`CS` has one), which this table does not count.

### Coverage

| Group | Count | Notes |
|-------|------:|-------|
| Active | 252 | |
| `officially-assigned` | 249 | |
| `exceptionally-reserved` | 2 | `EU`, `UK` |
| `user-assigned` | 1 | `XK` |
| Withdrawn | 30 | Every ISO 3166-3 entry but `CSHH`. 26 carry `withdrawal_date`, 14 of them dated by the ISO document that deletes the code; 4 are null (`BQ`, `BY`, `FX`, `GE`); one has `introduced` (`CS`); all have `status` `withdrawn`; `reservation` is `exceptionally-reserved` on 2 (`FX`, `SU`), `transitionally-reserved` on 7, null on 21 |
| Europe / Asia / Americas / Africa / Oceania | 51 / 50 / 57 / 60 / 29 | Active entries by `region`; 5 have none |
| `currency_codes` populated | 248 of 252 | Missing `AQ`, `EU`, `UK`, `XK` |
| `calling_codes` populated | 249 of 252 | Missing `EU`, `UK`, `XK` |
| `tlds` populated | 244 of 252 | Missing `BL`, `BQ`, `EH`, `EU`, `MF`, `UK`, `UM`, `XK` |
| `languages` populated | 248 of 252 | Missing `AQ`, `EU`, `UK`, `XK` |
| `borders` populated | 162 of 252 | |
| `subregion` populated | 247 of 252 | Missing `AQ`, `EU`, `TW`, `UK`, `XK` |

[`docs/STATE.md`](./docs/STATE.md) is the generated version of this table, and `tools/check_state_doc.py` verifies it against the tree.

### Enums

**`status`** is the one closed vocabulary on identity. Active entries use three of its four values; `withdrawn` is for the other array.

| Value | Meaning | Count |
|-------|---------|------:|
| `officially-assigned` | In ISO 3166-1 | 249 |
| `exceptionally-reserved` | Reserved by the ISO 3166/MA at request (`EU`, `UK`) | 2 |
| `user-assigned` | Free for users (`XK`) | 1 |
| `withdrawn` | No longer in the standard | 30 |

**`reservation`** (withdrawn entries only, v1.14.0) says whether ISO still reserves the alpha-2 of a withdrawn entry, from the status on its ISO alpha-2 page. It never changes `status`, which stays `withdrawn` ([`withdrawn-alpha4.md`](./docs/decisions/withdrawn-alpha4.md)).

| Value | Meaning | Count |
|-------|---------|------:|
| `exceptionally-reserved` | ISO reserves the alpha-2 at request (`FX`, `SU`) | 2 |
| `transitionally-reserved` | ISO reserves the alpha-2 for a period after the change (`AN`, `BU`, `CS`, `NT`, `TP`, `YU`, `ZR`) | 7 |
| null | ISO shows the entry as formerly used, with no current reservation of its alpha-2 | 21 |

**`region`** is one of `Africa`, `Americas`, `Asia`, `Europe`, `Oceania`, or `null`. The registry has no `classification` or `relationship` enum; those belong to the ISO 4217 registry.

Design decisions behind these fields are recorded in [`docs/decisions/v1.0.0-decisions.md`](./docs/decisions/v1.0.0-decisions.md) (with [amendments](./docs/decisions/v1.9.2-amendments.md)), [`withdrawn-codes.md`](./docs/decisions/withdrawn-codes.md), [`withdrawn-alpha4.md`](./docs/decisions/withdrawn-alpha4.md), [`introduced-field.md`](./docs/decisions/introduced-field.md) and [`club-memberships.md`](./docs/decisions/club-memberships.md).

---

## 7. The temporal identity layer

Three facts change over time for a country code: whether the code existed, which club the country was in, and what currency it used. This section is what the registry answers, how, and where it stops.

### `introduced`: when the code existed

`introduced` is the date the ISO 3166-1 standard added the code. It is not the date a country became independent or adopted a currency. Of 252 active entries, **205 are dated and 47 are null**.

| `introduced` | Count | Meaning |
|--------------|------:|---------|
| Dated from an ISO document | 44 | 30 codes by the pre-1997 ISO 3166 newsletter that adds them, read on the page image: `BF` (No. 26, 1984), `AW`, `FM`, `MH`, `MP`, `PW`, `UM` (Nos. 28 to 37, issued 1986-07-14), `MM` (III-1, 1989), the post-Soviet and post-Yugoslav codes, `ER`, `GS`, `MK`, `YT` (III-16 to III-57, 1992 to 1993) and `CD` (IV-2, 1997). `PS`, `TL`, `AX`, `GG`, `IM`, `JE`, `ME`, `RS`: the ISO 3166-1 newsletter (V-2 to V-12) that assigns the code. Each is dated by its newsletter's issue date. `BL`, `MF` (VI-1, 2007), `BQ`, `CW`, `SX` (VI-8, 2010) and `SS` (VI-10, 2011): the ISO 3166-1 newsletter of series VI that assigns the code, read on the page image; the Online Browsing Platform's change history agrees and is kept as corroboration only |
| Dated from the 1974 list | 161 | `1974-09-15`, from a maintainer-supplied list of 1974 codes. An inference: the ISO 3166:1974 text has not been read |
| Null, **quarantined** | 10 | The candidate date is not credible and no ISO document read dates the code: `BJ`, `DJ`, `KI`, `VU`, `ZW` and `NU` [confirmed]; `BY`, `UA`, `KG`, `SH` [likely] ([`docs/introduced-reconnaissance.md`](./docs/introduced-reconnaissance.md)) |
| Null, **source silent** | 34 | No source gives a date |
| Null, **not officially assigned** | 3 | `EU`, `UK`, `XK` are not in ISO 3166-1 |

Of the 30 withdrawn entries, one has an `introduced` date: `CS` (Serbia and Montenegro), 2003-07-23, the day ISO 3166-1 Newsletter V-8 assigned it in place of `YU`. 24 are recorded in `meta.null_reasons` as "start date not sourced"; `AI`, `BQ`, `BY`, `GE` and `SK` share their key with an active entry, whose value it holds.

Each of the 277 snapshot keys has a row in [`tools/introduced_evidence.json`](./tools/introduced_evidence.json) that names its class (`iso_primary`, `ma_member`, `lead_only` or `inference`), its document and its verdict. Only an `iso_primary` row that is `adopted` can set a value; [`docs/decisions/introduced-evidence.md`](./docs/decisions/introduced-evidence.md) explains why, and `tools/check_introduced_evidence.py` enforces it. Today: 45 `iso_primary` adopted (44 active codes and withdrawn `CS`), 1 `iso_primary` unconfirmed (`KG`: its newsletter III-32 was cancelled and replaced by one that does not assign it), 168 `inference` (the 161 dates of the 1974 list and the 7 quarantined codes it names), 63 `lead_only` (`NU` and `SH`, whose Wikipedia rows are refused, and 61 codes with no candidate at all). 15 rows carry a predecessor bound (`not_before`, from an ISO 3166-3 page), which narrows a date without setting one; 14 of them are now adopted and respect it. `introduced` is the publication date: where an ISO document gives an earlier decision date (the Maintenance Agency's meeting of 1992-03-24 for ten post-Soviet codes, the "Date" 1986-05-05 of the 1986 sheets), the ledger records it as `decided` and `is_active_on` answers `false` between the two dates.

**The quarantined codes.** The builder refuses a date it cannot defend rather than writing it. A code is quarantined when the Wikipedia table's date is a *change newsletter*, not an assignment date, or when the code cannot have been in the 1974 edition. 28 codes are quarantined; an ISO newsletter that adds the code overrides the quarantine, and since v1.14.2 one does so for 18 of them (`MM` by III-1, `AM`, `AZ`, `BA`, `CZ`, `EE`, `ER`, `GE`, `KZ`, `LT`, `LV`, `MD`, `RU`, `SI`, `SK`, `TJ`, `TM`, `UZ` by series III). The other 10 are null and carry their reason in `tools/introduced_snapshot.json`, `meta.null_reasons`.

| Reason | Count | Codes still null |
|--------|------:|-------|
| Successor of a withdrawn code in the tree [confirmed] | 5 | `BJ` (of `DY`), `DJ` (of `AI`), `KI` (of `CT`; the April 1980 ISO Bulletin shows it replacing `GE` in 1979), `VU` (of `NH`), `ZW` (of `RH`) |
| Post-Soviet state; cannot be in the 1974 edition [likely] | 3 | `BY`, `UA` (both "already in ISO 3166-1988" per the 1993-03-19 User Memo, which contradicts the reason), `KG` (its newsletter III-32 was cancelled and replaced) |
| The source date is a change newsletter | 2 | `SH` [likely], `NU` [confirmed] |

### `withdrawal_date`: when the code stopped

Since v1.15.0 `withdrawal_date` is the printed issue date of the ISO document that deletes the code, by the rule `introduced` follows ([`docs/decisions/withdrawal-date.md`](./docs/decisions/withdrawal-date.md)). A decision date printed beside an issue date (the 1986 sheets: "Date 1986-05-05", "issued 1986-07-14") is recorded as `decided`, and the date of the event (an independence, a merger, mostly from UN M49) as `event`; neither is adopted. Each of the 30 withdrawn entries has a row in [`tools/withdrawal_evidence.json`](./tools/withdrawal_evidence.json): 14 are dated by the deleting document (ISO 3166 and ISO 3166-1 newsletters from No. 26 of 1984 to VI-8 of 2010); 12 keep a second-hand date, labelled `inference` (`YD`'s newsletter prints two different months on its two sides, `SU`'s month digit is written over, and the rest have no deleting document in the archive or one that gives a year or a month only); 4 are null. When one newsletter deletes a code and adds its successor, the two dates are equal (checked by `tools/check_withdrawal_evidence.py`); the boundaries that are not so dated are listed, generated, in [`docs/withdrawn-completeness.md`](./docs/withdrawn-completeness.md).

### `is_active_on(code, date)`: tri-state

Was `code` an assigned ISO 3166-1 code on `date`? The answer is `true`, `false` or `null`, and `null` means "the source is silent", never "no".

- Active entry, `introduced` set: `date >= introduced`.
- Active entry, `introduced` null: `null`. (`XK`, `BJ`, and the other 45.)
- Withdrawn entry: `false` after `withdrawal_date`; `true` from 1974-01-01 up to and including it; `null` before 1974, because ISO 3166 did not exist.
- Unknown code: `false`. Malformed date: an error (Python `ValueError`, JavaScript `TypeError`, Go `error`, Rust `Err(InvalidDate)`, CLI exit 2). It was `false` before v1.12.5.

```text
is_active_on("DE", "1990-01-01")  -> true     introduced 1974-09-15
is_active_on("DE", "1960-01-01")  -> false    before introduced
is_active_on("BJ", "2000-01-01")  -> null     quarantined
is_active_on("DD", "1990-10-30")  -> true     the withdrawal date is inclusive
is_active_on("DD", "1990-10-31")  -> false    after withdrawal_date
```

On the CLI the three answers are exit 0 (`true`), 1 (`false`) and 4 (`unknown`).

### `currency_at(code, date)`: lifetime-bounded, not historical (EUR excepted)

`currency_at` is exact about *when the code exists* and approximate about *what the currency was*. Before `introduced`, after `withdrawal_date`, and wherever `introduced` is null, the answer is `None`. Otherwise it returns a copy of the entry's **current** `currency_codes`. The registry stores no currency history. The one exception is EUR (after v1.15.11): a euro-area member answers `None` before the first `from` of its `eurozone_membership`, because the registry knows it did not use the euro yet but not what it used instead.

```text
currency_at("DE", "1990-01-01") -> None      before DE joined the euro area (1999-01-01)
currency_at("DE", "1999-01-01") -> ["EUR"]
currency_at("ME", "2007-01-01") -> ["EUR"]   uses EUR without being a member: unchanged
currency_at("VE", "2000-01-01") -> ["VES"]   other currencies: current, not historical
currency_at("DD", "1990-01-01") -> ["EUR"]   a withdrawn entry returns its successor's current currency
currency_at("DE", "1960-01-01") -> None      before introduced
```

A caller who needs the currency actually in force on a past date must not rely on this query. A historical-currency source is a separate release ([Known limitations](#20-known-limitations)).

### The four club queries: date-scoped, binary

`is_eu_member_at`, `is_eea_member_at`, `is_eurozone_member_at` and `is_in_customs_union_at` take a code and a date and answer `true` or `false`. A date that is not a real `YYYY-MM-DD` is an error, not `false` (v1.12.5). They are never null: the membership arrays are complete range lists, and `[]` is a definite "never a member". Ranges are inclusive on both ends.

```text
is_eu_member_at("GB", "2020-01-31")        -> true    the last day of membership
is_eu_member_at("GB", "2020-02-01")        -> false
is_eurozone_member_at("GR", "2000-01-01")  -> false   Greece adopted the euro on 2001-01-01
```

`is_eu`, `is_eea` and `is_eurozone` are **current-status aliases**: they read the same arrays at today's date. `is_eu("GB")` is `false` because the UK is not a member today, not because it never was.

The start of each club in the data: the EU from `1958-01-01` (the founding six), the EU customs union from `1968-07-01`, the EEA from `1994-01-01`, the eurozone from `1999-01-01`. The 1974 boundary applies to `introduced` and `is_active_on`, not to the club arrays.

### `club_memberships.csv`: the club columns in long format

[`club_memberships.csv`](./club_memberships.csv) holds the same membership ranges as the four club columns, one row per range: `alpha_2, club, from, to, from_verdict, to_verdict`. `club` is `eu`, `eea`, `eurozone` or `customs_union`; `from` and `to` are the snapshot's dates, inclusive, and `to` is empty while the membership is open. The two verdict columns come from the evidence ledger, [`tools/club_evidence.json`](./tools/club_evidence.json): `adopted` (a first-party document states the date), `conflict` or `unconfirmed` (the date still rests on the Wikipedia transcription); `to_verdict` is empty when `to` is. Rows follow the snapshots' `data` ranges, so the EEA's provisional-application periods, which `eea_membership` unions in, are not rows. They are sorted by club in the order above, then `alpha_2`, then `from`. `tools/gen_club_memberships.py` writes it in release step 2; `datapackage.json` describes it as the resource `club-memberships-csv`, with a Table Schema whose primary key is `alpha_2`, `club`, `from`.

### The five snapshots

Five committed snapshots feed the temporal fields. Each has a sibling `.meta.json`, and `tools/check_snapshot_freshness.py` fails the release gate when a `review_by` date passes. A date cannot see a sibling that shipped ten releases: `check_snapshot_freshness.py --check-upstream` (opt-in, network, warns only) compares `meta.source_version` with the source repository's stable tags, and `tools/check_consumers_current.py` does the same for the registries that vendor this one.

| Snapshot | Feeds | Source | Vendored | `review_by` |
|----------|-------|--------|----------|-------------|
| `introduced_snapshot.json` | `introduced` | 44 active codes and the withdrawn `CS`: an ISO document each, 30 by an ISO 3166 newsletter of 1984 to 1997, 8 and `CS` by an ISO 3166-1 newsletter of series V (1999 to 2006), 6 by an ISO 3166-1 newsletter of series VI (2007 to 2011). 161 codes: a maintainer-supplied 1974 list. Wikipedia, ISO 3166-1 Changes (edition and newsletter table), permalinked `oldid=1258392980`, dates none: its candidates for `NU` and `SH` are refused. Per code: `tools/introduced_evidence.json` | 2026-10-28 | 2027-10-28 |
| `eu_membership_snapshot.json` | `eu_membership` | Wikipedia: Member state of the European Union | 2026-10-29 | 2027-10-29 |
| `eea_membership_snapshot.json` | `eea_membership` | Wikipedia: European Economic Area; provisional dates from EFTA and the EEA Legal Texts | 2026-10-29 | 2027-10-29 |
| `eurozone_membership_snapshot.json` | `eurozone_membership` | Wikipedia: Euro area, cross-checked against the Council of the EU timeline | 2026-10-29 | 2027-10-29 |
| `customs_union_snapshot.json` | `customs_union` | Wikipedia: European Union Customs Union | 2026-10-29 | 2027-10-29 |

Wikipedia is an explicit, documented exception to the registry's first-party rule. ISO 3166 does not publish club membership; the clubs' first-party sources are the treaties, agreements and decisions themselves. A first-party ledger, [`tools/club_evidence.json`](./tools/club_evidence.json), now backs 77 of the 115 range boundaries of the four club snapshots (EU 23, EEA 32, euro area 21, customs union 1), with no conflict; the other 38 are `unconfirmed` and still rest on the Wikipedia transcription. `tools/check_club_evidence.py` checks the ledger in CI and in the release gate. For `introduced`, ISO's own documents date 44 active codes and the withdrawn `CS`. 30 are dated by the ISO 3166 newsletter that adds them, from No. 26 (1984) to IV-2 (1997), read on the page images of the Maintenance Agency's documents page; 8, and `CS`, by the ISO 3166-1 newsletter of series V that assigns them (1999–2006, read as Internet Archive captures of iso.org); 6 by the ISO 3166-1 newsletter of series VI that assigns them (2007–2011). The Online Browsing Platform's change history dates none: the Maintenance Agency Secretariat explained on 2026-12-15 that a code's change or validity date there is not necessarily the publication date of the newsletter that recorded it. The other 161 dated codes rest on the maintainer-supplied 1974 list, labelled `inference` in `tools/introduced_evidence.json`; no date comes from Wikipedia. ISO answered the request for its older documents on 2026-11-30: series III and IV are on the Maintenance Agency's documents page, and old editions are obtained through the national member body. The Maintenance Agency does not distribute its historical newsletters (its reply of 2026-12-01), so Newsletters No. 1 to 24 (1974–1984) will not arrive as documents; it offered to give, per code, the newsletter number and date where it can verify them, and was asked on 2026-12-15 for 20 codes (7 active, 13 withdrawn) and Newsletter III-39; its Secretariat answered the same day that it cannot confirm any of them without the original records, and asked that the original newsletter or edition remain the primary citation. INNORPI was asked on 2026-11-30 for the 1974, 1981 and 1988 editions and for the conditions to cite them; no answer yet ([`docs/introduced-reconnaissance.md`](./docs/introduced-reconnaissance.md)). Until an answer arrives, those 161 codes stay under the exception. The four club snapshots cite the page title URL, not an `oldid` permalink; the ADR records this as a known deviation to fix at the first review.

### EEA: provisional application is modeled

Twelve countries applied the EEA Agreement provisionally before it formally entered into force for them. The EEA snapshot records both ranges and `tools/enrich_club_memberships.py` unions them into `eea_membership`, so `is_eea_member_at` answers for the day the country actually applied the agreement.

| Provisional application | Countries |
|-------------------------|-----------|
| 2004-05-01 to 2005-12-05 | `CY`, `CZ`, `EE`, `HU`, `LT`, `LV`, `MT`, `PL`, `SI`, `SK` |
| 2007-08-01 to 2011-11-08 | `BG`, `RO` |

`HR` has formal dates only: its provisional application is not dated in the sources read. The UK's EEA end date is `2020-12-31`; the source's state table says 31 January 2020, its prose says 31 December 2020, and the snapshot records the prose date and flags it as likely.

### Known gaps

- No historical currencies; `currency_at` returns the current currency for the lifetime-bounded answer.
- `introduced` is null for 47 active entries and 29 of the 30 withdrawn ones; `is_active_on` answers `null` for the active ones, and for the four withdrawn entries without a `withdrawal_date`.
- Nothing before 1974 can be dated for the identity layer. The club arrays reach back to 1958.
- The club ranges come from Wikipedia and are reviewed once a year.

---

## 8. Flat exports: SQL, CSV, TSV, Parquet

All nine flat exports are CURATED. They are regenerated from `iso3166.json`, committed, and compared in CI by each generator's `--check` mode.

| Artifact | Columns | Rows | Generator |
|----------|--------:|-----:|-----------|
| `iso3166.sql`, `.postgresql.sql`, `.mysql.sql`, `.sqlite.sql` | 25 (`countries`) + 2 (`country_currencies`) | 282 + 249 | `tools/export_sql.py` |
| `iso3166.csv`, `.excel.csv`, `.european.csv`, `.tsv` | 26 | 282 | `tools/export_csv.py` |
| `iso3166.parquet` | 26 | 282 | `tools/export_parquet.py` |

Rows are active and withdrawn entries together (252 + 30). Filter on `status` (`<> 'withdrawn'`) for active only.

**Serialization of lists and clubs.** A list field is one string with items joined by `|` (`ES|FR`, `AT|BE|CH|CZ|DK|FR|LU|NL|PL`). A club array is one string of `from:to` ranges joined by `|`: `1973-01-01:2020-01-31` is one range, and an empty end (`2004-05-01:`) means still a member. A country that was never a member, and every withdrawn entry, has an empty cell (CSV, TSV) or `NULL` (SQL, Parquet). The logic is in `tools/club_format.py`.

### SQL

Four self-contained files, one per dialect, each with the same two tables.

| File | Target |
|------|--------|
| [`iso3166.sql`](./iso3166.sql) | ANSI SQL-92, portable default |
| [`iso3166.postgresql.sql`](./iso3166.postgresql.sql) | PostgreSQL 12+ |
| [`iso3166.mysql.sql`](./iso3166.mysql.sql) | MySQL 8+ / MariaDB 10.4+ |
| [`iso3166.sqlite.sql`](./iso3166.sqlite.sql) | SQLite 3.37+ |

`countries` has 25 columns and the primary key `(alpha_2, status)`, which is what lets `AI`, `BQ`, `BY`, `GE` and `SK` appear twice. Withdrawn rows have `status` `withdrawn`, and `reservation` says whether ISO still reserves the alpha-2; the active filter is `status IN ('officially-assigned', 'user-assigned', 'exceptionally-reserved')`. `country_currencies` is a join table of `(country_alpha_2, currency_code)`, 249 rows. `currency_codes` is therefore not a column of `countries`. The four club arrays are `VARCHAR(80)` strings in the format above. Loading `iso3166.sqlite.sql` into SQLite yields 282 and 249 rows.

```sql
SELECT alpha_2, name FROM countries WHERE status <> 'withdrawn' AND region = 'Europe';
SELECT country_alpha_2 FROM country_currencies WHERE currency_code = 'EUR';
```

### CSV and TSV

Four files, one per audience. LF line endings, a header row, 26 columns, 282 data rows.

| File | Audience | Quirk |
|------|----------|-------|
| [`iso3166.csv`](./iso3166.csv) | Every CSV parser | RFC 4180, comma-delimited |
| [`iso3166.excel.csv`](./iso3166.excel.csv) | Excel on Windows | UTF-8 BOM; the only file with one |
| [`iso3166.european.csv`](./iso3166.european.csv) | European Excel locales | Semicolon-delimited |
| [`iso3166.tsv`](./iso3166.tsv) | Terminal, clipboard, Sheets | Tab-separated |

Columns, in order: `alpha_2`, `alpha_3`, `numeric`, `name`, `status`, `independent`, `official_name`, `region`, `subregion`, `intermediate_region`, `currency_codes`, `calling_codes`, `tlds`, `languages`, `borders`, `note`, `last_verified`, `withdrawal_date`, `replaced_by`, `introduced`, `eu_membership`, `eea_membership`, `eurozone_membership`, `customs_union`, `alpha_4` and `reservation` (both withdrawn rows only; v1.14.0, last so that no column moved).

Read `numeric` and `calling_codes` as text: `020` is Andorra, and a spreadsheet will turn it into `20`. Note that `note` contains newlines inside a quoted field.

### Parquet

[`iso3166.parquet`](./iso3166.parquet): columnar, typed, 26 columns, 282 rows. Columns follow the CSV, except that `numeric` is named `numeric_code`.

- `currency_codes`, `calling_codes`, `tlds`, `languages`, `borders` and `replaced_by` are native lists of strings (for example `list<string>` for `currency_codes`), not pipe-joined.
- `independent` is a native boolean.
- The four club columns are **strings**, in the `from:to|from:to` format. Parquet could hold structs; the registry serializes the clubs so that the CSV, SQL and Parquet cells are identical.
- Null is a real null.

**Footer metadata.** The file carries `iso3166.version`, `iso3166.updated`, `iso3166.schema_version` and `iso3166.generator`. A consumer who receives only the `.parquet` file can tell which registry version produced it, and the footer version is one of the version sites.

```python
import pyarrow.parquet as pq
print(pq.read_table("iso3166.parquet").schema.metadata[b"iso3166.version"])   # b'1.15.12'
```

### Data Package

[`datapackage.json`](./datapackage.json) is a [Frictionless Data Package](https://datapackage.org/) (2.0) descriptor of the files above: the four CSV/TSV exports, `club_memberships.csv` (with its own Table Schema, inline), `iso3166.json` and the two Parquet files, each with its size and SHA-256 (`hash`), the registry's version and licence. Its `licenses` entry is Apache-2.0 with a `title` stating that scope, `sources` has one entry per section of [`ATTRIBUTION.md`](./ATTRIBUTION.md), and every resource's `description` points there. The SQL exports are not described. `tools/gen_datapackage.py` writes it in release step 2, after the exports; its `--check` runs in the release preflight and in `tests/test_datapackage.py`. It validates against the vendored Data Package 2.0 profiles in `tools/schemas/` (`tests/test_datapackage_profile.py`).

The four delimited exports share one Table Schema, [`tableschema.json`](./tableschema.json), each with its own dialect. It has no primary key: no column is unique (a withdrawn `alpha_2` can repeat an assigned one, `alpha_3` repeats for `ATF`, `numeric` repeats), and the `(alpha_2, alpha_4)` key of the withdrawn list belongs to the next major version. It declares one unique key, `(alpha_2, alpha_4)`: Table Schema excludes null values from a unique-key check, so it constrains the 30 withdrawn rows, and the data also satisfies it with nulls counted. `numeric` is a string with the pattern `^[0-9]{3}$`. List and club columns are typed `string`, with the `|` separator in each field's description: the specification's text defines a `list` type with a delimiter, but its own 2.0 Table Schema profile does not accept it.

```bash
pip install frictionless
for r in iso3166-csv iso3166-european-csv iso3166-excel-csv iso3166-tsv iso3166-json; do
  frictionless validate datapackage.json --resource-name "$r"
done
```

```python
from frictionless import Package
rows = Package("datapackage.json").get_resource("iso3166-csv").read_rows()   # 282 rows, typed
```

Validate resource by resource, as above: each of those five is VALID. `frictionless validate datapackage.json` on the whole package exits 1 with frictionless 5.21, because of two defects in its Parquet support, not in the files: its type detection fails on the list columns of `iso3166.parquet`, and it cannot measure a Parquet file's size, so it reports `countries_by_region.parquet` with a `byte-count` error although the file matches the `bytes` and `hash` that `datapackage.json` records for it (`gen_datapackage.py --check` verifies both). `pyarrow` reads both Parquet files as shown above.

### Comparison semantics and the build pin

`export_sql.py --check`, `export_csv.py --check` and `export_parquet.py --check` regenerate in memory and compare with the committed file; `export_aggregated.py --check` compares logical content. Parquet bytes depend on the `pyarrow` version, so [`requirements-dev.txt`](./requirements-dev.txt) pins `pyarrow==26.0.0`, and [`constraints.txt`](./constraints.txt) repeats the pin. `countries_by_region.parquet` is written through pandas, which records its own version in the file's footer, so `constraints.txt` also pins `pandas==3.0.6`, the version that wrote the committed file; with another pandas the aggregate regenerates with different bytes, and its `hash` in `datapackage.json` and `registry_release.json` would change. `tests/test_pip_pins.py` fails, naming file, job and line, when a workflow install line that mentions `pyarrow` lacks `-c constraints.txt` or names another version.

---

## 9. Countries and aggregated tables

The registry has one grain: one row per `(alpha_2, status)` entry. The only table at another grain is the AGGREGATED layer.

### `countries_by_region.parquet`

**AGGREGATED.** How many entries sit in each region and subregion, and how many are independent? One row per `(region, subregion)`. 30 rows. Generated from the CURATED `iso3166.parquet` by `tools/export_aggregated.py`.

| Column | Type | Notes |
|--------|------|-------|
| `region` | string, nullable | UN M49 region; null for 13 of the 30 rows |
| `subregion` | string, nullable | Null for one row |
| `country_count` | int | Entries in the group |
| `independent_count` | int | Entries with `independent = true` |

Four properties to know before you join to it:

- **It counts all 282 entries, active and withdrawn.** `country_count` sums to 282 and `independent_count` to 206, not to the 252 and 195 of the active entries. For active-only counts, query `iso3166.parquet`.
- **Null does not equal null.** A withdrawn entry has no `region`, so the 30 withdrawn entries and the 5 active entries without a region (`AQ`, `EU`, `TW`, `UK`, `XK`) fall into rows with a null `region`. Join on region with `IS NOT DISTINCT FROM`, or an ordinary `=` join silently drops them.
- **The join key is the pair.** `Melanesia` and `Micronesia` appear under Oceania and, for withdrawn entries, with a null region; `Southern Europe` appears under Europe and under a null region. Join on `(region, subregion)`.
- **`AI`, `BQ`, `BY`, `GE` and `SK` are counted twice**, once as the active entry and once as the withdrawn one.

The file carries no `iso3166.*` footer metadata, and is not a version site.

### The vendored ISO 4217 snapshot

One more committed table sits outside the registry's grain: the list of ISO 4217 codes that `currency_codes` is checked against. It is a copy of a release of the sibling registry [`slimissa/iso4217`](https://github.com/slimissa/iso4217), not a live dependency.

**What it holds and who reads it.** [`tools/iso4217_snapshot.json`](./tools/iso4217_snapshot.json) has two sorted code lists, `active` (178 codes) and `withdrawn` (129), a `classification` map giving each active code the class slimissa/iso4217 assigns it (`circulating`, `fund`, `precious_metal`, `supranational_unit`, `bond_market_unit`, `indexation`, `settlement`, `testing`, `no_currency`), and an embedded `meta` with the counts, the source (`source`, `source_repo`, `source_version`, `iso4217_version`, `iso4217_updated`) and the review date (`review_by`, `refresh_cadence`). `tools/validate.py` layer 4 fails when a `currency_codes` value is not in `active` or is not `circulating` in the map (since v2.0.0 of the source, `active` is all of List One: funds such as BOV, metals such as XAU, the test code XTS and XXX would otherwise pass). It fails closed: `circulating` is the only accepted value, and a snapshot with no map, a code in use missing from the map, or any value outside slimissa/iso4217's schema enum at the vendored tag is an error; layer 5 and `tools/enrich_field.py --field currency_codes --check` read the same file. `tools/check_iso4217_snapshot.py` checks that it parses, has no duplicate code and agrees with its own counts, and that the map names exactly the active codes with known classes.

**The meta sibling.** [`tools/iso4217_snapshot.meta.json`](./tools/iso4217_snapshot.meta.json) records where the copy came from, in two places. Its `meta` object is the shared vendoring contract (CC-2): `source`, `source_repo`, `source_version`, `vendored_at`, `review_by` and `refresh_cadence`, equal to the same keys in the snapshot's embedded `meta`. The top level repeats `source`, `source_version` and `vendored_at`, adds `vendored_from` (the blob URL at the tag), and holds the three pins, which exist only there: `source_commit`, the commit the tag `v<source_version>` peels to, `source_sha256`, the SHA-256 of iso4217.json at that commit, and `snapshot_sha256`, the SHA-256 of the committed `tools/iso4217_snapshot.json` (`tools/revendor_iso4217.py` writes it). `tests/test_snapshot_meta.py` checks the keys, the agreement of the two copies and the cadence rule.

**The gate fetches the tag.** `tools/gen_iso4217_snapshot.py --check --at-tag` (release gate check 7) shallow-clones `v<source_version>` of `source_repo` into a temporary directory, or of the repository that `$ISO4217_UPSTREAM` names. It fails when the upstream cannot be reached or the tag is missing (exit 2, never a pass), when the tag no longer peels to `source_commit`, when the file's SHA-256 is not `source_sha256`, or when the snapshot it builds differs from the committed one (exit 1). It needs the network, so CI runs only the offline well-formedness check.

**Re-vendoring is one command.** `tools/revendor_iso4217.py --tag vX.Y.Z` fetches the tag the same way, regenerates the snapshot and rewrites the meta sibling (version, `vendored_at`, `vendored_from`, both pins, `review_by`). It writes those two files and nothing else, and it stages and commits nothing: it prints the diff to review and the steps left (the CHANGELOG entry, the gate). Run for the vendored tag on its vendoring date, it rewrites the same bytes.

**Two hashes.** `source_sha256` is the digest of what upstream published and the generator read; only `--at-tag` compares it, against a fresh fetch. `snapshot_sha256` is the digest of the committed snapshot file; `tools/gen_registry_release.py` (write and `--check`) recomputes it offline and fails, naming both values, when the file and the pin differ. The manifest's `vendors[].sha256` in [`registry_release.json`](./registry_release.json) carries the same digest. The first says what was read, the second what was written.

**Two ways to see upstream move, and what each misses.** `tools/check_snapshot_freshness.py --check-upstream` compares `source_version` with the stable `vX.Y.Z` tags of `source_repo` and says how many releases behind the copy is; it sees version numbers, not content, and only warns. `tools/gen_iso4217_snapshot.py --check --at-latest` fetches the highest stable tag and compares its codes with the snapshot, ignoring the keys that only name the release; it says whether a re-vendor would change a code (exit 1) or only the version (exit 0), and it cannot see a release that is not tagged `vX.Y.Z`. Neither writes, and neither checks a pin.

**The List One fixture.** `currency_codes` is also checked against ISO 4217 itself: [`tests/iso4217_list_one.json`](./tests/iso4217_list_one.json) holds two facts of one SIX List One publication, its date (`published`) and its alpha codes. `tests/test_currency_codes_in_list_one.py` fails on a `currency_codes` value that is not in it, unless the test names a dated, reasoned exception. The XML is not committed: `tools/gen_iso4217_list_one.py` reads a local copy (`--source PATH`) and writes, or with `--check` compares, the fixture. Its review date lives in [`tests/iso4217_list_one.meta.json`](./tests/iso4217_list_one.meta.json) (`source_published`, `vendored_at`, `meta.review_by`), which `tools/check_snapshot_freshness.py` checks with the snapshots. `tools/check_list_one_upstream.py` downloads the current List One and reports a new publication date or a changed code.

**Where each check runs.** None of the network checks runs on push (Rule 35):

| Check | Network | CI (push) | Release gate | Scheduled (daily) |
|-------|---------|:---------:|:------------:|:-----------------:|
| `check_iso4217_snapshot.py` | no | yes | yes | no |
| `check_snapshot_freshness.py` (`review_by`, snapshot and fixture) | no | yes | yes | 30 days ahead |
| `tests/test_currency_codes_in_list_one.py`, `tests/test_snapshot_meta.py` | no | yes | yes | no |
| `gen_iso4217_snapshot.py --check --at-tag` | yes | no | yes | yes |
| `gen_iso4217_snapshot.py --check --at-latest` | yes | no | no | yes |
| `check_list_one_upstream.py` | yes | no | no | yes |
| `check_snapshot_freshness.py --check-upstream` | yes | no | no | no (by hand) |
| `revendor_iso4217.py` | yes | no | no | no (by hand; writes) |

Every command below runs as written from the repository root; the last four need the network, and the last one re-vendors the current tag on its own date, which changes nothing:

```bash
python3 tools/check_iso4217_snapshot.py
python3 tools/check_snapshot_freshness.py
python3 tools/gen_iso4217_snapshot.py --check --at-tag
python3 tools/gen_iso4217_snapshot.py --check --at-latest
python3 tools/check_list_one_upstream.py
python3 tools/revendor_iso4217.py --tag v2.0.0 --today 2026-12-26
```

---

## 10. Worked example: a strategy across four dates

A strategy desk holds positions keyed by `alpha_2` and needs to know, as of four dates, which countries were in the EU and the eurozone. The script below reads only `iso3166.parquet` with DuckDB, parses the club cells, and asks the same questions the wrapper queries answer. It was run against v1.12.12 with DuckDB 2.0.1 and PyArrow 26.0.0; the Python wrapper gives the same counts.

```bash
pip install duckdb pyarrow
```

Save the script and run it from the repository root:

```python
import duckdb

con = duckdb.connect()
con.execute("CREATE VIEW c AS SELECT * FROM 'iso3166.parquet' WHERE status <> 'withdrawn'")

# A club cell is one string: 'from:to|from:to'; an empty end means "still a member".
con.execute("""
CREATE MACRO member_at(cell, d) AS (
    coalesce(list_bool_or(list_transform(
        string_split(cell, '|'),
        lambda r: split_part(r, ':', 1) <= d
         AND (split_part(r, ':', 2) = '' OR split_part(r, ':', 2) >= d)
    )), false)
)
""")

print("Q1-Q3: who was in the EU, and in the eurozone, on four dates?")
for d in ("1990-01-01", "2000-01-01", "2010-01-01", "2023-01-01"):
    eu, ez = con.execute(
        "SELECT count(*) FILTER (WHERE member_at(eu_membership, ?)),"
        "       count(*) FILTER (WHERE member_at(eurozone_membership, ?)) FROM c",
        [d, d],
    ).fetchone()
    print(f"  {d}  EU={eu:2d}  eurozone={ez:2d}")

print("\nQ4: the current alias against the dated query, for GB")
for d in ("2010-01-01", "2020-01-31", "2020-02-01"):
    (n,) = con.execute(
        "SELECT count(*) FROM c WHERE alpha_2='GB' AND member_at(eu_membership, ?)", [d]
    ).fetchone()
    print(f"  GB in the EU on {d}: {bool(n)}")
(cur,) = con.execute(
    "SELECT count(*) FROM c WHERE alpha_2='GB' AND member_at(eu_membership, '2026-11-23')"
).fetchone()
print(f"  GB in the EU today:  {bool(cur)}   (is_eu('GB') is the same current-status answer)")

print("\nQ5: which countries list EUR as a currency, and how many are in the eurozone today?")
eur, ez_now, only = con.execute("""
SELECT count(*) FILTER (WHERE list_contains(currency_codes, 'EUR')),
       count(*) FILTER (WHERE list_contains(currency_codes, 'EUR')
                          AND member_at(eurozone_membership, '2026-11-23')),
       string_agg(alpha_2, ' ' ORDER BY alpha_2) FILTER (WHERE list_contains(currency_codes, 'EUR')
                          AND NOT member_at(eurozone_membership, '2026-11-23'))
FROM c
""").fetchone()
print(f"  EUR in currency_codes: {eur}; eurozone members: {ez_now}; EUR without membership: {eur - ez_now}")
print(f"  those {eur - ez_now}: {only}")
```

Output:

```text
Q1-Q3: who was in the EU, and in the eurozone, on four dates?
  1990-01-01  EU=12  eurozone= 0
  2000-01-01  EU=15  eurozone=11
  2010-01-01  EU=27  eurozone=16
  2023-01-01  EU=27  eurozone=20

Q4: the current alias against the dated query, for GB
  GB in the EU on 2010-01-01: True
  GB in the EU on 2020-01-31: True
  GB in the EU on 2020-02-01: False
  GB in the EU today:  False   (is_eu('GB') is the same current-status answer)

Q5: which countries list EUR as a currency, and how many are in the eurozone today?
  EUR in currency_codes: 36; eurozone members: 21; EUR without membership: 15
  those 15: AD AX BL GF GP MC ME MF MQ PM RE SM TF VA YT
```

What the numbers say:

- **The EU was 12, then 15, then 27, then 27 again.** 2010 and 2023 have the same count with different members: the UK is in 2010, Croatia (2013) is in 2023.
- **A current alias would have answered all four dates the same.** `is_eu` over the 252 entries gives 27 today. A fact table dated 1990 joined on `is_eu` mislabels 16 countries that were not yet members and the UK, which was.
- **"Uses the euro" is not "is in the eurozone".** 36 entries list `EUR`; 21 are members. The other 15 are microstates and overseas territories (`AD`, `MC`, `SM`, `VA`, `ME`, the French departments and collectivities) that use the euro without membership. The registry keeps both facts.

**What the example costs to store.** The example reads one file, `iso3166.parquet`: 282 rows (252 active entries and 30 withdrawn) in 26 columns. This README gives no byte size for it: the file's bytes depend on the PyArrow version and change at every regeneration, and its size in memory depends on the pandas version, so any figure here would drift unchecked. Measure it where it matters (`wc -c iso3166.parquet`; `memory_usage(deep=True)` after loading). In memory the table costs more per row than on disk, because the club cells and the list columns are strings and lists. An orders table, like the ISO 4217 registry's `orders-5k` example, grows with the business, so its per-row cost is the number to budget. The country table does not grow with it: it is a fixed lookup of 282 rows that every order joins to, held once per process however many orders reference it. The countries are the smaller join table, and the cost to plan for is the join, not the table.

### Which countries were active in 1990?

`active_on(date)` answers `is_active_on` for every code at once: 277 keys (the 252 active entries and the 25 withdrawn codes that are not also active), each `true`, `false` or `null`. The trap is `null`. It means the source is silent, not "no", and on 1990-01-01 it covers 47 active entries, including `UA`, `KG` and `BJ`, and two withdrawn ones, `PU` and `FX`, whose ISO pages give no withdrawal date.

```python
from iso3166 import CountryRegistry

reg = CountryRegistry()
r = reg.active_on("1990-01-01")          # {alpha_2: True | False | None}, 277 codes

yes     = sorted(c for c, v in r.items() if v is True)
no      = sorted(c for c, v in r.items() if v is False)
unknown = sorted(c for c, v in r.items() if v is None)
print(f"True {len(yes)}, False {len(no)}, None {len(unknown)}  (of {len(r)})")

naive = [c for c, v in r.items() if v]   # the trap: None is falsy
print(f"filtering on truthiness keeps {len(naive)}; it drops {len(unknown)}, e.g. {unknown[:4]}")
print("DD, SU, YU were active:", all(r[c] for c in ("DD", "SU", "YU")))
print("CS is the 2003 entry, not Czechoslovakia:", r["CS"])
print("CZ, SK, RU were not yet assigned:", [r[c] for c in ("CZ", "SK", "RU")])
print("UA, KG, BJ are unknown, not false:", [r[c] for c in ("UA", "KG", "BJ")])
```

```text
True 177, False 51, None 49  (of 277)
filtering on truthiness keeps 177; it drops 49, e.g. ['AI', 'AQ', 'AS', 'BJ']
DD, SU, YU were active: True
CS is the 2003 entry, not Czechoslovakia: False
CZ, SK, RU were not yet assigned: [False, False, False]
UA, KG, BJ are unknown, not false: [None, None, None]
```

A universe built from `if v` is 177 codes, not the 226 the registry can place (177 true plus 49 unknown). Decide per use whether unknown means in or out, and count the unknowns so the choice is visible. The withdrawn codes matter here: in 1990 `DD`, `SU` and `YU` were assigned and the current entries for Germany, Russia and the others cannot stand in for them. `CS` answers `false`: the registry's `CS` is Serbia and Montenegro, assigned 2003-07-23; in 1990 `CS` meant Czechoslovakia (ISO 3166-3 `CSHH`), which the registry does not hold.

**What happens when the code is wrong?** An unknown code is an ordinary answer, not an error: `active("XX")` is `None`, `currencies("XX")` is `[]` (the same as real `AQ`, which has no currency), `is_eu_member_at("XX", d)` is `false`. A malformed *date* is an error. Lowercase codes work; padded ones (`" us "`) do not in a lookup, though they do in the dated queries. The table, per surface, is in [section 4b](#4b-api-contract).

---

## 11. Command-line interface

The command is `iso3166`. Two files implement it: the packaged CLI (`wrappers/python/iso3166/cli.py`, installed as the `iso3166` console script by `pip install -e wrappers/python`) and the repo CLI (`tools/iso3166_cli.py`). `bin/iso3166` runs the installed script when one is on the `PATH`, and otherwise the repo CLI. All commands are read-only and offline. Twenty-six subcommands:

| Subcommand | Purpose |
|------------|---------|
| `lookup CODE` | All fields for one code |
| `list` | Filter across the registry |
| `currency CODE` | Currencies in circulation in a country |
| `country CCY` | Countries where a currency circulates |
| `region NAME` | All countries in a region |
| `info` | Registry metadata |
| `validate CODE...` | Exit 0 if every code exists, 1 otherwise |
| `search QUERY` | Substring search on names and codes |
| `successors CODE` | All descendants through `replaced_by` (transitive closure) |
| `predecessors CODE` | All ancestors: withdrawn codes that lead to the code |
| `is-eu`, `is-eea`, `is-eurozone` | Current membership; prints `true` or `false` |
| `is-eu-member-at CODE DATE`, `is-eea-member-at`, `is-eurozone-member-at`, `is-in-customs-union-at` | Dated membership |
| `region-tree CODE` | Region, subregion, intermediate region |
| `borders-transitively CODE [--max-hops N]` | Neighbours within N hops |
| `succession-path FROM TO` | Shortest `replaced_by` path |
| `calling-code-for NUMBER` | Countries for a phone number |
| `currency-at CODE DATE` | Lifetime-bounded current currency |
| `region-countries REGION [--subregion S]` | Codes in a region |
| `introduced CODE` | The `introduced` date, or `unknown` |
| `is-active-on CODE DATE` | Tri-state: `true`, `false`, `unknown` |
| `active-on DATE` | `is-active-on` for every code: one `CODE<TAB>true\|false\|unknown` line each (277); `--json` prints an object |

**Queries that do not exist.** There is no `root` and no `siblings` query, in the CLI or in any wrapper. There is no query named `descendants` either: `successors CODE` is the descendants query (the transitive closure of `replaced_by`), and `predecessors CODE` is its reverse. The repository records no decision about `root` or `siblings`, so no reason for their absence is given here; they are not implemented.

**Global options:** `--registry PATH`, `--color {never,auto,always}`. **Output modes**, mutually exclusive: `--json`, `--jsonl`, `--csv`, `--tsv`, `--raw [FIELD]`.

**Exit codes:**

| Code | Meaning |
|-----:|---------|
| 0 | Success. For `is-eu`, `is-eea` and `is-eurozone`, the code exists (the answer is on stdout). For the dated queries, the answer is `true`. |
| 1 | Code not found, or the dated answer is `false` |
| 2 | Usage error, including a malformed date |
| 3 | Registry file missing or invalid |
| 4 | Tri-state `unknown` (`is-active-on`, `introduced`, `currency-at`) |

```console
$ bin/iso3166 is-eu GB ; echo "[exit $?]"
false
[exit 0]
$ bin/iso3166 is-eu XX ; echo "[exit $?]"
error: not found: XX
[exit 1]
$ bin/iso3166 is-eu-member-at GB 2010-01-01 ; echo "[exit $?]"
true
[exit 0]
$ bin/iso3166 is-eu-member-at GB 2023-01-01 ; echo "[exit $?]"
false
[exit 1]
$ bin/iso3166 is-active-on XK 2000-01-01 ; echo "[exit $?]"
unknown
[exit 4]
$ bin/iso3166 currency-at DE 1990-01-01
EUR
$ bin/iso3166 successors YU --raw alpha_2
CS
ME
RS
$ bin/iso3166 is-eu-member-at GB 2010-13-45 ; echo "[exit $?]"
error: malformed date: '2010-13-45' (want YYYY-MM-DD)
[exit 2]
```

```bash
# Guard a pipeline on a dated fact, and tell "false" from "unknown" from "typo".
bin/iso3166 is-active-on "$CODE" "$DATE" >/dev/null
case $? in 0) echo active ;; 1) echo not-active ;; 4) echo unknown ;; 2) echo usage ;; esac
```

The two CLIs agree; `tools/check_cli_agreement.sh` enforces it. For `--raw`, a null or empty-list value prints one empty line in both, so a scalar field keeps one line per entry (`list --region Oceania --raw tlds` prints 29 lines from each). The script runs the packaged CLI from the source tree, not through `bin/iso3166`, which falls back to the repo CLI when `iso3166` is not installed.

---

## 12. Language wrappers

Four wrappers, one contract. Each embeds a byte-identical copy of `iso3166.json` and is verified against the shared fixture [`tests/cross_language_consistency.json`](./tests/cross_language_consistency.json).

| Language | Package | Source | Minimum | Import | Tests |
|----------|---------|--------|---------|--------|------:|
| Python | `iso3166-registry` | [`wrappers/python`](./wrappers/python) | Python 3.9 | `from iso3166 import CountryRegistry` | 126 |
| JavaScript | `iso3166-registry` | [`wrappers/javascript`](./wrappers/javascript) | Node 18 | `require("iso3166-registry")` | 113 |
| Rust | `iso3166-registry` | [`wrappers/rust`](./wrappers/rust) | edition 2021 | `use iso3166_registry::CountryRegistry;` | 43 |
| Go | `github.com/slimissa/iso3166-go` | [`wrappers/go`](./wrappers/go) | Go 1.21 | `import iso3166 "github.com/slimissa/iso3166-go"` | 54 |

All four counts are from running the suites (`pytest`, `npm test`, `cargo test`, `go test -v`). The Rust count includes 3 doc-tests. Each wrapper has its own README with the full API. Python, JavaScript and Go have no runtime dependencies; the Rust crate depends on `serde` and `serde_json`.

### One API, four spellings

| Query | Python | JavaScript | Rust | Go |
|-------|--------|------------|------|----|
| Load | `CountryRegistry()` | `new CountryRegistry()` | `CountryRegistry::load()` | `Load()` |
| Active entry | `.active("US")` | `.active("US")` | `.active("US")` | `.Active("US")` |
| Current EU | `.is_eu(c)` | `.isEu(c)` | `.is_eu(c)` | `.IsEU(c)` |
| EU on a date | `.is_eu_member_at(c, d)` | `.isEuMemberAt(c, d)` | `.is_eu_member_at(c, d)` | `.IsEUMemberAt(c, d)` |
| Customs union on a date | `.is_in_customs_union_at(c, d)` | `.isInCustomsUnionAt(c, d)` | `.is_in_customs_union_at(c, d)` | `.IsInCustomsUnionAt(c, d)` |
| Code existed on a date, all codes | `.active_on(d)` (`dict[str, bool \| None]`) | `.activeOn(d)` (`{[code]: boolean \| null}`) | `.active_on(d)` (`Result<BTreeMap<String, Option<bool>>, InvalidDate>`) | `.ActiveOn(d)` (`(map[string]*bool, error)`) |
| Code existed on a date | `.is_active_on(c, d)` (`bool \| None`) | `.isActiveOn(c, d)` (`boolean \| null`) | `.is_active_on(c, d)` (`Result<Option<bool>, InvalidDate>`) | `.IsActiveOn(c, d)` (`(*bool, error)`) |
| Currency on a date | `.currency_at(c, d)` (`list \| None`) | `.currencyAt(c, d)` | `.currency_at(c, d)` (`Option<Vec<String>>`) | `.CurrencyAt(c, d)` (`([]string, bool)`) |
| Descendants | `.successors(c)` | `.successors(c)` | `.successors(c)` | `.Successors(c)` |
| Succession path | `.succession_path(a, b)` | `.successionPath(a, b)` | `.succession_path(a, b)` | `.SuccessionPath(a, b)` |
| Region tree | `.region_tree(c)` | `.regionTree(c)` | `.region_tree(c)` | `.RegionTree(c)` |
| Phone number to countries | `.calling_code_for(n)` | `.callingCodeFor(n)` | `.calling_code_for(n)` | `.CallingCodeFor(n)` |

The tri-state spelling is the part that differs by language: a missing answer is `None`, `null`, `None` or a nil pointer, never `false`. Since v1.12.5 Rust and Go also return the malformed-date error in the same call (`Result`, `(value, error)`).

### The shared fixture

`tests/cross_language_consistency.json` is generated by `tools/gen_consistency_fixture.py` from the registry and checked in the gate with `--check`. Its `derived_queries` section holds 129 cases (a method name, arguments and the expected result), marked `enforced`; every wrapper and the CLI must produce them. The rest of the fixture holds the lookup, field, status-count and ambiguity cases. Adding a language does not require editing the fixture.

### Verify every wrapper agrees

```bash
bash tools/check_cross_language.sh --probe-list   # US GB JP TW XK UK, from tools/cross_language_codes.txt
```

The script runs the same `lookup` through all four wrappers and diffs the output literally. A code that no wrapper finds counts as agreement. Exit 0: all agreed. Exit 1: output differed. Exit 2: usage error or missing prerequisite. Exit 3: a wrapper failed to run. The CI job passes six codes; the release gate passes three (`US GB JP`).

---

## 13. Validation

[`tools/validate.py`](./tools/validate.py) has seven independent layers, each runnable alone.

```bash
python3 tools/validate.py iso3166.json                                      # all seven
python3 tools/validate.py iso3166.json --only ground-truth
python3 tools/validate.py iso3166.json --skip cross-reference --skip coverage
python3 tools/validate.py iso3166.json --strict-count --strict-independent --require-schema   # what the gate and CI run
```

Without `jsonschema` installed, layer 1 reports SKIP and `validate.py` can still exit 0 on the other six layers. `--require-schema` closes that: with the flag, a missing `jsonschema` (or an unreadable `schema.json`) exits 2 and names `pip install jsonschema`. The gate and the `validate-json` CI job both pass it.

| Layer | What it checks |
|-------|----------------|
| 1. Schema | JSON structure against `schema.json` |
| 2. Integrity | Format patterns, no empty strings, calendar-valid dates; `introduced` on every active entry equals `tools/introduced_snapshot.json` |
| 3. Business | Uniqueness, status consistency, withdrawal rules, border symmetry, acyclic succession |
| 4. Cross-reference | `currency_codes` against the ISO 4217 snapshot (present and `circulating`); `borders` and `replaced_by` resolvable |
| 5. Snapshot value | Every value of the seven snapshot-backed fields (`currency_codes`, `calling_codes`, `tlds`, `languages`, `borders`, `subregion`, `intermediate_region`) against its snapshot, by calling `enrich_field.py`'s value check, so `validate.py` and `enrich_field.py --only-value` cannot disagree |
| 6. Ground truth | Codes by status against the frozen sets in `tools/parse_source.py` |
| 7. Coverage | `meta.count_*` against the actual counts; `VERSION` against `meta.version` |

Exit codes: 0 pass, 1 data error, 2 usage, 3 schema violation. A clean run prints `Summary: 7 OK, 0 WARN, 0 FAIL, 0 SKIP`.

### The release gate: 37 checks

Everything below runs in the release gate, in this order, inside one `set -e` subshell. The first failure stops the release.

| # | Command | What it catches |
|--:|---------|-----------------|
| 1 | `check_version_consistency.py` | Any version site disagreeing with `VERSION` |
| 2 | `check_release_claims.py "$VERSION"` | A claim for this version in `tools/release_claims.json` that is false (10 for 1.12.5) |
| 3 | `check_mojibake.py` | UTF-8 / Latin-1 round-trip corruption and unclosed code fences in text files |
| 4 | `check_snapshot_freshness.py` | A `*_snapshot.json`, or the List One fixture (`tests/iso4217_list_one.meta.json`), whose `meta.review_by` has passed |
| 5 | `check_registry_freshness.py` | An entry whose `last_verified` is more than 365 days old |
| 6 | `check_iso4217_snapshot.py` | `tools/iso4217_snapshot.json` that does not parse, holds duplicate codes, or disagrees with its own meta counts |
| 7 | `gen_iso4217_snapshot.py --check --at-tag` | A committed `tools/iso4217_snapshot.json` that differs from what the generator makes from `iso4217.json` at the vendored tag, fetched from `slimissa/iso4217` (the tag `v<source_version>` of `tools/iso4217_snapshot.meta.json`); a tag that no longer peels to the pinned `source_commit`, or a file whose sha256 is not `source_sha256`. An unreachable upstream or a missing tag exits 2: never a pass |
| 8 | `validate.py iso3166.json --strict-count --strict-independent --require-schema` | Any of the seven validator layers; a count mismatch; an `independent` regression in Northern America; a missing `jsonschema` (the schema layer must run) |
| 9 | `parse_source.py --verify iso3166.json` | A code set in `iso3166.json` that disagrees with the frozen ground-truth sets in `tools/parse_source.py` (run on its own) |
| 10 | `check_introduced.py` | An active entry whose `introduced` differs from `tools/introduced_snapshot.json` |
| 11 | `check_introduced_meta.py` | `introduced_snapshot.meta.json` missing `review_by`, `source` or `vendored_at`, or disagreeing with the snapshot's own `meta` |
| 12 | `check_introduced_evidence.py` | `tools/introduced_evidence.json` not one row per snapshot code, a malformed row, an `adopted` row that is not `iso_primary` or lacks a document hash, or an adopted date that differs from `iso3166.json` |
| 13 | `check_withdrawal_evidence.py` | `tools/withdrawal_evidence.json` not one row per withdrawn entry, a malformed row, an `adopted` row that is not `iso_primary` or lacks a document hash, or a value that differs from `iso3166.json` |
| 14 | `check_club_evidence.py` | `tools/club_evidence.json` not one record per club-snapshot boundary, a value that differs from the snapshot, an `adopted` or `conflict` record without a first-party document (title, issuing body, identifier, URL, passage, stated date), an `adopted` record whose documents do not state its date, or a first-party record citing Wikipedia |
| 15 | `check_state_doc.py --strict` | A number in `docs/STATE.md` that differs from the tree |
| 16 | `check_docs_match_tree.py` | A count, version or list stated in README, ENRICHMENT, PROVENANCE, CONTRIBUTING or LAYERS that the tree contradicts (18 checks) |
| 17 | `check_doc_status.py` | A status line (`Status as of vX.Y.Z`) in README, CONTRIBUTING or `docs/` with no `(recheck YYYY-MM-DD)`, a recheck date that has passed, or a version later than `VERSION` |
| 18 | `enrich_official_name.py --check` | `official_name` differing from its source |
| 19 | `enrich_withdrawn.py --check` | The withdrawn array differing from its source |
| 20 | `enrich_field.py --field currency_codes --check` | A `currency_codes` value missing on an entry, or not in the ISO 4217 snapshot |
| 21 | `enrich_field.py --field calling_codes --check` | A `calling_codes` value missing on an entry, or not in the ITU snapshot |
| 22 | `enrich_field.py --field tlds --check` | A `tlds` value missing on an entry, or not in the IANA snapshot |
| 23 | `enrich_field.py --field languages --check` | A `languages` value missing on an entry, or not in the ISO 639-3 snapshot |
| 24 | `enrich_field.py --field borders --check` | A `borders` value missing on an entry, or not an active alpha-2 code |
| 25 | `enrich_field.py --field subregion --check` | A `subregion` value missing on an entry, or not in the M49 snapshot |
| 26 | `enrich_field.py --field intermediate_region --check` | An `intermediate_region` value missing where M49 defines one, or not in the M49 snapshot |
| 27 | `enrich_field.py --only-value` | Any value of the seven snapshot-backed fields that is not in its snapshot; skips the presence check, so a value problem is reported on its own |
| 28 | `enrich_club_memberships.py --check` | The four club arrays differing from their snapshots |
| 29 | `check_release_diff.py` | A regenerated artifact that differs from `HEAD` in anything but the version string and the `updated` date (Parquet: in table content) |
| 30 | `python3 -m pytest tests/ -v` | The root suite (975 tests, pinned in `tests/test_counts.json`, including the architecture test and the index-vs-fixture test) |
| 31 | `python3 -m pytest wrappers/python/tests/ -q` | The Python wrapper suite (126 tests) |
| 32 | `build_introduced_snapshot.py --check` | `introduced_snapshot.json` differing from what its generator produces (the hand-written sibling `.meta.json` is checked by `check_introduced_meta.py`) |
| 33 | `build_club_snapshots.py --check` | A club snapshot or its `.meta.json` differing from what the generator produces |
| 34 | `bash tests/test_release_force.sh` | A regression in `release.sh --force` resume mode or in the gate's fail-closed behavior: 9 scenarios in a throwaway repository, two of them mutations that must be caught, two that refuse a commit on top of the release commit and an uncommitted regeneration |
| 35 | `check_cross_language.sh --probe-list` | A wrapper that disagrees on a lookup of a code in `tools/cross_language_codes.txt` (US GB JP TW XK UK, the list CI probes) |
| 36 | `cargo clippy --all-targets -- -D warnings` | A clippy warning in the Rust crate |
| 37 | `gen_registry_release.py --check --release --version "$VERSION"` | A `registry_release.json` that fails `registry_release.schema.json` (checked first: a missing or extra key, a wrong type, a bad date or hash), or that differs, byte for byte, from what the tree produces: a listed artifact whose size or SHA-256 changed, a stale count, a wrong version; a vendored snapshot whose bytes differ from its meta's `snapshot_sha256`; or a `released_at` that is not `null` in the tree about to be tagged |

The gate is not the whole test surface. The JavaScript suite (`npm test`), the Go suite (`go test`) and the Rust suite (`cargo test`) run in CI only, in `wrapper-javascript`, `wrapper-go` and `wrapper-rust`. The full wrapper surface is gated by the CI check the release script waits for before tagging.

### Tests

| Suite | Command | Tests |
|-------|---------|------:|
| Root (Python) | `python3 -m pytest tests/ -q` | 975 |
| Python wrapper | `(cd wrappers/python && python3 -m pytest tests -q)` | 126 |
| JavaScript | `(cd wrappers/javascript && node --test)` | 113 |
| Rust | `(cd wrappers/rust && cargo test)` | 43 (20 unit, 20 integration, 3 doc) |
| Go | `(cd wrappers/go && go test ./...)` | 54 |
| **Total** | | **1311** |

Every number is a test run: `pytest` (the root count is pinned in `tests/test_counts.json`), `npm test`, `cargo test` and `go test -v`. This table is also the source of `counts.tests` in `registry_release.json`: `tools/gen_registry_release.py` reads its leading integers, so a change here needs the manifest regenerated.

### Additional checks

Beyond the seven-layer validator, the repo carries seventeen auxiliary checks, listed with where each one runs. Cross-language agreement is checked separately by `tools/check_cross_language.sh`.

| Tool | Purpose | Runs in |
|------|---------|---------|
| `tools/check_version_consistency.py` | Reads the registry-axis version sites; fails on any disagreement. | CI and release gate |
| `tools/check_mojibake.py` | Scans every text file for UTF-8/Latin-1 round-trip corruption. Fails on any hit. | CI and release gate |
| `tools/check_snapshot_freshness.py` | Reads `meta.review_by` on each `tools/*_snapshot.json`; fails on any date in the past. | CI and release gate |
| `tools/check_iso4217_snapshot.py` | Well-formedness of `tools/iso4217_snapshot.json`: parses, no duplicate codes, meta counts agree. | CI and release gate |
| `tools/check_release_claims.py` | Verifies machine-checkable claims about the version being released. | release gate only |
| `tools/check_release_diff.py` | After the version bump and regeneration, every generated artifact differs from `HEAD` only in the version string and the `updated` date; Parquet tables must hold the same data. | release gate only |
| `tools/check_registry_freshness.py` | Fails when any entry's `last_verified` is older than 365 days. | CI (`validate-json`) and release gate |
| `tools/check_consumers_current.py` | Fetches each consumer's vendoring metadata (`tools/consumers.json`) from GitHub and prints how many minor versions behind this registry it is; exits 1 at 5 or more. A comparison that cannot run exits 2. | advisory, network: `scheduled-checks.yml`; not in the gate or CI |
| `tools/check_list_one_upstream.py` | Downloads SIX's current ISO 4217 List One (one request) and compares its publication date and codes with `tests/iso4217_list_one.json`; exits 1 on any difference, naming the new date and the codes added and removed. Unreachable or not List One exits 2. Writes nothing. | advisory, network: `scheduled-checks.yml`; not in the gate or CI |
| `tools/check_state_doc.py` | Verifies every number in `docs/STATE.md` against the tree. | CI and release gate |
| `tools/check_docs_match_tree.py` | Verifies the counts, versions and lists that the README, ENRICHMENT, PROVENANCE, CONTRIBUTING and LAYERS docs state about the tree. | CI and release gate |
| `tools/check_doc_status.py` | Every status line (`Status as of vX.Y.Z (recheck YYYY-MM-DD)`) in README, CONTRIBUTING and `docs/` has a recheck date that has not passed, and no version later than `VERSION`. On the recheck day it still passes; the day after, it fails. | CI (`check-docs-match-tree`) and release gate |
| `tools/check_introduced.py` | Every active entry's `introduced` equals `tools/introduced_snapshot.json`; a null needs a `meta.null_reasons` entry; no `introduced` date, in the entry or the snapshot, is later than today. The same comparison runs in the validator's integrity layer. | release gate; CI through `validate.py` |
| `tools/check_introduced_evidence.py` | `tools/introduced_evidence.json` has one row per key of `tools/introduced_snapshot.json`; only an `iso_primary` row with a document hash may be `adopted`, and an adopted date must equal `iso3166.json` ([`introduced-evidence.md`](./docs/decisions/introduced-evidence.md)). | CI (`check-snapshots`) and release gate |
| `tools/check_introduced_meta.py` | `tools/introduced_snapshot.meta.json` has `review_by`, `source` and `vendored_at` (valid dates, `review_by` not before `vendored_at`) and agrees with the snapshot's own `meta` (`review_by`, `source`, `source_permalink`, `source_accessed`). The generator never reads this hand-written file. | release gate and CI (`check-snapshots`) |
| `tools/check_withdrawal_evidence.py` | `tools/withdrawal_evidence.json` has one row per withdrawn entry, keyed by `alpha_4`; only an `iso_primary` row with a document hash may be `adopted`, an adopted date is the document's printed date, and every value equals `iso3166.json`. | CI (`check-snapshots`) and release gate |
| `tools/check_club_evidence.py` | `tools/club_evidence.json` has one record per range boundary of the four club snapshots, each value equal to the snapshot; an `adopted` or `conflict` record is first-party (title, issuing body, identifier, URL, passage, stated date, read date), an adopted record's document states its date, a `lead` record is `unconfirmed`, and no first-party record cites Wikipedia. Prints counts per club and verdict | CI (`check-snapshots`) and release gate |

### Build and test with make

The [`Makefile`](./Makefile) at the repository root names the commands that already exist in [`scripts/release.sh`](./scripts/release.sh) and in the Tests table above. It adds no step of its own, and `release.sh` does not call it.

| Target | What it runs |
|--------|--------------|
| `make dev-install` | `pip install -r requirements-dev.txt -c constraints.txt`, then `pip install -e wrappers/python`: the installs CI makes. Run it inside a virtualenv. |
| `make package` | Nine generators of `release.sh` step 2: `export_sql`, `export_csv`, `export_parquet`, `export_aggregated`, `sync_wrappers`, `gen_consistency_fixture`, `gen_withdrawn_doc`, `gen_state_doc`, `gen_club_memberships` (not `gen_datapackage.py` or `gen_registry_release.py`). Then `gen_iso4217_snapshot.py --source iso4217.json` if that file is present; if not, it prints a skip line and leaves `tools/iso4217_snapshot.json` as is. |
| `make build-wheel` | `python3 -m build --wheel --sdist` in `wrappers/python`. Needs the `build` package (`pip install build`). |
| `make test` | The root and Python-wrapper pytest suites, `npm test`, `cargo test`, `go test ./...`, and `tools/check_cross_language.sh --probe-list`. It stops at the first failing command, and needs Node, Cargo and Go installed. |
| `make registry-release` | `python3 tools/gen_registry_release.py`, which rewrites `registry_release.json`. |
| `make check` | `bash examples/run_all.sh --check`: runs every example under `examples/` and diffs its output against the pinned `expected_output.txt`. |

`make` with no target prints the list. Set `PYTHON=` to use another interpreter, and `CURRENCY_SOURCE=` to point `make package` at an ISO 4217 registry file other than `iso4217.json`. On a clean v1.12.10 tree, `make package` and `make registry-release` leave `git status` empty. `make build-wheel` writes `wrappers/python/build/` and `wrappers/python/dist/`, which `.gitignore` does not list: stage files by name, not with `git add -A`.

---

## 14. Continuous integration

Five workflows. [`.github/workflows/validate.yml`](./.github/workflows/validate.yml) is CI, with 23 CI jobs. It runs on pushes to `main` and to `v*` branches, on pull requests to `main`, and on manual dispatch, and ignores pushes that touch only `.gitignore`, `.gitattributes` or `LICENSE`. It has read-only `contents` permission and cancels an in-progress run for the same ref.

[`.github/workflows/attest-release.yml`](./.github/workflows/attest-release.yml) runs when a release is published (and on manual dispatch with a `tag` input, to attest an existing tag again): it attests the tag's data files with GitHub artifact attestations (`actions/attest-build-provenance`, Sigstore-backed). Its subjects are `tools/release_paths.py --attest-subjects`: `iso3166.json`, every export, the four wrapper copies and `registry_release.json`, each named by its path; a missing subject fails the run. Only its job has permissions (`contents: read`, `id-token: write`, `attestations: write`). `release.sh` waits for it after step 6 (see [Verify a release](#verify-a-release)).

[`.github/workflows/scheduled-checks.yml`](./.github/workflows/scheduled-checks.yml) is advisory and never a release gate (Rule 35). It runs daily at 05:41 UTC and on manual dispatch, with read-only `contents` permission by default, and holds the checks that can turn red without a commit: snapshot review dates 30 days ahead, the vendored ISO 4217 tag (`--check --at-tag`), ISO 4217 content at the latest tag (`--check --at-latest`), SIX's List One, the consumers' vendored versions, and `cargo audit`, `pip-audit`, `govulncheck` and `npm audit`. Each job writes one line to the run summary. A last job, `escalate`, is the only one with a write permission (`issues`): a failing scheduled run opens the issue "Scheduled checks failing" or comments on it, listing each failing job and the run, and the next run in which every non-advisory job passes comments and closes it. `consumers-current` is listed as advisory in that issue and never opens or keeps it; a manual run never touches issues. The decision is `tools/scheduled_escalate.py`'s, tested offline; the job only runs `gh`. `release.sh` never waits for it: preflight prints the conclusion of its latest run on `main`. GitHub disables a schedule after 60 days without repository activity; `scheduled-keepalive.yml` enables it again each month.

[`.github/workflows/scheduled-scorecard.yml`](./.github/workflows/scheduled-scorecard.yml) runs OpenSSF Scorecard (`ossf/scorecard-action`) weekly and on manual dispatch, never on push and never as a release gate, and uploads its results as SARIF to GitHub code scanning (the repository's Security tab). It does not publish them to the Scorecard API, so its job holds one permission, `security-events: write`, and there is no Scorecard badge.

[`.github/workflows/scheduled-keepalive.yml`](./.github/workflows/scheduled-keepalive.yml) exists because GitHub disables the scheduled workflows of a public repository after 60 days without repository activity. Monthly (the 9th, 06:37 UTC) and on manual dispatch, it enables every workflow file in `.github/workflows/` that has a `schedule:` trigger, itself included, through the REST endpoint `PUT /repos/{owner}/{repo}/actions/workflows/{workflow_id}/enable`, and prints each result to the log and the run summary. The list is derived from the files, not written by hand; `tests/test_keepalive_workflow.py` checks that it selects exactly the workflows whose parsed `on:` has `schedule`. Its job holds one permission, `actions: write`; it commits and pushes nothing, and is never a release gate.

[`.github/dependabot.yml`](./.github/dependabot.yml) opens version updates weekly for the Rust, Go and JavaScript wrappers, the root `requirements-dev.txt` and the workflows' actions: one grouped pull request of minor and patch updates per ecosystem, at most 5 open per ecosystem. How one is handled is in [`CONTRIBUTING.md`](./CONTRIBUTING.md#dependabot-pull-requests).

There is no sanctions workflow. `sanctions-freshness.yml` does not exist: sanctions is not scheduled; it waits on a maintainer decision.

| Job | What it runs |
|-----|--------------|
| `validate-json` | `validate.py` (strict), `check_registry_freshness.py`, root `pytest`, `parse_source.py --verify` and `--audit`; matrix of Ubuntu 22.04 and 24.04, Python 3.11 and 3.12 |
| `check-version-consistency` | `check_version_consistency.py` |
| `check-iso4217-snapshot` | `check_iso4217_snapshot.py` |
| `check-wrapper-sync` | `sync_wrappers.py --check`, `gen_consistency_fixture.py --check` |
| `check-sql-export` | `export_sql.py --check` |
| `check-csv-export` | `export_csv.py --check` |
| `check-parquet-export` | `export_parquet.py --check`, `export_aggregated.py --check` |
| `check-cli` | `lookup US` succeeds; `lookup XX`, an unknown command and a missing registry fail with the right exit status; `check_cli_agreement.sh` (the two CLIs print the same bytes for `--raw`) |
| `check-docs` | An inline check of the repository's documentation |
| `check-withdrawn` | `enrich_withdrawn.py --check` |
| `check-withdrawn-doc` | `gen_withdrawn_doc.py --check` |
| `check-fields` | `enrich_official_name.py`, seven `enrich_field.py --field F`, and `enrich_club_memberships.py`, all `--check` |
| `check-state-doc` | `check_state_doc.py --strict` |
| `check-docs-match-tree` | `check_docs_match_tree.py`, `check_doc_status.py` |
| `check-mojibake` | `check_mojibake.py` |
| `check-snapshot-freshness` | `check_snapshot_freshness.py` |
| `check-snapshots` | `build_introduced_snapshot.py --check`, `build_club_snapshots.py --check`, `check_introduced_meta.py`, `check_introduced_evidence.py`, `check_withdrawal_evidence.py`, `check_club_evidence.py` |
| `check-force-test` | `bash tests/test_release_force.sh` |
| `cross-language` | `check_cross_language.sh --probe-list` (the codes in `tools/cross_language_codes.txt`); needs `check-wrapper-sync` |
| `wrapper-python` | Wrapper tests on Python 3.11 and 3.12; `pip-audit` |
| `wrapper-javascript` | `npm test` on a Node matrix |
| `wrapper-go` | `go vet`, `go test`, `govulncheck` on a Go matrix |
| `wrapper-rust` | `cargo clippy -D warnings`, `cargo test`, `cargo audit` |

`check_registry_freshness.py` runs in `validate-json` and in the release gate. Because it compares `last_verified` with today's date, CI goes red on a day with no commit behind it: for the current data, on 2027-09-23, when the entries verified on 2026-09-22 pass 365 days. Re-attest the entries (see `docs/PROVENANCE.md`) before then.

---

## 15. Release pipeline

Releases are cut by [`scripts/release.sh`](./scripts/release.sh):

```bash
bash scripts/release.sh <version> --dry-run   # print every step; changes nothing; ends with "=== dry run complete — nothing released (v<version>) ==="
bash scripts/release.sh <version>             # release
bash scripts/release.sh <version> --force     # resume from a post-commit state
```

It requires bash 4+, git, `gh`, python3 and cargo, runs on Linux only (it uses GNU `grep -P`), and needs a clean tree on `main`. In order:

0. **Preflight.** Before anything runs Python (only the `CURRENCY_SOURCE` refusal below comes earlier), the interpreter: `python3` on `PATH` must be the repository's `.venv/bin/python3` (its directory and `sys.prefix`, symlinks resolved; `ISO3166_ALLOW_SYSTEM_PYTHON=1` accepts another one with a `WARN:`), and `pyarrow`, `pandas`, `jsonschema` and `yaml` must import; otherwise the run stops, naming the interpreter or the module. Next, the GitHub CLI must offer `gh attestation verify --signer-workflow` (2.49 or later), which step 6 needs after the tag exists; otherwise a real run stops and a `--dry-run` warns. Then: inside a git repository, tree clean, branch `main`, `HEAD` equal to `origin/main`, CI on `HEAD` complete and green (then one line, never a stop: the conclusion of the latest `scheduled-checks.yml` run on `main`, `WARN:` on a failure, `unavailable` when there is none; Rule 35), a `## [<version>]` section in `CHANGELOG.md`, the tag free locally and on `origin`, `VERSION` different from the target, the heading dated with the release date, today (Rule 34; a `--dry-run` only warns), `CURRENCY_SOURCE` unset (retired: gate line 7 fetches the ISO 4217 source at the vendored tag), and the committed artifacts equal to what the tree generates: every export `--check` runs first (exit 1 is a stale artifact; any other non-zero exit stops the run as `TOOL ERROR: <cmd> (exit N): could not run; nothing was compared`), then the generators run, then `git diff --exit-code` compares the regenerated files with `HEAD` (in `--force` mode this runs at the start of step 2, where `HEAD` is the release commit). The release's entry in `tools/release_claims.json` is checked at gate line 2 (`check_release_claims.py`), not in preflight: that check exits 2 when the entry is missing. A `--check` after regeneration would compare a file with itself, so the gate has none; `tools/check_release_diff.py` checks the bumped, regenerated tree against `HEAD` instead.
1. **Bump the version sites** (below).
2. **Regenerate and gate.** Regenerates SQL, CSV, Parquet, aggregated, wrapper copies, the fixture, `WITHDRAWN.md`, `STATE.md`, `club_memberships.csv`, `datapackage.json` and `registry_release.json`, then runs the gate: 37 checks run in sequence, listed in [Section 13](#13-validation). The first failure stops the release.
3. **Commit** `chore: release v<version>`, after checking that staged paths are not all ignored by the workflow's `paths-ignore`.
4. **Push and wait for CI.** Every workflow run for the release SHA must complete with `success`. `release.sh` polls at a 20s interval for at most 90 iterations (30 minutes), and waits at most 180s for a run to start (`CI_POLL_INTERVAL`, `CI_POLL_MAX` and `CI_START_TIMEOUT` in `scripts/release.sh`). A run that does not start within the 180s start timeout, a failed run, or a poll timeout stops the release before the tag exists.
5. **Tag** `v<version>` only on green. The tag message is read from the changelog section, checked for a header and body, written with `git tag -a -F ... --cleanup=verbatim`, read back with git and compared with the file; a mismatch or a wrong target deletes the local tag and pushes nothing. Then `git push origin v<version>`.
6. **GitHub release** with `gh release create`; the body is read back and refused if it contains placeholder text. Publishing it starts `attest-release.yml`; `release.sh` waits for that run (event `release`, on the tag's commit; every 15s for at most 10 minutes, at most 180s for it to start) and verifies `iso3166.json` and `registry_release.json` from the tag with `gh attestation verify --signer-workflow` (the attestation must come from `attest-release.yml`). A failure stops the release before the report, with the run URL and the command that attests again (`gh workflow run attest-release.yml -f tag=v<version>`); the tag is never moved. `--dry-run` prints what it would wait for and verify.
7. **Verification report.** Writes `docs/v<version>-verification.md` through `tools/write_verification_report.py` (with the attestation result as one line), committed and pushed with a sibling `docs/v<version>-verification.md.sha256`. Every command of the artifact freshness checks and of the gate is recorded with its exit code as it runs. The report lists them under **Gate commands:** and **Exit codes:**, numbered alike, with a `Result:` line and the SHA-256 of the gate log. The sibling file holds the report's own SHA-256 in the format `sha256sum -c` reads, run from the repository root. Each run keeps its record and log in its own `mktemp` directory (`$TMPDIR/iso3166-release.XXXXXX`, printed as `gate record:` and `gate log:` in step 2). An inherited path is ignored, so a `release.sh` run inside the gate cannot truncate the outer run's record. The gate log itself is not committed: keep it, and its hash shows it is the log the report describes. The v1.12.3 report is known to be incomplete (11 of about 38 commands); its correction is `docs/v1.12.3-verification-errata.md`, and the report and its hash are left as they were.

**`--force`** resumes from a post-commit state: when `VERSION` already equals the target because a previous run committed the release but did not reach the tag. It skips bump, commit and push, checks that `HEAD` **is** the `chore: release v<version>` commit (a commit on top of it is refused, because the tag lands on `HEAD`) and is on `origin/main`, **re-runs the gate and the CI check**, and refuses if regeneration left uncommitted files, then tags, releases and writes the report. `--force` and `--dry-run` are mutually exclusive, and `tests/test_release_force.sh` exercises the mode; it runs in the release gate and in the `check-force-test` CI job. `docs/README-AUDIT-NOTES.md` records the failures behind the rules: never reset `VERSION` to re-run the script, never interrupt the CI wait.

Seventy-three verification reports exist, `docs/v1.0.0-verification.md` through [`docs/v1.15.11-verification.md`](./docs/v1.15.11-verification.md), from v1.12.2 each recording the commands and exit codes of its gate (see step 7); the earlier ones record the date, commit, tag and workflows, and some add a hand-written summary of the gate. Tags are immutable. The shared release pattern is [`docs/RELEASE_PATTERN.md`](./docs/RELEASE_PATTERN.md).


### Verify a release

Each release's data files are attested by this repository's `attest-release` workflow. With the GitHub CLI, check a file you downloaded or installed against them:

```bash
W=slimissa/iso3166/.github/workflows/attest-release.yml
gh attestation verify iso3166.json --repo slimissa/iso3166 --signer-workflow $W
gh attestation verify registry_release.json --repo slimissa/iso3166 --signer-workflow $W
gh attestation verify iso3166.parquet --repo slimissa/iso3166 --signer-workflow $W   # any export, or a wrapper's bundled iso3166.json
```

This needs GitHub CLI 2.49 or later (`gh attestation` does not exist before it). `--signer-workflow` requires the attestation to come from `attest-release.yml`; with `--repo` alone, any workflow of this repository would pass. Take `registry_release.json` from the release tag: on `main` it carries the `released_at` stamp of the report commit, so its bytes differ and it does not verify.

A pass means the file's SHA-256 is one this repository's `attest-release` workflow attested for a release tag, signed through Sigstore; the output names the workflow run. `registry_release.json` then gives the SHA-256 of every other released file. What an attestation does and does not prove is in [`SECURITY.md`](./SECURITY.md#data-integrity).
---

## 16. Versioning

One version number, held by twelve files. `tools/version_axes.json` lists them, and it is the one list: `tools/check_version_consistency.py` reads it to verify them (every result line names its site), and the bump step of `scripts/release.sh` reads it to write them.

| # | Site | File | Why it is a site |
|--:|------|------|------------------|
| 1 | `version-file` | `VERSION` | The source of truth |
| 2 | `registry-meta-version` | `iso3166.json` `meta.version` | A consumer holding only the JSON can tell what it is |
| 3 | `changelog-heading` | `CHANGELOG.md` first released heading | The release history names the version it describes |
| 4 | `readme-badge` | `README.md` registry badge | The version a reader sees first |
| 5 | `python-pyproject` | `wrappers/python/pyproject.toml` | The Python package version |
| 6 | `python-init` | `wrappers/python/iso3166/__init__.py` `__version__` | The version the imported module reports |
| 7 | `javascript-package` | `wrappers/javascript/package.json` | The npm package version |
| 8 | `rust-cargo-toml` | `wrappers/rust/Cargo.toml` | The crate version |
| 9 | `rust-cargo-lock` | `wrappers/rust/Cargo.lock` | The locked crate version |
| 10 | `parquet-footer` | `iso3166.parquet` footer `iso3166.version` | A consumer holding only the Parquet can tell |
| 11 | `registry-release-json` | `registry_release.json` `version` | The release manifest names the version it describes |
| 12 | `datapackage-version` | `datapackage.json` `version` | The Data Package descriptor names the version it describes |

`registry_release.json` carries two dates. `released` is the data update date (`meta.updated` of `iso3166.json`, set at the bump). `released_at` is the tag date: it is `null` in the tagged tree and `release.sh` stamps it in the verification-report commit after the tag, so `gen_registry_release.py --check` ignores its value (it must be `null` or a real date). The write mode keeps a stamp only for the version it was made for, and the step-2 gate (`--check --release`) requires `null`. Before v1.15.0 the write mode kept any stamp, so every tagged tree from v1.12.8 to v1.14.5 carries the previous tag's date; tags are not moved, and the date to trust is the one in the verification-report commit that follows each tag.

Each site in `version_axes.json` carries `bumped` and, when it is true, the `bumper` that writes it. `release.sh` runs `check_version_consistency.py --bump VERSION`, which writes the seven sites with `bumped: true` (1, 2, 4 to 8), and then `--expect VERSION`, which asserts every site except those with `generated_by`. The other five are not bumped by hand: the changelog heading (3) is written before the release, the lockfile (9) is regenerated by `cargo build`, and the Parquet footer (10), the manifest (11) and the Data Package descriptor (12) follow from regeneration (`generated_by`). Add a site by adding it to `version_axes.json`: `tests/test_version_axes.py` fails if the README table, the checker output or the bump step disagree with it.

Deliberate exclusions:

- **Go is not a site.** Go modules carry no version in `go.mod`; the version is the git tag.
- **The SQL and CSV files are not sites.** The SQL headers state the version in a comment, and `--check` fails if it is stale.
- **The aggregated Parquet has no footer version.**

The schema has its own version (`schema.json`, currently 1.0.0, shown in the schema badge); a schema change does not bump the registry sites. The registry follows [Semantic Versioning](https://semver.org/): major for breaking schema changes, minor for new entries, new optional fields or new tooling, patch for data corrections. Wrapper package versions track the registry version.

---

## 17. Project structure

Every tracked file is named below. The 73 verification reports are collapsed into one line.

```text
iso3166/
  .gitattributes                            # LF endings for text artifacts; parquet is binary
  .gitignore                                # Ignore rules
  ATTRIBUTION.md                            # Per-source attribution: what each source feeds, its terms page and what it says
  CHANGELOG.md                              # Release history (version site)
  CONTRIBUTING.md                           # Rules, change workflows, CI job list
  LICENSE                                   # Apache 2.0
  README.md                                 # This file (version badge is a version site)
  SECURITY.md                               # How to report a vulnerability; scope; data-integrity mechanisms and their limits
  VERSION                                   # Registry version, source of truth
  club_memberships.csv                      # The club snapshots in long format: one row per membership range, with the ledger's verdicts (generated)
  constraints.txt                           # pip constraint: pyarrow==26.0.0 (Parquet bytes depend on it)
  datapackage.json                          # Data Package (v2) descriptor: the exports and the JSON, with sizes and SHA-256 (generated; version site 12)
  registry_release.json                     # Release manifest: 19 artifacts with sizes and SHA-256 digests (generated; version site 11)
  registry_release.schema.json              # JSON Schema (draft 2020-12) for registry_release.json
  countries_by_region.parquet               # AGGREGATED: 30 rows, grain (region, subregion)
  iso3166.csv                               # CURATED: CSV, RFC 4180, 26 columns
  iso3166.european.csv                      # CURATED: CSV, semicolon-delimited
  iso3166.excel.csv                         # CURATED: CSV with UTF-8 BOM
  iso3166.json                              # RAW: the registry (252 active, 30 withdrawn)
  iso3166.mysql.sql                         # CURATED: SQL, MySQL 8+ / MariaDB 10.4+
  iso3166.parquet                           # CURATED: Parquet, 26 columns (version site: footer)
  iso3166.postgresql.sql                    # CURATED: SQL, PostgreSQL 12+
  iso3166.sql                               # CURATED: SQL, ANSI SQL-92 (portable)
  iso3166.sqlite.sql                        # CURATED: SQL, SQLite 3.37+
  iso3166.tsv                               # CURATED: TSV
  Makefile                                  # Build and test targets
  requirements-dev.txt                      # Tool-time dependencies; pins pyarrow==26.0.0 (constraints.txt repeats it)
  schema.json                               # JSON Schema for iso3166.json (schema version 1.0.0)
  tableschema.json                          # Table Schema shared by the four CSV/TSV exports (generated with datapackage.json)
  .github/
    dependabot.yml                          # Weekly version updates: cargo, gomod, npm, pip, github-actions; grouped minor and patch, 5 PRs each
    workflows/
      attest-release.yml                    # Release provenance attestations for the tag's data files (release: published, manual)
      scheduled-checks.yml                  # Advisory network checks, daily; never a release gate (Rule 35)
      scheduled-keepalive.yml               # Monthly: enables every workflow with a schedule trigger (actions: write only)
      scheduled-scorecard.yml               # OpenSSF Scorecard, weekly; SARIF to code scanning, results not published
      validate.yml                          # CI: 23 CI jobs
  bin/
    iso3166                                 # Repo-local shim: installed `iso3166` if present, else tools/iso3166_cli.py
  docs/
    AUDIT.md                                # Tool inventory: --check mode, CI and release-gate coverage of each tool
    CROSS_REGISTRY_CONTRACT.md              # Proposed contract between the six registries: nine rules, ISO 3166's standing
    ENRICHMENT.md                           # How each enriched field is sourced and refreshed
    JOINS.md                                # Which fields each consumer reads, and the join rules
    LAYERS.md                               # RAW / CURATED / AGGREGATED model
    PROVENANCE.md                           # Per-field source, access date and refresh cadence
    QUERIES-DECISIONS.md                    # Why each derived query is shaped as it is; deferred queries
    QUERIES.md                              # Signature, semantics and worked examples of every derived query
    README-AUDIT-NOTES.md                   # Append-only receipts: the failure behind each release rule
    RELEASE_PATTERN.md                      # Release invariants shared across the registry family
    SCOPE.md                                # What the registry does not do, with the trigger that would start each item
    SPEC-phase1.md                          # v1.11.0 Phase 1 spec: the `introduced` snapshot
    SPEC-v1.12.0-phase1.md                  # v1.12.0 Phase 1 spec: the club-membership snapshots
    SPEC-v1.12.1-readme.md                  # The v1.12.1 README rewrite: audit, and where the prompt disagreed with the tree
    STATE.md                                # Generated current-state doc; numbers verified by check_state_doc.py
    WITHDRAWN.md                            # Generated list of the 30 withdrawn codes
    introduced-reconnaissance.md            # `introduced` code by code: what the ledger and the OBP harvest show, what would replace each lead
    sanctions-reconnaissance.md             # Country-level sanctions sources, and why the registry has none
    v*-verification.md                      # 73 release gate records, v1.0.0 to v1.15.11
    v*-verification.md.sha256               # SHA-256 of each report, from v1.12.3 (sha256sum -c)
    v1.12.3-verification-errata.md          # Correction to the v1.12.3 report (11 of about 38 commands recorded)
    withdrawn-completeness.md               # The 30 withdrawn entries against the 31 ISO 3166-3 pages: 30 present, CSHH deferred to the next major version
    decisions/
      README.md                             # Index: one row per file, with kind, status, date and what it decides
      club-memberships.md                   # ADR: club membership arrays, sources, null policy
      cross-registry-edges.md               # ADR: the state of each edge to a sibling registry, 2026-11-04
      gs-issue-draft.md                     # Draft issue text for the `GS` currency request; not filed
      input-contract.md                     # ADR: the input contract of the four wrappers (v1.8.0)
      introduced-evidence.md                # ADR: which documents may date `introduced`; the four evidence classes
      introduced-field.md                   # ADR: the `introduced` field and its quarantine rules
      languages-audit-2026-09.md            # Audit of the `languages` field, 2026-09
      languages-borders-sources.md          # Source selection for `languages` and `borders`
      v1.0.0-decisions.md                   # The locked v1.0.0 design decisions
      v1.5.0-scope.md                       # v1.5.0 scope: reconnaissance of the remaining fields
      v1.9.2-amendments.md                  # Where the tree no longer matches the v1.0.0 decisions
      v1.9.3-version-policy.md              # Version strings in PROVENANCE.md and CONTRIBUTING.md
      withdrawal-date.md                    # ADR: withdrawal_date is the printed date of the ISO document that deletes the code
      withdrawn-alpha4.md                   # ADR: ISO 3166-3 alpha-4, reservation, CSHH deferred to the next major version
      withdrawn-codes.md                    # ADR: withdrawn codes and successors
  examples/
    README.md                               # What each example proves; real versus synthetic data
    run_all.sh                              # Run every example; --check diffs against expected_output.txt, --write regenerates it
    historical-entity-resolution/
      README.md                             # The example: validate a decades-long country column row by row
      analyze.py                            # Validates each row against is_active_on on its own date
      expected_output.txt                   # Pinned output; tests/test_examples.py diffs against it
      generate_fake_trades.py               # Synthetic trades with a known share of deliberately wrong rows
      requirements.txt                      # Example dependencies
  scripts/
    release.sh                              # The release pipeline (steps 0 to 7, 35-check gate)
  tests/
    cross_language_consistency.json         # Shared fixture for all four wrappers (generated)
    test_api_misuse.py                      # The malformed-input contract: dated queries raise on a malformed date, per surface
    test_architecture.py                    # AST guardrail: export_aggregated.py must not read RAW JSON
    test_attribution.py                     # ATTRIBUTION.md names every ENRICHMENT source, snapshot meta and datapackage source; terms_url kept by the generators
    test_attest_release.py                  # attest-release.yml, its derived subjects, and release.sh's attest-verify block against a fake gh
    test_cli.py                             # --raw prints one line for a null or empty-list value, in both CLIs
    test_cli_docstring_counts.py            # Each CLI's docstring states the subcommands argparse registers
    test_counts.json                        # Pinned count of collected tests, per file and in total
    test_datapackage.py                     # datapackage.json matches the tree: hashes, the shared Table Schema against every CSV cell, stale and cannot-run
    test_datapackage_profile.py             # datapackage.json and tableschema.json validate against the vendored Data Package 2.0 profiles; each matches its meta
    test_dependabot.py                      # dependabot.yml: five ecosystems and their directories, weekly, grouped, 5 PRs each
    iso4217_list_one.json                   # ISO 4217 List One facts: publication date and alpha codes (tools/gen_iso4217_list_one.py)
    test_counts.py                          # Fails when pytest collects a different number of tests than the pin
    test_examples.py                        # Every example runs and prints its pinned output
    test_malformed_date_contract.py         # A malformed date is an error on every surface
    test_no_unshipped_versions_in_docs.py   # No tracked document gives unshipped work a release number
    test_python_datetime_conversion.py      # Python-only: date, datetime and pandas.Timestamp are converted, the rest raise
    test_check_introduced_future.py         # check_introduced.py rejects an introduced date in the future
    test_check_introduced_evidence.py       # The ledger rules, one negative case each; the 161 LIST_1974 dates are inference
    test_check_club_evidence.py             # The club evidence ledger rules: one boundary each, values, adopted evidence, no Wikipedia as first party
    test_check_withdrawal_evidence.py       # The withdrawal ledger rules, one negative case each; YD and SU are not adopted
    test_build_withdrawal_dates.py          # The builder reproduces the committed registry byte for byte; only adopted rows change; old value in the note
    test_succession_invariant.py            # One ISO document dates both ends of a succession: withdrawal_date = successor introduced; the generated boundary table
    test_changelog_dates.py                 # A released CHANGELOG heading reads '## [x.y.z] — YYYY-MM-DD' with a real date
    test_check_release_diff.py              # check_release_diff.py allows only version and date changes after a bump
    test_club_memberships.py                # club_memberships.csv: rows and dates equal the snapshots, verdicts the ledger; --check exits 1 on a changed verdict
    test_club_ranges.py                     # validate.py rejects overlapping, touching and misordered club ranges
    test_release_evidence_unique.py         # release.sh uses per-run temp files; the v1.12.3 report is known incomplete
    test_consumers_json.py                  # consumers.json is well formed and agrees with JOINS.md and README section 22
    test_check_consumers_current.py         # check_consumers_current.py reads served metadata, exits 0/1/2
    test_decision_index.py                  # docs/decisions/README.md lists every file once, with its own title, status and date; README section 18 counts agree
    test_check_list_one_upstream.py         # check_list_one_upstream.py against synthetic XML (file:// and 127.0.0.1), exits 0/1/2, writes nothing
    test_scorecard_workflow.py              # scheduled-scorecard.yml: weekly and manual, security-events: write only, SARIF upload, exempt by name
    test_scheduled_workflow.py              # scheduled-checks.yml: schedule and dispatch only, read-only but escalate (issues), nine checks, the escalate job; release.sh exempts it
    test_scheduled_escalate.py              # scheduled_escalate.py's decision table, and the escalate step run against a fake gh
    test_security_policy.py                 # SECURITY.md: advisory URL, every path it names exists; the List One parser refuses external entities and amplification
    test_tool_error_not_stale.py            # The nine freshness --check tools exit 2 when nothing was compared; release.sh reports that as TOOL ERROR, never stale
    test_check_doc_status.py                # check_doc_status.py: past, due-today, missing and malformed recheck dates
    test_check_snapshot_upstream.py         # check_snapshot_freshness.py --check-upstream against a local repository
    test_cross_language_derived_sort.py     # cross_language_derived.py rejects an active_on map whose keys are out of order
    test_enrich_field_citations.py          # record_source writes one source line per field
    test_enrich_field_values.py             # enrich_field.py --only-value compares values with the snapshot
    test_enrich_independent.py              # enrich_independent.py logic that needs no live ISO markup
    test_export_aggregated.py               # Aggregated export tests
    test_docs_version_sites.py              # The README version sites are checked, and each check fails when its site is broken
    test_docs_entry_counts.py               # The README entry counts and the withdrawn-only counts follow iso3166.json; each check fails on a wrong number
    test_docs_version_site_counts.py        # The version-site counts in README and RELEASE_PATTERN.md follow version_axes.json
    test_known_traps.py                     # README Known traps: each row checked against the tree; currency_at docstring and CLI help say "Not historical:"
    test_joins_boundary.py                  # JOINS.md boundary convention: inclusive ends, each cited file:line holds its comparison
    test_export_check_order.py              # The artifact freshness block fails at --check, before regeneration
    test_keepalive_workflow.py              # scheduled-keepalive.yml: monthly and manual, actions: write only, the derived list covers every scheduled workflow
    test_index_matches_fixture.py           # docs/QUERIES.md worked-examples index equals the fixture's derived_queries
    test_release_force.sh                   # Shell test of release.sh --force resume mode (release gate and CI)
    test_pip_pins.py                        # Every workflow pip install line that mentions pyarrow carries -c constraints.txt
    test_version_axes.py                    # version_axes.json is the one list: checker, release.sh bump and README table follow it
    test_changelog_unreleased.py           # A CHANGELOG with [Unreleased] above the version heading passes both version checks
    test_registry_release_released_at.py    # released is the data date, released_at the tag date (stamped after the tag, ignored by --check)
    test_registry_release_tagged_null.py    # released_at is null in every tagged tree: releases on different days and the same day; the 95b020a regression
    test_registry_release_schema_check.py   # --check validates registry_release.json against its schema first; one test per mutation class
    test_gen_registry_release.py            # registry_release.json matches the tree, validates, and lists 19 artifacts with matching SHA-256
    test_validate_require_schema.py         # validate.py --require-schema exits 2 without jsonschema
    test_validate_snapshot_value.py         # validate.py's snapshot-value layer fails on one wrong value in each of seven fields
    test_verification_report_evidence.py    # The report records every gate command, exit code and the log hash
    test_readme_introduced_counts.py        # Every README sentence counting `introduced` values carries the numbers of iso3166.json and the evidence ledger
    test_readme_no_byte_sizes.py            # README states no byte size that no check verifies
    test_readme_withdrawal_counts.py        # README and PROVENANCE withdrawal_date counts follow the ledger; the DD sample and examples are the registry's DD
    test_readme_vendored_iso4217.py         # README section 9, the vendored ISO 4217 snapshot: paths exist, commands name real tools and flags, counts are the snapshot's
    test_release_pattern.py                 # Release-pattern properties
    test_cross_language_codes.py            # CI, the release gate and make test probe the same codes (tools/cross_language_codes.txt)
    test_release_ci_poll.py                 # Both CI polls of release.sh count only push runs of validate
    test_release_paths.py                   # The release commit's path list equals what a bump and step 2 write; no git add -A
    test_currency_codes_in_list_one.py      # Every currency_codes entry is in ISO 4217 List One, or a dated, reasoned exception
    test_currency_circulating.py            # currency_codes must be circulating: one mutant per non-circulating class is rejected; fails closed
    test_currency_at_euro.py                # currency_at: no EUR before a euro-area member joined; ledger-backed; CLI agrees
    test_xcg_mutants.py                     # 17 mutants of the XCG data and its List One guard, each run in a copy; all must be killed
    test_snapshot_meta.py                   # iso4217_snapshot.meta.json: CC-2 keys, the source_commit/source_sha256/snapshot_sha256 pins and no drift from the embedded meta; every *.meta.json: the cadence rule
    test_snapshot_sha256.py                 # snapshot_sha256 pins the vendored snapshot's bytes; a mismatch fails, naming both hashes
    _iso4217_upstream.py                    # Test helper: a local bare upstream holding iso4217.json at a tag, and a scratch root
    test_gen_iso4217_at_tag.py              # gen_iso4217_snapshot.py --check --at-tag: fetch, pins, exit 2 when unreachable; CURRENCY_SOURCE refused
    test_gen_iso4217_at_latest.py           # gen_iso4217_snapshot.py --check --at-latest: latest stable tag, content diff, exit 0/1/2, never writes
    test_revendor_iso4217.py                # revendor_iso4217.py: the vendored tag again changes only the pins; a new tag rewrites every vendoring key
    iso4217_list_one.meta.json              # Review date of the List One fixture (quarterly; read by check_snapshot_freshness.py)
    test_list_one_meta.py                   # The List One meta file: values, review_by rule, and the freshness check's three states
    test_release_date_rule.py               # Rule 34: the released heading carries the release date; preflight stops or warns
    test_release_python_environment.py      # Preflight's first check: python3 is the repository's .venv and the gate's modules import, or the run stops; the override WARNs
    test_release_scheduled_line.py          # Rule 35: preflight prints the latest scheduled-checks run on main: one line, WARN on failure, never a stop
    test_release_dry_run_banner.py          # A dry run ends with the dry-run banner, a real run with 'released'
    test_release_claims_preflight.py        # Preflight stops on missing or failing release claims, before any bump
  tools/
    archive/                                # tools/archive/: one-shot tools kept for the record; neither CI nor the gate runs them
      build_initial_data.py                 # Archival: one-shot importer that produced the first iso3166.json
      initial_exceptions.json               # Archival: hand-maintained overrides for the initial import
    audit_languages.py                      # Classify each entry's languages list
    build_club_snapshots.py                 # Generate the four club snapshots and their meta files
    build_introduced_snapshot.py            # Generate introduced_snapshot.json: adopted ISO rows of the ledger, then the 1974 list and wikipedia_dates.json
    build_withdrawal_dates.py               # Write the adopted rows of withdrawal_evidence.json into iso3166.json (--apply); the one way a withdrawal_date changes
    cadence.py                              # review_by = vendored_at + 1 cadence period (monthly, quarterly, yearly)
    gen_datapackage.py                      # Writes datapackage.json and tableschema.json; --check compares them byte for byte
    gen_registry_release.py                 # Writes registry_release.json; --check --version X.Y.Z validates it against registry_release.schema.json, then compares it byte for byte; --release also requires released_at null; both refuse a snapshot that differs from its snapshot_sha256
    check_cli_agreement.sh                  # The repo CLI and the packaged CLI print the same bytes for --raw
    check_cross_language.sh                 # Run a lookup through all four wrappers and diff the output
    check_doc_status.py                     # Status lines carry a recheck date that has not passed
    check_docs_match_tree.py                # Prose claims (README, ENRICHMENT, ...) vs the tree
    check_introduced.py                     # Every active entry's `introduced` equals introduced_snapshot.json
    check_introduced_evidence.py            # The evidence ledger: one row per code, only iso_primary adopted, adopted = iso3166.json
    check_club_evidence.py                  # The club evidence ledger: one record per snapshot boundary, adopted only on a first-party passage
    check_withdrawal_evidence.py            # The withdrawal_date ledger: one row per withdrawn entry, only iso_primary adopted, adopted = printed date = iso3166.json
    check_introduced_meta.py                # introduced_snapshot.meta.json is complete and agrees with the snapshot
    check_iso4217_snapshot.py               # Well-formedness of iso4217_snapshot.json
    check_mojibake.py                       # UTF-8 / Latin-1 round-trip corruption detector
    check_registry_freshness.py             # `last_verified` within 365 days on every entry
    check_consumers_current.py              # Consumers' vendored versions against this one (advisory, network)
    check_list_one_upstream.py              # SIX's current List One against tests/iso4217_list_one.json (advisory, network)
    check_release_claims.py                 # Verify the claims for one version in release_claims.json
    check_release_diff.py                   # Regenerated artifacts differ from HEAD only in the version
    check_snapshot_freshness.py             # Every snapshot's meta.review_by not in the past (--check-upstream: version gap, opt-in)
    check_state_doc.py                      # Verify docs/STATE.md against the tree
    check_version_consistency.py            # Version sites agree
    club_evidence.json                      # Evidence ledger for the club dates: first-party document per range boundary, verdict
    club_format.py                          # Serialize club arrays to 'from:to|from:to' for flat exports
    cross_language_codes.txt                # The cross-language probe codes; check_cross_language.sh --probe-list reads them (CI, gate, make test)
    cross_language_derived.py               # Run every derived-query fixture case through the Python wrapper
    consumers.json                          # The registries that vendor this one: repo, vendored path, fields read
    customs_union_snapshot.json             # Snapshot: EU customs union (yearly)
    customs_union_snapshot.meta.json        # Vendoring metadata and review_by
    eea_membership_snapshot.json            # Snapshot: EEA, with provisional-application dates
    eea_membership_snapshot.meta.json       # Vendoring metadata and review_by
    enrich_club_memberships.py              # Populate the four club arrays on active entries (--check)
    enrich_field.py                         # Populate one list field from its snapshot (--field F --check, --only-value)
    enrich_independent.py                   # Populate `independent` from ISO OBP, with an audit trail
    enrich_official_name.py                 # Populate `official_name` (--check)
    enrich_withdrawn.py                     # Maintain the withdrawn array (--check)
    eu_membership_snapshot.json             # Snapshot: EU membership (yearly)
    eu_membership_snapshot.meta.json        # Vendoring metadata and review_by
    eurozone_membership_snapshot.json       # Snapshot: eurozone membership (yearly)
    eurozone_membership_snapshot.meta.json  # Vendoring metadata and review_by
    export_aggregated.py                    # Generate countries_by_region.parquet from iso3166.parquet (--check)
    export_csv.py                           # Generate the four CSV/TSV files (--check)
    export_parquet.py                       # Generate iso3166.parquet (--check, bytes)
    export_sql.py                           # Generate the four SQL files (--check)
    gen_club_memberships.py                 # Writes club_memberships.csv from the club snapshots and the evidence ledger (--check)
    gen_consistency_fixture.py              # Regenerate the cross-language fixture (--check)
    gen_iso4217_list_one.py                 # Generate tests/iso4217_list_one.json from SIX's ISO 4217 List One XML (--check)
    gen_iso4217_snapshot.py                 # Generate iso4217_snapshot.json from an ISO 4217 registry file (--check --source PATH, or --check --at-tag: fetch the vendored tag; --check --at-latest: content drift at the latest tag, advisory)
    gen_state_doc.py                        # Generate docs/STATE.md
    gen_withdrawn_doc.py                    # Generate docs/WITHDRAWN.md and the succession section of docs/withdrawn-completeness.md (--check)
    iana_tld_snapshot.json                  # Snapshot: IANA ccTLDs (248)
    independent_snapshot.json               # Snapshot: ISO OBP `independent` extract
    introduced_snapshot.json                # Snapshot: `introduced` dates and null_reasons
    introduced_snapshot.meta.json           # Vendoring metadata and review_by
    introduced_evidence.json                # Evidence ledger for `introduced`: class, document, verdict per code (ADR introduced-evidence.md)
    iso3166_cli.py                          # The repo CLI (26 subcommands)
    iso4217_snapshot.json                   # Snapshot: ISO 4217 codes, v2.0.0
    iso4217_snapshot.meta.json              # Vendoring metadata (Sentinel CC-2): source, vendored_at, quarterly review_by
    schemas/                                # Vendored Data Package 2.0 profiles (JSON Schema draft-07, Unlicense), byte for byte from the spec's repository
      datapackage-2.0.json                  # The package profile; datapackage.json validates against it (tests/test_datapackage_profile.py)
      datapackage-2.0.meta.json             # Source URL, the spec's 2.0 tag commit, retrieval date, sha256, licence
      tableschema-2.0.json                  # The Table Schema profile; tableschema.json validates against it
      tableschema-2.0.meta.json             # Source URL, the spec's 2.0 tag commit, retrieval date, sha256, licence
    iso639_3_snapshot.json                  # Snapshot: ISO 639-3 languages (7,927 codes)
    itu_calling_code_snapshot.json          # Snapshot: ITU calling codes (204)
    m49_intermediate_region_snapshot.json   # Snapshot: UN M49 intermediate regions (7, closed)
    m49_subregion_snapshot.json             # Snapshot: UN M49 subregions (17, closed)
    migrate_notes_to_per_field.py           # Archival: one-shot per-field source-note migration
    parse_source.py                         # Frozen ground-truth code sets
    patterns.py                             # Regular expressions shared by more than one tool
    release_claims.json                     # Machine-checkable claims per version
    release_paths.py                        # The files a release commit stages: bumped sites + step-2 outputs + the manifest's schema, derived (release.sh step 3)
    revendor_iso4217.py                     # Vendor slimissa/iso4217 at a tag: snapshot and meta file (pins, dates, review_by); stages nothing
    scheduled_escalate.py                   # Decides the scheduled-checks issue action (upsert, close, none) and writes its text
    sync_wrappers.py                        # Copy iso3166.json into the four wrapper directories (--check)
    validate.py                             # Seven-layer validator (--require-schema fails when the schema layer cannot run)
    version_axes.json                       # The one list of version sites: read by check_version_consistency.py (check, and --bump/--expect for release.sh)
    wikipedia_dates.json                    # Input to build_introduced_snapshot.py
    withdrawal_evidence.json                # Evidence ledger for `withdrawal_date`: class, document, verdict per withdrawn entry (ADR withdrawal-date.md)
    write_verification_report.py            # Write docs/vX-verification.md with the gate evidence and its .sha256
  wrappers/
    go/
      README.md                             # Go API
      clubs.go                              # Dated club queries
      clubs_test.go                         # Club query tests
      derived_fixture_test.go               # The 129 derived cases of the shared fixture
      derived_test.go                       # Derived-query worked examples
      unknown_code_test.go                  # Unknown-code contract, Go column
      go.mod                                # Module github.com/slimissa/iso3166-go (no version site)
      iso3166.json                          # CURATED: byte-identical copy of the registry
      registry.go                           # CountryRegistry and the derived queries
      registry_test.go                      # Registry and fixture tests
      cmd/
        lookup/
          main.go                           # Lookup binary used by check_cross_language.sh
        query/
          main.go                           # Query binary
          main_test.go                      # Exit status of the query binary
    javascript/
      README.md                             # JavaScript API
      clubs.js                              # Dated club queries
      contract.js                           # Argument and date contract shared by clubs.js and derived.js
      derived.js                            # Derived queries
      index.js                              # CountryRegistry
      iso3166.json                          # CURATED: byte-identical copy of the registry
      package.json                          # Package iso3166-registry (version site)
      test/
        clubs.test.js                       # Club query tests
        consistency.test.js                 # Shared-fixture test
        contract.test.js                    # Frozen sets and the argument/date contract
        derived.test.js                     # Derived-query tests
        extra_args.test.js                  # An extra or missing argument throws TypeError
        unknown_code.test.js                # Unknown-code contract, JavaScript column
        registry.test.js                    # Registry tests
    python/
      README.md                             # Python API
      pyproject.toml                        # Package iso3166-registry (version site)
      iso3166/
        __init__.py                         # Exports; __version__ (version site)
        _dates.py                           # Date validation shared by derived.py and clubs.py
        cli.py                              # Packaged CLI, `iso3166` console script (26 subcommands)
        clubs.py                            # Dated club queries (4)
        derived.py                          # Derived queries (12)
        iso3166.json                        # CURATED: byte-identical copy of the registry
        registry.py                         # Country and CountryRegistry
      tests/
        cli_support.py                      # run_cli(): the CLI runner shared by the test_cli_*.py files
        test_cli_clubs.py                   # CLI: is-eu, is-eea, is-eurozone and the club cells
        test_cli_core.py                    # CLI: entry point, lookup, validate, exit codes
        test_cli_derived.py                 # CLI: derived-query subcommands
        test_cli_output.py                  # CLI: --raw, --csv, --tsv, --jsonl, --limit
        test_cli_temporal.py                # CLI: date-scoped queries and active-on
        test_clubs.py                       # Club query tests
        test_consistency.py                 # Shared-fixture test
        test_derived.py                     # Derived-query tests
        test_registry.py                    # Registry tests
        test_unknown_code_contract.py       # Unknown-code contract, Python column
    rust/
      Cargo.lock                            # Lockfile (version site)
      Cargo.toml                            # Crate iso3166-registry (version site)
      README.md                             # Rust API
      iso3166.json                          # CURATED: byte-identical copy of the registry
      src/
        lib.rs                              # CountryRegistry and the derived queries
        bin/
          lookup.rs                         # Lookup binary used by check_cross_language.sh
          query.rs                          # Query binary
      tests/
        consistency.rs                      # Shared-fixture test
```

---

## 18. Documentation index

| Document | What does it answer? |
|----------|----------------------|
| [`docs/LAYERS.md`](./docs/LAYERS.md) | Which layer does a file belong to, how is it produced, and how is it checked? |
| [`docs/PROVENANCE.md`](./docs/PROVENANCE.md) | Where does each field come from, how often is it refreshed, and what is not covered? |
| [`docs/ENRICHMENT.md`](./docs/ENRICHMENT.md) | How are the enriched fields populated, and where does the naive rule break? |
| [`docs/QUERIES.md`](./docs/QUERIES.md) | What are the signature, semantics and edge cases of each derived query? |
| [`docs/QUERIES-DECISIONS.md`](./docs/QUERIES-DECISIONS.md) | Why is each query shaped as it is, and which queries are deferred? |
| [`docs/STATE.md`](./docs/STATE.md) | What is the current state of the registry, with every number verified? |
| [`docs/WITHDRAWN.md`](./docs/WITHDRAWN.md) | Which codes are withdrawn, when, and replaced by what? |
| [`docs/AUDIT.md`](./docs/AUDIT.md) | Which tools exist, and does each run in CI and in the release gate? |
| [`docs/RELEASE_PATTERN.md`](./docs/RELEASE_PATTERN.md) | What invariants does every release refuse on? |
| [`docs/README-AUDIT-NOTES.md`](./docs/README-AUDIT-NOTES.md) | What failure is behind each release rule? |
| [`docs/decisions/`](./docs/decisions) | Why was each design choice made? 14 decision records (11 decisions, 3 records) and one unfiled issue draft (`gs-issue-draft.md`), from [`v1.0.0-decisions.md`](./docs/decisions/v1.0.0-decisions.md) to [`withdrawal-date.md`](./docs/decisions/withdrawal-date.md). The [index](./docs/decisions/README.md) gives each one's kind, status, date and what it decides. |
| [`docs/introduced-reconnaissance.md`](./docs/introduced-reconnaissance.md) | What stands behind each `introduced` value or null, what did the OBP harvest prove, and what would replace each lead or inference? |
| [`docs/sanctions-reconnaissance.md`](./docs/sanctions-reconnaissance.md) | Which sanctions sources exist, why is there no sanctions data, and what would reopen that? |
| [`docs/SCOPE.md`](./docs/SCOPE.md) | What did we not build, and what would start each item? |
| [`docs/withdrawn-completeness.md`](./docs/withdrawn-completeness.md) | Which ISO 3166-3 entries does the withdrawn list lack, and what would modelling them need? |
| `docs/SPEC-phase1.md`, `docs/SPEC-v1.12.0-phase1.md` | What did the Phase 1 research of the `introduced` and club-membership snapshots find? |
| `docs/v<version>-verification.md` | What did the gate print when this version shipped? |
| [`examples/`](./examples) | Which claims in the documentation run as programs, with pinned output? |
| [`ATTRIBUTION.md`](./ATTRIBUTION.md) | Where does each value come from, and what do that source's terms say? |
| [`CHANGELOG.md`](./CHANGELOG.md) | What changed in each release? |
| [`CONTRIBUTING.md`](./CONTRIBUTING.md) | How do I correct data, add a code, or change a tool? |
| [`SECURITY.md`](./SECURITY.md) | How do I report a vulnerability, what is in scope, and how can I check what I hold? |
| `wrappers/*/README.md` | What is the full API of each wrapper? |

---

## 19. Contributing

Open an issue before starting a large change; report a vulnerability privately, as [`SECURITY.md`](./SECURITY.md) describes, not in an issue. Data corrections go through an enrichment tool, not a hand edit of `iso3166.json`. [`CONTRIBUTING.md`](./CONTRIBUTING.md) covers data corrections, adding or withdrawing a code, wrapper contributions and release prerequisites. The quick workflow:

1. Set up (once): `python3 -m venv .venv && source .venv/bin/activate && make dev-install` (it runs `pip install -r requirements-dev.txt -c constraints.txt` and `pip install -e wrappers/python`, as CI does)
2. Change the data through its tool (`tools/enrich_*.py`), or change the tool.
3. Validate; it must exit 0: `python3 tools/validate.py iso3166.json --strict-count --strict-independent`
4. Regenerate the derived files, in layer order:
   `python3 tools/export_sql.py && python3 tools/export_csv.py && python3 tools/export_parquet.py && python3 tools/export_aggregated.py && python3 tools/sync_wrappers.py && python3 tools/gen_consistency_fixture.py && python3 tools/gen_withdrawn_doc.py && python3 tools/gen_state_doc.py && python3 tools/gen_club_memberships.py`
5. Check for drift: `for t in export_sql export_csv export_parquet export_aggregated sync_wrappers gen_consistency_fixture gen_withdrawn_doc gen_club_memberships enrich_club_memberships; do python3 tools/$t.py --check || break; done`
6. Check the conventions: `python3 tools/check_version_consistency.py && python3 tools/check_mojibake.py && python3 tools/check_docs_match_tree.py && python3 tools/check_doc_status.py && python3 tools/check_state_doc.py --strict`
7. Run the tests: `python3 -m pytest tests/ -q && python3 -m pytest wrappers/python/tests/ -q`
8. Run the cross-language check: `bash tools/check_cross_language.sh --probe-list` (needs `node`, `cargo` and `go`).
9. Rehearse the release: `bash scripts/release.sh <version> --dry-run`
10. Open a pull request. CI runs 23 jobs.

**Source discipline.** Every enrichable field is first-party (ISO, UN, IANA, ITU, ISO 639-3, a documented government statistical service). Wikipedia, countrycode.org and aggregator CSVs are not acceptable as the origin of a field, with one explicit, documented exception: the four club arrays and the `introduced` dates that no ISO document read so far confirms (161 of 205; [Section 7](#7-the-temporal-identity-layer)).

**Rules for scripts and commits.** No heredocs for patch scripts: write `/tmp/script.py`, run it, check its exit code. No live corruption examples in docs. Commit messages are claims about the diff: run `git diff --cached --stat` first. No tag before CI is green; the release script enforces it.

---

## 20. Known limitations

Stated plainly, because a canonical registry is a claim and a claim needs its edges drawn.

- **`introduced` is null for 47 of 252 active entries and 29 of the 30 withdrawn ones:** 10 quarantined (6 confirmed, 4 likely), 34 source-silent, 3 not officially assigned. `is_active_on` answers `null` for them.
- **The quarantine reasons for 4 of the 10 are `[likely]`** (`BY`, `UA`, `KG`, `SH`), inferred, not read in a primary record. Six are `[confirmed]`: `BJ`, `DJ`, `KI`, `VU` and `ZW` against the tree's own withdrawn entries, `NU` against Newsletter V-4.
- **No historical currencies.** `currency_at` returns the entry's current currency inside its lifetime and `None` outside it. The one exception is EUR: a euro-area member is `None` before it joined, so `currency_at("DE", "1990-01-01")` is `None` (it was `["EUR"]` up to v1.15.11), not the Deutsche Mark. `currency_at("VE", "2000-01-01")` is still `["VES"]`. For a withdrawn entry it returns the successor's current currency up to and including `withdrawal_date`.
- **`introduced` and `is_active_on` have no data before 1974.** ISO 3166-1 starts in 1974; for a withdrawn entry before 1974-01-01 `is_active_on` is `null`.
- **Club arrays reach back to the EU's 1958 founding.** `eu_membership` starts on 1958-01-01 (for `DE`); the EEA, eurozone and customs-union arrays start when those clubs did (1994, 1999, 1968-07-01). `is_eu_member_at`, `is_eea_member_at`, `is_eurozone_member_at` and `is_in_customs_union_at` answer for any date from 1958-01-01; they are not bounded by the 1974 limit, and before a club existed the answer is `false`. So `is_active_on("DE", "1960-01-01")` is `false` while `is_eu_member_at("DE", "1960-01-01")` is `true`.
- **The club data and 161 of the 205 `introduced` dates are not first-party.** The club data rests on Wikipedia and those dates on a maintainer-supplied 1974 list, under a documented exception; 44 `introduced` dates come from ISO's own documents (newsletters). Each snapshot is reviewed yearly (`refresh_cadence` `yearly`, `review_by` 2027-10-28 and 2027-10-29), and the four club snapshots cite a page title URL, not an `oldid` permalink.
- **EEA provisional application is dated for 12 countries.** Croatia has formal dates only. The UK's EEA end (2020-12-31) is the page prose's date, and the state table disagrees; it is flagged likely in the snapshot.
- **Five active entries have no region:** `AQ`, `EU`, `TW`, `UK`, `XK`. In `countries_by_region.parquet` they, and the 30 withdrawn entries, fall into rows with a null `region`.
- **The aggregated table counts withdrawn entries.** Its 282 sums to the total, not to the 252 active entries, and `AI`, `BQ`, `BY`, `GE` and `SK` are counted twice.
- **The club arrays are strings in CSV, TSV, SQL and Parquet,** in the `from:to|from:to` format, not native lists or structs. A consumer who wants ranges parses the string or reads the JSON.
- **The SQL export has no `currency_codes` column;** currencies are in the `country_currencies` join table (249 rows).
- **The release gate does not run the JavaScript, Go or Rust test suites.** It runs the Python suites, `cargo clippy` and the cross-language lookup; the other three run in CI, which the release script waits for before tagging.
- **`independent` has no ISO OBP extract for `UK`** (`tools/independent_snapshot.json`), so that one value has no OBP source (`docs/STATE.md`, limitation 1).
- **Sanctions is not scheduled: it waits on a maintainer decision.** No `sanctions_regime` field and no `is_sanctioned_at` query exists. A first attempt stopped because no first-party source was reachable.
- **Geography is planned (IANA tzdb), not shipped.** There is no `regions.json` and no `timezones[]`.
- **No subdivisions.** ISO 3166-2 is not covered.
- **Language packages are not published** to PyPI, npm, crates.io or a Go proxy. Install from a clone.
- **The release script is Linux-only,** and its network-dependent steps (`gh`) need access to GitHub.

---

## 21. FAQ

**Why does `is_eu("GB")` return false?**
`is_eu` is the *current-status* alias: the UK left the EU on 2020-01-31, so it is not a member today. For a date, use `is_eu_member_at("GB", "2010-01-01")`, which is `true`.

**Why is `currency_at("DE", "1990-01-01")` `None` and not the Deutsche Mark?**
The registry stores no currency history. `currency_at` bounds the answer to the entry's lifetime (`introduced` to `withdrawal_date`) and returns the *current* currencies inside it. It returns `None` before `introduced`, so `currency_at("DE", "1960-01-01")` is `None`. For EUR it also knows when each euro-area member joined (`eurozone_membership`), so before that day it answers `None` rather than a euro that did not exist; it still cannot say `DEM`. Until v1.15.11 it answered `["EUR"]`.

**What does a null in `introduced` mean?**
No source gave a date the registry can defend. 10 are quarantined with a recorded reason, 34 are source-silent, 3 (`EU`, `UK`, `XK`) are not in ISO 3166-1. `is_active_on` returns `null` for them, never `false`. See [`docs/decisions/introduced-field.md`](./docs/decisions/introduced-field.md) and, per code, [`tools/introduced_evidence.json`](./tools/introduced_evidence.json).

**Why are the club arrays strings in CSV, SQL and Parquet?**
So the cell is identical across all nine files (`1973-01-01:2020-01-31`, ranges joined with `|`). The JSON and the wrappers hold real `{from, to}` ranges.

**How do I query "which countries were in the EU in 2010?"**
Call `is_eu_member_at(code, "2010-01-01")` for each code, or filter the ranges in the JSON, or use the DuckDB macro in [Section 10](#10-worked-example-a-strategy-across-four-dates). The answer is 27.

**Is the EEA provisional date modeled, or only the formal one?**
Both. The snapshot holds the formal entry into force and, for 12 countries, the earlier provisional-application range; `enrich_club_memberships.py` unions them into `eea_membership`.

**What is the difference between `is_active_on` and `is_eu_member_at`?**
`is_active_on` asks whether the *code* existed, and is tri-state because `introduced` can be null. `is_eu_member_at` asks whether the *country* was in a club, and is binary because the ranges are complete. Both are date-scoped.

**Why do `AI`, `BQ`, `BY`, `GE` and `SK` appear twice?**
Each is an active code (Anguilla, Bonaire, Belarus, Georgia, Slovakia) whose alpha-2 an earlier, withdrawn ISO 3166-3 entry also carried. Key on `(alpha_2, status)`, or on `alpha_4` for the withdrawn side. Queries that take a code alone prefer the active entry.

**Why do 36 entries list EUR but only 21 are in the eurozone?**
Membership and currency are different facts. Andorra, Monaco, San Marino, the Vatican, Montenegro, and several French and Finnish territories use the euro without being members.

**Why does `successors("YU")` return three codes?**
It returns the full transitive closure: `CS`, `ME`, `RS`. Before v1.10.0 the CLI returned terminal successors only.

**Why do some CSV values look like `1974-09-15` text and not dates?**
Dates are plain `YYYY-MM-DD` text in every flat file except Parquet. Parse them on read.

**How do I know which version produced a file I was handed?**
JSON: `meta.version`. Parquet: footer key `iso3166.version`. SQL: the `-- Registry version:` comment in the header.

---

## 22. Consumed by

ISO 3166 is a root of the join graph: other registries reference `alpha_2`. This registry in turn vendors an ISO 4217 snapshot to validate `currency_codes`. The proof column says where the evidence lives. Which fields each consumer reads, and the comparison rules, are in [`docs/JOINS.md`](./docs/JOINS.md); the rules the six registries are asked to share are in the proposed [`docs/CROSS_REGISTRY_CONTRACT.md`](./docs/CROSS_REGISTRY_CONTRACT.md).

| Project | Edge | Proof |
|---------|------|-------|
| [ISO 4217](https://github.com/slimissa/iso4217) | Vendors a byte-for-byte snapshot of this registry at `tools/iso3166_snapshot.json`; every `countries[].code` must resolve in `countries.active[].alpha_2`. Reads `alpha_2`, `region`, `subregion`, and `currency_codes` (its country-to-currency check) | In ISO 4217's README and CI. Not checkable from this tree. |
| [ISO 10383](https://github.com/slimissa/iso10383) | Vendors a snapshot (252 codes, v1.6.9 per its README); every MIC's `country_code` must resolve, or be `ZZ` | In ISO 10383's README and CI. Not checkable from this tree. |
| [Exchange Calendar](https://github.com/slimissa/exchange-calendar) | Vendors a snapshot; every exchange's `country_code` must resolve, and its `country` must equal this registry's `name` byte for byte | In that repository's CI, as recorded in the previous README. Not checkable from this tree. |
| [Corporate Actions](https://github.com/slimissa/corporate-actions) | No country field found in its public schema, data or README (as of 2026-11-04); the edge is planned | None in this tree |
| [Asset Identifiers](https://github.com/slimissa/asset-identifiers) | Already has `instruments[].country` in its schema (a pattern check, `^[A-Z]{2}$`); not yet vendored | None in this tree |
| [LAS_Shell](https://github.com/slimissa/Las_shell) | Reads country codes for market status and prompt display | None in this tree |
| Tempus (repo not publicly reachable at 2026-11-04) | Planned compile-time `Country<ISO3166>` validation | None in this tree |
| ISO 4217 (reverse edge) | This registry's `currency_codes` must resolve to circulating codes in an ISO 4217 snapshot | `tools/iso4217_snapshot.json` (v2.0.0, `review_by` 2027-03-26, quarterly; vendoring metadata in `tools/iso4217_snapshot.meta.json`), checked by validator layer 4 and `check_iso4217_snapshot.py` |

No external adopter is recorded. *Using this registry in your project? Open a pull request to add a row.*

---

## 23. License and author

Apache 2.0. See [`LICENSE`](./LICENSE). The licence covers the repository's code, documentation and tests, and its own compilation work: the selection and arrangement of the data, and the evidence ledgers. Values taken from the upstream sources (ISO 3166, ISO 4217 through slimissa/iso4217, ITU, IANA, the CIA World Factbook, UNESCO UIS, UN M49, ISO 639-3, Wikipedia, EUR-Lex and EFTA) remain subject to those sources' terms. [`ATTRIBUTION.md`](./ATTRIBUTION.md) gives each source, the columns and files it feeds, its terms page and what that page says, and the attribution it asks for; ISO's statement on the use of ISO 3166 codes is quoted there in ISO's words. `datapackage.json` lists the same sources.

**Le P'tit**, [github.com/slimissa](https://github.com/slimissa)

---

## 24. What's next

The planned work, in order. No item carries a version number until it ships; the `CHANGELOG.md` entry of the release that takes it names it.

1. **Club memberships from first-party sources:** the evidence part has shipped: `tools/club_evidence.json` records, for each range boundary of the four snapshots, the first-party document (EUR-Lex, the Council or ECB, EFTA) that states its date, and `tools/check_club_evidence.py` checks it. What remains: reading the documents for the unconfirmed boundaries, changing a value where adopted evidence differs (a data release decided by the maintainer), and a Wikidata cross-check.
2. **Geography:** a `timezones[]` field from the IANA tz database (tzdb).
3. **Historical currencies:** currency history from Unicode CLDR `currencyData`, reconciled with ISO 4217, so `currency_at` can answer with the currency in force on a past date.
4. **Ecosystem documentation:** a release that documents the six registries together as a platform. It is not this README, which documents ISO 3166 alone. It starts when the six registries are stable enough to be documented as a platform.
5. **CSHH and the `(alpha_2, alpha_4)` withdrawn key (the next major version):** the withdrawn list is keyed by `(alpha_2, alpha_4)`, and Czechoslovakia (`CSHH`) joins as a second withdrawn `CS`. It breaks every lookup keyed by alpha-2 alone ([`withdrawn-alpha4.md`](./docs/decisions/withdrawn-alpha4.md)).

Not scheduled, in no order:

- **Sanctions** (`sanctions_regime`, `is_sanctioned_at(code, regime, date)`): waits on a maintainer decision ([`docs/sanctions-reconnaissance.md`](./docs/sanctions-reconnaissance.md)).
- **Subdivisions** (ISO 3166-2): whether in this repository or a separate registry is undecided.
- **`is_landlocked(code)`:** no source chosen; it is not derivable from `borders`.
- **`source_hash`:** waits for a stable raw source; the current sources are not stable files.
- **Any other breaking schema change:** waits for a consumer who needs one.

See [`CHANGELOG.md`](./CHANGELOG.md) for release history and [`docs/decisions/`](./docs/decisions) for locked decisions.
