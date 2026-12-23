# Security policy

## Reporting a vulnerability

Do not open a public issue for a security vulnerability. Use GitHub's
private vulnerability reporting:

    https://github.com/slimissa/iso3166/security/advisories/new

We acknowledge a report within 72 hours and aim to fix it, or to publish a
remediation plan, within 30 days. Fixes land on `main` and ship in the next
tagged release; tags are never moved.

## In scope

The registry is a data file and the tools that make, read and release it.
Four areas:

- **The command-line interface** (`tools/iso3166_cli.py`, and the same
  program installed as `iso3166` from `wrappers/python/iso3166/cli.py`): path
  traversal or command injection through `--registry PATH` or the
  `ISO3166_REGISTRY` environment variable, which names the registry file to
  read. `ISO3166_COLOR` and `NO_COLOR` only switch colour on or off.
- **The wrappers** (Python, JavaScript, Rust, Go): a caller-supplied path
  (the Python `CountryRegistry(path)`, the JavaScript `CountryRegistry`
  constructor, Rust `load_from`, Go `LoadFrom`) or object that makes a
  wrapper read a file it should not, or return data from a different
  registry; a result a caller can mutate to change the registry for later
  callers.
- **The tools that read the network:**
  - `tools/gen_iso4217_snapshot.py --check --at-tag` and `--check
    --at-latest`, and `tools/revendor_iso4217.py`: each shallow-clones a tag
    of the slimissa/iso4217 repository (or the one named by
    `ISO4217_UPSTREAM`)
    into a temporary directory and reads one JSON file from it. `--at-tag`
    then checks the two pins described under "Data integrity"; `--at-latest`
    checks none and writes nothing; `tools/revendor_iso4217.py` writes
    `tools/iso4217_snapshot.json` and `tools/iso4217_snapshot.meta.json` and
    commits nothing.
  - `tools/check_list_one_upstream.py` downloads SIX's List One (or the URL
    named by `LIST_ONE_URL`), reads at most 10 MiB, and parses it with
    Python's `xml.etree.ElementTree` in a temporary directory removed on
    exit. Two properties of that parser protect it, and neither is checked
    by the tool: ElementTree does not load external entities or DTDs (an
    external entity is an "undefined entity" parse error), and expat 2.4.0
    and later refuse entity amplification ("billion laughs").
    `tests/test_security_policy.py` checks both against the Python that
    runs the tests. A Python linked against an expat older than 2.4.0 has
    no amplification limit. Any parse error exits 2; nothing is written.
  - `tools/check_consumers_current.py` fetches the JSON metadata that the
    registries listed in `tools/consumers.json` publish, and prints how far
    behind each one is.

  A downloaded file that gets past a parser's checks and changes a
  committed file, or makes a tool write outside its declared outputs, is in
  scope.
- **The release and scheduled machinery** (`scripts/release.sh`,
  `.github/workflows/validate.yml`, `.github/workflows/scheduled-checks.yml`):
  a path by which a release could tag or publish something other than what
  the gate verified, or by which a workflow could gain write access, read a
  secret or run code from a pull request with the repository's permissions.
  Both workflows run with `contents: read` and use no secret.

## Out of scope

- **The content of the data.** A wrong code, name or date is a data issue,
  not a security issue. Open an ordinary issue or a pull request as
  described in `CONTRIBUTING.md`, under "Data corrections".
- **Package registries.** The wrappers are source-only: nothing is
  published to PyPI, npm, crates.io or a Go proxy, so there is no listing
  to report.
- **Third-party dependencies** (`pyarrow`, `pandas`, `jsonschema`,
  `pyyaml`, `serde`, `serde_json`): report upstream. Tell us if our pins or
  `wrappers/rust/Cargo.lock` leave us affected. `cargo audit`, `pip-audit`,
  `govulncheck` and `npm audit` run on every push in
  `.github/workflows/validate.yml` and daily in
  `.github/workflows/scheduled-checks.yml` (Rule 35 in
  `docs/RELEASE_PATTERN.md`).

## Data integrity

Five mechanisms let a consumer or a reviewer check what they hold. Each
has a limit.

1. **`registry_release.json`** lists the SHA-256 and size of every released
   artifact (the registry, the schema, the exports, the bundled wrapper
   copies) and the version and SHA-256 of the vendored ISO 4217 snapshot.
   Its limit: it detects a change to a released file after the release. It
   cannot detect an error that was in the file when it was released.
2. **[`docs/PROVENANCE.md`](./docs/PROVENANCE.md)** records where each
   field comes from, when it was read and how to audit it. Its limit: it
   names the source; it does not prove that the value was copied from it
   correctly. The checks in `tools/validate.py` and `tools/enrich_field.py
   --check` compare the values with the committed snapshots, not with the
   sources.
3. **The ISO 4217 pins.** `tools/iso4217_snapshot.meta.json` records
   `source_commit`, the commit the vendored tag of slimissa/iso4217 peels
   to, `source_sha256`, the SHA-256 of the file read at that tag, and
   `snapshot_sha256`, the SHA-256 of the committed snapshot, which
   `tools/gen_registry_release.py` checks offline on every run. The
   release gate fetches the tag again (`tools/gen_iso4217_snapshot.py
   --check --at-tag`) and fails if the tag has moved, the hash differs or
   the rebuilt snapshot differs from the committed one. Its limits: it needs
   the network, and it proves that the snapshot matches what upstream
   published at that tag, not that upstream is right.
4. **The `introduced` evidence ledger.** Every `iso_primary` row of
   `tools/introduced_evidence.json` records the SHA-256 of the ISO document
   it was read from, with the document's title, URL and page.
   `tools/check_introduced_evidence.py` checks that each hash is present and
   well formed. Its limit: ISO documents are not committed, so no tool in
   this repository recomputes a hash. A hash lets someone who holds a copy
   of the document confirm it is the one that was read; it does not show
   that the date was read from it correctly.
5. **Release attestations.** When a release is published,
   `.github/workflows/attest-release.yml` attests the tag's data files
   (`iso3166.json`, every export, the four wrapper copies and
   `registry_release.json`) with GitHub artifact attestations, signed
   through Sigstore with the workflow's own identity; `scripts/release.sh` verifies
   two of them before it writes the release's report. `gh attestation verify
   <file> --repo slimissa/iso3166 --signer-workflow
   slimissa/iso3166/.github/workflows/attest-release.yml` proves that these
   bytes are the files at that tag, attested by that workflow (`--repo`
   alone would accept an attestation from any workflow of the repository). Its limits: it is not a
   reproducible build (the files are committed and attested as they are, not
   rebuilt from their sources), and it says nothing about the correctness of
   the data. A file attested with an error in it verifies.

The control for what these mechanisms cannot see is review: the diff of a
release and the receipts in `docs/README-AUDIT-NOTES.md`.
