import numpy as np
import pytest

from bldc import Motor, emf, run, sector, torque_ripple


def test_emf():
    assert [emf(np.radians(x), 120.0) for x in (0, 30, 90, 150, 180, 270)] == pytest.approx([0, 1, 1, 1, 0, -1])
    assert emf(1.0, 0.0) == pytest.approx(np.sin(1.0))


def test_sectors_drive_the_phases_with_the_strongest_voltage():
    from bldc.motor import MINUS, PLUS

    for deg in range(5, 360, 10):
        e = [emf(np.radians(deg - 120 * k), 0.0) for k in range(3)]
        s = sector(np.radians(deg))
        assert e[PLUS[s]] - e[MINUS[s]] == pytest.approx(max(e) - min(e))


def test_energy():
    r = run(Motor(), 0.3)
    supply, copper, shaft = r.energy[-1]
    assert copper + shaft == pytest.approx(supply, rel=2e-3)
    assert shaft > 0.5 * Motor().j * r.w[-1] ** 2


def test_no_load_speed_is_below_the_ideal_one():
    m = Motor(friction=0.0, viscous=0.0)
    w = run(m, 1.0).w[-1]
    assert 0.85 * m.vdc / (2 * m.ke) < w <= 1.05 * m.vdc / (2 * m.ke)


def test_star_point():
    r = run(Motor(), 0.05)
    assert np.abs(r.i.sum(1)).max() < 1e-3


def test_ripple_of_sine_and_trapezoid():
    """Slow shaft, currents almost constant: a sine gives 1 - cos 30 degrees, a wide flat top gives nothing."""
    def quiet(flat):
        x = run(Motor(flat=flat, l=2e-6), 0.4, hold=20.0, h=1e-7, every=7).torque
        a, b = np.percentile(x, (1, 99.9))
        return (b - a) / b

    assert quiet(0.0) == pytest.approx(1 - np.cos(np.pi / 6), abs=0.02)
    assert quiet(125.0) < 0.02


def test_load_slows_it_down_and_too_much_stops_it():
    free, loaded = run(Motor(), 0.6), run(Motor(), 0.6, load=2e-3)
    assert loaded.rpm[-1] < free.rpm[-1]
    assert run(Motor(), 0.3, load=0.05).w[-1] == 0
    assert torque_ripple(loaded, 0.05) > 0
