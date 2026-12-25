# Attribution and sources' terms

**Scope.** The Apache License 2.0 in [`LICENSE`](./LICENSE) covers this repository's code,
documentation and tests, and its own compilation work: the selection and arrangement of the
data, and the evidence ledgers. Values taken from the sources below remain subject to those
sources' terms. ISO's position on the reuse of ISO 3166 codes is given in the ISO section
below, in ISO's words.

This file reports what each source's own terms page says, read on 2026-12-25, with the
page's address. Where a source publishes no terms, or its terms page could not be read, the
section says so; no licence is inferred. It is not legal advice and draws no conclusion
beyond what the terms say.

`datapackage.json` lists one `sources` entry per section below, and each of its resources
points here. Each snapshot's sibling `tools/*.meta.json` names its source's terms page in
`meta.terms_url`. `tests/test_attribution.py` checks that every source named in
`docs/ENRICHMENT.md`, every snapshot meta and every `datapackage.json` source has a section
here.

## This repository (slimissa/iso3166)

- **Feeds:** the compilation as a whole: the schema, the arrangement of the exports, the
  `note` texts, the evidence ledgers (`tools/club_evidence.json`,
  `tools/introduced_evidence.json`, `tools/withdrawal_evidence.json`) and their selection of
  passages.
- **Source:** https://github.com/slimissa/iso3166
- **Terms:** the Apache License 2.0, in [`LICENSE`](./LICENSE), within the scope stated above.
- **Attribution asked for:** as the Apache License 2.0 sets out.

## ISO 3166-1 (ISO 3166 Maintenance Agency, Online Browsing Platform)

- **Feeds:** `alpha_2`, `alpha_3`, `numeric`, `alpha_4`, `name`, `official_name`, `status`,
  `reservation`, `independent` (`tools/independent_snapshot.json`), `withdrawal_date` and
  `replaced_by`; `introduced` where an ISO document dates the code (the ISO 3166 and ISO
  3166-1 newsletters cited by sha256 in `tools/introduced_evidence.json` and
  `tools/withdrawal_evidence.json`).
- **Source:** https://www.iso.org/obp/ui/ (Online Browsing Platform) and
  https://www.iso.org/iso-3166-country-codes.html
- **Terms:** two ISO pages speak to reuse.
  - https://www.iso.org/iso-3166-country-codes.html ("Using ISO Codes"): ISO allows
    free-of-charge use of its country, currency and language codes from ISO 3166, ISO 4217
    and ISO 639. The page offers an optional paid service for updates and ready-to-use
    formats.
  - https://www.iso.org/contact-iso.html, answering "What can I do with the country codes
    collection that I have purchased?": "…selling them to others and further reproduction is
    not permitted."
- **Attribution asked for:** none stated on either page.

## ISO 4217 (via slimissa/iso4217)

- **Feeds:** `currency_codes`, from `tools/iso4217_snapshot.json`, vendored from
  slimissa/iso4217 at the tag named in `tools/iso4217_snapshot.meta.json`.
- **Source:** https://github.com/slimissa/iso4217
- **Terms:** slimissa/iso4217's README (License section) states the Apache License 2.0 and
  "use it anywhere, no attribution required". It states no terms for the ISO or SIX material
  it is built from. ISO's statement on the free-of-charge use of ISO 4217 codes is quoted in
  the ISO 3166-1 section.
- **Attribution asked for:** none ("no attribution required").

## ITU-T E.164 (ITU)

- **Feeds:** `calling_codes`, from `tools/itu_calling_code_snapshot.json` (ITU-T E.164D,
  11/2011).
- **Source:** https://www.itu.int/oth/T02020000E8/en
- **Terms:** the ITU Website Terms of Use,
  https://www.itu.int/en/about/Pages/terms-of-use.aspx.
  - ITU keeps the intellectual property in the site's content unless stated otherwise.
  - Content may be downloaded, copied and used for personal, educational or non-commercial
    purposes, if the source is acknowledged and copyright notices are kept.
  - Modifying, reproducing, distributing, selling or commercial use need prior written
    permission ("without obtaining prior written permission from ITU").
  - ITU publications may carry their own licensing terms. The Terms do not name the E.164
    list.
- **Attribution asked for:** acknowledge the source and keep ITU's copyright notices.

## IANA

- **Feeds:** `tlds`, from `tools/iana_tld_snapshot.json`.
- **Source:** https://data.iana.org/TLD/tlds-alpha-by-domain.txt
- **Terms:** IANA's "Licensing Terms", https://www.iana.org/help/licensing-terms, apply the
  Creative Commons CC0 1.0 dedication to the "Protocol Registries" (the data linked at
  https://www.iana.org/protocols and https://www.ietf.org/assignments/). They say these "may be
  freely used by any party for any purpose". The page does not mention the root zone or the
  TLD list.
- **Attribution asked for:** none stated.

## CIA World Factbook

- **Feeds:** `languages` and `borders` (per-country pages; see `docs/ENRICHMENT.md`).
- **Source:** https://www.cia.gov/the-world-factbook/
- **Terms:** not readable. The Factbook's pages on cia.gov, including
  https://www.cia.gov/the-world-factbook/about/copyright-and-contributors/ and its FAQ, now
  show an article dated 4 February 2026 saying the Factbook "has sunset". They hold no
  copyright or reuse statement. CIA's site policies page did not load. No licence is
  inferred here.
- **Attribution asked for:** none read.

## UNESCO Institute for Statistics (UIS)

- **Feeds:** `languages`, as the second source where the Factbook's list is incomplete (named
  in the entry's `note`).
- **Source:** https://uis.unesco.org/
- **Terms:** the UIS terms page, https://uis.unesco.org/en/terms-and-conditions, holds no
  licence text. It links to UNESCO's Terms of Use, https://www.unesco.org/en/terms-use, which
  say the following (they do not name UIS):
  - Individual materials may be consulted, cited, translated and reproduced occasionally for
    personal use and non-commercial educational and research purposes.
  - Commercial use needs a licence or specific authorisation.
  - Extracting "all or a Substantial Part" of a UNESCO database needs prior written
    authorisation.
  - Materials under an IGO licence may be used under that licence.
- **Attribution asked for:** "proper attribution to UNESCO", in the form
  "UNESCO (year), Title, URL".

## UN M49 (United Nations Statistics Division)

- **Feeds:** `region`, `subregion` and `intermediate_region`, from
  `tools/m49_subregion_snapshot.json` and `tools/m49_intermediate_region_snapshot.json`.
- **Source:** https://unstats.un.org/unsd/methodology/m49/
- **Terms:** the M49 page states no terms for the list. Its footer reads "© 2026 United
  Nations" and links "Terms of Use"; the United Nations Terms of Use page,
  https://www.un.org/en/about-us/terms-of-use, could not be read on 2026-12-25. No licence is
  inferred here.
- **Attribution asked for:** none read.

## ISO 639-3 (SIL International)

- **Feeds:** `languages`, whose codes are validated against `tools/iso639_3_snapshot.json`.
- **Source:** https://iso639-3.sil.org/
- **Terms:** the Terms of Use on https://iso639-3.sil.org/code_tables/download_tables.
  - The code set may be downloaded and built into software, web systems or devices,
    commercial or not, on three conditions:
    - attribution;
    - no change to or extension of the identifiers, except privately in the private-use
      range;
    - no feature that lets users redistribute the code set.
  - The ISO 639-3 website is the only authorised distribution site.
  - Added information is allowed if it is marked as not part of the standard.
  - Questions go to ISO639-3@sil.org.
- **Attribution asked for:** cite "www.iso639-3.sil.org as the source of the codes".

## Wikipedia

- **Feeds:** the four club snapshots (`tools/eu_membership_snapshot.json`,
  `tools/eea_membership_snapshot.json`, `tools/eurozone_membership_snapshot.json`,
  `tools/customs_union_snapshot.json`) and so the `eu_membership`, `eea_membership`,
  `eurozone_membership` and `customs_union` columns and `club_memberships.csv`. Also the
  table read for `tools/introduced_snapshot.json` (it dates no code) and
  `tools/wikipedia_dates.json`.
- **Source:** the article named in each snapshot's `meta.source_permalink`.
- **Terms:** the Wikimedia Foundation Terms of Use,
  https://foundation.wikimedia.org/wiki/Policy:Terms_of_Use. The page could not be read on
  2026-12-25 (the fetch was refused), so this file states nothing about its terms.
- **Attribution asked for:** not read.

## EUR-Lex and the Publications Office of the EU

- **Feeds:** `tools/club_evidence.json`: the Official Journal documents cited and the short
  passages quoted from them.
- **Source:** https://eur-lex.europa.eu/
- **Terms:** the EUR-Lex legal notice,
  https://eur-lex.europa.eu/content/legal-notice/legal-notice.html.
  - Reuse is authorised "for commercial or non-commercial purposes provided the source is
    acknowledged".
  - The reuse policy is "implemented by the Commission Decision of 12 December 2011".
  - "Only European Union documents published in the Official Journal of the European Union
    are deemed authentic."
  - Some documents carry special conditions of use, stated in the Official Journal.
  - The EUR-Lex logo needs the Publications Office's consent.
- **Attribution asked for:** the source acknowledgement the notice gives: "© European Union,"
  followed by the EUR-Lex address and the years.

## EFTA

- **Feeds:** `tools/club_evidence.json` (the EEA Agreement's consolidated text, EEA Council
  decisions and EFTA reports cited there) and the EEA snapshot's provisional-application
  dates.
- **Source:** https://www.efta.int/
- **Terms:** the EFTA Disclaimer, https://www.efta.int/disclaimer: "© EFTA Secretariat, 2014".
  "Reproduction is authorised, provided the source is acknowledged, save where otherwise
  stated." Where prior permission is required, it replaces this general permission and must
  "clearly indicate any restrictions on use".
- **Attribution asked for:** acknowledge the source.
