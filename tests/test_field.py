import numpy as np
import pytest
from scipy.constants import epsilon_0
from scipy.special import ellipk

from slayer import Coil
from slayer.experiments import reach
from slayer.field import solve


@pytest.fixture(scope="module")
def f():
    return solve(Coil())


def test_medhurst_lies_between_two_profiles(f):
    """The real voltage profile lies between a line and a sine, and so does the measured capacitance of Medhurst."""
    assert solve(Coil(), profile="line").capacitance < Coil().c_top < f.capacitance


def test_ball_alone():
    """A ball on a very small coil has the capacitance of a sphere, plus a little for the earthed walls."""
    x = solve(Coil(d=0.004, length=0.02, top=0.03), base=0.35)
    assert x.capacitance == pytest.approx(4 * np.pi * epsilon_0 * 0.03, rel=0.12, abs=0)


def ring_potential(a, r, z):
    """Potential of a ring with a charge of one coulomb."""
    far2 = (r + a) ** 2 + z**2
    return ellipk(4 * r * a / far2) / (2 * np.pi**2 * epsilon_0 * np.sqrt(far2))


@pytest.mark.parametrize("profile", ["sine", "line"])
def test_charged_rings(profile):
    """The winding as 300 charged rings with their images below the floor, without any grid."""
    c, x = Coil(), solve(Coil(), profile=profile)
    a, n = c.d / 2, 300
    w = c.length / n
    s = (np.arange(n) + 0.5) / n
    z = x.base + s * c.length
    v = np.sin(np.pi / 2 * s) if profile == "sine" else s
    dz = z[:, None] - z[None, :]
    dz[np.diag_indices(n)] = w / 4  # a flat band acts like a round wire with a quarter of its width as radius
    charge = np.linalg.solve(ring_potential(a, a, dz) - ring_potential(a, a, z[:, None] + z[None, :]), v)
    assert x.capacitance == pytest.approx(charge @ v, rel=0.02, abs=0)
    for d in (0.05, 0.10, 0.165):  # on the axis, further away the earthed walls of the grid are felt
        h = x.top + d

        def axis(h, z=z, charge=charge):
            return (charge * (ring_potential(a, 0.0, h - z) - ring_potential(a, 0.0, h + z))).sum()
        assert x.at(0.0, h) == pytest.approx((axis(h - 1e-4) - axis(h + 1e-4)) / 2e-4, rel=0.05)


def test_potential_has_its_extremes_on_metal(f):
    assert f.phi.min() >= -1e-12
    assert f.phi.max() == pytest.approx(1.0)


def test_grid(f):
    fine = solve(Coil(), step=0.8e-3)
    for d in (0.03, 0.1, 0.25):
        assert f.at(0.0, f.top + d) == pytest.approx(fine.at(0.0, fine.top + d), rel=0.03)


def test_field_falls_and_reach_grows_with_voltage(f):
    e = f.at(np.zeros(20), f.top + np.linspace(0.02, 0.4, 20))
    assert (np.diff(e) < 0).all()
    assert reach(f, 1000, 500) < reach(f, 4000, 500)
