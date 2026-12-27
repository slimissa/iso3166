# Provenance

Every field in `iso3166.json` traces to a first-party source, with the
documented exceptions in "What is a first-party source". This
document records those sources, the refresh cadence, the audit
procedure, and the known gaps in v1.0.0.

This document is current as of v1.15 for the sections "Sources", "Current
sources and refresh" and "Refresh cadence". The sections titled "Known
gaps in v1.0.0" and "Known limitations in v1.0.0" are a historical record
of the first release; the present state of the registry is in
[`STATE.md`](./STATE.md).

## Sources

| Field(s) | Source | URL |
|----------|--------|-----|
| `alpha_2`, `alpha_3`, `numeric`, `name`, `independent` | ISO 3166-1:2020 | https://www.iso.org/iso-3166-country-codes.html |
| `region`, `subregion`, `intermediate_region` | UN M49 | https://unstats.un.org/unsd/methodology/m49/ |
| `withdrawal_date` | Per entry, in `tools/withdrawal_evidence.json` ([withdrawal-date](decisions/withdrawal-date.md)): 14 from the printed date of the ISO document that deletes the code (ISO 3166 and ISO 3166-1 newsletters, 1984 to 2010); 12 kept from UN M49 or the year of the ISO 3166-3 validity period (`inference`); 4 null | https://www.iso.org/committee/48750.html ; https://unstats.un.org/unsd/methodology/m49/ |
| `replaced_by` | ISO 3166-3:2013 | https://www.iso.org/standard/63545.html |
| `currency_codes` | ISO 4217, via committed snapshot | https://github.com/slimissa/iso4217 |
| `tools/iso4217_snapshot.json` | ISO 4217, regenerated from the sibling registry | https://github.com/slimissa/iso4217 |
| `tlds` | IANA ccTLD registry | https://www.iana.org/domains/root/db |
| `calling_codes` | ITU-T E.164 | https://www.itu.int/ |
| `official_name` | ISO 3166-1 Online Browsing Platform | https://www.iso.org/obp/ui/ |
| `languages` | CIA World Factbook; codes are ISO 639-3 | https://www.cia.gov/the-world-factbook/ |
| `borders` | CIA World Factbook, land boundaries | https://www.cia.gov/the-world-factbook/ |
| `introduced` | Per code, in `tools/introduced_evidence.json` ([introduced-evidence](decisions/introduced-evidence.md)): 44 active codes and withdrawn `CS` from ISO documents (30 from the ISO 3166 newsletters of 1984 to 1997, Nos. 26 to 37 and series III and IV, scans from the ISO/TC 46 documents page read on the page image; 8 and `CS` from ISO 3166-1 newsletters of series V; 6 from ISO 3166-1 newsletters of series VI, VI-1, VI-8 and VI-10; the Online Browsing Platform change history only corroborates); 161 from a maintainer-supplied 1974 list under the explicit exception ([introduced-field](decisions/introduced-field.md)). The Wikipedia ISO 3166-1 "Changes" table dates none (its `NU` and `SH` candidates are refused) | https://www.iso.org/committee/48750.html ; https://web.archive.org/web/2002/http://www.iso.org/iso/en/prods-services/iso3166ma/03updates-on-iso-3166/ ; https://www.iso.org/obp/ui/ ; https://en.wikipedia.org/w/index.php?title=ISO_3166-1&oldid=1258392980 |

## Current sources and refresh

Per enriched field: where it comes from and when it was last refreshed.
For snapshot-backed fields the date is the snapshot's own date. Fields
sourced per entry carry no snapshot, so the date is the newest
`last_verified` among entries that have the field populated. Cadence is as
documented in [`ENRICHMENT.md`](./ENRICHMENT.md).

| Field | Source | Last refreshed | Cadence |
|-------|--------|----------------|---------|
| `official_name` | ISO 3166-1 Online Browsing Platform, per entry | 2026-10-21 (newest `last_verified` among populated entries) | per amendment |
| `currency_codes` | ISO 4217 snapshot (v1.8.0) | 2026-10-16 (snapshot date) | per amendment |
| `calling_codes` | ITU-T E.164 snapshot | 2026-09-23 (snapshot generated) | yearly (`review_by` 2027-09-23) |
| `tlds` | IANA snapshot | 2026-09-23 (snapshot generated) | yearly (`review_by` 2027-09-23) |
| `languages` | CIA World Factbook, codes validated against ISO 639-3 snapshot | 2026-10-21 (newest `last_verified` among populated entries) | approximately annual |
| `borders` | CIA World Factbook, land boundaries | 2026-10-21 (newest `last_verified` among populated entries) | approximately annual |
| `subregion` | UN M49 snapshot | 2026-09-23 (snapshot generated) | closed (static list; `closed_reason` in the snapshot) |
| `intermediate_region` | UN M49 snapshot | 2026-09-23 (snapshot generated) | closed (static list; `closed_reason` in the snapshot) |
| `eu_membership` | Wikipedia (explicit exception, see [club-memberships](decisions/club-memberships.md)), via `tools/eu_membership_snapshot.json` | 2026-10-29 (snapshot `accessed_at`) | yearly (`review_by` 2027-10-29) |
| `eea_membership` | Wikipedia (explicit exception, see [club-memberships](decisions/club-memberships.md)), via `tools/eea_membership_snapshot.json` | 2026-10-29 (snapshot `accessed_at`) | yearly (`review_by` 2027-10-29) |
| `eurozone_membership` | Wikipedia (explicit exception, see [club-memberships](decisions/club-memberships.md)), via `tools/eurozone_membership_snapshot.json` | 2026-10-29 (snapshot `accessed_at`) | yearly (`review_by` 2027-10-29) |
| `customs_union` | Wikipedia (explicit exception, see [club-memberships](decisions/club-memberships.md)), via `tools/customs_union_snapshot.json` | 2026-10-29 (snapshot `accessed_at`) | yearly (`review_by` 2027-10-29) |
| `introduced` | ISO documents for 44 active codes and withdrawn `CS` (ISO 3166 newsletters of 1984 to 1997, ISO 3166-1 newsletters of series V and VI); the 1974 list for 161 (explicit exception, see [introduced-field](decisions/introduced-field.md)); Wikipedia for none; via `tools/introduced_snapshot.json`; per code in `tools/introduced_evidence.json` | 2026-10-28 (snapshot `source_accessed`) | yearly (`review_by` 2027-10-28) |

## What is a first-party source

A first-party source is the standards body that defines the code: ISO
for ISO 3166, the UN Statistics Division for M49, IANA for TLDs, the
ITU for calling codes. Anything else — Wikipedia, countrycode.org,
aggregator CSVs, blog posts — is a third-party source and is not
acceptable as the origin of a field, except for the exceptions below.

If a field cannot be traced to a first-party source, it is left
`null`. It is never populated from a third-party source, with these
recorded exceptions. Each is justified in its ADR under `docs/decisions/`.

- The four club-membership arrays (`eu_membership`, `eea_membership`,
  `eurozone_membership`, `customs_union`) come from Wikipedia, because ISO
  does not publish those facts. A first-party ledger,
  `tools/club_evidence.json`, now backs 77 of the 115 range boundaries
  (adopted on the issuing institution's own text); the other 38 are
  unconfirmed and rest on the transcription
  ([club-memberships](decisions/club-memberships.md), amendment of
  2026-12-24).
- `introduced`, narrowed: the exception covers only the rows of
  `tools/introduced_evidence.json` that are still `lead_only` or `inference`
  (ADR [introduced-evidence](decisions/introduced-evidence.md)). Of the 205
  dated active codes, 44 are `iso_primary` and outside the exception: 30
  dated by the pre-1997 ISO 3166 newsletter that adds them (Nos. 26 to 37,
  series III and IV, scans from the ISO/TC 46 documents page read on the
  page image), 8 by the ISO 3166-1 newsletter that assigns them (V-2 to
  V-12, Internet Archive captures of iso.org) and 6 by the ISO OBP change
  history. 161 are `inference` (a maintainer-supplied 1974 list; the ISO
  3166:1974 text has not been read). Of the 47 null active codes, 7 have an
  `inference` candidate, 1 (KG) an `iso_primary` row that is not adopted
  because its newsletter was cancelled, and 39 a `lead_only` row (NU and SH,
  whose Wikipedia dates are refused, 34 with no source, 3 not officially
  assigned). Of the 25 withdrawn-only codes, `CS` is `iso_primary`
  (2003-07-23, Newsletter V-8) and 24 are `lead_only` with no candidate
  (FX and PU since v1.14.0).
- `languages` and `borders` come from the CIA World Factbook, because no
  standards body publishes official languages or land borders. The ADR
  [languages-borders-sources](decisions/languages-borders-sources.md)
  widens "first-party" to "a government standards body or a government
  statistical service", under which the Factbook counts. That ADR reads
  `Status: accepted`; this document follows it.
An empty field is honest; a wrong field is not.

## Refresh cadence

| Trigger | Action |
|---------|--------|
| ISO publishes an amendment to ISO 3166-1 | Manual update within 30 days; new patch release |
| ISO publishes an amendment to ISO 3166-3 | Manual update within 30 days; new patch release |
| UN M49 publishes an update | Manual cross-check; update `region` fields if changed |
| ISO 4217 publishes a new version | Snapshot refresh (see D5); patch release if `currency_codes` change |
| Quarterly | Audit sweep: re-verify `last_verified` on curated entries; `tools/check_registry_freshness.py` fails CI and the release gate for any entry older than 365 days |

There is no automatic sync. Every update is a human-reviewed commit
with the source cited in the commit message and the CHANGELOG entry.

## Audit procedure

To audit a single entry:

1. Look up the `alpha_2` code in the current ISO 3166-1 online
   browsing platform (`https://www.iso.org/obp/ui/#search/code/`).
2. Confirm `alpha_3`, `numeric`, and `name` match.
3. Confirm the `independent` flag against ISO's designation.
4. For non-ISO fields, confirm the source listed above.
5. If `last_verified` is older than 12 months, update it to today's
   date and record the audit in the commit message.

To audit the registry as a whole:

1. `python3 tools/validate.py` — must exit 0.
2. `python3 tools/validate.py --only ground-truth` — must confirm all 249
   officially-assigned codes are present.
3. `python3 tools/validate.py --only cross-reference` — must confirm every
   `currency_codes` entry exists in the ISO 4217 snapshot.
4. Diff the entry count against the last release:
   `git diff <last-tag> -- iso3166.json | grep -c '^+.*alpha_2'`.
   Any change must be explained in the CHANGELOG.

## Known gaps in v1.0.0

These are fields that are deliberately empty in the first release.
They are populated in later releases, one field at a time.

| Field | Why it's empty | Target release |
|-------|----------------|----------------|
| `official_name` | Requires reading ISO's full official-name column; ~250 rows | v1.1.0 |
| `currency_codes` | Requires ISO 4217 snapshot (D5) plus a country-to-currency mapping | v1.2.0 |
| `calling_codes` | Requires ITU E.164 ingestion | v1.2.0 |
| `tlds` | Requires IANA ccTLD ingestion; note that some territories share a TLD | v1.2.0 |
| `languages` | Requires ISO 639-3 ingestion; note that multilingual countries need careful handling | v1.3.0 |
| `borders` | Requires a first-party source for adjacency; UN M49 does not provide one | v1.3.0 |

## Known limitations in v1.0.0

- **The `independent` flag is only populated for a small set of countries.**
  The full population is a Phase 1.5 enrichment. Until then, `independent`
  defaults to `false` for entries not in `tools/archive/initial_exceptions.json`.
  This is not a data error; it is an incomplete population, and consumers
  should not rely on the flag being correct until v1.1.0.
- **The withdrawn list is a representative sample, not the full ISO 3166-3
  set.** The mechanism is proven; the population is completed in v1.1.0.
- **User-assigned code ranges (`AA`, `QM–QZ`, `XA–XZ`, `ZZ`) are not
  enumerated.** Only specific user-assigned codes in production use
  (`XK` for Kosovo) are entries. The ranges are documented here, not in
  the JSON.
- **Exceptionally-reserved codes are limited to `UK` and `EU`.** Others
  exist; they are added on discovery.

## Discrepancy log

Any discrepancy between sources is recorded here, with the resolution.

| Date | Discrepancy | Resolution |
|------|-------------|------------|
| 2026-09-22 | UN M49 omits `TW` (Taiwan). ISO 3166-1 assigns it. | `TW` supplied manually via `tools/archive/initial_exceptions.json`, sourced from the ISO 3166-1 official list, with the omission noted in the entry's `note` field. |


## Snapshot policy

`tools/iso4217_snapshot.json` is a committed extract of the ISO 4217
registry: the alpha currency codes, and the classification of each
active code. It exists so that the cross-reference validation layer can
check `currency_codes` references, present and `circulating`, without a
runtime dependency on the sibling repository. The check fails closed:
`circulating` is the only accepted value, and a missing map, a code in
use missing from it, or a value outside the enum of slimissa/iso4217's
`schema.json` at the vendored tag
(`definitions.activeCurrency.properties.classification`) is an error.

As of v1.0.1, `tools/validate.py` treats a missing snapshot as a FAIL
rather than a WARN. The `--allow-missing-snapshot` flag restores the
v1.0.0 WARN behavior for forks and downstream repositories that
legitimately do not ship the snapshot. Recorded in decision D5.

Refresh procedure: `tools/gen_iso4217_snapshot.py --source PATH`,
run manually on every ISO 4217 release. The snapshot's `meta` block
records the source version and date. Synthetic codes (for example
`MXN_OLD`) are filtered out; the snapshot contains only codes
matching `^[A-Z]{3}$`.

The vendoring metadata lives in the sibling
`tools/iso4217_snapshot.meta.json` (qlf-sentinel client contract CC-2):
`source`, `source_version`, `vendored_at`, `vendored_from`, and a `meta`
object with `review_by` and `refresh_cadence` (`quarterly`).
`tools/check_snapshot_freshness.py` reads `review_by` from that file.
After a refresh, set `source_version`, `vendored_at` and `vendored_from`
in the sibling by hand, and set `review_by` to `vendored_at` plus three
calendar months in both the sibling and the snapshot's embedded `meta`
(the generator preserves the embedded value).
`tests/test_snapshot_meta.py` fails until the two files agree and the
date follows the rule in `tools/cadence.py`.
