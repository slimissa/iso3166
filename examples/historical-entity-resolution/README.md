# Historical entity resolution

A trade database that spans 1990 to 2024 holds country codes that no longer
exist: `SU`, `DD`, `YU`, `ZR`, `AN`. A validator that checks each code against
today's list rejects every one of them, including the trades that were correct
the day they were booked. This example runs three validators over the same
10,000 trades and shows what each one gets wrong.

**Data.** The trades are synthetic: `generate_fake_trades.py` writes 10,000
rows from seed 3166, dated 1990-01-01 to 2024-12-31, with weighted country
codes. About 2 percent are deliberately wrong: a withdrawn code used after its
withdrawal date, as a legacy system might still emit it. The generator labels
each row `valid` or `stale_code` from raw dates, never from `is_active_on`, so
the answers can be checked against something the query did not produce. The
registry is the repository's real `iso3166.json`.

## The failures

1. **Naive: is the code in today's list?** It rejects 660 trades. 475 of them
   are genuine, correct trades in withdrawn codes, and 185 are bugs, and the
   validator gives the same answer for both. A report built on it silently
   loses the Soviet and Yugoslav years.
2. **Silent-fail: `if reg.is_active_on(code, date):`.** The query is
   tri-state. `true` and `false` are answers; `null` means the registry's
   source is silent about when the code began. `None` is falsy, so the `if`
   drops all 688 of those trades (47 distinct codes, among them `UA`, `GP` and
   `TK`), every one of them valid. That is 6.9 percent of the data, gone with
   no error.

## The solutions

3. **Temporal: `is_active_on(code, trade_date)`, read with `is True`,
   `is False` and `is None`.** It accepts the genuine legacy trades, catches
   all 185 stale codes, and has no false accepts or false rejects against the
   generator's labels. The `null` rows are not rejected and not accepted: they
   are a third list, to be reviewed or resolved by another source.

For the legacy codes that are accepted, `successors(code)` rolls them up to
today's countries where the tree has exactly one active heir (`DD` to `DE`,
`ZR` to `CD`, `TP` to `TL`, `YD` to `YE`), reports the candidates where it has
several (`YU` to `ME` or `RS`, `AN` to `BQ`, `CW` or `SX`), and says
"unresolved" where it has none (`SU`, `NT`). A rollup that picked one of
several heirs would be a guess; this one does not.

## Output

```text
Historical entity resolution: 10,000 synthetic trades, 1990-01-01 to 2024-12-31
seed 3166; generator truth: 9,815 valid, 185 stale_code; notional $5,001,487,000

== Scenario 1: naive (is the code in today's list?) ==
accepted : 9,340 (93.4%)
rejected : 660 (6.6%), notional $333,859,000
  genuine trades rejected (truth=valid): 475, notional $240,902,000
  bugs rejected (truth=stale_code)     : 185
  rejected codes: SU 234, YU 110, DD 84, ZR 73, AN 71, YD 37, NT 27, TP 24
verdict  : every genuine SU, DD, YU, ZR ... trade is rejected, and it is
           rejected for the same reason as the bugs. Nothing tells them apart.

== Scenario 2: temporal (is_active_on at the trade date) ==
true     : 9,127 (91.3%)   the code existed that day
false    : 185 (1.9%)   the code did not exist that day
null     : 688 (6.9%)   the registry does not know
check against truth: stale_code caught 185 of 185; false accepts 0; false rejects 0
  null: 47 distinct codes, introduced date not recorded; top: UA 115, GP 22, TK 22, KG 21, UK 19, CC 18, BV 18, XK 16

Withdrawn codes in valid trades, rolled up to today's countries:
  AN    48 trades    $22,356,000  -> ambiguous  BQ, CW, SX
  DD    53 trades    $25,927,000  -> resolved   DE
  NT    20 trades     $9,693,000  -> unresolved -
  SU   169 trades    $88,794,000  -> unresolved -
  TP    17 trades     $7,232,000  -> resolved   TL
  YD    30 trades    $16,413,000  -> resolved   YE
  YU    83 trades    $43,760,000  -> ambiguous  ME, RS
  ZR    55 trades    $26,727,000  -> resolved   CD
  ambiguous 131, resolved 155, unresolved 189
verdict  : genuine legacy trades are kept and the bugs are caught. Where the
           tree has one heir the trade rolls up; with several or none it does
           not, and the output says so instead of guessing.

== Scenario 3: silent-fail (the answer read with `if`) ==
`if is_active_on(...)` accepts 9,127 (91.3%)
scenario 2 accepts true + null  9,815 (98.2%)
silently dropped by `if`: 688 trades, notional $355,559,000, all truth=valid: True
  dropped codes: UA 115, GP 22, TK 22, KG 21, UK 19, CC 18, BV 18, XK 16
verdict  : None is falsy. The query says "the source is silent" and `if`
           reads that as "no". Test `is True`, `is False`, `is None`.

A malformed date is not silent any more (v1.12.5):
  is_active_on('DE', '1990-13-45') raises ValueError: malformed date: '1990-13-45' (want YYYY-MM-DD)
  is_active_on('DE', datetime.date(1990, 1, 1)) -> True
  is_active_on('XX', '1990-01-01') -> False   (unknown code: known not to exist)
  is_active_on('UA', '1990-01-01') -> None   (introduced date not recorded)

== Honest limits, as the registry answers them ==
  successors('SU') = []   (no heir recorded in the tree)
  successors('YU') = ['CS', 'ME', 'RS']   (two active heirs)
  is_active_on('CS', '1991-06-01') = False   (CS holds one entry, Serbia and Montenegro, assigned 2003-07-23; Czechoslovakia's older CS is not split out)
```

## Honest limits

- **The trades are made up.** The 2 percent of bad rows, the weights and the
  dates are the generator's choices. The example shows the mechanism catches a
  known mistake; it says nothing about how often real systems make it.
- **The answer to "which rows are unknown" depends on the registry.** 47 active
  codes have no recorded `introduced` date, far more than the 10 that carry a
  documented quarantine reason. `null` is the registry saying it will not guess.
  If a later release fills in dates, the numbers and `expected_output.txt`
  change, and the diff shows exactly which rows moved.
- **`SU` has no heir.** The tree records none, so 169 genuine `SU` trades stay
  unresolved. Splitting them among the successor states needs a source
  the registry does not hold.
- **Reused codes are one entry.** `CS` was Czechoslovakia and later Serbia and
  Montenegro; the registry holds the later entry, which ISO 3166-1 Newsletter
  V-8 assigned on 2003-07-23, so `is_active_on("CS", "1991-06-01")` answers
  `false`. A 1991 trade coded `CS` meant Czechoslovakia, whose entry
  (ISO 3166-3 `CSHH`) the registry does not hold.
- **Dates only.** The query answers whether a code existed on a day, not
  whether a country's borders, name or currency were what the trade assumed.

## Run it

```bash
python3 examples/historical-entity-resolution/analyze.py
python3 examples/historical-entity-resolution/generate_fake_trades.py --out trades.csv
```

`analyze.py` does not need the CSV; it calls the generator directly.
