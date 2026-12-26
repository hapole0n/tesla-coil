"""Inductance, capacitance and resistance of the two windings, calculated from their dimensions."""

from __future__ import annotations

from dataclasses import dataclass, replace
from math import exp, log, pi, sqrt

import numpy as np
from scipy.special import ellipe, ellipk

MU0 = 4e-7 * pi
EPS0 = 8.8541878128e-12
RHO_CU = 1.72e-8

# Medhurst 1947: self capacitance of a single layer coil with one end earthed, C = H * D, D in cm, C in pF
_MEDHURST = np.array([
    (0.10, 0.96), (0.15, 0.79), (0.20, 0.70), (0.25, 0.64), (0.30, 0.60), (0.35, 0.57), (0.40, 0.54), (0.45, 0.52),
    (0.50, 0.50), (0.60, 0.48), (0.70, 0.47), (0.80, 0.46), (0.90, 0.46), (1.00, 0.46), (1.50, 0.47), (2.00, 0.50),
    (2.50, 0.56), (3.00, 0.61), (3.50, 0.67), (4.00, 0.72), (4.50, 0.77), (5.00, 0.81), (6.00, 0.92), (7.00, 1.01),
    (8.00, 1.12), (9.00, 1.22), (10.0, 1.32), (15.0, 1.86), (20.0, 2.36), (25.0, 2.81), (30.0, 3.30),
])


def wheeler(d: float, length: float, n: float) -> float:
    """Wheeler's formula of 1928 for a single layer coil. Metres in, henries out. Good to 1 % for length > 0.4 d."""
    r, ln = d / 2 / 0.0254, length / 0.0254
    return r * r * n * n / (9 * r + 10 * ln) * 1e-6


def current_sheet(d: float, length: float, n: float) -> float:
    """Exact inductance of a cylindrical current sheet (Lorenz 1879, Nagaoka's coefficient comes from it)."""
    a = d / 2
    m = 4 * a * a / (4 * a * a + length * length)
    k = sqrt(m)
    bracket = ((2 * m - 1) * ellipe(m) + (1 - m) * ellipk(m)) / k**3 - 1
    return 8 * MU0 * n * n * a**3 / (3 * length**2) * bracket


def nagaoka(ratio: float) -> float:
    """Nagaoka's coefficient for diameter / length."""
    return current_sheet(ratio, 1.0, 1.0) / (MU0 * pi * ratio**2 / 4)


def mutual_loops(a, b, z):
    """Neumann's integral for two coaxial circles (Maxwell's formula with elliptic integrals)."""
    m = 4 * a * b / ((a + b) ** 2 + z**2)
    k = np.sqrt(m)
    return MU0 * np.sqrt(a * b) * ((2 / k - k) * ellipk(m) - 2 / k * ellipe(m))


def turns(length: float, n: int, z0: float = 0.0) -> np.ndarray:
    """Heights of the middle of every turn."""
    return z0 + (np.arange(n) + 0.5) * length / n


def by_loops(d: float, length: float, n: int, wire: float) -> float:
    """Inductance as a sum over all pairs of turns. Slow and independent of the formulas above."""
    a, z = d / 2, turns(length, n)
    dz = np.abs(z[:, None] - z[None, :])
    off = ~np.eye(n, dtype=bool)
    self_loop = MU0 * a * (log(8 * a / (wire / 2)) - 1.75)
    return float(mutual_loops(a, a, dz[off]).sum() + n * self_loop)


def medhurst(d: float, length: float) -> float:
    """Self capacitance in farads."""
    return float(np.interp(length / d, _MEDHURST[:, 0], _MEDHURST[:, 1])) * d * 100 * 1e-12


def wire_resistance(wire: float, total: float, f: float, proximity: float = 1.0) -> float:
    """Resistance of a round wire with the skin effect, times a factor for the neighbouring turns."""
    delta = sqrt(RHO_CU / (pi * f * MU0))
    area = pi * wire**2 / 4
    if wire > 2 * delta:  # ring with an exponential profile of the current
        x = delta * (1 - exp(-wire / 2 / delta))
        area = pi * (wire - x) * x
    return RHO_CU * total / area * proximity


@dataclass(frozen=True)
class Coil:
    """Dimensions in metres. Only the number of turns is known, the rest was read from two photos."""

    d: float = 0.032
    length: float = 0.150
    n: int = 400
    n1: int = 3
    primary_length: float = 0.010
    primary_gap: float = 0.0015
    top: float = 0.0  # radius of a metal ball on top, 0 = as built
    proximity: float = 3.0
    fill: float = 0.9  # copper diameter / pitch of the winding

    def with_(self, **k) -> Coil:
        return replace(self, **k)

    @property
    def wire(self) -> float:
        return self.length / self.n * self.fill

    @property
    def ls(self) -> float:
        return current_sheet(self.d, self.length, self.n)

    @property
    def d1(self) -> float:
        return self.d + 2 * self.primary_gap

    @property
    def lp(self) -> float:
        return by_loops(self.d1, self.primary_length, self.n1, min(8e-4, self.primary_length / self.n1))

    @property
    def m(self) -> float:
        z1 = turns(self.primary_length, self.n1)
        z2 = turns(self.length, self.n)
        return float(mutual_loops(self.d1 / 2, self.d / 2, z1[:, None] - z2[None, :]).sum())

    @property
    def k(self) -> float:
        return self.m / sqrt(self.lp * self.ls)

    @property
    def c_top(self) -> float:
        """Capacitance at the free end. A ball adds its own capacitance (the shading by the winding is left out)."""
        return medhurst(self.d, self.length) + 4 * pi * EPS0 * self.top

    @property
    def f0(self) -> float:
        return 1 / (2 * pi * sqrt(self.ls * self.c_top))

    @property
    def rs(self) -> float:
        return wire_resistance(self.wire, pi * self.d * self.n, self.f0, self.proximity)

    @property
    def rp(self) -> float:
        return wire_resistance(8e-4, pi * self.d1 * self.n1, self.f0)

    @property
    def q(self) -> float:
        return 2 * pi * self.f0 * self.ls / self.rs
