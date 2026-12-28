# Joins: what the other registries read from this one

Status: normative for this registry's fields. The other registries' own
`docs/JOINS.md` files describe their side of each join; where they disagree
with this file about an ISO 3166 field, this file is the one to fix.

ISO 3166 is the root of the join graph: other registries key on `alpha_2`.
ISO 10383's JOINS.md says a join is documented where the target of the join
lives, because a consumer "cannot see the shape from its own side". This is
that document for ISO 3166. The consumer list is `tools/consumers.json`; the
rules every registry follows are in
[`CROSS_REGISTRY_CONTRACT.md`](./CROSS_REGISTRY_CONTRACT.md).

Facts below were read from the consumers' public repositories on 2026-11-04
and re-read from their code at `main` on 2026-11-24 (ISO 4217 `028863f`,
ISO 10383 `db454bc`, Exchange Calendar `a18ab08`) and on 2026-12-26 (ISO 4217
`36d0588`, ISO 10383 `d3e39f9`, Exchange Calendar `02e6120`); no field read
changed.
A row that says "none recorded" means no reader was found there on that day,
not that none exists.

## The fields consumers read

| Field | Read by | How: join key and comparison rule |
|-------|---------|-----------------------------------|
| `alpha_2` | ISO 4217, ISO 10383, Exchange Calendar | **Join key.** The consumer's country code must equal an `alpha_2` of an **active** entry, compared as an exact uppercase string. ISO 4217 checks `countries[].code` against the active list; ISO 10383 checks every MIC's `country_code` (`ZZ` allowed there); Exchange Calendar checks every exchange's `country_code`. Asset Identifiers declares `instruments[].country` with the pattern `^[A-Z]{2}$` and does not vendor this registry yet. |
| `name` | Exchange Calendar | Its `country` value must equal `name` **byte for byte**: no case folding, no Unicode normalization, no trimming. |
| `region` | ISO 4217 | Read from the vendored snapshot to group currencies by region. The string is used as it is; this registry owns the value. |
| `subregion` | ISO 4217 | As `region`. In v1.12.4 the allowed values are the 17 M49 subregions in `tools/m49_subregion_snapshot.json`. |
| `currency_codes` | ISO 4217 | ISO 4217's `check_country_codes.py --membership` compares each country's list with ISO 4217's own country-to-currency entries, against a reviewed allow-list. A `null` list means "no currency recorded" and is treated as empty. The reverse edge: every code here must be an active code of `tools/iso4217_snapshot.json` whose classification there is `circulating` (validator layer 4). |
| `independent` | none recorded | Part of the surface a consumer may read. Nothing in the consumers' code reads it on 2026-11-24 or 2026-12-26. |

## Rules for every join

1. **Join on active only.** `SK` and `AI` appear in both `countries.active`
   and `countries.withdrawn` (a withdrawn code was reissued). A consumer must
   resolve a code against the **active** list. A code found only in the
   withdrawn list does not resolve.
2. **`ZZ` is not a country.** It is allowed in ISO 10383's `country_code` for
   MICs with no single country. It is not an `alpha_2` here and no other
   registry may use it as one.
3. **Names compare byte for byte.** A consumer that stores a `name` stores
   the string it vendored and compares it exactly.
4. **Vendor a tag, record it.** A consumer vendors the `iso3166.json` of a
   tagged release (`vX.Y.Z`), byte for byte, and records the tag and the
   file's SHA-256 next to it (contract rule 2). Whether a copy is current is
   answered by `tools/check_consumers_current.py` (advisory, network).
5. **A country can lack a field.** `currency_codes` can be `null` or empty
   (`AQ`, `EU`, `UK`, `XK`) and `subregion` can be `null` (`AQ`, `EU`, `TW`,
   `UK`, `XK`). A consumer must not treat that as an error.

### Boundary convention: end dates are inclusive

Every end date in this registry is the **last day in force**, and every
range is closed on both sides:

- a club range `{from, to}` (and `from`, `to` in `club_memberships.csv`)
  holds on `to`: `from <= D <= to`, a null `to` being open-ended. `GB` is an
  EU member on 2020-01-31 and not on 2020-02-01;
- a withdrawn entry's `withdrawal_date` is inside its lifetime: the entry is
  in force on that day and not after. `DD` is active on 1990-10-30 and not
  on 1990-10-31.

The code that implements it:

| Rule | Python | JavaScript |
|------|--------|------------|
| club `to` inclusive | `wrappers/python/iso3166/clubs.py:95` | `wrappers/javascript/clubs.js:57` |
| `withdrawal_date` inclusive in `currency_at` | `wrappers/python/iso3166/derived.py:483` | `wrappers/javascript/derived.js:329` |
| `withdrawal_date` inclusive in `is_active_on` | `wrappers/python/iso3166/derived.py:558` | |

`tests/test_joins_boundary.py` checks that each cited line holds the
comparison and that the two examples above hold.

**Joining with an exclusive end.** ISO 10383 publishes `expiration_date` as
an exclusive end: a MIC is valid on D when `creation_date <= D <
expiration_date` (its ADR 0017, `docs/decisions/0017-dates-and-point-in-time.md`
line 98, at `d3e39f9`). Convert before comparing; never compare an
inclusive end with an exclusive one directly:

With `club_memberships.csv` loaded as a table whose `from` and `to` are
dates (an empty `to` as `NULL`) and ISO 10383's MICs as `mics`:

```sql
-- this registry's inclusive end as an exclusive one: to + 1 day
SELECT m.mic, c.alpha_2
FROM   mics m
JOIN   club_memberships c
  ON   c.alpha_2 = m.country_code
 AND   m.creation_date < COALESCE(c."to" + INTERVAL '1 day', DATE '9999-12-31')
 AND   c."from" < COALESCE(m.expiration_date, DATE '9999-12-31');
```

That is the overlap test of two half-open ranges `[from, to + 1 day)` and
`[creation_date, expiration_date)`. For a single date D, test
`from <= D AND (to IS NULL OR D <= to)` here and
`creation_date <= D AND (expiration_date IS NULL OR D < expiration_date)`
there.

## Consumer impact

From v1.12.4 on, each release's CHANGELOG section carries one line,
`Consumer impact:`, that names which of the consumed fields above changed
in the release (`alpha_2`, `name`, `region`, `subregion`, `currency_codes`,
`independent`, and the set of active codes), or says `none`. A consumer
decides from that line whether to re-vendor.

## Not consumers of a field

- **Corporate Actions**: no country field in its public `schema.json`,
  `actions.json` or README on 2026-11-04, nor on 2026-11-24 (`e66509b`;
  on 2026-12-26 at `97c29ee`, no file other than Markdown contains `iso3166`
  or `alpha_2`;
  `tools/check_sibling_versions.py` says ISO 3166 is not referenced by its
  data). The edge is planned.
- **Asset Identifiers**: has `instruments[].country` in its schema (a
  pattern check only); it does not vendor this registry yet. On 2026-11-24
  and again on 2026-12-26 (`0a9e5b1`, unchanged) its `tools/validate.py`
  hard-codes `ISO3166_COUNTRIES` (250 codes, line 69) for the ISIN prefix check: it holds `AN`, which is
  not an active code here, and lacks `EU`, `UK` and `XK`. A hard-coded copy
  reads no field of `iso3166.json`, so it is not listed in
  `tools/consumers.json`.
- **QLF Sentinel**: on 2026-12-26 (`2e7e547`) it names this registry as
  a client it observes (`sentinel.toml` `[clients.iso3166]`, release
  subjects); it keeps no copy of `iso3166.json` and reads none of its fields.
- **LAS_Shell**, **Tempus**: no country field found, or no public repository
  reachable, on 2026-11-04.

## Open disagreements

Recorded in [`decisions/cross-registry-edges.md`](./decisions/cross-registry-edges.md):
six countries where this registry's `currency_codes` and ISO 4217's
country-to-currency entries differ, one of them (`GS`) an open request to this
registry.
