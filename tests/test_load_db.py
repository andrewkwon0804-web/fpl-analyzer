"""Tests for load_db helpers that need no raw files."""
import pandas as pd

from fpl.load_db import _bool


def test_bool_reads_every_archive_spelling():
    """Flags may arrive as strings in either case, bools or 1/0; all map to 1 or 0, and blanks to 0."""
    raw = pd.Series(["True", "False", "true", "false", 1, 0, "1", "0", True, False, None])
    assert _bool(raw).tolist() == [1, 0, 1, 0, 1, 0, 1, 0, 1, 0, 0]
