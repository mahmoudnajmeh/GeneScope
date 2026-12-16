"""Verify parameterized filters without a live database."""

import pytest

pytest.importorskip("psycopg")
from genomivelle.api import filters


def test_empty_filters():
    """An unfiltered request must not introduce a WHERE clause."""
    assert filters("", "", "") == ("", [])


def test_parameterized_filters():
    """Untrusted search strings must remain bound values, not SQL syntax."""
    value = "x' OR 1=1"
    where, params = filters("BRCA1", "Uncertain", value)
    assert value not in where
    assert params == ["BRCA1", "Uncertain", f"%{value}%", f"%{value}%", value]
