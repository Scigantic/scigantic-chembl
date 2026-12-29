import re

import pytest

import scigantic_chembl as chembl

surechembl = pytest.importorskip("scigantic_surechembl")


def _skip_if_surechembl_is_down(exc):
    # An outage at EBI says nothing about this package; any other error still fails.
    if re.match(r"SureChEMBL 5\d\d ", str(exc)):
        pytest.skip(f"SureChEMBL is down: {exc}")
    raise exc


def test_patents_for_aspirin_via_surechembl():
    try:
        _check_patents_for_aspirin()
    except surechembl._client.SureChEMBLError as exc:
        _skip_if_surechembl_is_down(exc)


def _check_patents_for_aspirin():
    ids = chembl.surechembl_ids("CHEMBL25")
    assert 1353 in ids
    hits = chembl.patents("chembl25", max_results=5)  # case-insensitive
    assert len(hits) == 5
    assert all(h.url.startswith("https://www.surechembl.org/patent/") for h in hits)
    assert chembl.patents("CHEMBL999999999") == []
