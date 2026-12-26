"""Windings against values that were known long before this program."""

import numpy as np
import pytest

from slayer import coil as c


@pytest.mark.parametrize(("ratio", "k"), [(0.0001, 1.0), (0.5, 0.8181), (1.0, 0.6884), (2.0, 0.5255), (5.0, 0.3198)])
def test_nagaoka_table(ratio, k):
    assert c.nagaoka(ratio) == pytest.approx(k, abs=1e-4)


def test_three_ways_to_the_inductance():
    x = c.Coil()
    assert c.wheeler(x.d, x.length, x.n) == pytest.approx(x.ls, rel=0.01)
    assert c.by_loops(x.d, x.length, x.n, x.wire) == pytest.approx(x.ls, rel=0.01)


def test_far_loops_are_dipoles():
    a, z = 0.01, 1.0
    assert c.mutual_loops(a, a, z) == pytest.approx(c.MU0 * np.pi * a**4 / (2 * z**3), rel=1e-3, abs=0)


def test_inductance_scales():
    assert c.current_sheet(0.06, 0.3, 200) == pytest.approx(2 * c.current_sheet(0.03, 0.15, 200))
    assert c.current_sheet(0.03, 0.15, 400) == pytest.approx(4 * c.current_sheet(0.03, 0.15, 200))


def test_medhurst():
    assert c.medhurst(0.01, 0.01) == pytest.approx(0.46e-12, rel=1e-6, abs=0)
    assert c.medhurst(0.1, 0.5) == pytest.approx(8.1e-12, rel=1e-6, abs=0)


def test_resistance_without_skin_effect():
    assert c.wire_resistance(1e-4, 1.0, 50.0) == pytest.approx(c.RHO_CU / (np.pi * 1e-8 / 4))
    # thick wire at a high frequency: only a ring as thick as the skin depth conducts
    d, f = 2e-3, 10e6
    delta = np.sqrt(c.RHO_CU / (np.pi * f * c.MU0))
    assert c.wire_resistance(d, 1.0, f) == pytest.approx(c.RHO_CU / (np.pi * d * delta), rel=0.02)


def test_coupling_is_possible():
    x = c.Coil()
    assert 0 < x.k < 1
    assert x.m == pytest.approx(x.with_(n1=6).m / 2, rel=0.05)
