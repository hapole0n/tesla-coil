"""Model in phase values: resistance, inductance, back voltage, two transistors on at a time, diodes for the third phase."""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
from numba import njit

# which phase is connected to plus and which to minus in the six sectors of 60 electrical degrees
PLUS = np.array([0, 0, 1, 1, 2, 2])
MINUS = np.array([1, 2, 2, 0, 0, 1])


@dataclass(frozen=True)
class Motor:
    """All values are assumptions for a motor of this size. Ours was never measured."""

    r: float = 1.5  # ohm per phase
    l: float = 150e-6  # noqa: E741  henry per phase
    ke: float = 0.004  # peak of the back voltage of one phase per rad/s
    pairs: int = 2
    j: float = 2e-6
    friction: float = 2e-4  # N m, always against the motion
    viscous: float = 5e-7
    vdc: float = 5.0
    vdiode: float = 0.7
    flat: float = 120.0  # width of the flat part of the back voltage in degrees, 0 = sine

    def with_(self, **k) -> Motor:
        return replace(self, **k)


@njit(cache=True, error_model="numpy")
def emf(theta, flat):
    """Shape of the back voltage of one phase, between -1 and 1. Flat top `flat` degrees wide, or a sine."""
    if flat <= 0:
        return np.sin(theta)
    a = theta % (2 * np.pi)
    sign = 1.0
    if a >= np.pi:
        a -= np.pi
        sign = -1.0
    ramp = (np.pi - np.radians(flat)) / 2
    return sign * min(1.0, a / ramp, (np.pi - a) / ramp)


@njit(cache=True)
def sector(theta):
    """Sector 0 to 5 from the electrical angle, what three Hall sensors would say."""
    return int(((theta - np.pi / 6) % (2 * np.pi)) / (np.pi / 3)) % 6


@njit(cache=True, error_model="numpy")
def _kernel(p, load, h, steps, every, hold):
    r, ind, ke, pairs, j, tf, b, vdc, vd, flat = p
    i, v, e, on = np.zeros(3), np.zeros(3), np.zeros(3), np.zeros(3, np.bool_)
    th, w, t = 0.6, hold, 0.0
    out = np.empty((steps // every + 1, 10))
    ein = eheat = emech = 0.0
    row = 0
    for n in range(steps + 1):
        el = th * pairs
        s = sector(el)
        torque = 0.0
        for k in range(3):
            shape = emf(el - k * 2 * np.pi / 3, flat)
            e[k] = ke * w * shape
            torque += ke * shape * i[k]
        if n % every == 0:
            out[row] = (t, th, w, i[0], i[1], i[2], torque, ein, eheat, emech)
            row += 1
        if n == steps:
            break
        for k in range(3):
            if k == PLUS[s]:
                on[k], v[k] = True, vdc
            elif k == MINUS[s]:
                on[k], v[k] = True, 0.0
            else:  # not driven: its current goes on through a diode until it is zero
                on[k] = i[k] != 0.0
                v[k] = -vd if i[k] > 0 else vdc + vd
        m = on.sum()
        star = ((v - e) * on).sum() / m
        for k in range(3):
            if not on[k]:
                continue
            old = i[k]
            i[k] += h / ind * (v[k] - e[k] - star - r * old)
            if k != PLUS[s] and k != MINUS[s] and old * i[k] <= 0:
                rest, i[k] = i[k], 0.0
                i[PLUS[s]] += rest / 2
                i[MINUS[s]] += rest / 2
            ein += h * v[k] * old
            eheat += h * r * old * old
        emech += h * torque * w
        if hold == 0.0:
            drag = tf + load
            if w == 0.0 and abs(torque) <= drag:
                acc = 0.0
            else:
                acc = (torque - (drag if w > 0 or (w == 0 and torque > 0) else -drag) - b * w) / j
            new = w + h * acc
            w = 0.0 if w * new < 0 else new
        th += h * w
        t += h
    return out


@dataclass
class MotorRun:
    t: np.ndarray
    theta: np.ndarray
    w: np.ndarray
    i: np.ndarray
    torque: np.ndarray
    energy: np.ndarray  # from the supply, heat in the copper, mechanical

    @property
    def rpm(self) -> np.ndarray:
        return self.w * 30 / np.pi


def run(m: Motor | None = None, time: float = 0.5, load: float = 0.0, hold: float = 0.0, h=1e-6, every=50) -> MotorRun:
    """Starts from rest. `hold` turns the shaft with a constant speed instead (a test bench)."""
    m = m or Motor()
    p = np.array([m.r, m.l, m.ke, m.pairs, m.j, m.friction, m.viscous, m.vdc, m.vdiode, m.flat], float)
    o = _kernel(p, load, h, round(time / h), every, hold)
    return MotorRun(o[:, 0], o[:, 1], o[:, 2], o[:, 3:6], o[:, 6], o[:, 7:])


def torque_ripple(r: MotorRun, seconds: float) -> float:
    """Peak to peak ripple divided by the mean."""
    x = r.torque[r.t > r.t[-1] - seconds]
    return float((x.max() - x.min()) / x.mean())
