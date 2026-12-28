# Derived Queries — contract (v1.10.0, extended in v1.12.0)

**Status:** the contract for v1.10.0, with Query 10 (club memberships) added
in v1.12.0. The wrappers, the CLI, the README,
the docstrings and the tests all implement and point at this document.
**Rationale:** [QUERIES-DECISIONS.md](QUERIES-DECISIONS.md) explains why the
queries are what they are. This file says what they do.
**Data:** `iso3166.json` at v1.12.4 (252 active entries, 25 withdrawn entries).
The file documents 17 public queries in eleven numbered sections (Query 1 to Query 11).
The 129 rows of the worked examples index are the same cases as `derived_queries`
in `tests/cross_language_consistency.json` (verified equal at v1.12.4), and all five
surfaces are checked against that fixture by `tools/check_cross_language.sh`. Inline
examples outside the index are not machine-checked; `tests/test_index_matches_fixture.py`
enforces that the index and the fixture stay equal.
Query 10 and the rewritten Query 1 reproduce on `iso3166.json` at v1.12.0, which
carries the four membership arrays.

A reader who reads only this file can predict the return value of every
query on every input. If you find an input this file does not let you
predict, that is a bug in this file.

## Worked examples index

One row per example. "Input" is the JSON argument list, "Expected" the JSON
result (`null` is the `None` / `nil` / `Option::None` / "no answer" of the
language). "Exact / approximate" says whether the tree contains what is
needed to answer exactly (see each query's section). "Tree source" names the
field and array the answer is read from.

| # | Query | Input (JSON arguments) | Expected (JSON) | Exact / approximate | Tree source |
|---|---|---|---|---|---|
| E01 | `is_eu` | `["DE"]` | `true` | exact (current status) | `eu_membership` (active; open-ended range) |
| E02 | `is_eu` | `["de"]` | `true` | exact (current status) | `eu_membership` (active; open-ended range) |
| E03 | `is_eu` | `["GB"]` | `false` | exact (current status) | `eu_membership` (active; open-ended range) |
| E04 | `is_eu` | `["CH"]` | `false` | exact (current status) | `eu_membership` (active; open-ended range) |
| E05 | `is_eu` | `["XK"]` | `false` | exact (current status) | `eu_membership` (active; open-ended range) |
| E06 | `is_eu` | `["UK"]` | `false` | exact (current status) | `eu_membership` (active; open-ended range) |
| E07 | `is_eu` | `["EU"]` | `false` | exact (current status) | `eu_membership` (active; open-ended range) |
| E08 | `is_eu` | `["ZZ"]` | `false` | exact (current status) | `eu_membership` (active; open-ended range) |
| E09 | `is_eea` | `["DE"]` | `true` | exact (current status) | `eea_membership` (active; open-ended range) |
| E10 | `is_eea` | `["NO"]` | `true` | exact (current status) | `eea_membership` (active; open-ended range) |
| E11 | `is_eea` | `["IS"]` | `true` | exact (current status) | `eea_membership` (active; open-ended range) |
| E12 | `is_eea` | `["LI"]` | `true` | exact (current status) | `eea_membership` (active; open-ended range) |
| E13 | `is_eea` | `["CH"]` | `false` | exact (current status) | `eea_membership` (active; open-ended range) |
| E14 | `is_eurozone` | `["DE"]` | `true` | exact (current status) | `eurozone_membership` (active; open-ended range) |
| E15 | `is_eurozone` | `["BG"]` | `true` | exact (current status) | `eurozone_membership` (active; open-ended range) |
| E16 | `is_eurozone` | `["SE"]` | `false` | exact (current status) | `eurozone_membership` (active; open-ended range) |
| E17 | `is_eurozone` | `["AD"]` | `false` | exact (current status) | `eurozone_membership` (active; open-ended range) |
| E18 | `is_eurozone` | `["ME"]` | `false` | exact (current status) | `eurozone_membership` (active; open-ended range) |
| E19 | `is_eurozone` | `["GF"]` | `false` | exact (current status) | `eurozone_membership` (active; open-ended range) |
| E20 | `is_eurozone` | `["GB"]` | `false` | exact (current status) | `eurozone_membership` (active; open-ended range) |
| E21 | `region_tree` | `["FR"]` | `["Europe", "Western Europe"]` | exact | `region`, `subregion`, `intermediate_region` |
| E22 | `region_tree` | `["US"]` | `["Americas", "Northern America"]` | exact | `region`, `subregion`, `intermediate_region` |
| E23 | `region_tree` | `["MX"]` | `["Americas", "Latin America and the Caribbean", "Central America"]` | exact | `region`, `subregion`, `intermediate_region` |
| E24 | `region_tree` | `["YU"]` | `["Southern Europe"]` | exact | `region`, `subregion`, `intermediate_region` |
| E25 | `region_tree` | `["DD"]` | `["Western Europe"]` | exact | `region`, `subregion`, `intermediate_region` |
| E26 | `region_tree` | `["TW"]` | `[]` | exact | `region`, `subregion`, `intermediate_region` |
| E27 | `region_tree` | `["AQ"]` | `[]` | exact | `region`, `subregion`, `intermediate_region` |
| E28 | `region_tree` | `["ZZ"]` | `[]` | exact | `region`, `subregion`, `intermediate_region` |
| E29 | `borders_transitively` | `["US", 1]` | `["CA", "MX"]` | exact | `borders` (active) |
| E30 | `borders_transitively` | `["DE", 1]` | `["AT", "BE", "CH", "CZ", "DK", "FR", "LU", "NL", "PL"]` | exact | `borders` (active) |
| E31 | `borders_transitively` | `["DE", 2]` | `["AD", "AT", "BE", "BY", "CH", "CZ", "DK", "ES", "FR", "HU", "IT", "LI", "LT", "LU", "MC", "NL", "PL", "RU", "SI", "SK", "UA"]` | exact | `borders` (active) |
| E32 | `borders_transitively` | `["LI", 2]` | `["AT", "CH", "CZ", "DE", "FR", "HU", "IT", "SI", "SK"]` | exact | `borders` (active) |
| E33 | `borders_transitively` | `["AQ", 2]` | `[]` | exact | `borders` (active) |
| E34 | `borders_transitively` | `["US", 0]` | `[]` | exact | `borders` (active) |
| E35 | `borders_transitively` | `["DD", 2]` | `[]` | exact | `borders` (active) |
| E36 | `succession_path` | `["YU", "RS"]` | `["YU", "CS", "RS"]` | exact | `replaced_by` (withdrawn) |
| E37 | `succession_path` | `["YU", "ME"]` | `["YU", "CS", "ME"]` | exact | `replaced_by` (withdrawn) |
| E38 | `succession_path` | `["YU", "YU"]` | `["YU"]` | exact | `replaced_by` (withdrawn) |
| E39 | `succession_path` | `["DD", "DE"]` | `["DD", "DE"]` | exact | `replaced_by` (withdrawn) |
| E40 | `succession_path` | `["AN", "CW"]` | `["AN", "CW"]` | exact | `replaced_by` (withdrawn) |
| E41 | `succession_path` | `["SK", "IN"]` | `["SK", "IN"]` | exact | `replaced_by` (withdrawn) |
| E42 | `succession_path` | `["SU", "RU"]` | `null` | exact | `replaced_by` (withdrawn) |
| E43 | `succession_path` | `["US", "GB"]` | `null` | exact | `replaced_by` (withdrawn) |
| E44 | `succession_path` | `["YU", "ZZ"]` | `null` | exact | `replaced_by` (withdrawn) |
| E45 | `successors` | `["YU"]` | `["CS", "ME", "RS"]` | exact | `replaced_by` (withdrawn) |
| E46 | `successors` | `["CS"]` | `["ME", "RS"]` | exact | `replaced_by` (withdrawn) |
| E47 | `successors` | `["AN"]` | `["BQ", "CW", "SX"]` | exact | `replaced_by` (withdrawn) |
| E48 | `successors` | `["SK"]` | `["IN"]` | exact | `replaced_by` (withdrawn) |
| E49 | `successors` | `["RS"]` | `[]` | exact | `replaced_by` (withdrawn) |
| E50 | `successors` | `["US"]` | `[]` | exact | `replaced_by` (withdrawn) |
| E51 | `successors` | `["SU"]` | `[]` | exact | `replaced_by` (withdrawn) |
| E52 | `predecessors` | `["RS"]` | `["CS", "YU"]` | exact | `replaced_by` (withdrawn) |
| E53 | `predecessors` | `["ME"]` | `["CS", "YU"]` | exact | `replaced_by` (withdrawn) |
| E54 | `predecessors` | `["CS"]` | `["YU"]` | exact | `replaced_by` (withdrawn) |
| E55 | `predecessors` | `["CW"]` | `["AN"]` | exact | `replaced_by` (withdrawn) |
| E56 | `predecessors` | `["IN"]` | `["SK"]` | exact | `replaced_by` (withdrawn) |
| E57 | `predecessors` | `["YU"]` | `[]` | exact | `replaced_by` (withdrawn) |
| E58 | `predecessors` | `["US"]` | `[]` | exact | `replaced_by` (withdrawn) |
| E59 | `region_tree` | `["GE"]` | `["Asia", "Western Asia"]` | exact | `region`, `subregion`, `intermediate_region` (the active entry) |
| E60 | `region_tree` | `["BQ"]` | `["Americas", "Latin America and the Caribbean", "Caribbean"]` | exact | `region`, `subregion`, `intermediate_region` (the active entry) |
| E61 | `region_tree` | `["BY"]` | `["Europe", "Eastern Europe"]` | exact | `region`, `subregion`, `intermediate_region` (the active entry) |
| E62 | `is_active_on` | `["GE", "1977-01-01"]` | `false` | before 1992-08-28, when Newsletter III-28 added the active Georgia (not the withdrawn GEHH) | `introduced` (active); `withdrawal_date` (withdrawn) |
| E63 | `is_active_on` | `["BQ", "1977-01-01"]` | `false` | exact (the active BQ, introduced 2010; not the withdrawn BQAQ) | `introduced` (active); `withdrawal_date` (withdrawn) |
| E64 | `is_active_on` | `["BY", "1980-01-01"]` | `null` | unknown (quarantined; the active Belarus, not the withdrawn BYAA) | `introduced` (active); `withdrawal_date` (withdrawn) |
| E65 | `successors` | `["GE"]` | `["KI", "TV"]` | exact | `replaced_by` (withdrawn) |
| E66 | `successors` | `["BQ"]` | `["AQ"]` | exact | `replaced_by` (withdrawn) |
| E67 | `predecessors` | `["KI"]` | `["CT", "GE"]` | exact | `replaced_by` (withdrawn) |
| E68 | `predecessors` | `["AQ"]` | `["BQ", "NQ"]` | exact | `replaced_by` (withdrawn) |
| E69 | `predecessors` | `["BQ"]` | `["AN"]` | exact | `replaced_by` (withdrawn) |
| E70 | `succession_path` | `["AN", "BQ"]` | `["AN", "BQ"]` | exact | `replaced_by` (withdrawn) |
| E71 | `succession_path` | `["AN", "AQ"]` | `null` | exact (AN's BQ is the active BQ: an active code ends a walk) | `replaced_by` (withdrawn) |
| E72 | `is_active_on` | `["PU", "1980-01-01"]` | `true` | exact (withdrawn 1986-05-05 by Newsletter No. 41; start before 1974) | `introduced` (active); `withdrawal_date` (withdrawn) |
| E73 | `is_active_on` | `["FX", "1995-01-01"]` | `null` | unknown (no withdrawal date on the ISO page) | `introduced` (active); `withdrawal_date` (withdrawn) |
| E74 | `is_active_on` | `["FX", "2025-01-01"]` | `null` | unknown (no withdrawal date on the ISO page) | `introduced` (active); `withdrawal_date` (withdrawn) |
| E75 | `predecessors` | `["UM"]` | `["PU"]` | exact | `replaced_by` (withdrawn) |
| E76 | `predecessors` | `["FR"]` | `["FX"]` | exact | `replaced_by` (withdrawn) |
| E77 | `calling_code_for` | `["+44 20 7946 0958"]` | `["GB", "GG", "IM", "JE"]` | exact | `calling_codes` (active) |
| E78 | `calling_code_for` | `["44 20 7946 0958"]` | `["GB", "GG", "IM", "JE"]` | exact | `calling_codes` (active) |
| E79 | `calling_code_for` | `["+44 (0) 20.7946.0958"]` | `["GB", "GG", "IM", "JE"]` | exact | `calling_codes` (active) |
| E80 | `calling_code_for` | `["+49 30 1234567"]` | `["DE"]` | exact | `calling_codes` (active) |
| E81 | `calling_code_for` | `["+7 495 123 4567"]` | `["KZ", "RU"]` | exact | `calling_codes` (active) |
| E82 | `calling_code_for` | `["+1 202 555 0100"]` | `["AG", "AI", "AS", "BB", "BM", "BS", "CA", "DM", "DO", "GD", "GU", "JM", "KN", "KY", "LC", "MP", "MS", "PR", "SX", "TC", "TT", "UM", "US", "VC", "VG", "VI"]` | exact | `calling_codes` (active) |
| E83 | `calling_code_for` | `["+1-867-555-0100"]` | `["AG", "AI", "AS", "BB", "BM", "BS", "CA", "DM", "DO", "GD", "GU", "JM", "KN", "KY", "LC", "MP", "MS", "PR", "SX", "TC", "TT", "UM", "US", "VC", "VG", "VI"]` | exact | `calling_codes` (active) |
| E84 | `calling_code_for` | `["+999 123"]` | `[]` | exact | `calling_codes` (active) |
| E85 | `calling_code_for` | `["nonsense"]` | `[]` | exact | `calling_codes` (active) |
| E86 | `calling_code_for` | `[""]` | `[]` | exact | `calling_codes` (active) |
| E87 | `currency_at` | `["DE", "2000-01-01"]` | `["EUR"]` | lifetime-bounded (current currency) | `introduced`, `currency_codes` (active); `withdrawal_date`, `replaced_by` (withdrawn) |
| E88 | `currency_at` | `["DE", "1990-01-01"]` | `null` | unknown (before euro adoption) | `introduced`, `currency_codes`, `eurozone_membership` (active); `withdrawal_date`, `replaced_by` (withdrawn) |
| E89 | `currency_at` | `["DE", "1998-12-31"]` | `null` | unknown (before euro adoption) | `introduced`, `currency_codes`, `eurozone_membership` (active); `withdrawal_date`, `replaced_by` (withdrawn) |
| E90 | `currency_at` | `["DE", "1999-01-01"]` | `["EUR"]` | exact (euro adoption day) | `introduced`, `currency_codes`, `eurozone_membership` (active); `withdrawal_date`, `replaced_by` (withdrawn) |
| E91 | `currency_at` | `["HR", "2022-12-31"]` | `null` | unknown (before euro adoption) | `introduced`, `currency_codes`, `eurozone_membership` (active); `withdrawal_date`, `replaced_by` (withdrawn) |
| E92 | `currency_at` | `["HR", "2023-01-01"]` | `["EUR"]` | exact (euro adoption day) | `introduced`, `currency_codes`, `eurozone_membership` (active); `withdrawal_date`, `replaced_by` (withdrawn) |
| E93 | `currency_at` | `["BG", "2025-12-31"]` | `null` | unknown (before euro adoption) | `introduced`, `currency_codes`, `eurozone_membership` (active); `withdrawal_date`, `replaced_by` (withdrawn) |
| E94 | `currency_at` | `["BG", "2026-01-01"]` | `["EUR"]` | exact (euro adoption day) | `introduced`, `currency_codes`, `eurozone_membership` (active); `withdrawal_date`, `replaced_by` (withdrawn) |
| E95 | `currency_at` | `["ME", "2007-01-01"]` | `["EUR"]` | lifetime-bounded (uses EUR, not a member) | `introduced`, `currency_codes`, `eurozone_membership` (active); `withdrawal_date`, `replaced_by` (withdrawn) |
| E96 | `currency_at` | `["AD", "1990-01-01"]` | `["EUR"]` | lifetime-bounded (uses EUR, not a member) | `introduced`, `currency_codes`, `eurozone_membership` (active); `withdrawal_date`, `replaced_by` (withdrawn) |
| E97 | `currency_at` | `["PA", "2000-01-01"]` | `["PAB", "USD"]` | lifetime-bounded (current currency) | `introduced`, `currency_codes`, `eurozone_membership` (active); `withdrawal_date`, `replaced_by` (withdrawn) |
| E98 | `currency_at` | `["DE", "1970-01-01"]` | `null` | exact (before `introduced`) | `introduced`, `currency_codes`, `eurozone_membership` (active); `withdrawal_date`, `replaced_by` (withdrawn) |
| E99 | `currency_at` | `["BJ", "2000-01-01"]` | `null` | unknown (`introduced` is null) | `introduced`, `currency_codes`, `eurozone_membership` (active); `withdrawal_date`, `replaced_by` (withdrawn) |
| E100 | `currency_at` | `["AQ", "2000-01-01"]` | `null` | unknown (`introduced` is null) | `introduced`, `currency_codes`, `eurozone_membership` (active); `withdrawal_date`, `replaced_by` (withdrawn) |
| E101 | `currency_at` | `["EU", "2000-01-01"]` | `null` | unknown (`introduced` is null) | `introduced`, `currency_codes`, `eurozone_membership` (active); `withdrawal_date`, `replaced_by` (withdrawn) |
| E102 | `currency_at` | `["DD", "1990-01-01"]` | `["EUR"]` | successor's currency | `introduced`, `currency_codes`, `eurozone_membership` (active); `withdrawal_date`, `replaced_by` (withdrawn) |
| E103 | `currency_at` | `["DD", "1990-10-30"]` | `["EUR"]` | successor's currency | `introduced`, `currency_codes`, `eurozone_membership` (active); `withdrawal_date`, `replaced_by` (withdrawn) |
| E104 | `currency_at` | `["DD", "1990-10-31"]` | `null` | exact (after withdrawal) | `introduced`, `currency_codes`, `eurozone_membership` (active); `withdrawal_date`, `replaced_by` (withdrawn) |
| E105 | `currency_at` | `["DD", "1991-01-01"]` | `null` | exact (after withdrawal) | `introduced`, `currency_codes`, `eurozone_membership` (active); `withdrawal_date`, `replaced_by` (withdrawn) |
| E106 | `currency_at` | `["YU", "2003-07-23"]` | `["EUR", "RSD"]` | successor's currency | `introduced`, `currency_codes`, `eurozone_membership` (active); `withdrawal_date`, `replaced_by` (withdrawn) |
| E107 | `currency_at` | `["YU", "2004-01-01"]` | `null` | exact (after withdrawal) | `introduced`, `currency_codes`, `eurozone_membership` (active); `withdrawal_date`, `replaced_by` (withdrawn) |
| E108 | `currency_at` | `["AN", "2010-11-30"]` | `["USD", "XCG"]` | successor's currency | `introduced`, `currency_codes`, `eurozone_membership` (active); `withdrawal_date`, `replaced_by` (withdrawn) |
| E109 | `currency_at` | `["AN", "2010-12-01"]` | `["USD", "XCG"]` | successor's currency | `introduced`, `currency_codes`, `eurozone_membership` (active); `withdrawal_date`, `replaced_by` (withdrawn) |
| E110 | `currency_at` | `["SU", "2000-01-01"]` | `null` | unknown (no successor) | `introduced`, `currency_codes`, `eurozone_membership` (active); `withdrawal_date`, `replaced_by` (withdrawn) |
| E111 | `currency_at` | `["DE", "2000-13-01"]` | `null` | exact (malformed date) | `introduced`, `currency_codes`, `eurozone_membership` (active); `withdrawal_date`, `replaced_by` (withdrawn) |
| E112 | `currency_at` | `["ZZ", "2000-01-01"]` | `null` | exact (unknown code) | `introduced`, `currency_codes`, `eurozone_membership` (active); `withdrawal_date`, `replaced_by` (withdrawn) |
| E113 | `region_countries` | `["Europe", "Western Europe"]` | `["AT", "BE", "CH", "DE", "FR", "LI", "LU", "MC", "NL"]` | exact | `region`, `subregion` (active) |
| E114 | `region_countries` | `["europe", "western europe"]` | `["AT", "BE", "CH", "DE", "FR", "LI", "LU", "MC", "NL"]` | exact | `region`, `subregion` (active) |
| E115 | `region_countries` | `["Americas", "Northern America"]` | `["BM", "CA", "GL", "PM", "US"]` | exact | `region`, `subregion` (active) |
| E116 | `region_countries` | `["Antarctica"]` | `[]` | exact | `region`, `subregion` (active) |
| E117 | `region_countries` | `["Nonexistent"]` | `[]` | exact | `region`, `subregion` (active) |
| E118 | `is_active_on` | `["DE", "1990-01-01"]` | `true` | exact | `introduced` (active); `withdrawal_date` (withdrawn) |
| E119 | `is_active_on` | `["DE", "1970-01-01"]` | `false` | exact | `introduced` (active); `withdrawal_date` (withdrawn) |
| E120 | `is_active_on` | `["BJ", "2000-01-01"]` | `null` | unknown (source silent) | `introduced` (active); `withdrawal_date` (withdrawn) |
| E121 | `is_active_on` | `["DD", "1990-01-01"]` | `true` | exact (withdrawn: end date only) | `introduced` (active); `withdrawal_date` (withdrawn) |
| E122 | `is_active_on` | `["DD", "1990-10-31"]` | `false` | exact | `introduced` (active); `withdrawal_date` (withdrawn) |
| E123 | `is_active_on` | `["YU", "2010-01-01"]` | `false` | exact | `introduced` (active); `withdrawal_date` (withdrawn) |
| E124 | `is_active_on` | `["ZZ", "2000-01-01"]` | `false` | exact | `introduced` (active); `withdrawal_date` (withdrawn) |
| E125 | `is_active_on` | `["EU", "2000-01-01"]` | `null` | unknown (not officially assigned) | `introduced` (active); `withdrawal_date` (withdrawn) |
| E126 | `is_active_on` | `["DD", "1800-01-01"]` | `null` | unknown (before 1974) | `introduced` (active); `withdrawal_date` (withdrawn) |
| E127 | `is_active_on` | `["AN", "2010-12-10"]` | `true` | exact (withdrawn: end date only) | `introduced` (active); `withdrawal_date` (withdrawn) |
| E128 | `is_active_on` | `["AN", "2010-12-16"]` | `false` | exact | `introduced` (active); `withdrawal_date` (withdrawn) |
| E129 | `is_eu_member_at` | `["GB", "2010-01-01"]` | `true` | exact | `eu_membership` (active) |
| E130 | `is_eu_member_at` | `["GB", "2023-01-01"]` | `false` | exact | `eu_membership` (active) |
| E131 | `is_eu_member_at` | `["GB", "2020-01-31"]` | `true` | exact (range boundary, inclusive) | `eu_membership` (active) |
| E132 | `is_eu_member_at` | `["GB", "2020-02-01"]` | `false` | exact | `eu_membership` (active) |
| E133 | `is_eu_member_at` | `["GR", "1980-01-01"]` | `false` | exact | `eu_membership` (active) |
| E134 | `is_eu_member_at` | `["GR", "2000-01-01"]` | `true` | exact | `eu_membership` (active) |
| E135 | `is_eu_member_at` | `["DE", "1950-01-01"]` | `false` | exact | `eu_membership` (active) |
| E136 | `is_eu_member_at` | `["DE", "2000-02-29"]` | `true` | exact (leap day is a real date) | `eu_membership` (active) |
| E137 | `is_eu_member_at` | `["ZZ", "2000-01-01"]` | `false` | exact (unknown code) | `eu_membership` (active) |
| E138 | `is_eea_member_at` | `["GB", "2020-12-31"]` | `true` | exact (range boundary, inclusive) | `eea_membership` (active) |
| E139 | `is_eea_member_at` | `["GB", "2021-01-01"]` | `false` | exact | `eea_membership` (active) |
| E140 | `is_eea_member_at` | `["BG", "2010-01-01"]` | `true` | exact (provisional application) | `eea_membership` (active) |
| E141 | `is_eea_member_at` | `["NO", "1994-01-01"]` | `true` | exact (range boundary, inclusive) | `eea_membership` (active) |
| E142 | `is_eurozone_member_at` | `["GR", "2000-01-01"]` | `false` | exact | `eurozone_membership` (active) |
| E143 | `is_eurozone_member_at` | `["GR", "2000-12-31"]` | `false` | exact (range boundary, inclusive) | `eurozone_membership` (active) |
| E144 | `is_eurozone_member_at` | `["GR", "2001-01-01"]` | `true` | exact (range boundary, inclusive) | `eurozone_membership` (active) |
| E145 | `is_eurozone_member_at` | `["GR", "2002-01-01"]` | `true` | exact | `eurozone_membership` (active) |
| E146 | `is_eurozone_member_at` | `["BG", "2025-12-31"]` | `false` | exact | `eurozone_membership` (active) |
| E147 | `is_eurozone_member_at` | `["BG", "2026-01-01"]` | `true` | exact (range boundary, inclusive) | `eurozone_membership` (active) |
| E148 | `is_in_customs_union_at` | `["GB", "2010-01-01"]` | `true` | exact | `customs_union` (active) |
| E149 | `is_in_customs_union_at` | `["GB", "2023-01-01"]` | `false` | exact | `customs_union` (active) |
| E150 | `is_in_customs_union_at` | `["TR", "1995-12-30"]` | `false` | exact | `customs_union` (active) |
| E151 | `is_in_customs_union_at` | `["TR", "1995-12-31"]` | `true` | exact (range boundary, inclusive) | `customs_union` (active) |
| E152 | `is_eea_member_at` | `["BG", "2012-01-01"]` | `true` | exact (formal range) | `eea_membership` (active) |
| E153 | `is_eea_member_at` | `["BG", "2005-01-01"]` | `false` | exact (before provisional application) | `eea_membership` (active) |
| E154 | `is_eea_member_at` | `["BG", "2007-07-31"]` | `false` | exact (day before provisional application) | `eea_membership` (active) |
| E155 | `is_eea_member_at` | `["BG", "2007-08-01"]` | `true` | exact (first day of provisional application) | `eea_membership` (active) |
| E156 | `is_eea_member_at` | `["CY", "2005-01-01"]` | `true` | exact (provisional application) | `eea_membership` (active) |
| E157 | `is_eea_member_at` | `["CY", "2003-01-01"]` | `false` | exact (before provisional application) | `eea_membership` (active) |

## Conventions that apply to every query

**Codes.** Every `code` argument is an ISO 3166-1 alpha-2 string. It is
trimmed and upper-cased before use, so `"de"` and `" DE "` mean `"DE"`.
The empty string and non-string values match nothing.

**Unknown codes are not errors.** A code that is in neither the active nor
the withdrawn array of the tree is simply unknown. Boolean queries return
`false`, list queries return an empty list, and optional queries return
`None`. Only the CLI turns "unknown" into an exit code (see each query).

**Active entries win.** Two codes exist twice in the tree: `AI` is
Anguilla (active) and the French Afars and Issas (withdrawn, replaced by
`DJ`), and `SK` is Slovakia (active) and Sikkim (withdrawn, replaced by
`IN`). Every query that reads a field of a code (region, borders,
calling codes, currency codes) reads the **active** entry when there is one,
and the withdrawn entry only when the code is not active. The succession
graph is built from withdrawn entries only, because only withdrawn entries
carry `replaced_by`. Consequence: `successors("SK")` is `["IN"]`
(Sikkim's successor) even though `SK` is also active Slovakia, and
`region_tree("SK")` is Slovakia's region. This is documented behavior, not
an accident; callers who need to tell the two apart use the registry's
alpha-2 lookup that returns every entry (Go: `WithAlpha2`).

**List results are sorted and are copies.** Unless a query says otherwise, a
list result is sorted ascending by plain string comparison of the alpha-2
codes, and it is a new list: changing it never changes the registry. In
JavaScript the result is a frozen array (`Object.freeze`); in Go and Rust it
is a fresh slice or `Vec`.

**`None` means "the tree cannot answer."** It never means "false" and never
means "empty". Where a query can fail to answer, its section lists every
case.

**Dates** are strings in the form `YYYY-MM-DD`, a real calendar date, year
1 or later. Anything else (`"2000-13-01"`, `"20000101"`, `"2000-1-1"`, `""`, a timestamp,
a trailing newline) is a malformed date.

**Malformed input raises.** Since v1.12.5 a malformed date is an error, not an
answer: malformed input raises instead of returning `false`. In Query 9 and Query 10 it raises (Python `ValueError`, JavaScript
`TypeError`, Go `*InvalidDateError`, Rust `Err(InvalidDate)`) and the CLI exits
2. Before v1.12.5 these queries returned `false`, which a caller could not tell
from a real "no". `currency_at` (Query 7) is unchanged: it still returns `None`
for a malformed date. Dates compare as strings, which is correct for this
format.

The JavaScript query methods throw `TypeError("expected N arguments, got M")` on an extra
or missing argument, as Python and the CLI do (v1.12.5; the extra argument used to be
ignored). The lookup methods in `index.js` are unchanged.

Python also accepts a `datetime.date`, a `datetime.datetime` or a
`pandas.Timestamp` and converts it with `.date()`; a time of day and a timezone
are discarded, not converted. JavaScript, Go and Rust take only the string.

**Naming across surfaces.**

| Query | Python / Rust | JavaScript | Go | CLI |
|---|---|---|---|---|
| EU membership | `is_eu` | `isEu` | `IsEU` | `is-eu` |
| EEA membership | `is_eea` | `isEea` | `IsEEA` | `is-eea` |
| Eurozone membership | `is_eurozone` | `isEurozone` | `IsEurozone` | `is-eurozone` |
| Region hierarchy | `region_tree` | `regionTree` | `RegionTree` | `region-tree` |
| Border closure | `borders_transitively` | `bordersTransitively` | `BordersTransitively` | `borders-transitively` |
| Succession path | `succession_path` | `successionPath` | `SuccessionPath` | `succession-path` |
| All descendants | `successors` | `successors` | `Successors` | `successors` |
| All ancestors | `predecessors` | `predecessors` | `Predecessors` | `predecessors` |
| Phone number lookup | `calling_code_for` | `callingCodeFor` | `CallingCodeFor` | `calling-code-for` |
| Currency on a date | `currency_at` | `currencyAt` | `CurrencyAt` | `currency-at` |
| Countries in a region | `region_countries` | `regionCountries` | `RegionCountries` | `region-countries` |
| Code assigned on a date | `is_active_on` | `isActiveOn` | `IsActiveOn` | `is-active-on` |
| Every code on a date | `active_on` | `activeOn` | `ActiveOn` | `active-on` |
| EU member on a date | `is_eu_member_at` | `isEuMemberAt` | `IsEUMemberAt` | `is-eu-member-at` |
| EEA member on a date | `is_eea_member_at` | `isEeaMemberAt` | `IsEEAMemberAt` | `is-eea-member-at` |
| Eurozone member on a date | `is_eurozone_member_at` | `isEurozoneMemberAt` | `IsEurozoneMemberAt` | `is-eurozone-member-at` |
| Customs union member on a date | `is_in_customs_union_at` | `isInCustomsUnionAt` | `IsInCustomsUnionAt` | `is-in-customs-union-at` |
| Date a code was added | field `introduced` | `introduced` | `Introduced` | `introduced` |

**Examples inside sections** are written language-neutrally as
`` `query(args)` → `result` `` using JSON literals (`true`, `false`,
`null`, lists). They are the same cases as the index, in prose context.

**No hardcoded lists.** Until v1.11.1 the three EU predicates read a
hardcoded list, `KNOWN_EU_MEMBERS` (27 states at v1.9.3), plus `EEA_NON_EU`
(`IS LI NO`). v1.12.0 retires them: membership is read from four arrays on
every active entry (`eu_membership`, `eea_membership`, `eurozone_membership`,
`customs_union`), which `check_docs_match_tree.py` and `validate.py` can check.
The two constants are still exported, unused, so that existing imports keep
compiling; they are a frozen v1.9.3 snapshot and are not updated.

## Query 1 — `is_eu`, `is_eea`, `is_eurozone` (current status)

**Signatures.**

```python
reg.is_eu(code: str) -> bool            # Python
reg.is_eea(code: str) -> bool
reg.is_eurozone(code: str) -> bool
```
```js
reg.isEu(code) -> boolean               // JavaScript (also isEea, isEurozone)
```
```rust
reg.is_eu(code: &str) -> bool           // Rust (also is_eea, is_eurozone)
```
```go
reg.IsEU(code string) bool              // Go (also IsEEA, IsEurozone)
```
```bash
iso3166 is-eu DE        # CLI (also is-eea, is-eurozone)
# prints true or false to stdout; exit code 0 on success (whether true or false),
# 1 if the code is not found, 2 on usage error, 3 if the registry is missing
# help text: "Current member only; see is-eu-member-at for dated membership."
```

**Semantics.** Current-status aliases for Query 10, kept so v1.10.0 callers
keep working. `is_eu(code)` is true exactly when the active entry's
`eu_membership` has a range whose `to` is `null`. `is_eea(code)` and
`is_eurozone(code)` do the same on `eea_membership` and `eurozone_membership`.
All three are false for unknown codes and for codes with `[]`. The answer does
not depend on the clock: it changes when the data changes (a state joins, or
a range gets its `to`), not on a date. For a date, use Query 10.

Before v1.12.0 these were approximate (a hardcoded v1.9.3 list). Their
answers are unchanged for every code in the registry; the difference is that
they now follow the data.

**CLI contract.** The CLI prints true/false to stdout; the boolean is the
answer and the exit code is the plumbing, the same as for every other
subcommand. `iso3166 is-eu DE` prints `true` and exits 0; `iso3166 is-eu GB`
prints `false` and exits 0 (GB exists, so the command succeeded); `iso3166
is-eu XX` prints `error: not found: XX` on stderr and exits 1; `iso3166 is-eu
--bogus` is a usage error and exits 2; a missing registry file exits 3. With
`--json` the output is `{"code": "DE", "is_eu": true, "result": "true"}` (the
key is `is_eea` or `is_eurozone` for the other two). The wrappers return the
same boolean as a value. A shell script that needs the answer reads stdout, not
`$?`. The dated subcommands of Query 10 differ: they exit 1 for `false`.

**Data read.** `eu_membership`, `eea_membership` or `eurozone_membership` of
the active entry.

**Edge cases, with the tree's values.**

- `is_eu("GB")` → `false`: the range ended 2020-01-31. The tree also has an
  active entry `UK` (exceptionally reserved), and `is_eu("UK")` → `false`.
- `is_eu("CH")` → `false`: European, not a member.
- `is_eu("XK")` → `false`: Kosovo has `eu_membership` `[]`.
- `is_eu("EU")` → `false`: `EU` is an active (exceptionally reserved) entry
  for the European Union itself; the Union is not one of its own members.
- `is_eu("ZZ")` → `false`: unknown code. (The CLI prints `error: not found: ZZ`
  on stderr and exits 1 here.)
- `is_eurozone("AD")` → `false`: Andorra's `currency_codes` is `["EUR"]` but
  it is not a eurozone member. The same holds for `MC`, `SM`, `VA` and `ME`,
  which use the euro without being in the eurozone.
- `is_eurozone("GF")` → `false`: French Guiana's `currency_codes` is
  `["EUR"]` and legally it is part of the eurozone through France, but it is
  a separate ISO code with `eurozone_membership` `[]`. The same holds for
  `GP`, `MQ`, `RE`, `YT`, `PM`, `BL`, `MF`, `TF` and `AX`. The membership
  arrays are per ISO code and do not inherit from the sovereign state.
- `is_eurozone("SE")` → `false`: Sweden is an EU member with `[]` for the
  eurozone.
- `is_eurozone("BG")` → `true`: Bulgaria's range starts 2026-01-01 and is open.

**Worked examples** (all in the index): `is_eu("DE")` → `true`;
`is_eu("GB")` → `false`; `is_eea("NO")` → `true`; `is_eea("CH")` → `false`;
`is_eurozone("DE")` → `true`; `is_eurozone("AD")` → `false`.

**Deprecation trigger.** None. The v1.10.0 trigger fired in v1.12.0: the
approximation is retired and these methods are the current-status view of the
same data as Query 10. The `is_eu` docstring points at `is_eu_member_at`.

**What it does not answer.** Whether a country was a member on a past date
(use Query 10). Whether an overseas territory is inside the eurozone (separate
ISO codes carry `[]`). Whether a country is in the Schengen area.

## Query 2 — `region_tree`

**Signatures.**

```python
reg.region_tree(code: str) -> list[str]
```
```js
reg.regionTree(code) -> readonly string[]
```
```rust
reg.region_tree(code: &str) -> Vec<String>
```
```go
reg.RegionTree(code string) []string
```
```bash
iso3166 region-tree FR
# prints "Europe, Western Europe"; --json prints a list; exit 0 if the code is
# known (even if the list is empty), 1 if the code is not in the tree
```

**Semantics.** Returns the entry's `region`, `subregion` and
`intermediate_region`, in that order, with null (and empty) values removed.
The result is not padded: a missing level shifts the later levels up, so the
list is not a fixed `[region, subregion, intermediate_region]` triple. An
active entry is preferred over a withdrawn one. An unknown code returns the
empty list.

**Data read.** `region`, `subregion`, `intermediate_region` of the entry.

**Edge cases, with the tree's values.**

- `region_tree("TW")` → `[]`. Taiwan has `region: null` and
  `subregion: null` in the tree. (It is not `["Asia"]`; that would be an
  invention.) This is a limitation of the tree, not a bug in the query. The
  five active entries with a null region are `AQ`, `EU`, `TW`, `UK` and `XK`.
- `region_tree("AQ")` → `[]`: Antarctica has a null region.
- `region_tree("US")` → `["Americas", "Northern America"]`.
- `region_tree("MX")` →
  `["Americas", "Latin America and the Caribbean", "Central America"]`.
- `region_tree("YU")` → `["Southern Europe"]`. Withdrawn entries have a null
  `region` but may have a subregion; the query drops only nulls, so the
  result is a lone subregion. `region_tree("DD")` →
  `["Western Europe"]`.
- `region_tree("ZZ")` → `[]`: unknown code.

**Worked examples.** `region_tree("FR")` → `["Europe", "Western Europe"]`;
`region_tree("TW")` → `[]`; `region_tree("MX")` as above.

**Deprecation trigger.** None.

**What it does not answer.** Which continent a null-region entry belongs to.
The tree does not say, and the query does not guess.

## Query 3 — `borders_transitively`

**Signatures.**

```python
reg.borders_transitively(code: str, max_hops: int = 2) -> list[str]
```
```js
reg.bordersTransitively(code, maxHops = 2) -> readonly string[]
```
```rust
reg.borders_transitively(code: &str, max_hops: usize) -> Vec<String>
```
```go
reg.BordersTransitively(code string, maxHops int) []string
```
```bash
iso3166 borders-transitively DE --max-hops 2
# one code per line; --json prints a list; exit 0 if the code is known
# (even if the list is empty), 1 if not in the tree
```

**Semantics.** The set of codes reachable from `code` by following the
`borders` arrays of active entries for at most `max_hops` steps, excluding
`code` itself, sorted. One hop is the entry's own `borders`. If `max_hops`
is less than 1, or the code is unknown, the result is empty. Withdrawn
entries have `borders: null`, and so do `EU` and `UK`; such a code returns the empty list.
(Rust and Go take `max_hops` explicitly; the Python and JavaScript default
is 2, and the CLI default is 2.)

**Data read.** `borders` of active entries.

**Edge cases, with the tree's values.**

- `borders_transitively("US", 1)` → `["CA", "MX"]`: the tree gives the
  United States exactly those two land neighbors.
- `borders_transitively("DE", 1)` →
  `["AT", "BE", "CH", "CZ", "DK", "FR", "LU", "NL", "PL"]` (9 codes).
- `borders_transitively("DE", 2)` → 21 codes (all in the index),
  including `AD`, `BY`, `ES`, `HU`, `IT`, `LI`, `LT`, `MC`, `RU`, `SI`,
  `SK` and `UA`; it never contains `DE`, even though Germany is a neighbor
  of its neighbors.
- `borders_transitively("AQ", 2)` → `[]`: Antarctica has an empty `borders`
  list.
- `borders_transitively("US", 0)` → `[]`.
- `borders_transitively("DD", 2)` → `[]`: withdrawn, no borders.

**Deprecation trigger.** None; `borders` is a permanent field.

**What it does not answer.** Sea borders, distance, or whether two countries
are connected by a road. Only the land-border graph in the tree.

## Query 4 — `succession_path`

**Signatures.**

```python
reg.succession_path(from_code: str, to_code: str) -> list[str] | None
```
```js
reg.successionPath(fromCode, toCode) -> readonly string[] | null
```
```rust
reg.succession_path(from: &str, to: &str) -> Option<Vec<String>>
```
```go
reg.SuccessionPath(fromCode, toCode string) ([]string, bool)   // bool is false for "no path"
```
```bash
iso3166 succession-path YU RS
# prints "YU -> CS -> RS"; --json prints a list or null; exit 0 if a path exists,
# 1 if there is none or either code is not in the tree
```

**Semantics.** The shortest path from `from_code` to `to_code` along
`replaced_by` edges (each withdrawn code points to the codes that replaced
it), including both endpoints. If several shortest paths exist, the one
found first in the registry's `replaced_by` order is returned. A code to
itself is the one-element path `[code]` if the code exists. If there is no
path, or either code is unknown, the result is `None`.

**Data read.** `replaced_by` of withdrawn entries. Active codes have no
outgoing edges.

**Edge cases, with the tree's values.**

- `succession_path("YU", "RS")` → `["YU", "CS", "RS"]`: Yugoslavia was
  replaced by `CS` (Serbia and Montenegro), which was replaced by `RS`
  and `ME`.
- `succession_path("YU", "ME")` → `["YU", "CS", "ME"]`.
- `succession_path("YU", "YU")` → `["YU"]`.
- `succession_path("DD", "DE")` → `["DD", "DE"]`: East Germany to Germany,
  one edge.
- `succession_path("AN", "CW")` → `["AN", "CW"]`: Netherlands Antilles to
  Curaçao.
- `succession_path("SU", "RU")` → `null`. The USSR (`SU`) has
  `replaced_by: null` in the tree, so no edge leaves it. This is a
  limitation of the tree, not a bug in the query. Five withdrawn entries
  have no successor in the tree (`JT`, `MI`, `NT`, `SU`, `WK`), and all of
  them behave this way.
- `succession_path("US", "GB")` → `null`: neither is withdrawn.
- `succession_path("YU", "ZZ")` → `null`: unknown endpoint.
- `succession_path("SK", "IN")` → `["SK", "IN"]`: follows Sikkim's edge, as
  described under "Active entries win".

**Deprecation trigger.** None; `replaced_by` is a permanent field.

**What it does not answer.** Why a country was replaced, or the order in
which two parallel successors split off.

## Query 5 — `successors` and `predecessors` (transitive closure)

**Signatures.**

```python
reg.successors(code: str) -> list[str]
reg.predecessors(code: str) -> list[str]
```
```js
reg.successors(code) / reg.predecessors(code) -> readonly string[]
```
```rust
reg.successors(code: &str) -> Vec<String>     // and predecessors
```
```go
reg.Successors(code string) []string          // and Predecessors
```
```bash
iso3166 successors YU       # human output lists the chain, then the closure
iso3166 successors YU --json
iso3166 predecessors RS
# exit 0 if the code is in the tree (even if the answer is empty), 1 if not
```

**Semantics.** `successors(code)` is the **transitive closure** of
`replaced_by` starting at `code`: every code reachable by following
`replaced_by` edges one or more times, including intermediate codes that were
themselves later withdrawn, excluding `code` itself, sorted. These are
**all descendants**. `predecessors(code)` is the reverse: **all ancestors**,
every withdrawn code from which `code` can be reached by one or more
`replaced_by` edges, excluding `code`, sorted. Both are empty for a code
with no edges in the relevant direction, and for unknown codes.

**A code with an active entry ends a walk** (v1.14.0). A `replaced_by` that
names a code with an active entry means that entry, so the walk records the
code and goes no further, in both directions; only the starting code is
expanded whatever it is. Before v1.14.0 no `replaced_by` named a code that also
had a withdrawn entry, so no earlier answer changes; since then `AN` names `BQ`
(Bonaire, Sint Eustatius and Saba), while the withdrawn `BQ` (British Antarctic
Territory) leads to `AQ`. `succession_path` (Query 4) follows the same rule.

This is the same definition on every surface. In v1.9.x the CLI returned
only terminal successors (codes that were never replaced); from v1.10.0 the
CLI returns the full closure, matching the wrappers. This is a breaking change
for CLI users and is announced in the release notes.

**Data read.** `replaced_by` of withdrawn entries (forward edges for
`successors`, the same edges reversed for `predecessors`).

**Edge cases, with the tree's values.**

- `successors("YU")` → `["CS", "ME", "RS"]`: `CS` is included because it is
  reachable (`YU` → `CS`), even though `CS` was itself withdrawn.
- `successors("CS")` → `["ME", "RS"]`.
- `successors("AN")` → `["BQ", "CW", "SX"]`: `BQ` is active, so the walk stops
  there and does not reach `AQ` through the withdrawn `BQ`.
- `successors("BQ")` → `["AQ"]` and `successors("GE")` → `["KI", "TV"]`: the
  start is expanded, as for `SK`.
- `predecessors("AQ")` → `["BQ", "NQ"]`, not `AN`.
- `successors("RS")` → `[]`: active, no edges.
- `successors("US")` → `[]`: active.
- `successors("SU")` → `[]`: withdrawn but with `replaced_by: null`.
- `successors("SK")` → `["IN"]`: Sikkim's edge, although `SK` is also active
  Slovakia (see "Active entries win").
- `predecessors("RS")` → `["CS", "YU"]`.
- `predecessors("ME")` → `["CS", "YU"]`.
- `predecessors("CS")` → `["YU"]`: an intermediate code has ancestors too.
- `predecessors("CW")` → `["AN"]`; `predecessors("IN")` → `["SK"]`.
- `predecessors("YU")` → `[]`: no withdrawn entry lists `YU` in its `replaced_by`.
- `predecessors("US")` → `[]`.

**Deprecation trigger.** None.

**What it does not answer.** Which descendants are still active (look each returned code up), and which branch of a split a particular
territory went to.

## Query 6 — `calling_code_for`

**Signatures.**

```python
reg.calling_code_for(number: str) -> list[str]
```
```js
reg.callingCodeFor(number) -> readonly string[]
```
```rust
reg.calling_code_for(number: &str) -> Vec<String>
```
```go
reg.CallingCodeFor(number string) []string
```
```bash
iso3166 calling-code-for "+44 20 7946 0958"
# one code per line; --json prints a list; exit 0 if any match, 1 if none
```

**Semantics.** Returns the sorted alpha-2 codes of every **active** entry that
has a `calling_codes` value which is a prefix of the number's digits. The
characters space, hyphen, dot, parentheses and plus are ignored. If any
other character remains, or no digit remains, the result is empty. A number
may be written with or without the leading plus. Because the tree stores
country calling codes only (for example `"1"`, `"44"`), this is a
**country-level** lookup: it cannot narrow a shared code by area code.

**Data read.** `calling_codes` of active entries.

**Edge cases, with the tree's values.**

- `calling_code_for("+44 20 7946 0958")` → `["GB", "GG", "IM", "JE"]`. The
  tree gives `44` to all four. The registry returns every candidate and the
  caller decides.
- `calling_code_for("+1 202 555 0100")` → all 26 NANP entries:
  `AG AI AS BB BM BS CA DM DO GD GU JM KN KY LC MP MS PR SX TC TT UM US VC VG VI`.
  The tree has `"1"`, not area codes, so Washington's `202` cannot narrow it
  to `US`, and `+1 867` (Canada's Yukon) also returns all 26.
- `calling_code_for("+7 495 123 4567")` → `["KZ", "RU"]`.
- `calling_code_for("+49 30 1234567")` → `["DE"]`.
- `calling_code_for("+999 123")` → `[]`: no entry has a calling code that
  prefixes `999123`.
- `calling_code_for("nonsense")` → `[]`; `calling_code_for("")` → `[]`.
- `EU`, `UK` and `XK` have no calling codes in the tree and are never
  returned.

**Deprecation trigger.** None.

**What it does not answer.** Which of several countries sharing a code owns
a number (needs area-code data the tree does not carry), whether a number is
valid, or whether it is mobile or landline.

## Query 7 — `currency_at` (lifetime-bounded)

**Signatures.**

```python
reg.currency_at(code: str, date: str) -> list[str] | None
```
```js
reg.currencyAt(code, date) -> readonly string[] | null
```
```rust
reg.currency_at(code: &str, date: &str) -> Option<Vec<String>>
```
```go
reg.CurrencyAt(code, date string) ([]string, bool)   // bool is false for "no answer"
```
```bash
iso3166 currency-at DE 2000-01-01
# one code per line; --json prints a list or null
# exit 0 list, 4 unknown (None), 1 code not found, 2 malformed DATE
```

**Malformed date.** `currency_at` is the exception to the malformed-input
rule in "Dates" above: the library does not raise. Python returns `None`,
JavaScript `null`, Rust `None` and Go `nil, false`, the same as for an
unknown code or an unknown answer, so a library caller cannot tell a typo
in the date from "no answer". The CLI does exit 2 (`error: malformed date`).
Check the date's form before the call where that matters.

**Exactness.** `currency_at` is exact for active entries with `introduced` set
and exact for withdrawn entries with `withdrawal_date` set, in one respect:
*when the code exists*. Before `introduced` or after `withdrawal_date` the
answer is `None`. It is unknown (`None`) where `introduced` is null. The
currency itself is the **current** one: the tree stores no currency history.
One exception, after v1.15.11, and for EUR only: a euro-area member (an entry
with a `eurozone_membership` range) answers `None`, not `["EUR"]`, before the
first range's `from`, so `currency_at("DE", "1990-01-01")` is `None`: the
tree does not know the Deutsche Mark, and it no longer claims the euro. The
`from` counts
from euro adoption as currency (currency of account), not from euro cash:
1999-01-01 for the founding eleven, by Council decision, while euro
notes and coins became legal tender on 2002-01-01 for the first twelve. So
`currency_at("DE", "2000-06-01")` is `["EUR"]`. Every
other currency is still not historical: `currency_at` returns an entry's
current non-EUR codes for any date inside its lifetime. An entry that uses EUR
without being a euro-area member (`ME`, `AD`, `MC`, `SM`, `VA` and the
territories) is not covered by the rule. Callers who need the currency
actually in force on a past date must not rely on this query; a source for
historical currencies is a separate release.

**Semantics.** In order:

1. A malformed date → `None`. Unknown code → `None`.
2. **Active** entry (an active entry wins when a code is in both arrays, AI and
   SK):
   a. `introduced` null → `None` (source silent; 47 of 252 entries).
   b. `date < introduced` → `None`.
   c. `currency_codes` null → `None`.
   d. `currency_codes` contains `EUR`, the entry has a `eurozone_membership`
      range, and `date` is before the earliest range's `from` → `None`
      (after v1.15.11). Each `from` is an `adopted` record in
      `tools/club_evidence.json` (club `eurozone`, boundary `from`).
   e. Otherwise a copy of its current `currency_codes`.
3. **Withdrawn** entry:
   a. `date > withdrawal_date` → `None` (the code no longer exists; the
      withdrawal date itself counts as inside the lifetime).
   b. `introduced` set and `date < introduced` → `None`. Of the 30 withdrawn
      entries only `CS` has an `introduced` (2003-07-23).
   c. Otherwise follow `replaced_by` transitively and return the sorted union
      of the **current** `currency_codes` of the active codes reached, or
      `None` if there are none. For withdrawn entries, this is the successor's
      current currency; the withdrawn entry's historical currency is not in
      the tree. For null `introduced`, it may differ from the withdrawn entry's
      historical currency.

**Data read.** `introduced`, `currency_codes`, `eurozone_membership` of active entries;
`withdrawal_date`, `introduced` and `replaced_by` of withdrawn entries.

**Edge cases, with the tree's values.**

- `currency_at("DE", "2000-01-01")` → `["EUR"]` (exact lifetime; current currency).
  The euro became Germany's currency on 1999-01-01, its `eurozone_membership`
  `from`; euro notes and coins followed on 2002-01-01.
- `currency_at("DE", "1970-01-01")` → `null` (exact): before `DE`'s `introduced`
  date, 1974-09-15.
- `currency_at("DE", "1990-01-01")` → `null` (it was `["EUR"]` up to v1.15.11):
  before `DE` joined the euro area on 1999-01-01. `1998-12-31` is `null`,
  `1999-01-01` is `["EUR"]`.
- `currency_at("HR", "2022-12-31")` → `null`; `currency_at("HR", "2023-01-01")`
  → `["EUR"]`: Croatia's `from` is 2023-01-01.
- `currency_at("ME", "2007-01-01")` → `["EUR"]`: Montenegro uses the euro but
  has no `eurozone_membership` range, so the rule does not apply.
- `currency_at("DD", "1990-01-01")` → `["EUR"]` (successor's currency; approximation
  documented). East Germany (`DD`) was withdrawn on 1990-10-30 (Newsletter III-13;
  the date of reunification, 1990-10-03, is its `event` in the ledger) and its own
  currency, the East German mark, is not in the tree. `DE` is its successor and
  the euro did not exist in 1990. The EUR rule applies to active
  entries only, so this withdrawn path is unchanged and still answers
  `["EUR"]`.
- `currency_at("DD", "1990-10-30")` → `["EUR"]`: the withdrawal date itself counts.
- `currency_at("DD", "1990-10-31")` → `null` (exact): after `withdrawal_date`.
  (Before v1.15.0 these two examples were 1990-10-03 and 1990-10-04: the date
  moved from the M49 event to the newsletter that deletes `DD`.)
- `currency_at("YU", "2003-07-23")` → `["EUR", "RSD"]` (successor's currency):
  `YU` → `CS` → `RS` (`RSD`) and `ME` (`EUR`); `currency_at("YU", "2004-01-01")`
  → `null` (after withdrawal).
- `currency_at("AN", "2010-11-30")` and `("AN", "2010-12-01")` →
  `["USD", "XCG"]` (successor's currency): `BQ` has `USD`, `CW` and `SX` have
  `XCG` (since v1.14.1; `ANG` before); both dates are inside the lifetime,
  which ends on the withdrawal date, 2010-12-15 (ISO's change history; the
  registry held 2010-12-01 before v1.14.0). The tree stores no currency
  history, so the answer is today's currency, like DE's `EUR` in 1990: in
  2010 the successors used `ANG` (ISO 4217 List Three: withdrawn 2025-03 for
  CURAÇAO and SINT MAARTEN (DUTCH PART)), and `XCG` did not exist yet.
- `currency_at("BJ", "2000-01-01")` → `null` (unknown): `BJ`'s `introduced` is
  null (quarantined).
- `currency_at("PA", "2000-01-01")` → `["PAB", "USD"]`: a multi-currency active
  entry.
- `currency_at("AQ", "2000-01-01")` → `null` (unknown): `AQ`'s `introduced` is
  null, so the empty `currency_codes` list is not reached. v1.11.0 returned `[]`.
- `currency_at("EU", "2000-01-01")` → `null`: `EU` is not officially assigned, so
  `introduced` is null; `UK` and `XK` likewise.
- `currency_at("SU", "2000-01-01")` → `null`: withdrawn, no successor.
- `currency_at("DE", "2000-13-01")` → `null`: malformed date (the CLI exits 2).
- `currency_at("ZZ", "2000-01-01")` → `null`: unknown code (the CLI exits 1).

**CLI exit codes.** 0 a list was returned, 4 the answer is unknown (`None`), 1
the code is in neither array, 2 a malformed `DATE`. The EU predicates differ:
they exit 0 whenever the code exists.

**Changed in v1.11.1.** v1.11.0 returned the current currency of an active
entry for every date (`DE` in 1970, `BJ`, and `AQ` as `[]`) and `None` for a
withdrawn entry before its withdrawal; it now returns the successor's
currency up to `withdrawal_date` and `None` after it. This reverses the
withdrawn rule: `("DD", "1991-01-01")` and `("YU", "2004-01-01")` were
`["EUR"]` and `["EUR", "RSD"]` and are now `null`. Deprecation: none. The
approximation for withdrawn entries stays until a historical-currency source
exists.

**What it does not answer.** Any currency before the current one (the tree has
no history), the currency of a withdrawn entry itself, or which of several
currencies in a multi-currency entry is primary.

## Query 8 — `region_countries`

**Signatures.**

```python
reg.region_countries(region: str, subregion: str | None = None) -> list[str]
```
```js
reg.regionCountries(region, subregion = null) -> readonly string[]
```
```rust
reg.region_countries(region: &str, subregion: Option<&str>) -> Vec<String>
```
```go
reg.RegionCountries(region, subregion string) []string   // "" means no subregion filter
```
```bash
iso3166 region-countries Europe --subregion "Western Europe"
# one code per line; --json prints a list; exit 0 if any, 1 if none
```

**Semantics.** The sorted alpha-2 codes of **active** entries whose `region`
equals `region` and, when a subregion is given, whose `subregion` equals it.
Comparison is case-insensitive. An empty region matches nothing. Entries with
a null region (`AQ`, `EU`, `TW`, `UK`, `XK`) belong to no region. Withdrawn
entries are never returned.

**Data read.** `region` and `subregion` of active entries.

**Edge cases, with the tree's values.**

- `region_countries("Europe", "Western Europe")` →
  `["AT", "BE", "CH", "DE", "FR", "LI", "LU", "MC", "NL"]` (9 codes).
- `region_countries("europe", "western europe")` → the same nine
  (case-insensitive).
- `region_countries("Europe")` → 51 codes at v1.9.3.
- `region_countries("Americas", "Northern America")` →
  `["BM", "CA", "GL", "PM", "US"]`.
- `region_countries("Antarctica")` → `[]`. Antarctica is not a region in the
  tree; `AQ` has `region: null`. (It is not `["AQ"]`.)
- `region_countries("Nonexistent")` → `[]`.

**Deprecation trigger.** None.

**What it does not answer.** Membership of null-region entries in any
region, or anything about withdrawn codes.

## Query 9 — `is_active_on` (tri-state)

**Signatures.**

```python
reg.is_active_on(code: str, date: str) -> bool | None
```
```js
reg.isActiveOn(code, date) -> boolean | null
```
```rust
reg.is_active_on(code: &str, date: &str) -> Result<Option<bool>, InvalidDate>
```
```go
reg.IsActiveOn(code, date string) (*bool, error)   // nil pointer and nil error: unknown
```
```bash
iso3166 is-active-on DE 1990-01-01
# prints true, false or unknown; --json prints
# {"code", "date", "is_active_on": true|false|null, "result": "true|false|unknown"}
# exit 0 true, 1 false, 4 unknown, 2 on a malformed DATE or usage error
# help text: "tri-state: prints true, false, or unknown"
iso3166 introduced DE
# prints the date, or "unknown"; exit 0 known, 4 unknown (null), 1 code not found
```

**Semantics.** Was `code` an assigned ISO 3166-1 code on `date`? The answer is
tri-state, because `introduced` is null for some entries and the registry must
not turn "the source is silent" into a confident answer. In order:

1. A date that is not a real `YYYY-MM-DD` → `false`.
2. Code in neither array → `false`.
3. The code is **active** (an active entry wins when a code is in both arrays,
   AI, BQ, BY, GE and SK): `introduced` null → `null`; else `date >= introduced`.
4. The code is **withdrawn**. If its `withdrawal_date` is null (GE, BQ, BY and
   FX, with no adoptable ISO date; only FX is reached, the other three having
   an active entry; PU has one since v1.15.0, Newsletter No. 41): `date < introduced` → `false`,
   otherwise `null`, since the end is unknown. Else `date > withdrawal_date`
   → `false`. Otherwise,
   `introduced` is set → `introduced <= date`. If `introduced` is null (29 of
   the 30 withdrawn entries; CS is dated 2003-07-23 by Newsletter V-8): `date < 1974-01-01` → `null`; else `true`. The start is
   unknown, but ISO 3166 did not exist before 1974, so the registry cannot
   answer for earlier dates and says so. From 1974-01-01 up to and including
   `withdrawal_date` the answer is `true`: the code existed at some point
   before withdrawal, but the exact start is not sourced.

`introduced` is the date the ISO 3166-1 standard added the code (see
[docs/decisions/introduced-field.md](decisions/introduced-field.md)). It is not
the date a country became independent or adopted a currency.

**Data read.** `introduced` of active entries; `withdrawal_date` and
`introduced` of withdrawn entries.

**Edge cases, with the tree's values.**
- `is_active_on("DE", "1990-01-01")` → `true`: `DE` was introduced 1974-09-15.
- `is_active_on("DE", "1970-01-01")` → `false`: before `introduced`.
- `is_active_on("BJ", "2000-01-01")` → `null`: `BJ` is quarantined, so its
  `introduced` is null.
- `is_active_on("DD", "1990-01-01")` → `true`: withdrawn 1990-10-30, start unknown.
- `is_active_on("DD", "1800-01-01")` → `null`: before 1974, the floor for ISO 3166.
- `is_active_on("DD", "1990-10-31")` → `false`: after `withdrawal_date`. The
  withdrawal date itself is inclusive (`DD` on 1990-10-30 is `true`).
- `is_active_on("YU", "2010-01-01")` → `false`: `YU` was withdrawn 2003-07-23.
- `is_active_on("ZZ", "2000-01-01")` → `false`: unknown code.
- `is_active_on("EU", "2000-01-01")` → `null`: not officially assigned.
- `is_active_on("DE", "1990-13-01")` raises: malformed date (v1.12.5; it
  returned `false`). The CLI exits 2.

**CLI.** `is-active-on` exits 0 for `true`, 1 for `false` and 4 for `unknown`.
This differs from the EU predicates, which exit 0 for both `true` and `false`.
`introduced` exits 0 when known, 4 when null and 1 when the code is not found.

**Deprecation trigger.** None.

**What it does not answer.** When a withdrawn code started (a date between
1974-01-01 and its withdrawal is `true` even if the code was assigned later),
or whether any code existed before 1974 (that is always `null` for withdrawn
codes and `false` for active ones with an `introduced` date). Dates are as sourced by the Wikipedia exception in
the ADR, not by ISO.

## Query 10 — `is_eu_member_at`, `is_eea_member_at`, `is_eurozone_member_at`, `is_in_customs_union_at`

**Signatures.**

```python
reg.is_eu_member_at(code: str, date: str) -> bool            # Python; ValueError on a malformed date
reg.is_eea_member_at(code: str, date: str) -> bool
reg.is_eurozone_member_at(code: str, date: str) -> bool
reg.is_in_customs_union_at(code: str, date: str) -> bool
```
```js
reg.isEuMemberAt(code, date) -> boolean     // TypeError on a malformed date; also isEeaMemberAt, isEurozoneMemberAt, isInCustomsUnionAt
```
```rust
reg.is_eu_member_at(code: &str, date: &str) -> Result<bool, InvalidDate>   // also is_eea_member_at, ...
```
```go
reg.IsEUMemberAt(code, date string) (bool, error)    // also IsEEAMemberAt, IsEurozoneMemberAt, IsInCustomsUnionAt
```
```bash
iso3166 is-eu-member-at GB 2010-01-01
# prints true or false; --json prints
# {"code", "date", "is_eu_member_at": true|false, "result": "true|false"}
# exit 0 true, 1 false, 2 on a malformed DATE or usage error, 3 registry missing
# (also is-eea-member-at, is-eurozone-member-at, is-in-customs-union-at)
```

**Semantics.** Was `code` in the club on `date`? Each club is stored on every
active entry as a list of inclusive ranges, `[{"from": "YYYY-MM-DD", "to":
"YYYY-MM-DD" | null}, ...]`. `from` is the first day of membership and `to`
the last day (`null` while the entry is still a member). An entry that was never a
member has `[]`. A country that joins, leaves and rejoins has several ranges,
sorted and disjoint. In order:

1. A date that is not a real `YYYY-MM-DD` → `false`.
2. An unknown code, a withdrawn code, or a code whose array is `[]` → `false`.
3. `from <= date` and (`to` is `null` or `date <= to`) for any range → `true`.
4. Otherwise (before the first range, in a gap, or after the last `to`) → `false`.

The answer is **never** `null`. An empty array is a statement ("not a member"),
not a silence, so there is no "unknown" state, unlike Query 9. The CLI keeps exit
code 4 reserved for the tri-state contract; no input reaches it.

**Provisional application.** The EEA Enlargement Agreements applied
provisionally before their formal entry into force: to the ten 2004
members from 2004-05-01 (formal 2005-12-06), and to BG and RO from
2007-08-01 (formal 2011-11-09). `is_eea_member_at` returns `true` from the
first day of provisional application, so for those twelve states it is
`true` for either range. The registry stores the union: `eea_membership`
for BG is one range from 2007-08-01, and the formal date is in the EEA
snapshot (`data`; `meta.provisional_application` holds the provisional
ranges). HR has formal dates only: no source read for this release dates
its provisional application, and none is invented, so `is_eea_member_at("HR",
"2020-01-01")` is `false`. The other three clubs have no such distinction.

**Where the dates come from.** Wikipedia, as an explicit exception to the ISO-only
rule (docs/decisions/club-memberships.md), through `tools/*_snapshot.json`,
copied into the tree by `tools/enrich_club_memberships.py`; the EEA
provisional dates also from EFTA's EEA Legal Texts. Annual refresh.

**Data read.** `eu_membership`, `eea_membership`, `eurozone_membership`,
`customs_union` of the active entry.

**Edge cases, with the tree's values.**

- `is_eu_member_at("GB", "2010-01-01")` → `true`; `"2023-01-01"` → `false`. The
  range is `1973-01-01` to `2020-01-31`, both days inclusive: `"2020-01-31"` →
  `true`, `"2020-02-01"` → `false`.
- `is_eu_member_at("GR", "1980-01-01")` → `false` (joined 1981-01-01);
  `"2000-01-01"` → `true`.
- `is_eurozone_member_at("GR", "2000-01-01")` → `false` (adopted 2001-01-01);
  `"2000-12-31"` → `false`; `"2001-01-01"` and `"2002-01-01"` → `true`.
- `is_eu_member_at("DE", "1950-01-01")` → `false`: the first range starts
  1958-01-01 (the EEC). The six founders have no date in Wikipedia's table;
  1958-01-01 is the EEC's entry into force. The question is about the
  Community and its successor, not only the Union of 1993.
- `is_in_customs_union_at("GB", "2010-01-01")` → `true`; `"2023-01-01"` →
  `false`: the UK's range ends 2020-12-31, the end of the transition period,
  not 2020-01-31. Northern Ireland's arrangements are not modelled.
- `is_eea_member_at("GB", "2020-12-31")` → `true`; the table in the source says
  2020-01-31, its prose says 2020-12-31 (decision 3 in the ADR).
- `is_eea_member_at("BG", "2010-01-01")` → `true`: the EEA Enlargement
  Agreement applied provisionally from 2007-08-01, before the formal entry
  into force on 2011-11-09. `"2007-07-31"` and `"2005-01-01"` → `false`;
  `"2007-08-01"` and `"2012-01-01"` → `true`. (Until v1.12.0 this was
  `false`; see "Provisional application".)
- `is_eea_member_at("CY", "2005-01-01")` → `true` (provisional from
  2004-05-01, formal 2005-12-06); `"2003-01-01"` → `false`.
- `is_eurozone_member_at("BG", "2025-12-31")` → `false`; `"2026-01-01"` → `true`.
- `is_in_customs_union_at("TR", "1995-12-31")` → `true`. Turkey's union covers
  industrial goods only, and so does Andorra's; the boolean does not carry
  scope.
- `is_eu_member_at("DE", "2000-13-01")` raises: malformed date (v1.12.5; it
  returned `false`). The CLI exits 2, as before.
- `is_eu_member_at("ZZ", "2000-01-01")` → `false`: unknown code. The CLI prints
  `false` and exits 1; it does not print `error: not found`.
- `is_eu_member_at(" gb ", "2010-01-01")` → `true`: codes are trimmed and
  upper-cased.

**CLI.** `is-eu-member-at` and its three siblings exit 0 for `true` and 1 for
`false`. This differs from `is-eu`, which exits 0 for both and 1 only for an
unknown code. The reason is the same as for `is-active-on`: a dated question has
a yes/no answer that scripts want in `$?`.

**Deprecation trigger.** None.

**What it does not answer.** Membership of a territory that has its own ISO
code but is inside the club through its sovereign state (`GF`, `GP`, `MQ`, `RE`,
`YT`, `AX`, ...; and Greenland, which was in the Community from 1973 to 1985,
returns `false` for those years); membership before 1958; the Schengen area;
partial scope within the customs union (AD, TR); whether the Windsor Framework
puts Northern Ireland in the union; a state's *candidate* or *applicant*
status; and any date after the snapshot's `review_by`, which is stale if a state
has joined or left since.

## Query 11 — `active_on` (bulk, tri-state)

Added in v1.12.5. It is the 17th public query ("Query 11" in the release notes
and the README count); the section number follows the file's numbered
sections, where Query 10 covers four queries.

**Signatures.**

```python
reg.active_on(date: str) -> dict[str, bool | None]
```
```js
reg.activeOn(date) -> { [alpha_2: string]: boolean | null }
```
```rust
reg.active_on(date: &str) -> Result<BTreeMap<String, Option<bool>>, InvalidDate>
```
```go
reg.ActiveOn(date string) (map[string]*bool, error)   // nil pointer: unknown
```
```bash
iso3166 active-on DATE [--json]    # exit 0; 2 on a malformed DATE
```

**Semantics.** `is_active_on` (Query 9) for every code, in one call. The keys are
the 252 active entries and the 25 withdrawn codes that are not also active:
277 keys, sorted. `AI`, `BQ`, `BY`, `GE` and `SK` are in both lists; the active entry wins, as in
`is_active_on`, so `active_on(d)[c] == is_active_on(c, d)` for every key.

**`null` is not `false`.** On 1990-01-01 the answer is 177 `true`, 52 `false`
and 48 `null` (169, 36 and 47 over the 252 active entries alone). 47 of the 48
are active entries whose `introduced` is null (see "Known Nulls"), among them
`UA`, `KG`, `BJ`; the other one is `FX`, withdrawn without a date. (Before
v1.15.0 `PU` was a second; Newsletter No. 41 now dates it 1986-05-05, so it
is `false` in 1990.) Filtering on truthiness drops them without saying so.

**Errors.** A malformed date raises, as in Query 9 (the CLI exits 2). A `date` is
accepted in Python as in Query 9.

**Examples** (not in the index: the result is an object, and the cross-language
check pins it under `derived_queries.active_on` in the fixture).

- `active_on("1990-01-01")["DE"]` → `true`; `["DD"]` → `true`; `["BU"]` → `false`
  (Burma, withdrawn 1989-12-15 by Newsletter III-1); `["BJ"]` → `null`.
- `active_on("1990-01-01")` has 277 keys: 177 `true`, 52 `false`, 48 `null`. `["CS"]` is `false`: the
  registry's `CS` is Serbia and Montenegro, dated 2003-07-23 by Newsletter V-8.

**CLI.** `active-on DATE` prints one `CODE<TAB>true|false|unknown` line per code;
`--json` prints an object of `true`/`false`/`null`. It exits 0 whatever the mix
of answers, because no single code is "the" answer; 2 for a malformed `DATE`.

## Known Nulls

The `introduced` field is null for 47 active entries (10 quarantined, 34 source
silent, 3 not officially assigned) and 29 of the 30 withdrawn entries (`CS` is
dated).
Reasons are in `tools/introduced_snapshot.json`'s `meta.null_reasons`. 205 active
entries have a date. `is_active_on` returns `null` for the 47 active nulls.

## What no query answers

These are not registry facts and are out of scope for v1.10.0: whether a
country is a democracy, its population or GDP, its capital, its official
language (`languages[]` is not "official"), whether it is a member of NATO
or of any club other than the EU, the EEA, the eurozone and the EU customs union, a country's time zones, subdivisions, sanctions status, or
whether it is landlocked. The ones that need new fields are scheduled in
[QUERIES-DECISIONS.md](QUERIES-DECISIONS.md).

## Consistency contract

All four wrappers and the CLI must return the value in the index for every
row. `tools/check_cross_language.sh` enforces this by running the fixture's
`derived_queries` cases (generated by `tools/gen_consistency_fixture.py`,
which contains the same cases as the index above) through the Python,
JavaScript, Go and Rust wrappers and the CLI. The CLI differs from the
wrappers only in presentation: text output, and that an unknown code is
reported on stderr with exit code 1 instead of an empty, false or `None`
result. Exit codes are the CLI's standard ones for every subcommand: 0
success, 1 not found, 2 usage error, 3 registry missing. The tri-state
subcommands (`is-active-on`, `introduced`) add 4, unknown. `active-on` exits 0. The four dated
club subcommands (Query 10) exit 0 for `true` and 1 for `false`, including for an
unknown code, and 2 for a malformed date; they have no unknown state, so the
exit code 4 is reserved and unreachable.
