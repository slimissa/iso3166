"""club_memberships.csv: the club snapshots in long format, with the ledger's verdicts.

- one row per range of the four snapshots, and each row's dates are the
  snapshot's;
- each verdict is the ledger's record for that boundary; to_verdict is empty
  exactly when to is;
- (alpha_2, club, from) is unique and never empty: the primary key the
  datapackage.json resource declares;
- the format: header, comma, "\\n", UTF-8, sorted by club (ledger order),
  alpha_2, from;
- --check passes on the tree; a changed ledger verdict makes it exit 1; a
  missing ledger makes it exit 2;
- the datapackage.json resource and its Table Schema.
"""
import csv
import io
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GEN = ROOT / "tools" / "gen_club_memberships.py"
CSV = ROOT / "club_memberships.csv"
TEXT = CSV.read_bytes().decode("utf-8")
ROWS = list(csv.DictReader(io.StringIO(TEXT, newline="")))
CLUBS = {"eu": "eu_membership_snapshot.json", "eea": "eea_membership_snapshot.json",
         "eurozone": "eurozone_membership_snapshot.json",
         "customs_union": "customs_union_snapshot.json"}
LEDGER = json.loads((ROOT / "tools" / "club_evidence.json").read_text(encoding="utf-8"))["records"]
VERDICT = {(r["club"], r["alpha_2"], r["boundary"], r["value"]): r["verdict"] for r in LEDGER}


def _snapshot(club):
    return json.loads((ROOT / "tools" / CLUBS[club]).read_text(encoding="utf-8"))["data"]


def run(*args, root=None):
    cmd = [sys.executable, str(GEN), *args]
    if root is not None:
        cmd += ["--root", str(root)]
    return subprocess.run(cmd, capture_output=True, text=True)


def _scratch(tmp_path: Path) -> Path:
    root = tmp_path / "tree"
    (root / "tools").mkdir(parents=True)
    for name in list(CLUBS.values()) + ["club_evidence.json"]:
        shutil.copy2(ROOT / "tools" / name, root / "tools" / name)
    shutil.copy2(CSV, root / "club_memberships.csv")
    return root


def test_one_row_per_snapshot_range():
    ranges = sum(len(v) for club in CLUBS for v in _snapshot(club).values())
    assert len(ROWS) == ranges == 112


def test_every_row_has_the_snapshot_dates():
    want = sorted((a, club, r["from"], r["to"] or "")
                  for club in CLUBS for a, rs in _snapshot(club).items() for r in rs)
    got = sorted((r["alpha_2"], r["club"], r["from"], r["to"]) for r in ROWS)
    assert got == want


def test_every_verdict_is_the_ledgers():
    for r in ROWS:
        assert r["from_verdict"] == VERDICT[(r["club"], r["alpha_2"], "from", r["from"])], r
        if r["to"]:
            assert r["to_verdict"] == VERDICT[(r["club"], r["alpha_2"], "to", r["to"])], r
        else:
            assert r["to_verdict"] == "", r


def test_every_ledger_record_is_used_once():
    used = [(r["club"], r["alpha_2"], "from", r["from"]) for r in ROWS]
    used += [(r["club"], r["alpha_2"], "to", r["to"]) for r in ROWS if r["to"]]
    assert sorted(used) == sorted(VERDICT)


def test_the_primary_key_is_unique_and_never_empty():
    keys = [(r["alpha_2"], r["club"], r["from"]) for r in ROWS]
    assert all(all(k) for k in keys)
    assert len(set(keys)) == len(keys)


def test_the_format():
    assert TEXT.startswith("alpha_2,club,from,to,from_verdict,to_verdict\n")
    assert TEXT.endswith("\n") and "\r" not in TEXT and not TEXT.startswith("\ufeff")
    order = list(CLUBS)
    keys = [(order.index(r["club"]), r["alpha_2"], r["from"]) for r in ROWS]
    assert keys == sorted(keys)
    assert '"' not in TEXT


def test_check_passes_on_the_tree():
    r = run("--check")
    assert r.returncode == 0, r.stdout + r.stderr
    assert "OK: club_memberships.csv matches the snapshots and the ledger (112 rows)" in r.stdout


def test_a_changed_ledger_verdict_makes_check_exit_1(tmp_path):
    root = _scratch(tmp_path)
    assert run("--check", root=root).returncode == 0
    path = root / "tools" / "club_evidence.json"
    doc = json.loads(path.read_text(encoding="utf-8"))
    rec = next(r for r in doc["records"] if r["verdict"] == "adopted")
    rec["verdict"] = "unconfirmed"
    path.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    r = run("--check", root=root)
    assert r.returncode == 1, r.stdout + r.stderr
    assert "STALE: club_memberships.csv" in r.stderr


def test_a_missing_ledger_is_exit_2_not_stale(tmp_path):
    root = _scratch(tmp_path)
    (root / "tools" / "club_evidence.json").unlink()
    r = run("--check", root=root)
    assert r.returncode == 2 and r.stderr.startswith("error: tools/club_evidence.json:")


def test_write_mode_reproduces_the_committed_bytes(tmp_path):
    root = _scratch(tmp_path)
    (root / "club_memberships.csv").unlink()
    assert run(root=root).returncode == 0
    assert (root / "club_memberships.csv").read_bytes() == CSV.read_bytes()


def test_the_datapackage_resource():
    desc = json.loads((ROOT / "datapackage.json").read_text(encoding="utf-8"))
    res = next(r for r in desc["resources"] if r["name"] == "club-memberships-csv")
    assert (res["path"], res["type"], res["format"]) == ("club_memberships.csv", "table", "csv")
    schema = res["schema"]
    assert [f["name"] for f in schema["fields"]] == list(ROWS[0])
    assert schema["primaryKey"] == ["alpha_2", "club", "from"]
    fields = {f["name"]: f for f in schema["fields"]}
    assert fields["club"]["constraints"]["enum"] == list(CLUBS)
    for name in ("from_verdict", "to_verdict"):
        assert fields[name]["constraints"]["enum"] == ["adopted", "conflict", "unconfirmed"]
    required = {n for n, f in fields.items() if f.get("constraints", {}).get("required")}
    assert required == {"alpha_2", "club", "from", "from_verdict"}
    assert (fields["from"]["type"], fields["to"]["type"]) == ("date", "date")
