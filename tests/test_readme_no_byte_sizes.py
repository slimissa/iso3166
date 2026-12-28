"""README states no unchecked byte size (after v1.15.11).

README said iso3166.parquet was 44,233 bytes on disk and 388,327 bytes in
pandas; at v1.15.11 it was 44,755 and 389,121. Both depend on library
versions and change at every regeneration, and no check verified them. It
also said countries_by_region.parquet was 3450 bytes; datapackage.json
records that size and gen_datapackage.py --check verifies it, so README now
points there instead. They are gone. This test keeps them gone: README may hold a size in bytes, KB or
MB only if this file lists it with the check that verifies it.
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")

# "N bytes", "N KB", "N MB", ... where N has at least two digits; sizes a
# check verifies would be listed here, with that check. There are none.
SIZE = re.compile(r"\b\d[\d,.]*\d\s?(?:bytes|B|KB|kB|KiB|MB|MiB)\b")
VERIFIED: dict[str, str] = {}


def test_readme_has_no_unchecked_byte_size():
    found = [m.group(0) for m in SIZE.finditer(README) if m.group(0) not in VERIFIED]
    assert not found, f"README byte sizes no check verifies: {found}"


def test_the_pattern_catches_the_old_figures():
    for old in ("44,233 bytes", "388,327 bytes", "157 bytes", "45 KB", "1.2 MB"):
        assert SIZE.search(old), old
