"""
Unit corrections for catalogs whose *_htmColCell.mat files mislabel units.

Run with:  python -m pytest tests/test_units.py
The catalog files are not needed: catsHTM is mocked.
"""

import importlib
import os
from math import radians
from unittest import mock

import numpy as np
import pytest

os.environ.setdefault("DATA_PATH", "/nonexistent")
os.environ.setdefault("CATALOGS", "XMM")
with mock.patch("catsHTM.script.search_htm_ind"):
    service = importlib.import_module("service.app")

# An XMM row as catsHTM returns it in production: RA and DEC in radians,
# labelled "deg" by XMM_htmColCell.mat.
XMM_COLUMNS = ["RA", "DEC", "POSERR"]
XMM_UNITS = ["deg", "deg", "arcsec"]
XMM_ROW = [4.462107540140287, 0.9053136547171402, 2.271929979324341]
# the position the row was reported for; it lies 16.0" away, not 0.40"
QUERY_RA, QUERY_DEC = 255.654048, 51.868080


def fake_cone_search(columns, units, row):
    def cone_search(catalog, ra, dec, radius, path):
        return (
            np.array([row]),
            np.array(columns, dtype=object),
            np.array(units, dtype=object),
        )

    return cone_search


def test_xmm_crossmatch_returns_degrees_and_true_distance():
    with mock.patch.object(
        service, "cone_search", fake_cone_search(XMM_COLUMNS, XMM_UNITS, XMM_ROW)
    ):
        result = service.crossmatch("XMM", radians(QUERY_RA), radians(QUERY_DEC), 20)
    assert result["RA"]["unit"] == "deg"
    assert result["RA"]["value"] == pytest.approx(255.6599, abs=1e-4)
    assert result["DEC"]["unit"] == "deg"
    assert result["DEC"]["value"] == pytest.approx(51.8707, abs=1e-4)
    assert result["distance"]["unit"] == "arcsec"
    assert result["distance"]["value"] == pytest.approx(16.02, abs=0.01)


def test_xmm_conesearch_returns_degrees():
    with mock.patch.object(
        service, "cone_search", fake_cone_search(XMM_COLUMNS, XMM_UNITS, XMM_ROW)
    ):
        result = service.conesearch("XMM", radians(QUERY_RA), radians(QUERY_DEC), 20)
    assert result["XMM"]["RA"]["units"] == "deg"
    assert result["XMM"]["RA"]["values"][0] == pytest.approx(255.6599, abs=1e-4)


def test_iracgc_uppercase_rad_is_converted():
    with mock.patch.object(
        service,
        "cone_search",
        fake_cone_search(
            ["RA", "Dec"], ["RAD", "RAD"], [4.649565853959153, -0.5075984696806408]
        ),
    ):
        result = service.conesearch("IRACgc", radians(266.4), radians(-29.0), 300)
    assert result["IRACgc"]["RA"] == {
        "units": "deg",
        "values": [pytest.approx(266.4005, abs=1e-4)],
    }


def test_wise_errdec_unit_is_arcsec():
    with mock.patch.object(
        service,
        "cone_search",
        fake_cone_search(
            ["RA", "Dec", "ErrRA", "ErrDec"],
            ["rad", "rad", "arcsec", "arcse"],
            [radians(188.5125), radians(7.6993795), 0.0257, 0.0275],
        ),
    ):
        result = service.crossmatch("WISE", radians(188.5125), radians(7.699086), 5)
    assert result["ErrDec"] == {"value": 0.0275, "unit": "arcsec"}
