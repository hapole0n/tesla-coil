"""The questions of the README. Every number in it comes from here and lands in results.json."""

from __future__ import annotations

from dataclasses import replace

import numpy as np

from bldc import Motor, run, torque_ripple

from . import coil as cl
from .circuit import Circuit, growth, simulate
from .coil import Coil
from .field import Field, solve

# what was estimated from the photos or assumed: (lowest, highest)
RANGES = {
    "d": (0.025, 0.040),
    "length": (0.110, 0.190),
    "n1": (2, 5),
    "proximity": (2.0, 4.0),
    "vcc": (4.0, 6.0),
    "lead": (0.1e-6, 0.6e-6),
    "bf": (100.0, 300.0),
}
NOMINAL = Circuit(vcc=5.0)
GLOW = (0.165, 0.288)  # metres of tube that were lit, photo.glow_length() on the picture
P_MAX = 0.625  # W, usual data sheet limit of a 2N2222 in a plastic case (TO-92) at 25 degrees without a heat sink


def settle(c: Circuit, time: float = 60e-6, per_period: int = 400) -> dict[str, float]:
    r = simulate(c, time, per_period)
    end = r.last(time / 5)
    return {"f": r.frequency(end), "v": r.peak(end), **r.power(end)}


def reach(f: Field, volts: float, threshold: float) -> float:
    """Distance above the coil at which the field falls below the threshold (V/m)."""
    d = np.linspace(0.005, 0.5, 991)
    e = f.at(0 * d, f.top + 2 * f.ball + d) * volts
    under = np.flatnonzero(e < threshold)
    return float(d[under[0]]) if len(under) else float(d[-1])


def geometry() -> dict:
    c = NOMINAL.coil
    f = solve(c)
    line = solve(c, profile="line")
    return {
        "inductance_mH": {
            "current sheet": c.ls * 1e3,
            "Wheeler": cl.wheeler(c.d, c.length, c.n) * 1e3,
            "sum over turns": cl.by_loops(c.d, c.length, c.n, c.wire) * 1e3,
        },
        "capacitance_pF": {"Medhurst": c.c_top * 1e12, "field, sine": f.capacitance * 1e12,
                           "field, line": line.capacitance * 1e12},
        "resonance_MHz": c.f0 / 1e6,
        "coupling": c.k,
        "q": float(c.q),
        "wire_mm": c.wire * 1e3,
        "wire_m": float(np.pi * c.d * c.n),
    }


def start() -> dict:
    c = NOMINAL
    out = {}
    for name, x in {
        "as built": c,
        "primary the other way round": c.with_(polarity=-1),
        "without the resistor": c.with_(rbias=1e12),
        "resistor 220 kOhm": c.with_(rbias=220e3),
    }.items():
        g, f = growth(x)
        out[name] = {"growth_per_us": g / 1e6, "f_MHz": f / 1e6, "volts": settle(x)["v"]}
    r = simulate(c, 60e-6, 400, every=2)
    env = np.maximum.accumulate(np.abs(r.vtop))
    final = settle(c)["v"]
    out["time_to_90_percent_us"] = float(r.t[np.argmax(env > 0.9 * final)] * 1e6)
    return out


def ball() -> list[dict]:
    """A metal ball on top, which our coil did not have. Threshold: the field where the light ended in the photo."""
    c = NOMINAL
    bare = solve(c.coil)
    v0 = settle(c)["v"]
    glow = [bare.at(0.0, bare.top + x) * v0 for x in GLOW]
    rows = []
    for radius in (0.0, 0.01, 0.02, 0.03, 0.04):
        f = solve(c.coil.with_(top=radius))
        s = settle(c.with_(c_extra=f.capacitance - bare.capacitance))
        rows.append({
            "diameter_mm": 2000 * radius, "extra_pF": (f.capacitance - bare.capacitance) * 1e12, "f_MHz": s["f"] / 1e6,
            "volts": s["v"], "supply_W": s["supply"],
            "reach_mm": [1e3 * reach(f, s["v"], e) for e in (glow[1], glow[0])],
            "strongest_field_kV_per_mm": float(f.e.max() * s["v"] / 1e6),
        })
    return rows


def tube() -> dict:
    """Field where the light ended, and how far a tube may be if starting needs a stronger field than burning."""
    f, v = solve(NOMINAL.coil), settle(NOMINAL)["v"]
    e = [f.at(0.0, f.top + x) * v for x in GLOW]
    middle = float(np.sqrt(e[0] * e[1]))
    return {
        "lit_mm": [1e3 * x for x in GLOW], "field_V_per_m": [e[1], e[0]], "threshold_V_per_m": middle,
        "reach_mm": {str(k): 1e3 * reach(f, v, k * middle) for k in (1, 2, 3, 5, 10)},
    }


def heat() -> list[dict]:
    rows = []
    for v in (2, 3, 4, 5, 6, 9, 12):
        s = settle(NOMINAL.with_(vcc=float(v)))
        rows.append({"vcc": v, "volts": s["v"], "supply_W": s["supply"], "transistor_W": s["transistor"],
                     "amperes": s["supply"] / v, "times_the_limit": s["transistor"] / P_MAX})
    return rows


def breakdown() -> dict:
    """What the breakdown of the junctions does: highest collector voltage, share of the heat, a weaker transistor."""
    def collector(vcc: float, **k) -> float:
        r = simulate(NOMINAL.with_(vcc=vcc, q=replace(NOMINAL.q, **k)), 60e-6, 400, every=1)
        return float(r.vc.max())

    r = simulate(NOMINAL, 60e-6, 400, every=1)
    end = r.last(12e-6)
    heat, high = r.heat[end], r.vc[end] > 70
    weak = settle(NOMINAL.with_(q=replace(NOMINAL.q, bvcb=40.0)))
    return {
        "collector_V_at_9_V": {
            "as calculated": collector(9.0), "without collector and base": collector(9.0, bvcb=1e4),
            "without both": collector(9.0, bvcb=1e4, bvbe=1e4),
        },
        "share_of_heat_above_70_V": float(heat[high].sum() / heat.sum()),
        "breakdown_at_40_V": {"volts": weak["v"], "transistor_W": weak["transistor"]},
    }


def spread(n: int = 150, seed: int = 2025) -> dict:
    """The same calculation for n coils with dimensions drawn from the ranges. 5, 50 and 95 percent of the results."""
    rng = np.random.default_rng(seed)
    rows = []
    for _ in range(n):
        x = {k: rng.uniform(*v) for k, v in RANGES.items()}
        c = Coil(d=x["d"], length=x["length"], n1=int(rng.integers(RANGES["n1"][0], RANGES["n1"][1] + 1)),
                 proximity=x["proximity"])
        q = Circuit(c, vcc=x["vcc"], lead=x["lead"])
        q = q.with_(q=q.q.__class__(bf=x["bf"]))
        g, _ = growth(q)
        s = settle(q, 40e-6, 200)
        rows.append((c.ls * 1e3, c.c_top * 1e12, s["f"] / 1e6, s["v"] / 1e3, s["transistor"], g / 1e6))
    a = np.array(rows)
    names = ("inductance_mH", "capacitance_pF", "f_MHz", "kilovolts", "transistor_W", "growth_per_us")
    out = {k: [float(x) for x in np.percentile(a[:, i], (5, 50, 95))] for i, k in enumerate(names)}
    out["started"] = int((a[:, 3] > 0.5).sum())
    out["coils"] = n
    return out


def motor() -> dict:
    m = Motor()
    free, loaded = run(m, 0.6), run(m, 0.6, load=1e-3)
    e = free.energy[-1]
    return {
        "assumed": m.__dict__,
        "rpm_free": float(free.rpm[-1]), "rpm_1_mNm": float(loaded.rpm[-1]),
        "start_current_A": float(np.abs(free.i).max()),
        "time_to_90_percent_s": float(free.t[np.argmax(free.w > 0.9 * free.w[-1])]),
        "ripple_free": torque_ripple(free, 0.05), "ripple_1_mNm": torque_ripple(loaded, 0.05),
        "energy_J": {"supply": e[0], "copper": e[1], "shaft": e[2]},
    }


ALL = {"geometry": geometry, "start": start, "tube": tube, "ball": ball, "heat": heat, "breakdown": breakdown,
       "spread": spread, "motor": motor}


def rounded(x):
    """Four digits are more than the model deserves and enough to compare two runs."""
    if isinstance(x, dict):
        return {k: rounded(v) for k, v in x.items()}
    if isinstance(x, list | tuple):
        return [rounded(v) for v in x]
    if isinstance(x, float | np.floating):
        return float(f"{x:.4g}")
    return x
