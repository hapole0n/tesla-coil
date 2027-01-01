"""The integrator against energy, against its own linear theory and against ngspice."""

import shutil

import numpy as np
import pytest

from slayer import Circuit, simulate
from slayer.circuit import growth, operating_point, system

C = Circuit(vcc=5.0)


@pytest.fixture(scope="module")
def built():
    return simulate(C, 60e-6, 2000, every=10)


def test_it_starts_by_itself(built):
    assert built.peak(built.last(10e-6)) > 1000
    assert growth(C)[0] > 1e6


@pytest.mark.parametrize("wrong", [{"polarity": -1}, {"rbias": 1e12}])
def test_it_does_not_start(wrong):
    x = C.with_(**wrong)
    r = simulate(x, 60e-6)
    assert growth(x)[0] < 0
    assert r.peak(r.last(10e-6)) < 1


def test_energy_balance(built):
    p = built.power(built.last(20e-6))
    assert sum(v for k, v in p.items() if k != "supply") == pytest.approx(p["supply"], rel=0.03)


def test_growth_from_the_simulation_is_the_eigenvalue():
    """A push of a microvolt grows as fast as the linear theory says."""
    x = C.with_(ramp=0.0)
    x0 = operating_point(x)
    x0[3] += 1e-6
    r = simulate(x, 3e-6, 1000, every=1, x0=x0)
    v = np.abs(r.vtop - operating_point(x)[3])
    peaks = np.flatnonzero((v[1:-1] > v[:-2]) & (v[1:-1] >= v[2:])) + 1
    peaks = peaks[(r.t[peaks] > 1e-6) & (v[peaks] < 0.05)]
    slope = np.polyfit(r.t[peaks], np.log(v[peaks]), 1)[0]
    assert slope == pytest.approx(growth(x)[0], rel=0.02)


def test_jacobians():
    """The derivatives in system() against finite differences, at points in every region of the transistor."""
    p = C.params()
    for x in ([5, 0.6, 0.62, 100, 0.01, 0.01], [0.1, 1.5, 0.85, -900, 1.2, -0.05], [60, -6.3, -6.2, 3000, 0, 0.03],
              [74.5, 0.7, 0.7, 10, 0.5, 0.0]):
        x = np.array(x, float)
        f, q, g, c = np.empty(6), np.empty(6), np.empty((6, 6)), np.empty((6, 6))
        system(x, 5.0, p, f, q, g, c)
        for j in range(6):
            d = np.zeros(6)
            d[j] = 1e-6 * max(1.0, abs(x[j]) * 1e-2)
            f1, q1, f2, q2, dummy = *(np.empty(6) for _ in range(4)), np.empty((6, 6))
            system(x + d, 5.0, p, f1, q1, dummy, dummy.copy())
            system(x - d, 5.0, p, f2, q2, dummy, dummy.copy())
            np.testing.assert_allclose((f1 - f2) / (2 * d[j]), g[:, j], rtol=1e-4, atol=1e-7 + 1e-7 * abs(g).max())
            np.testing.assert_allclose((q1 - q2) / (2 * d[j]), c[:, j], rtol=1e-4, atol=1e-18 + 1e-7 * abs(c).max())


def test_smaller_steps_change_little():
    a, b = (simulate(C, 40e-6, n) for n in (400, 1600))
    assert a.peak(a.last(8e-6)) == pytest.approx(b.peak(b.last(8e-6)), rel=0.02)
    assert a.frequency(a.last(8e-6)) == pytest.approx(b.frequency(b.last(8e-6)), rel=0.002)


def test_higher_supply_higher_voltage():
    v = [simulate(C.with_(vcc=x), 50e-6).peak(slice(-2000, None)) for x in (2.0, 3.0, 5.0)]
    assert v == sorted(v)


@pytest.mark.skipif(not shutil.which("ngspice"), reason="ngspice is not installed")
def test_ngspice():
    from slayer.spice import run

    a, r = run(C, 40e-6), simulate(C, 40e-6, 1000, every=5)
    v = np.interp(r.t, a[:, 0], a[:, 1])
    first, end = r.t < 8e-6, r.last(10e-6)
    assert np.sqrt(np.mean((r.vtop - v)[first] ** 2)) < 0.02 * np.abs(v[first]).max()
    assert np.ptp(v[end]) / 2 == pytest.approx(r.peak(end), rel=0.03)
