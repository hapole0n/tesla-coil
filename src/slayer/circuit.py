"""The circuit in the time domain: charge based Gummel-Poon transistor, two coupled coils, implicit integration.

Unknowns: collector, base pin, inner base, top of the coil (volts), primary and secondary current (amperes).
The equations have the form  d/dt q(x) + f(x, t) = 0  and are solved with TR-BDF2 and Newton's method.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from math import exp, sqrt

import numpy as np
from numba import njit

from .coil import Coil

VT = 0.025864186  # kT/q at 27 degrees, the temperature of ngspice
GAMMA = 2 - sqrt(2)


@dataclass(frozen=True)
class Transistor:
    """Gummel-Poon parameters typical for a 2N2222, rounded. Not measured on our transistor."""

    is_: float = 1e-14
    bf: float = 200.0
    br: float = 3.0
    vaf: float = 100.0
    ikf: float = 0.3
    rb: float = 10.0
    cje: float = 25e-12
    cjc: float = 8e-12
    vj: float = 0.75
    mj: float = 0.33
    tf: float = 400e-12
    tr: float = 100e-9
    bvbe: float = 6.0  # breakdown of base and emitter, both junctions behave like Zener diodes
    bvcb: float = 75.0  # breakdown of collector and base


@dataclass(frozen=True)
class Circuit:
    coil: Coil = field(default_factory=Coil)
    q: Transistor = field(default_factory=Transistor)
    vcc: float = 9.0
    rbias: float = 22e3
    polarity: int = 1  # -1 = primary connected the wrong way round
    lead: float = 0.3e-6  # inductance of the wires with clips between breadboard and primary
    cc: float = 5e-12  # wiring and breadboard at the collector
    cb: float = 5e-12  # and at the base
    ramp: float = 1e-6  # the supply rises in this time
    g_tube: float = 0.0  # conductance of a lit tube at the top
    c_extra: float = 0.0  # capacitance that a ball, a tube or a hand adds at the top

    def with_(self, **k) -> Circuit:
        return replace(self, **k)

    def params(self) -> np.ndarray:
        c, q = self.coil, self.q
        return np.array([
            self.vcc, self.rbias, c.lp + self.lead, c.ls, self.polarity * c.m, c.rp, c.rs, c.c_top + self.c_extra,
            self.g_tube, self.cc, self.cb, self.ramp, q.is_, q.bf, q.br, 1 / q.vaf, 1 / q.ikf, q.rb, q.cje, q.cjc,
            q.vj, q.mj, q.tf, q.tr, q.bvbe, q.bvcb,
        ], float)


@njit(cache=True, error_model="numpy")
def _exp(v):
    if v < 40.0:
        e = np.exp(v)
        return e, e
    e = np.exp(40.0)
    return e * (1 + v - 40.0), e


@njit(cache=True, error_model="numpy")
def _depletion(c0, vj, m, v):
    """Charge and capacitance of a junction, the same formula as in SPICE with FC = 0.5."""
    if v < 0.5 * vj:
        a = 1 - v / vj
        s = a ** (-m)
        return c0 * vj * (1 - a * s) / (1 - m), c0 * s
    f1 = vj * (1 - 0.5 ** (1 - m)) / (1 - m)
    f2 = 0.5 ** (1 + m)
    f3 = 1 - 0.5 * (1 + m)
    fv = 0.5 * vj
    return (c0 * (f1 + (f3 * (v - fv) + m / (2 * vj) * (v * v - fv * fv)) / f2), c0 / f2 * (f3 + m * v / vj))


@njit(cache=True, error_model="numpy")
def system(x, vs, p, f, q, g, c):
    """Fills f, q and their Jacobians g, c. Returns the heat in the transistor."""
    _, rbias, lp, ls, m, rp, rs, ct, gt, cc, cb, _ = p[:12]
    is_, bf, br, ivaf, iikf, rb, cje, cjc, vj, mj, tf, tr, bvbe, bvcb = p[12:]
    vc, vb, vi, vt, ip, i2 = x
    g[:] = 0.0
    c[:] = 0.0
    vbe, vbc = vi, vi - vc
    ef, dfe = _exp(vbe / VT)
    er, dre = _exp(vbc / VT)
    i_f, gf = is_ * (ef - 1) + 1e-12 * vbe, is_ * dfe / VT + 1e-12
    i_r, gr = is_ * (er - 1) + 1e-12 * vbc, is_ * dre / VT + 1e-12
    q1 = 1 / (1 - vbc * ivaf)
    dq1 = q1 * q1 * ivaf
    root = np.sqrt(1 + 4 * max(i_f, 0.0) * iikf)
    qb = q1 * (1 + root) / 2
    dqb_be = q1 * iikf * gf / root
    dqb_bc = dq1 * (1 + root) / 2
    it = (i_f - i_r) / qb
    it_be = gf / qb - it / qb * dqb_be
    it_bc = -gr / qb - it / qb * dqb_bc
    ic = it - i_r / br
    ib = i_f / bf + i_r / br
    # breakdown of base and emitter
    ez, dez = _exp(-(vbe + bvbe) / (2 * VT))
    iz, gz = -1e-3 * ez, 1e-3 * dez / (2 * VT)
    # breakdown of collector and base, this current is amplified by the transistor
    ea, dea = _exp(-(vbc + bvcb) / (2 * VT))
    ia, ga = 1e-3 * ea, 1e-3 * dea / (2 * VT)
    qe, ce = _depletion(cje, vj, mj, vbe)
    qc, cbc = _depletion(cjc, vj, mj, vbc)
    qe += tf * i_f / qb
    qe_be = ce + tf * (gf / qb - i_f / qb**2 * dqb_be)
    qe_bc = -tf * i_f / qb**2 * dqb_bc
    qc += tr * i_r
    qc_bc = cbc + tr * gr

    ic += ia
    ib += iz - ia
    f[0] = ic - ip
    g[0, 0], g[0, 2], g[0, 4] = -(it_bc - gr / br - ga), it_be + it_bc - gr / br - ga, -1.0
    q[0] = cc * vc - qc
    c[0, 0], c[0, 2] = cc + qc_bc, -qc_bc

    f[1] = (vb - vs) / rbias + (vb - vi) / rb + i2
    g[1, 1], g[1, 2], g[1, 5] = 1 / rbias + 1 / rb, -1 / rb, 1.0
    q[1] = cb * vb
    c[1, 1] = cb

    f[2] = (vi - vb) / rb + ib
    g[2, 0], g[2, 1], g[2, 2] = -gr / br - ga, -1 / rb, 1 / rb + gf / bf + gr / br + gz + ga
    q[2] = qe + qc
    c[2, 0], c[2, 2] = -qe_bc - qc_bc, qe_be + qe_bc + qc_bc

    f[3] = -i2 + gt * vt
    g[3, 3], g[3, 5] = gt, -1.0
    q[3] = ct * vt
    c[3, 3] = ct

    f[4] = vc - vs + rp * ip
    g[4, 0], g[4, 4] = 1.0, rp
    q[4] = lp * ip + m * i2
    c[4, 4], c[4, 5] = lp, m

    f[5] = vt - vb + rs * i2
    g[5, 1], g[5, 3], g[5, 5] = -1.0, 1.0, rs
    q[5] = m * ip + ls * i2
    c[5, 4], c[5, 5] = m, ls
    return ic * vc + ib * vi + (vb - vi) ** 2 / rb


@njit(cache=True, error_model="numpy")
def _solve(a, b):
    """Gauss elimination with partial pivoting, in place."""
    n = b.size
    for k in range(n):
        piv = k
        for i in range(k + 1, n):
            if abs(a[i, k]) > abs(a[piv, k]):
                piv = i
        if piv != k:
            for j in range(k, n):
                a[k, j], a[piv, j] = a[piv, j], a[k, j]
            b[k], b[piv] = b[piv], b[k]
        for i in range(k + 1, n):
            w = a[i, k] / a[k, k]
            if w != 0.0:
                for j in range(k + 1, n):
                    a[i, j] -= w * a[k, j]
                b[i] -= w * b[k]
    for i in range(n - 1, -1, -1):
        s = b[i]
        for j in range(i + 1, n):
            s -= a[i, j] * b[j]
        b[i] = s / a[i, i]


@njit(cache=True, error_model="numpy")
def _newton(x, rhs, w, vs, p, f, q, g, c, a, r):
    """Solves q(x) + w f(x) = rhs, starting from x. Returns the heat, or -1e9 if it did not converge."""
    for _ in range(200):
        system(x, vs, p, f, q, g, c)
        for i in range(6):
            r[i] = rhs[i] - q[i] - w * f[i]
            for j in range(6):
                a[i, j] = c[i, j] + w * g[i, j]
        _solve(a, r)
        # the current of a junction is exponential: from the knee on it moves by at most 0.1 V, in breakdown by 0.2 V
        lim = 1.0
        for v, dv, bv in ((x[2], r[2], p[24]), (x[2] - x[0], r[2] - r[0], p[25])):
            if dv > 0.1 and v + dv > 0.5:
                lim = min(lim, (max(0.4 - v, 0.0) + 0.1) / dv)
            if dv < -0.2 and v + dv < 0.1 - bv:
                lim = min(lim, (max(v - 0.3 + bv, 0.0) + 0.2) / -dv)
        big = 0.0
        for i in range(6):
            x[i] += lim * r[i]
            big = max(big, abs(r[i]) / ((1e-7 if i < 4 else 1e-9) + 1e-8 * abs(x[i])))
        if big < 1.0:
            return system(x, vs, p, f, q, g, c)
    return -1e9


@njit(cache=True, error_model="numpy")
def _source(t, p):
    return p[0] * min(1.0, t / p[11]) if p[11] > 0 else p[0]


@njit(cache=True, error_model="numpy")
def kernel(x0, p, h, steps, every):
    """TR-BDF2, fixed step. Rows: t, unknowns, supply current, heat. Joules: supply, transistor, coils, bias, tube."""
    x = x0.copy()
    f, q, r, rhs = np.empty(6), np.empty(6), np.empty(6), np.empty(6)
    g, c, a = np.empty((6, 6)), np.empty((6, 6)), np.empty((6, 6))
    out = np.empty((steps // every + 1, 9))
    energy = np.zeros((steps // every + 1, 5))
    acc, old, new = np.zeros(5), np.empty(5), np.empty(5)
    failed = 0
    t, row = 0.0, 0
    vs = _source(t, p)
    heat = system(x, vs, p, f, q, g, c)

    def power(x, vs, heat, w):
        w[0] = vs * (x[4] + (vs - x[1]) / p[1])
        w[1] = heat
        w[2] = p[5] * x[4] ** 2 + p[6] * x[5] ** 2
        w[3] = (vs - x[1]) ** 2 / p[1]
        w[4] = p[8] * x[3] ** 2

    power(x, vs, heat, old)
    for n in range(steps + 1):
        if n % every == 0:
            out[row, 0] = t
            out[row, 1:7] = x
            out[row, 7] = x[4] + (vs - x[1]) / p[1]
            out[row, 8] = heat
            energy[row] = acc
            row += 1
        if n == steps:
            break
        q0, f0 = q.copy(), f.copy()
        vm = _source(t + GAMMA * h, p)
        for i in range(6):
            rhs[i] = q0[i] - GAMMA * h / 2 * f0[i]
        ok = _newton(x, rhs, GAMMA * h / 2, vm, p, f, q, g, c, a, r)
        w1, w0 = 1 / (GAMMA * (2 - GAMMA)), (1 - GAMMA) ** 2 / (GAMMA * (2 - GAMMA))
        for i in range(6):
            rhs[i] = w1 * q[i] - w0 * q0[i]
        t = (n + 1) * h
        vs = _source(t, p)
        heat = _newton(x, rhs, (1 - GAMMA) / (2 - GAMMA) * h, vs, p, f, q, g, c, a, r)
        if ok < -1e8 or heat < -1e8:
            failed += 1
        power(x, vs, heat, new)
        for i in range(5):
            acc[i] += h * (old[i] + new[i]) / 2
            old[i] = new[i]
    return out, energy, failed


@dataclass
class Run:
    """Result of a simulation. Volts, amperes, seconds, joules."""

    circuit: Circuit
    t: np.ndarray
    vc: np.ndarray
    vb: np.ndarray
    vtop: np.ndarray
    ip: np.ndarray
    is_: np.ndarray
    supply: np.ndarray
    heat: np.ndarray
    energy: np.ndarray

    def last(self, seconds: float) -> slice:
        return slice(int(np.searchsorted(self.t, self.t[-1] - seconds)), None)

    def frequency(self, part: slice = slice(None)) -> float:
        """From the rising zero crossings of the voltage at the top."""
        t, v = self.t[part], self.vtop[part] - self.vtop[part].mean()
        i = np.flatnonzero((v[:-1] < 0) & (v[1:] >= 0))
        if len(i) < 3:
            return 0.0
        z = t[i] - v[i] * (t[i + 1] - t[i]) / (v[i + 1] - v[i])
        return float((len(z) - 1) / (z[-1] - z[0]))

    def peak(self, part: slice = slice(None)) -> float:
        v = self.vtop[part]
        return float((v.max() - v.min()) / 2)

    def power(self, part: slice) -> dict[str, float]:
        """Mean power in watts over a part of the run."""
        e, t = self.energy[part], self.t[part]
        w = (e[-1] - e[0]) / (t[-1] - t[0])
        return dict(zip(("supply", "transistor", "coils", "bias", "tube"), map(float, w), strict=True))


def simulate(c: Circuit | None = None, time: float = 60e-6, per_period: int = 200, every: int = 4, x0=None) -> Run:
    c = c or Circuit()
    h = 1 / c.coil.f0 / per_period
    x0 = np.zeros(6) if x0 is None else np.asarray(x0, float)
    out, energy, failed = kernel(x0, c.params(), h, round(time / h), every)
    if failed:
        raise RuntimeError(f"Newton's method failed in {failed} steps, use more steps per period")
    t, vc, vb, _, vt, ip, i2, sup, heat = out.T
    return Run(c, t, vc, vb, vt, ip, i2, sup, heat, energy)


def operating_point(c: Circuit) -> np.ndarray:
    """Direct current solution: the point where the circuit would rest if nothing disturbed it."""
    p = c.params()
    f, q, r = np.empty(6), np.empty(6), np.empty(6)
    g, cc, a = np.empty((6, 6)), np.empty((6, 6)), np.empty((6, 6))
    x = np.array([c.vcc / 2, 0.6, 0.6, 0.6, 1e-3, 0.0])
    # a very large step of the implicit method leaves only f(x) = 0
    if _newton(x, np.zeros(6), 1e3, c.vcc, p, f, q, g, cc, a, r) < -1e8:
        raise RuntimeError("no operating point")
    return x


def growth(c: Circuit) -> tuple[float, float]:
    """Small signals around the operating point: growth rate (1/s) and frequency (Hz) of the fastest growing mode."""
    from scipy.linalg import eig

    f, q, g, cc = np.empty(6), np.empty(6), np.empty((6, 6)), np.empty((6, 6))
    system(operating_point(c), c.vcc, c.params(), f, q, g, cc)
    s = eig(-g, cc, right=False)
    s = s[np.isfinite(s) & (np.abs(s.imag) > 1e4)]
    if not len(s):
        return -exp(1), 0.0
    best = s[np.argmax(s.real)]
    return float(best.real), float(abs(best.imag) / (2 * np.pi))
