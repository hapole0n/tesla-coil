"""Electric field around the coil: Laplace's equation in cylindrical coordinates, finite volumes, sparse solver."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.interpolate import RegularGridInterpolator
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu

from .coil import EPS0, Coil


def _stretched(fine_end: float, end: float, step: float, growth: float = 1.06) -> np.ndarray:
    x = list(np.linspace(0, fine_end, round(fine_end / step) + 1))
    while x[-1] < end:
        step *= growth
        x.append(x[-1] + step)
    x[-1] = end
    if x[-1] - x[-2] < step / 3:
        del x[-2]
    return np.array(x)


@dataclass
class Field:
    """Potential and field for 1 V at the top of the coil. Everything scales with the voltage."""

    r: np.ndarray
    z: np.ndarray
    phi: np.ndarray  # [z, r]
    er: np.ndarray
    ez: np.ndarray
    capacitance: float
    base: float  # height of the lower end of the winding
    top: float  # height of the upper end
    ball: float = 0.0  # radius of a ball on it

    @property
    def e(self) -> np.ndarray:
        return np.hypot(self.er, self.ez)

    def at(self, r, z):
        """Strength of the field (V/m per volt) at the points (r, z)."""
        f = RegularGridInterpolator((self.z, self.r), self.e, bounds_error=False, fill_value=0.0)
        v = f(np.stack([np.asarray(z, float), np.abs(np.asarray(r, float))], -1))
        return float(v[0]) if np.ndim(r) == 0 and np.ndim(z) == 0 else v


def solve(coil: Coil, base: float = 0.025, step: float = 1.5e-3, size: float = 0.7, profile: str = "sine") -> Field:
    """The coil stands on an earthed floor in an earthed cylinder of radius `size`, far away from the coil.

    The voltage along the winding rises like a quarter of a sine (or like a line), its value at the top is 1 V.
    """
    a, top = coil.d / 2, base + coil.length
    step = a / max(4, round(a / step))
    r = _stretched(a + 12 * step, size, step)
    zc = _stretched(15 * step, size, step)
    n = round(top / step)
    z = np.concatenate([np.linspace(0, top, n + 1), top + zc[1:]])
    nr, nz = len(r), len(z)
    fixed = np.zeros((nz, nr), bool)
    val = np.zeros((nz, nr))
    fixed[0], fixed[-1], fixed[:, -1] = True, True, True
    ia = int(np.argmin(np.abs(r - a)))
    s = (z - base) / coil.length
    on = (s >= -1e-9) & (s <= 1 + 1e-9)
    fixed[on, ia] = True
    val[on, ia] = np.sin(np.pi / 2 * s[on]) if profile == "sine" else s[on]
    if coil.top > 0:  # a metal ball that stands on the winding
        rr, zz = np.meshgrid(r, z)
        ball = np.hypot(rr, zz - top - coil.top) <= coil.top
        fixed |= ball
        val[ball] = 1.0
    # conductances between neighbouring nodes (finite volumes around the axis, divided by 2 pi eps0)
    rm, zm = (r[1:] + r[:-1]) / 2, (z[1:] + z[:-1]) / 2
    hr = np.diff(np.concatenate([[0], rm, [r[-1]]]) ** 2) / 2
    hz = np.diff(np.concatenate([[0], zm, [z[-1]]]))
    gr = hz[:, None] * rm[None, :] / np.diff(r)[None, :]
    gz = hr[None, :] / np.diff(z)[:, None]
    idx = np.arange(nr * nz).reshape(nz, nr)
    i = np.concatenate([idx[:, :-1].ravel(), idx[:-1].ravel()])
    j = np.concatenate([idx[:, 1:].ravel(), idx[1:].ravel()])
    g = np.concatenate([gr.ravel(), gz.ravel()])
    lap = coo_matrix((np.concatenate([-g, -g]), (np.concatenate([i, j]), np.concatenate([j, i]))), (nr * nz, nr * nz))
    lap = lap.tocsr()
    lap.setdiag(-np.asarray(lap.sum(1)).ravel())
    free = ~fixed.ravel()
    v = val.ravel().copy()
    v[free] = splu(lap[free][:, free].tocsc()).solve(-(lap[free][:, ~free] @ v[~free]))
    cap = 2 * np.pi * EPS0 * float(v @ (lap @ v))  # twice the energy at 1 V
    phi = v.reshape(nz, nr)
    dz, dr = np.gradient(phi, z, r)
    return Field(r, z, phi, -dr, -dz, cap, base, top, coil.top)
