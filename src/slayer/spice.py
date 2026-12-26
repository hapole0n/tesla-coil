"""The same circuit for ngspice, an independent program, to check the own integrator."""

from __future__ import annotations

import shutil
import subprocess
import tempfile
from pathlib import Path

import numpy as np

from .circuit import VT, Circuit


def netlist(c: Circuit, time: float, step: float, out: str = "out.txt") -> str:
    k, q = c.coil, c.q
    lp = k.lp + c.lead
    couple = c.polarity * k.m / (lp * k.ls) ** 0.5
    # resistance of the base, breakdown and the small leakage are outside the model of the transistor, so all of it is visible
    return f"""* slayer exciter
VCC s 0 PWL(0 0 {c.ramp:.9g} {c.vcc:.9g})
VP s p0 0
RP p0 p1 {k.rp:.9g}
LP p1 c {lp:.9g} IC=0
CC c 0 {c.cc:.9g} IC=0
RB s b {c.rbias:.9g}
CB b 0 {c.cb:.9g} IC=0
RBB b i {q.rb:.9g}
Q1 c i 0 QN
BE i 0 I = -1m*exp(min(40, -(V(i)+{q.bvbe})/{2 * VT:.9g}))
BC c i I = 1m*exp(min(40, (V(c)-V(i)-{q.bvcb})/{2 * VT:.9g}))
VS b l0 0
RS l0 l1 {k.rs:.9g}
LS l1 t {k.ls:.9g} IC=0
K1 LP LS {couple:.9g}
CT t 0 {k.c_top + c.c_tube:.9g} IC=0
.model QN NPN(IS={q.is_} BF={q.bf} BR={q.br} VAF={q.vaf} IKF={q.ikf} CJE={q.cje} CJC={q.cjc} VJE={q.vj} VJC={q.vj}
+ MJE={q.mj} MJC={q.mj} TF={q.tf} TR={q.tr})
.options reltol=1e-5 abstol=1e-10 vntol=1e-7 chgtol=1e-17 method=gear maxord=2 rshunt=1e12
.temp 27
.control
set wr_singlescale
set noaskquit
tran {step:.6g} {time:.6g} 0 {step:.6g} uic
wrdata {out} v(t) v(c) v(b) i(vp) i(vs)
quit
.endc
.end
"""


def run(c: Circuit, time: float = 30e-6, per_period: int = 400, program: str | None = None) -> np.ndarray:
    """Columns: t, top, collector, base, primary current, secondary current."""
    program = program or shutil.which("ngspice")
    if not program:
        raise FileNotFoundError("ngspice is not installed")
    with tempfile.TemporaryDirectory() as d:
        Path(d, "coil.cir").write_text(netlist(c, time, 1 / c.coil.f0 / per_period), encoding="ascii")
        r = subprocess.run([program, "-b", "coil.cir"], cwd=d, capture_output=True, text=True, timeout=600)
        out = Path(d, "out.txt")
        if not out.exists():
            raise RuntimeError(r.stdout[-2000:] + r.stderr[-2000:])
        return np.loadtxt(out)
