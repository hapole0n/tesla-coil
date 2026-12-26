"""slayer coil | start | tube | ball | heat | breakdown | spread | motor | spice | results"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from . import experiments as ex
from .circuit import growth, simulate
from .coil import Coil


def compare() -> dict:
    """Own integrator against ngspice, the same circuit and the same start."""
    from .spice import run

    c = ex.NOMINAL
    a, r = run(c, 40e-6), simulate(c, 40e-6, 1000, every=5)
    v = np.interp(r.t, a[:, 0], a[:, 1])
    r2 = simulate(c, 40e-6, 1000, every=5)
    r2.vtop = v
    first, end = r.t < 8e-6, r.last(10e-6)
    return {
        "first_8us_rms_percent": float(100 * np.sqrt(np.mean((r.vtop - v)[first] ** 2)) / np.abs(v[first]).max()),
        "volts": {"own": r.peak(end), "ngspice": r2.peak(end)},
        "f_MHz": {"own": r.frequency(end) / 1e6, "ngspice": r2.frequency(end) / 1e6},
    }


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(prog="slayer", description="Miniature Tesla coil with one transistor, calculated")
    sub = p.add_subparsers(dest="what", required=True)
    c = sub.add_parser("coil", help="a coil with your dimensions")
    c.add_argument("--diameter", type=float, default=32, help="mm")
    c.add_argument("--length", type=float, default=150, help="mm")
    c.add_argument("--turns", type=int, default=400)
    c.add_argument("--primary", type=int, default=3, help="turns of the primary")
    c.add_argument("--supply", type=float, default=5, help="V")
    c.add_argument("--resistor", type=float, default=22, help="kOhm")
    for name, f in ex.ALL.items():
        sub.add_parser(name, help=(f.__doc__ or name).splitlines()[0])
    sub.add_parser("spice", help="comparison with ngspice, has to be installed")
    r = sub.add_parser("results", help="calculates everything and writes results.json")
    r.add_argument("--out", type=Path, default=Path("results.json"))
    a = p.parse_args(argv)
    if a.what == "coil":
        coil = Coil(d=a.diameter / 1e3, length=a.length / 1e3, n=a.turns, n1=a.primary)
        x = ex.NOMINAL.with_(coil=coil, vcc=a.supply, rbias=a.resistor * 1e3)
        s = ex.settle(x)
        out = {"inductance_mH": coil.ls * 1e3, "capacitance_pF": coil.c_top * 1e12, "resonance_MHz": coil.f0 / 1e6,
               "coupling": coil.k, "growth_per_us": growth(x)[0] / 1e6, "oscillates_at_MHz": s["f"] / 1e6,
               "volts_at_the_top": s["v"], "supply_W": s["supply"], "transistor_W": s["transistor"]}
    elif a.what == "results":
        out = {k: f() for k, f in ex.ALL.items()}
        try:
            out["spice"] = compare()
        except FileNotFoundError:
            old = json.loads(a.out.read_text(encoding="utf-8")) if a.out.exists() else {}
            out["spice"] = old.get("spice")
        a.out.write_text(json.dumps(ex.rounded(out), indent=1) + "\n", encoding="utf-8", newline="\n")
    else:
        out = compare() if a.what == "spice" else ex.ALL[a.what]()
    print(json.dumps(ex.rounded(out), indent=1))


if __name__ == "__main__":
    main()
