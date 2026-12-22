# Reconnaissance: `introduced`, code by code

This page says, for every `introduced` value, what stands behind it, and what
would replace an inference or a lead with an ISO document. The per-code record
is the ledger [`tools/introduced_evidence.json`](../tools/introduced_evidence.json);
the rules are in [`decisions/introduced-evidence.md`](./decisions/introduced-evidence.md).
This page groups the ledger's rows and adds what the ISO documents showed.

Status as of v1.15.2 (recheck 2027-03-01), with the Maintenance Agency's answer
of 2026-12-15 under `[Unreleased]` in `CHANGELOG.md`. Sources
read: the files of the "ISO 3166 Newsletters" list on the documents page of
ISO/TC 46 (<https://www.iso.org/committee/48750.html>), downloaded by the maintainer on
2026-11-30 and checked against their `SHA256SUMS` (151 files): the ISO
Bulletin of April 1980 (English and French), the Country Code Newsletters of
1983 (Nos. 5 and 10) and Nos. 25 to 49 (1984-1988), ISO 3166/MA 201 (August
1987), series III-1 to III-60 (1989-1994) and IV-1, IV-2 (1996-1997), the
ISO 3166/MA User Memo of 1993-03-19 and its undated update, and series V and
VI, as scans (every file before 1997, read on the page image; OCR only to
find the page) or text PDFs. Earlier: ISO 3166-1 newsletters V-1 to V-12
(1998-2006) and VI-2, VI-10, VI-11, VI-13 (2008-2012) and ISO 3166-3
newsletters I-1 to I-5, as Internet Archive captures of iso.org fetched with
`id_` (original bytes); 249 ISO Online Browsing Platform (OBP) code pages
(2026-10-20/21) and 31 ISO 3166-3 and reserved-code pages (2026-11-25), saved
by the maintainer; the Wikipedia permalink `oldid=1258392980`
(`tools/wikipedia_dates.json`) and the 1974 list in
`tools/build_introduced_snapshot.py`. The ISO 3166-2 newsletters in the same
download were not read: they are out of scope.

ISO answered the maintainer's request on 2026-11-30, twice. Customer Care has
no record of newsletters of series I to IV as files. The ISO 3166
Maintenance Agency's documents page holds series III and IV (and the earlier
sheets listed above). Old editions of ISO 3166 are obtained through the
national member body, for Tunisia INNORPI, which also handles permission to
cite them.

The Maintenance Agency answered on 2026-12-01: its internal archives,
historical newsletters included, are not available for consultation or
distribution, so Newsletters No. 1 to 24 (1974-1984) will not arrive as
documents. The Online Browsing Platform's change history does not reach
before about 1997. The Agency offered to consult its records and give, per
code, the relevant newsletter or edition where it can verify it; asked, it
declined on 2026-12-15 (below).

What was asked, and what still waits:

- **The Maintenance Agency**, asked on 2026-12-15 (narrowed list): AI
  (Anguilla, said to be No. 3 of 1982) and TF (said to be No. 8 of 1983),
  the newsletters of DJ, BJ, VU and ZW and of the deletions of AI (Afars and
  Issas), DY, NH and RH, KG (III-32 was cancelled), which sheet is III-39,
  the YD date of III-7, the SU month of III-37, and the full dates of the
  deletions of SK, VD, PZ, FQ, GE, CT and NQ. **Answered the same day
  (2026-12-15, ISO 3166 Maintenance Agency Secretariat): it cannot confirm
  any of these without checking the original historical records.** Its
  procedural explanation, which the registry may cite by date and role: the
  Online Browsing Platform is the authoritative source for the maintained
  code data, current and former, but does not necessarily give the original
  newsletter number and issue date of a historical change, so a code's change
  or validity date there is not to be taken as the publication date of the
  newsletter that recorded it; where an original sheet is missing, cancelled
  or ambiguous, its number or date is not to be inferred from a later
  edition or from the OBP; the original newsletter or edition remains the
  primary citation. Nothing above is presented as confirmed by ISO: "said
  to be" marks a lead (`lead_only`). The registry followed the explanation
  in v1.15.3: the six codes it had dated from the OBP change history now cite
  Newsletters VI-1, VI-8 and VI-10 (same dates), and an OBP date or an
  e-mail never adopts a date (amendments of 2026-12-22 to
  [introduced-evidence](decisions/introduced-evidence.md) and
  [withdrawal-date](decisions/withdrawal-date.md)).
- **INNORPI**, asked on 2026-11-30: the 1974, 1981 and 1988 editions, and the
  conditions to cite them by reference, number and date. No answer as of
  2026-12-22.

## Where each value stands

| Group | Codes | Value | Ledger class / verdict |
|-------|------:|-------|------------------------|
| Dated by a pre-1997 ISO 3166 newsletter that adds the code | 30 | the issue date | `iso_primary` / `adopted` |
| Dated by an ISO 3166-1 newsletter of series V that assigns the code | 8 | the issue date | `iso_primary` / `adopted` |
| Dated by an OBP assignment entry | 6 | the entry's date | `iso_primary` / `adopted` |
| Dated by the 1974 list | 161 | `1974-09-15` | `inference` / `unconfirmed` |
| Quarantined, candidate from the 1974 list | 7 | `null` | `inference` / `unconfirmed` |
| Quarantined, the assigning newsletter cancelled (KG) | 1 | `null` | `iso_primary` / `unconfirmed` |
| Quarantined, candidate from Wikipedia (NU, SH) | 2 | `null` | `lead_only` / `unconfirmed` |
| Source silent | 34 | `null` | `lead_only`, no candidate |
| Not officially assigned (EU, UK, XK) | 3 | `null` | `lead_only`, no candidate |
| Withdrawn, dated by a newsletter (CS) | 1 | `2003-07-23` | `iso_primary` / `adopted` |
| Withdrawn only, undated | 24 | `null` | `lead_only`, no candidate (FX and PU joined in v1.14.0) |
| | **277** | | |

v1.14.2 dates 30 codes that were null: 18 quarantined and 12 source-silent.
None had a date before, so no dated value changed. Before that, two values
changed: withdrawn `CS`, from `null` to 2003-07-23, and `NU`, from
`2002-05-20` to `null` (quarantined, below). The 14 series V and OBP dates
confirm the values the tree already held.

## The newsletters (series V and VI)

Each newsletter has an issue date and a change table. Only a newsletter whose
alpha-2 cell has the code as its new entry assigns it; a change of name,
alpha-3 or numeric code, a spelling fix or a subdivision change does not. The
tree already dates every code a newsletter assigns by the newsletter's issue
date (PS, TL, AX, GG, IM, JE, ME, RS and SS all equal their newsletter's
date), and VI-2 says "The changes take effect on the date of publication of
this Newsletter". No newsletter read states another effective date.

| Newsletter | Assigns | Code | Date |
|------------|---------|------|------|
| V-2 | Occupied Palestinian Territory | PS | 1999-10-01 |
| V-5 | East Timor's new code (TP → TL) | TL | 2002-05-20 |
| V-8 | Serbia and Montenegro (YU → CS) | CS (withdrawn) | 2003-07-23 |
| V-9 | Åland Islands | AX | 2004-02-13 |
| V-11 | Jersey, Guernsey, Isle of Man | JE, GG, IM | 2006-03-29 |
| V-12 | Serbia, Montenegro | RS, ME | 2006-09-26 |
| VI-10 | South Sudan ("Assign code elements") | SS | 2011-08-09 |

The French versions of V-1 to V-9 agree with the English ones on number, date
and alpha-2. No French version of V-10 to V-12 was captured. BL, MF (VI-1),
BQ, CW and SX (VI-8) are dated from the OBP; their newsletters are not among
the captures.

## The pre-1997 newsletters (2026-11-30)

Each sheet has a printed number, a printed date and a change table whose
alpha-2 row shows the present and the new entry. A code is dated only where
the alpha-2 cell's new entry is the code (D5: a change of name, alpha-3 or
numeric, a deletion or a re-publication dates nothing; a changed alpha-2
assigns the new code), and only after the code, the action and the date were
read on the page image. `introduced` is the publication date (see the
decision's "Publication date, not decision date"): the 1986 sheets print
"Date 1986-05-05" and "issued 1986-07-14", and the issue date is adopted; the
1986-05-05 is recorded as `decided`. The User Memo of 1993-03-19 says the
Maintenance Agency released ten post-Soviet codes at its meeting of
1992-03-24; that is recorded as `decided` on the memo, and the newsletters'
dates are adopted.

| Newsletter | Date | Adds | Code |
|------------|------|------|------|
| No. 26 | 1984-11-30 | Upper Volta becomes Burkina Faso (HV -> BF) | BF |
| No. 28 | issued 1986-07-14 | Aruba (previously under AN) | AW |
| No. 32 | issued 1986-07-14 | Northern Mariana Islands | MP |
| No. 33 (and Rev., Rev. 2, re-publications) | issued 1986-07-14 | Micronesia | FM |
| No. 34 (and Rev., Rev. 2, re-publications) | issued 1986-07-14 | Marshall Islands | MH |
| No. 35 | issued 1986-07-14 | Palau | PW |
| No. 37 | issued 1986-07-14 | United States Minor Outlying Islands | UM |
| III-1 | 1989-12-15 | Myanmar (page 3; Burma deleted on page 1) | MM |
| III-16 | 1992-06-15 | Estonia (the file is named 1991-02-10) | EE |
| III-17, III-18 | 1992-06-15 | Latvia, Lithuania | LV, LT |
| III-26 | 1992-06-15 | Croatia | HR |
| III-27, III-29 to III-31, III-33, III-34, III-36 | 1992-06-15 | Armenia, Russian Federation, Turkmenistan, Kazakhstan, Tajikistan, Uzbekistan, Moldova | AM, RU, TM, KZ, TJ, UZ, MD |
| III-35 REV ("Engl. vers. corrected 1992-11") | 1992-06-15 | Azerbaijan | AZ |
| III-28 | 1992-08-28 | Georgia | GE |
| III-38 or III-39 | 1992-09-30 | Bosnia and Herzegovina; the last digit of the number is corrected by hand on both sides | BA |
| III-38 | 1993-06-15 | Slovenia | SI |
| III-49, III-50 | 1993-06-15 | Slovakia, Czech Republic (III-51 deletes Czechoslovakia) | SK, CZ |
| III-48 | 1993-07-12 | Mayotte | YT |
| III-56, III-57 | 1993-07-16 | Eritrea; Macedonia, the former Yugoslav Republic of | ER, MK |
| III-54 | 1993-07-23 | South Georgia and the South Sandwich Islands | GS |
| IV-2 | 1997-07-14 | Zaire becomes the Democratic Republic of the Congo (ZR -> CD) | CD |

Not adopted: KG. Newsletter III-32 (1992-06-15) adds it, but III-32 Rev.
(1993-07-25) "Cancels and replaces Newsletter III-32" and shows KG as the
present entry, changing only its official name, so no newsletter in force
assigns it. BY and UA are only renamed (III-19, III-23: alpha-2
"(unchanged)"), and the 1993 memo marks both "already in ISO 3166-1988".
KN is renamed and renumbered (No. 5 of 1983, No. 43 of 1987), never added.
No sheet in the archive adds AI, TF or the other source-silent codes; MA 201
(August 1987) names No. 3 of 1982 for AI and No. 8 of 1983 for TF, neither of
which is in the archive.

Files whose printed date or number differs from their name: III-16 (named
1991-02-10, printed 1992-06-15); No. 42 (named 1986-05-05, printed
1986-05-15); the "III-38" of 1992-09-30, whose number may read III-39. III-37,
which deletes SU, has its month digit overwritten (08 or 03).

## What the OBP harvest proves, and what it cannot

Every harvested page has a "Change history of country code" table whose
oldest entry is 2007-09-21 or later. It dates only codes assigned since 2007.
Six entries assign a code: BL and MF ("Add new entry", 2007-09-21), BQ, CW and
SX ("Add new entry", 2010-12-15) and SS ("Assign code elements",
2011-08-09). "Addition of code to align ISO 3166-1 and ISO 3166-2"
(2011-12-13) is housekeeping and dates nothing.

## The 161 dates of the 1974 list

They are `1974-09-15` because a maintainer-supplied list says the code was in
the first edition. That is an inference until the ISO 3166:1974 text is read.
It is not confirmed by elimination: a code in no newsletter read may have
entered through the editions of 1981, 1988, 1993 or 1997. The ISO 3166-3
pages corroborate one thing without dating it: TP (East Timor) was in ISO
3166 "From 1974", under the name Portuguese Timor (Part 3 Newsletter I-1).

### The April 1980 ISO Bulletin

The ISO Bulletin of April 1980 (printed page 5; English and French editions,
from the ISO 3166 Newsletters page of ISO/TC 46, sha256 in the KI ledger row)
reports the changes the Maintenance Agency approved in November 1979: GE
(Gilbert Islands) becomes KI (Kiribati), PZ (Panama Canal Zone) is deleted,
and twelve entities change name (eleven in the French list, which adds
Bermuda and leaves out the two whose French names do not change). It does not
reproduce the ISO 3166:1974 list and does not state that edition's
publication date; it refers to "the lists on pages 3-22 of ISO 3166-1974,
Amendment 1 published 1977-08-01 and Amendment 2 published 1978-07-15", and
says the changes become official only when ISO Council adopts the second
edition. So it settles neither the 161 dates nor their membership in the
1974 edition: an entity it renames may have entered through either
amendment. Two things follow. The 1974 list rows keep `inference`; and KI,
which the 1974 list holds, is a 1979 replacement of GE, which the KI row
now cites. No value changes.

## NU: a date the newsletters contradict

NU's value, 2002-05-20, comes from the Wikipedia table. Newsletter V-4 of that
date lists NIUE among name changes: the present entry "NIUE" is unchanged and
the official name "Republic of Niue" is added, and the newsletter says "None
of the code elements for the country names is changed". So NU was already in
ISO 3166-1 on 2002-05-20, and the date is a name change. No ISO document read
gives NU's assignment date, so the value stays, and the ledger row records the
contradiction. The maintainer quarantined NU for the same reason as SH:
the value is now `null` [confirmed], and the refused candidate stays in the
ledger row.

## The quarantined codes

The builder quarantines 28 codes (`QUARANTINE` in
`tools/build_introduced_snapshot.py`): it refuses their 1974-list or Wikipedia
candidate. An adopted `iso_primary` row overrides the quarantine, and since
v1.14.2 a pre-1997 newsletter does so for 18 of them (table above). Ten stay
null (`meta.null_reasons` in `tools/introduced_snapshot.json`); a predecessor
bound in a ledger row (`bound.not_before`) narrows a date and never sets it.

| Code | Candidate (refused) | What the ISO documents show |
|------|---------------------|-----------------------------|
| BJ | `1974-09-15` (1974 list) | DYBJ: "Name changed to Benin (BJ, BEN, 204)"; no date |
| DJ | `1974-09-15` | AIDJ: "Name changed ... to Djibouti (DJ, DJI, 262)"; no date |
| KI | `1974-09-15` | ISO Bulletin April 1980, p. 5: GE becomes KI, approved by the Maintenance Agency in November 1979 and official with the second edition; CTKI, GEHH. No day |
| VU | `1974-09-15` | NHVU: "Name changed from New Hebrides to Vanuatu"; no date |
| ZW | `1974-09-15` | RHZW: "Name changed from Southern Rhodesia ... to Zimbabwe"; no date |
| BY | `1974-09-15` | III-19 (1992-06-15) renames it (alpha-2 unchanged); SUHH and the 1993 memo: in ISO 3166 before the USSR was split ("already in ISO 3166-1988"). The quarantine reason is contradicted; no date |
| UA | `1974-09-15` | III-23 (1992-04-19) renames it (alpha-2 unchanged); the same SUHH and memo evidence as BY; no date |
| KG | `1974-09-15` | III-32 (1992-06-15) adds it, but III-32 Rev. (1993-07-25) cancels and replaces it; `iso_primary` / `unconfirmed`; bound not before 1992 |
| SH | `2010-02-22` (Wikipedia) | the OBP's oldest SH entry, 2010-02-22: "Change of name; Addition of islands" |
| NU | `2002-05-20` (Wikipedia) | Newsletter V-4 of that date: NIUE among name changes; "None of the code elements ... is changed" |

## The 34 source-silent codes

No document read dates: `AI`, `AQ`, `AS`, `BV`, `CC`, `CK`, `CX`, `EH`, `FK`, `FO`, `GF`, `GI`, `GP`, `GU`, `HM`, `IO`, `KN`, `KY`, `MQ`, `MS`, `NC`, `NF`, `PF`, `PM`, `PN`, `PR`, `RE`, `SJ`, `TC`, `TF`, `TK`, `VG`, `VI`, `WF`.
None is in the maintainer's 1974 list. The pre-1997 sheets rename some of them
(KN, VG, VI, PN) without adding them, which dates nothing (D5); that they
existed before such a sheet is an inference, recorded nowhere as a date. AI and TF were added by newsletters No. 3
(1982) and No. 8 (1983) according to MA 201, which gives the number and year
only.

## What would replace the rest

1. **The text of ISO 3166:1974** (and of the 1981 edition and its
   Amendments 1 and 2 of 1977-08-01 and 1978-07-15), through INNORPI. It would
   confirm or refute the 161 dates of the 1974 list, and date the source-silent
   territories that were in it.
2. **Newsletters No. 1 to 24 (1974-1984)** for AI, TF, BJ, DJ, VU, ZW and the
   deletions of the late 1970s, and **III-39** if the 1992-09-30 sheet is not
   it. The Maintenance Agency neither distributes them (2026-12-01) nor
   confirms their numbers or dates without them (2026-12-15); no route is
   known today.

Until then a labelled value is kept, and a null with a reason is the honest
answer. `is_active_on(code, date)` returns `null` (unknown), not `false`, for
an active code with a null `introduced`.
