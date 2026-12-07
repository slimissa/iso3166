"""check_list_one_upstream.py compares SIX's List One with the fixture.

Each test runs a copy of the tool in a scratch root whose fixture is
synthetic, and points $LIST_ONE_URL at a file:// URL or a local HTTP server
on 127.0.0.1, so none touches the network. The XML is built here; no ISO or
SIX document is committed.
"""
import http.server
import json
import os
import shutil
import subprocess
import sys
import threading
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
TOOL = "check_list_one_upstream.py"
FIXTURE = {"published": "2026-09-17", "codes": ["CHF", "EUR", "USD"]}


def _xml(published="2026-09-17", codes=("CHF", "EUR", "USD"), table="CcyTbl"):
    rows = "".join(f"<CcyNtry><CtryNm>X</CtryNm><Ccy>{c}</Ccy></CcyNtry>" for c in codes)
    rows += "<CcyNtry><CtryNm>ANTARCTICA</CtryNm><CcyNm>No universal currency</CcyNm></CcyNtry>"
    return f'<?xml version="1.0"?><ISO_4217 Pblshd="{published}"><{table}>{rows}</{table}></ISO_4217>'


def _root(tmp_path):
    root = tmp_path / "root"
    (root / "tools").mkdir(parents=True)
    (root / "tests").mkdir()
    for f in (TOOL, "gen_iso4217_list_one.py"):
        shutil.copy2(ROOT / "tools" / f, root / "tools" / f)
    (root / "tests" / "iso4217_list_one.json").write_text(
        json.dumps(FIXTURE, indent=2) + "\n", encoding="utf-8")
    return root


def _serve_file(tmp_path, text):
    path = tmp_path / "served" / "list-one.xml"
    path.parent.mkdir(exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path.as_uri()


def _run(root, url, **extra):
    tmp = root.parent / "tmpdir"
    tmp.mkdir(exist_ok=True)
    env = {k: v for k, v in os.environ.items() if k != "LIST_ONE_URL"}
    env.update(LIST_ONE_URL=url, TMPDIR=str(tmp), **extra)
    return subprocess.run([sys.executable, str(root / "tools" / TOOL)],
                          capture_output=True, text=True, env=env, cwd=root)


def _tree(root):
    return sorted((str(p.relative_to(root)), p.read_bytes()) for p in root.rglob("*")
                  if p.is_file() and "__pycache__" not in p.parts)


def test_the_same_publication_exits_0(tmp_path):
    root = _root(tmp_path)
    r = _run(root, _serve_file(tmp_path, _xml()))
    assert r.returncode == 0, r.stdout + r.stderr
    assert r.stdout == ("List One published 2026-09-17, 3 codes: "
                        "equals tests/iso4217_list_one.json\n")


def test_a_new_date_with_the_same_codes_exits_1(tmp_path):
    r = _run(_root(tmp_path), _serve_file(tmp_path, _xml("2026-12-01")))
    assert r.returncode == 1, r.stdout + r.stderr
    assert r.stdout.splitlines() == [
        "List One published 2026-12-01 (fixture 2026-09-17): differs from tests/iso4217_list_one.json",
        "  codes added: none", "  codes removed: none", "  count 3 -> 3"]


def test_codes_added_and_removed_are_named(tmp_path):
    r = _run(_root(tmp_path), _serve_file(tmp_path, _xml("2027-01-05", ("EUR", "USD", "XCG", "ZWG"))))
    assert r.returncode == 1, r.stdout + r.stderr
    assert "List One published 2027-01-05 (fixture 2026-09-17)" in r.stdout
    assert "  codes added: XCG ZWG\n  codes removed: CHF\n  count 3 -> 4\n" in r.stdout


def test_an_unreachable_url_exits_2(tmp_path):
    missing = (tmp_path / "no-such.xml").as_uri()
    r = _run(_root(tmp_path), missing)
    assert r.returncode == 2, r.stdout + r.stderr
    assert f"cannot fetch {missing}" in r.stderr


@pytest.mark.parametrize("text, message", [
    (_xml(table="HstrcCcyTbl"), "not ISO 4217 List One"),
    ("<html><body>moved</body></html>", "not 'ISO_4217'"),
    ("<ISO_4217 Pblshd='2026-09-17'><CcyTbl>", "cannot read XML"),
    (_xml(published="17 Sep 2026"), "is not YYYY-MM-DD"),
], ids=["list-three", "html", "truncated", "bad-date"])
def test_a_file_that_is_not_list_one_exits_2(tmp_path, text, message):
    r = _run(_root(tmp_path), _serve_file(tmp_path, text))
    assert r.returncode == 2, r.stdout + r.stderr
    assert message in r.stderr


def test_an_unreadable_fixture_exits_2(tmp_path):
    root = _root(tmp_path)
    (root / "tests" / "iso4217_list_one.json").write_text("{", encoding="utf-8")
    r = _run(root, _serve_file(tmp_path, _xml()))
    assert r.returncode == 2 and "cannot read" in r.stderr


def test_it_writes_nothing_and_leaves_no_temporary_file(tmp_path):
    root = _root(tmp_path)
    before = _tree(root)
    assert _run(root, _serve_file(tmp_path, _xml("2027-01-05"))).returncode == 1
    assert _tree(root) == before
    assert list((tmp_path / "tmpdir").iterdir()) == []


def test_one_request_with_a_user_agent_naming_the_repository(tmp_path):
    seen = []
    body = _xml().encode("utf-8")

    class Handler(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            seen.append((self.path, self.headers.get("User-Agent")))
            self.send_response(200)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *args):
            pass

    server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        url = f"http://127.0.0.1:{server.server_port}/list-one.xml"
        # A proxy configured for the session must not see the request.
        r = _run(_root(tmp_path), url, NO_PROXY="127.0.0.1", no_proxy="127.0.0.1")
    finally:
        server.shutdown()
    assert r.returncode == 0, r.stdout + r.stderr
    assert seen == [("/list-one.xml", "slimissa/iso3166 (tools/check_list_one_upstream.py)")]


def test_the_parser_is_imported_not_copied():
    text = (ROOT / "tools" / TOOL).read_text(encoding="utf-8")
    assert "from gen_iso4217_list_one import UsageError, facts_from_xml" in text
    assert "ElementTree" not in text and "Pblshd" not in text.split('"""', 2)[2]


def test_the_default_url_is_six_list_one():
    text = (ROOT / "tools" / TOOL).read_text(encoding="utf-8")
    assert ('"https://www.six-group.com/dam/download/financial-information/"\n'
            '                "data-center/iso-currrency/lists/list-one.xml"') in text
