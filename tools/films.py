"""Pictures of the README, all drawn from the simulation. python tools/films.py [banner start ball motor charts]"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy.signal import hilbert

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "tools" / "style"), str(ROOT / "src")]
import ostre  # noqa: E402
from okna import BLACK, GOLD, GREEN, NAVY, RED, SCOPE, SHADOW, WHITE, Box, font  # noqa: E402

from slayer import experiments as ex  # noqa: E402
from slayer.circuit import simulate  # noqa: E402
from slayer.field import Field, solve  # noqa: E402

OUT = ROOT / "docs" / "assets"
PHOTO = ROOT / "docs" / "diary" / "2025-06-03_tube_glows.jpg"
R = json.loads((ROOT / "results.json").read_text(encoding="utf-8")) if (ROOT / "results.json").exists() else {}
AMBER, SKY = (255, 176, 64), (110, 200, 255)
ANGLE = np.radians(33.6)  # of the tube, as in the photo
LENGTH, THICK = 0.438, 0.026

STOPS = np.array([(6, 24, 32), (8, 44, 62), (8, 70, 92), (10, 100, 120), (20, 136, 140), (70, 176, 150),
                  (160, 210, 130), (242, 220, 110), (255, 246, 214)], float)


def colours(e: np.ndarray) -> np.ndarray:
    """Four bands of colour per decade from 100 V/m to 100 kV/m."""
    x = np.clip((np.log10(np.maximum(e, 1.0)) - 2) / 3, 0, 1)
    x = np.floor(x * 12) / 12 * (len(STOPS) - 1)
    i = np.minimum(x.astype(int), len(STOPS) - 2)
    return STOPS[i] + (STOPS[i + 1] - STOPS[i]) * (x - i)[..., None]


class Scene:
    """Side view of the coil with the field, w x h real pixels, z from 0 (floor) to `height` metres."""

    def __init__(self, f: Field, w: int, h: int, height=0.50, right=0.12):
        self.f, self.w, self.h, self.k = f, w, h, h / height
        self.x0 = right - w / self.k
        x = self.x0 + (np.arange(w) + 0.5) / self.k
        z = (h - np.arange(h) - 0.5) / self.k
        xx, zz = np.meshgrid(x, z)
        self.e = f.at(xx, zz)
        self.d = 0.032

    def p(self, x, z):
        return (x - self.x0) * self.k, self.h - z * self.k

    def draw(self, volts: float, phase: float, threshold: float, gap: float | None, label=True) -> Image.Image:
        """volts: amplitude, phase: -1 to 1, gap: metres between the coil and the tube, None = no tube."""
        a = colours(self.e * volts * abs(phase))
        im = Image.fromarray(a.astype(np.uint8))
        edge = self.e * volts > threshold
        ring = edge ^ np.asarray(Image.fromarray(edge).filter(ImageFilter.MinFilter(3)))
        px = np.asarray(im).copy()
        px[ring] = GOLD
        im = Image.fromarray(px)
        if gap is not None:
            im = self.tube(im, volts, threshold, gap)
        self.coil(im)
        if label:
            ImageDraw.Draw(im).text((8, self.h - 34), "simulation", font=font("ui", 24), fill=(150, 190, 190))
        return im

    def tube(self, im, volts, threshold, gap):
        u = np.array([-np.cos(ANGLE), np.sin(ANGLE)])
        nrm = np.array([u[1], -u[0]])
        a = np.array([-0.012, self.f.top + 2 * self.f.ball + 0.016]) + u * gap
        s = np.linspace(0, LENGTH, 220)
        pts = a + s[:, None] * u
        e = self.f.at(pts[:, 0], pts[:, 1]) * volts / threshold
        lit = np.clip((e - 0.85) / 0.35, 0, 1) * np.clip(0.72 + 0.12 * e, 0, 1)
        dark, light = np.array([112, 116, 118.0]), np.array([206, 253, 255.0])
        halo = Image.new("RGB", im.size)
        hd, d = ImageDraw.Draw(halo), ImageDraw.Draw(im)
        half = nrm * THICK / 2
        for i in range(len(s) - 1):
            q = [self.p(*(pts[j] + sg * half)) for j, sg in ((i, 1), (i + 1, 1), (i + 1, -1), (i, -1))]
            d.polygon(q, fill=tuple((dark + (light - dark) * lit[i]).astype(int)))
            if lit[i] > 0:
                hd.polygon(q, fill=tuple((np.array([60, 150, 170]) * lit[i]).astype(int)))
        for t0, t1 in ((-0.004, 0.012), (LENGTH - 0.012, LENGTH + 0.004)):
            d.polygon([self.p(*(a + t * u + sg * half)) for t, sg in ((t0, 1), (t1, 1), (t1, -1), (t0, -1))],
                      fill=(176, 172, 160), outline=(90, 88, 80))
        glow = np.asarray(halo.filter(ImageFilter.GaussianBlur(14)), float)
        return Image.fromarray(np.clip(np.asarray(im, float) + glow * 1.1, 0, 255).astype(np.uint8))

    def coil(self, im):
        d = ImageDraw.Draw(im)
        b, t, a = self.f.base, self.f.top, self.d / 2

        def rect(x0, x1, z0, z1, fill):
            p, q = self.p(x0, z1), self.p(x1, z0)
            d.rectangle([p[0], p[1], q[0], q[1]], fill=fill)
        rect(-a + 0.001, a - 0.001, 0, t + 0.012, (214, 214, 208))
        for i in range(12):  # copper with the light from the left
            x = -a + self.d * i / 12
            c = np.array([196, 110, 48.0]) * (0.62 + 0.5 * np.sin(np.pi * (i + 1.5) / 13))
            rect(x, x + self.d / 12, b, t, tuple(np.clip(c, 0, 255).astype(int)))
        for z in np.arange(b, t, 0.0045):
            p, q = self.p(-a, z), self.p(a, z)
            d.line([p, q], fill=(120, 62, 28))
        rect(-a - 0.0025, a + 0.0025, b, b + 0.011, (40, 70, 190))
        if self.f.ball:
            r = self.f.ball
            for i in range(10):
                c = 130 + 11 * i
                rr = r * (1 - i / 11)
                ox = -r * 0.3 * i / 11
                p, q = self.p(ox - rr, t + r - ox + rr), self.p(ox + rr, t + r - ox - rr)
                d.ellipse([p[0], p[1], q[0], q[1]], fill=(c, c, c + 6))
        d.line([self.p(self.x0, 0.0015), self.p(1, 0.0015)], fill=(90, 84, 74), width=3)


class Strobe:
    """Picks the moments of a simulation at which the voltage has the wanted phase, like a stroboscope.

    The simulation has 100 samples per period."""

    def __init__(self, run):
        self.t, self.v = run.t, run.vtop
        a = hilbert(run.vtop - np.convolve(run.vtop, np.ones(100) / 100, "same"))
        self.amp = np.abs(a)
        self.phase = np.unwrap(np.angle(a))

    def at(self, t: float, phase: float):
        """Index of the sample next to t where the phase is `phase` (radians)."""
        i = int(np.searchsorted(self.t, t))
        want = self.phase[min(i, len(self.t) - 1)]
        want = want + (phase - want) % (2 * np.pi)
        j = int(np.searchsorted(self.phase[i:], want)) + i
        return min(j, len(self.t) - 1)


def scope(s, b: Box, t, ys, t1, lo, hi, now=None, nx=10, ny=6, grid=True):
    """Traces up to the time `now`. ys: list of (values, colour). Drawn as an envelope, so fast swings stay visible."""
    if grid:
        s.scope_grid(b, nx, ny)
    for y, colour in ys:
        n = int(np.searchsorted(t, min(t1, now if now is not None else t1)))
        x = b.x + np.round(t[:n] / t1 * (b.w - 1)).astype(int)
        yy = b.b - 1 - np.round((np.clip(y[:n], lo, hi) - lo) / (hi - lo) * (b.h - 1)).astype(int)
        prev = None
        cols = np.unique(x)
        if n > 1 and n < 3 * len(cols):  # few samples: a plain line
            s.d.line(list(zip(x.tolist(), yy.tolist(), strict=True)), fill=colour)
            continue
        swings = np.count_nonzero(np.diff(np.sign(y[:n] - y[:n].mean()))) / 2 if n > 9 else 0
        wide = swings > len(cols) / 6  # less than six columns for one swing: show the envelope
        for col in cols:
            part = yy[np.abs(x - col) <= 2] if wide else yy[x == col]
            top, bottom = int(part.min()), int(part.max())
            if prev is not None:
                top, bottom = min(top, prev[1]), max(bottom, prev[0])
            s.d.line([(int(col), top), (int(col), bottom)], fill=colour)
            prev = int(part.min()), int(part.max())


def banner():
    f, c = solve(ex.NOMINAL.coil), ex.NOMINAL
    r = simulate(c, 30e-6, 400, every=4)
    st, th = Strobe(r), R["tube"]["threshold_V_per_m"]
    base = ostre.Ostry(840, 280)
    x = base.window(8, 8, 240, 238, "tesla-coil", "tesla", menu=["File", "View", "Help"],
                    status=["Student club", "June 2025"])
    base.text(x.x + 9, x.y + 6, "Tesla coil", "h1", NAVY)
    base.lines(x.x + 10, x.y + 52, ["One transistor, one resistor,", "about 400 turns of wire,",
                                    "and a lamp without a cable."], "lead", step=19)
    for i, (ik, tx) in enumerate([("camera_photo", "the photo: our coil, 2025"),
                                  ("scope", "the rest: calculated, 2026")]):
        base.icon(ik, x.x + 10, x.b - 44 + i * 20, 16)
        base.text(x.x + 32, x.b - 42 + i * 20, tx)
    ph = base.window(254, 14, 184, 232, "photo_2025.jpg", "camera_photo", active=False)
    b = Box(ph.x + 1, ph.y + 1, ph.w - 2, ph.h - 2)
    im = Image.open(PHOTO)
    base.foto(b, ostre.kadr(im, b.w, b.h, .47, .44, 1.13))
    w = base.window(444, 8, 390, 238, "field.exe", "tesla")
    fb, sb = Box(w.x + 1, w.y + 1, 238, w.h - 2), Box(w.x + 243, w.y + 1, w.w - 244, 118)
    info = Box(sb.x, sb.b + 4, sb.w, w.b - sb.b - 5)
    sc = Scene(f, 2 * fb.w, 2 * fb.h, height=0.45, right=0.075)
    frames, fps = [], 10
    n1, n2, n3 = 26, 30, 16
    for i in range(n1 + n2 + n3):
        s = base.copy()
        s.taskbar([("tesla", "tesla-coil"), ("camera_photo", "photo_2025.jpg"), ("tesla", "field.exe")], "03.06.2025",
                  active=2)
        t = 14e-6 * min(1.0, i / n1) if i < n1 else 20e-6
        j = st.at(max(t, 3e-7), i * 2 * np.pi / 9)
        gap = 0.40 if i < n1 else 0.40 * (1 - np.clip((i - n1) / n2, 0, 1)) ** 1.3
        s.foto(fb, sc.draw(st.amp[j], np.cos(st.phase[j]), th, gap))
        scope(s, sb, r.t, [(r.vtop, GREEN)], 14e-6, -5200, 5200, now=t if i < n1 else 1, nx=7)
        s.text(sb.x + 5, sb.y + 3, "voltage at the top", "small", GREEN)
        s.text(sb.r - 4, sb.b - 14, "14 us", "small", (120, 170, 170), anchor="ra")
        s.sunken(info)
        v = st.amp[j]
        s.text(info.x + 8, info.y + 7, f"{v / 1000:.1f} kV", "h2", NAVY)
        s.text(info.x + 8, info.y + 35, f"{r.frequency(r.last(5e-6)) / 1e6:.2f} MHz from {c.vcc:.0f} V", "ui")
        s.text(info.x + 8, info.y + 53, f"tube at {gap * 100:.0f} cm", "uib" if gap < 0.2 else "ui")
        frames.append(s.gotowa())
    frames = frames[-12:] + frames[:-12]  # a still picture shows the lit tube
    print("banner", ostre.zapisz(frames, OUT / "banner.webp", 1000 // fps, 84) // 1024, "KB")


def schematic(s, b: Box, top: float, scale: float, ip: float, i2: float, move1: float, move2: float, texts: dict):
    """The circuit with moving points for the currents. move1, move2: charge that has flowed, in steps of the points."""
    d, ox, oy = s.d, b.x, b.y
    s.rect(b, WHITE)

    def line(*p, c=BLACK, w=1):
        d.line([(ox + x, oy + y) for x, y in p], fill=c, width=w)

    warm, blue = (196, 98, 30), (40, 70, 190)
    line((70, 26), (188, 26))
    s.text(ox + 70, oy + 9, texts["supply"], "uib", RED)
    line((70, 26), (70, 62))
    d.rectangle([ox + 62, oy + 62, ox + 78, oy + 108], outline=BLACK)
    s.text(ox + 16, oy + 78, "22 kOhm", "small")
    line((70, 108), (70, 270), (262, 270), (262, 236))
    line((70, 184), (152, 184))
    line((152, 166), (152, 202), w=3)
    line((152, 176), (188, 156), (188, 122))
    line((152, 192), (188, 212), (188, 240))
    d.polygon([(ox + 188, oy + 212), (ox + 178, oy + 211), (ox + 183, oy + 203)], fill=BLACK)
    d.ellipse([ox + 138, oy + 152, ox + 202, oy + 216], outline=SHADOW)
    s.text(ox + 92, oy + 204, "2N2222", "small")
    for k, w in enumerate((22, 14, 6)):
        line((188 - w // 2, 240 + 4 * k), (188 + w // 2, 240 + 4 * k))
    line((188, 26), (188, 56))
    for k in range(3):  # primary
        d.arc([ox + 178, oy + 56 + 22 * k, ox + 200, oy + 78 + 22 * k], -90, 90, fill=blue, width=3)
    for k in range(24):  # secondary, the colour shows the voltage along the wire
        y = oy + 236 - 8 * k
        v = np.sin(np.pi / 2 * (k + 1) / 24) * top / scale
        c = np.array(warm) * (1 - abs(v)) + np.array((214, 32, 32) if v > 0 else (24, 90, 214)) * abs(v)
        d.line([(ox + 238, y), (ox + 286, y - 5)], fill=tuple(c.astype(int)), width=3)
    v = top / scale
    rad = int(5 + 13 * abs(v))
    c = (214, 32, 32) if v > 0 else (24, 90, 214)
    for q, mix in ((rad, .75), (int(rad * .65), .45), (4, 0)):
        f = tuple(int(255 * mix + x * (1 - mix)) for x in c)
        d.ellipse([ox + 262 - q, oy + 40 - q, ox + 262 + q, oy + 40 + q], fill=f)
    # points that move with the current
    up = [(188, 26), (188, 156), (152, 176), (152, 192), (188, 212), (188, 240)]
    loop = [(152, 184), (70, 184), (70, 270), (262, 270), (262, 236)]
    for path, move, cur, big in ((up, move1, ip, 2.0), (loop, move2, i2, .12)):
        p = np.array(path, float)
        seg = np.hypot(*np.diff(p, axis=0).T)
        far = np.concatenate([[0], np.cumsum(seg)])
        n = int(min(4, 2 + 3 * abs(cur) / big))
        if abs(cur) < big / 60:
            continue
        for a in np.arange((move * 16) % 16, far[-1], 16):
            x, y = np.interp(a, far, p[:, 0]), np.interp(a, far, p[:, 1])
            d.ellipse([ox + x - n, oy + y - n, ox + x + n, oy + y + n], fill=RED if path is up else blue)
    for (x, y), t in texts["at"]:
        s.text(ox + x, oy + y, t, "monob", NAVY)


def start():
    """First the whole start, then two periods of the steady state in slow motion."""
    c = ex.NOMINAL
    r = simulate(c, 40e-6, 400, every=4)
    st, scale = Strobe(r), 4500.0
    q1, q2 = np.cumsum(r.ip) * r.t[1], np.cumsum(r.is_) * r.t[1]
    base = ostre.Ostry(840, 400)
    w1 = base.window(8, 8, 326, 356, "circuit", "tesla", status=["simulation", "points: current"])
    w2 = base.window(342, 8, 490, 356, "oscilloscope", "scope", status=["simulation, 400 steps per period"])
    cb = Box(w1.x + 1, w1.y + 1, w1.w - 2, w1.h - 2)
    boxes = [Box(w2.x + 46, w2.y + 4 + k * 100, w2.w - 50, 92) for k in range(3)]
    names = (("top of the coil, V", GREEN, r.vtop, -5000, 5000, (4000, 0, -4000)),
             ("collector, V", AMBER, r.vc, -20, 90, (80, 40, 0)), ("base, V", SKY, r.vb, -12, 8, (5, 0, -10)))
    period = 1 / r.frequency(r.last(8e-6))
    t0, t_end = 30e-6, 18e-6
    frames = []
    n1, n2 = 34, 56
    for i in range(n1 + n2):
        s = base.copy()
        s.taskbar([("tesla", "circuit"), ("scope", "oscilloscope")], "simulation", active=1)
        slow = i >= n1
        now = t0 + (i - n1) / n2 * 2 * period if slow else t_end * (i + 1) / n1
        j = int(np.searchsorted(r.t, now)) if slow else st.at(now, i * 2 * np.pi / 7)
        for b, (name, colour, y, lo, hi, marks) in zip(boxes, names, strict=True):
            if slow:
                m = (r.t >= t0) & (r.t <= t0 + 2 * period)
                scope(s, b, r.t[m] - t0, [(y[m], tuple(v // 3 for v in colour))], 2 * period, lo, hi)
                scope(s, b, r.t[m] - t0, [(y[m], colour)], 2 * period, lo, hi, now=now - t0, grid=False)
                x = b.x + int((now - t0) / (2 * period) * (b.w - 1))
                s.d.line([(x, b.y), (x, b.b - 1)], fill=(180, 210, 214))
            else:
                scope(s, b, r.t, [(y, colour)], t_end, lo, hi, now=now)
            for v in marks:
                yy = b.b - 1 - int((v - lo) / (hi - lo) * (b.h - 1))
                s.text(b.x - 4, yy - 6, str(v), "small", anchor="ra")
            s.rect(Box(b.x + 3, b.y + 3, s.width(name, "small") + 6, 13), SCOPE)
            s.text(b.x + 6, b.y + 3, name, "small", colour)
        b = boxes[0]
        label = f"two periods, {2e6 * period:.2f} us" if slow else f"start, {t_end * 1e6:.0f} us"
        s.rect(Box(b.r - s.width(label) - 9, b.y + 3, s.width(label) + 6, 14), SCOPE)
        s.text(b.r - 6, b.y + 3, label, "ui", GOLD, anchor="ra")
        schematic(s, cb, r.vtop[j], scale, r.ip[j], r.is_[j], q1[j] / 6e-9, q2[j] / 6e-10, {
            "supply": f"+{c.vcc:.0f} V", "at": [((122, 124), f"{r.ip[j]:5.2f} A"), ((78, 164), f"{r.vb[j]:5.1f} V"),
                                               ((214, 4), f"{r.vtop[j]:6.0f} V")]})
        frames.append(s.gotowa())
    print("start", ostre.zapisz(frames, OUT / "start.webp", 100, 80) // 1024, "KB")


def ball():
    rows = R["ball"]
    th = R["tube"]["threshold_V_per_m"]
    base = ostre.Ostry(840, 372)
    scenes, boxes, bare = [], [], solve(ex.NOMINAL.coil)
    for k, (x, radius, title) in enumerate(((8, 0.0, "as we built it"), (424, 0.04, "with a metal ball, 8 cm"))):
        coil = ex.NOMINAL.coil.with_(top=radius)
        f = solve(coil)
        kv, mhz = rows[4 * k]["volts"] / 1000, rows[4 * k]["f_MHz"]
        w = base.window(x, 8, 408, 328, title, "tesla", active=k == 1,
                        status=[f"{kv:.1f} kV", f"{mhz:.2f} MHz", "simulation"])
        b = Box(w.x + 1, w.y + 1, w.w - 2, w.h - 2)
        r = simulate(ex.NOMINAL.with_(c_extra=f.capacitance - bare.capacitance), 40e-6, 400, every=4)
        scenes.append((Scene(f, 2 * b.w, 2 * b.h, height=0.56, right=0.17), Strobe(r)))
        boxes.append(b)
    frames = []
    for i in range(66):
        s = base.copy()
        s.taskbar([("tesla", "as we built it"), ("tesla", "with a ball")], "simulation", active=1)
        gap = 0.42 * (1 - np.clip((i - 6) / 44, 0, 1)) ** 1.2
        for b, (sc, st) in zip(boxes, scenes, strict=True):
            j = st.at(30e-6, i * 2 * np.pi / 9)
            s.foto(b, sc.draw(st.amp[j], np.cos(st.phase[j]), th, gap, label=False))
        frames.append(s.gotowa())
    print("ball", ostre.zapisz(frames, OUT / "ball.webp", 100, 84) // 1024, "KB")


def motor():
    import film

    from bldc import Motor, run
    from bldc.motor import MINUS, PLUS, sector

    m = Motor()
    r = run(m, 0.045, every=10)
    phases = ((208, 32, 32), (30, 140, 60), (40, 70, 200))
    base = ostre.Ostry(840, 372)
    w1 = base.window(8, 8, 330, 328, "motor", "motor", status=["simulation", "values assumed, not measured"])
    w2 = base.window(346, 8, 486, 328, "currents", "scope", active=False, status=["simulation"])
    cb = Box(w1.x + 1, w1.y + 1, w1.w - 2, w1.h - 2)
    b1 = Box(w2.x + 40, w2.y + 4, w2.w - 44, 168)
    b2 = Box(w2.x + 40, b1.b + 8, b1.w, w2.b - b1.b - 12)
    frames = []
    n = 90
    for i in range(n):
        j = int((i + 1) / n * (len(r.t) - 1))
        s = base.copy()
        s.taskbar([("motor", "motor"), ("scope", "currents")], "simulation", active=0)
        s.rect(cb, WHITE)
        cx, cy, d = cb.x + cb.w // 2, cb.y + 142, s.d

        def poly(a, r0, r1, half, fill, cx=cx, cy=cy, d=d, outline=BLACK):
            u, v = np.array([np.cos(a), -np.sin(a)]), np.array([np.sin(a), np.cos(a)])
            p = [np.array([cx, cy]) + u * rr + v * hh for rr, hh in ((r0, half), (r1, half), (r1, -half), (r0, -half))]
            d.polygon([tuple(q) for q in p], fill=fill, outline=outline)
        el = r.theta[j] * m.pairs
        sec = sector(el)
        for k in range(6):  # bolts with a coil each, opposite ones belong to one phase
            a, ph = k * np.pi / 3, k % 3
            poly(a, 62, 128, 8, (176, 180, 186))
            poly(a, 126, 134, 15, (150, 154, 160))
            share = min(1.0, abs(r.i[j, ph]) / 1.6)
            on = np.array(phases[ph]) * share + np.array((214, 196, 176)) * (1 - share)
            poly(a, 74, 118, 17, tuple(on.astype(int)))
            u = np.array([np.cos(a), -np.sin(a)])
            t = np.array([cx, cy]) + u * 96
            sign = "+" if ph == PLUS[sec] else "-" if ph == MINUS[sec] else ""
            s.text(int(t[0]), int(t[1]) - 7, "ABC"[ph] + sign, "uib", WHITE if share > .4 else BLACK, anchor="ma")
        d.ellipse([cx - 56, cy - 56, cx + 56, cy + 56], fill=(96, 100, 108), outline=BLACK)
        for k in range(2 * m.pairs):  # north on the axis of phase A means that its back voltage is zero
            a = -(r.theta[j] - np.pi / m.pairs) + k * np.pi / m.pairs
            deg = np.degrees(a)
            d.pieslice([cx - 54, cy - 54, cx + 54, cy + 54], deg - 38, deg + 38,
                       fill=RED if k % 2 == 0 else (40, 70, 200))
        d.ellipse([cx - 30, cy - 30, cx + 30, cy + 30], fill=(196, 200, 206), outline=BLACK)
        field = sum(r.i[j, k] * np.exp(1j * k * 2 * np.pi / 3) for k in range(3))
        if abs(field) > 0.2:
            for turn in (0, np.pi):  # two pairs of poles: the field has two axes
                a = (np.angle(field) + 2 * turn) / 2
                e = np.array([cx + 50 * np.cos(a), cy - 50 * np.sin(a)])
                d.line([(cx, cy), tuple(e)], fill=GOLD, width=5)
                for sg in (2.6, -2.6):
                    d.line([tuple(e), (e[0] + 14 * np.cos(a + sg), e[1] - 14 * np.sin(a + sg))], fill=GOLD, width=5)
        s.text(cb.x + 8, cb.b - 18, f"{r.t[j] * 1000:4.1f} ms", "monob", NAVY)
        s.text(cb.r - 8, cb.b - 18, f"{r.rpm[j]:5.0f} rpm", "monob", NAVY, anchor="ra")
        lines = [(r.i[:, k], c) for k, c in enumerate(((255, 96, 96), GREEN, SKY))]
        scope(s, b1, r.t, lines, r.t[-1], -2, 2, now=r.t[j])
        scope(s, b2, r.t, [(r.torque * 1000, AMBER)], r.t[-1], 0, 16, now=r.t[j], ny=4)
        for b, marks, lo, hi, name, colour in ((b1, (1.5, 0, -1.5), -2, 2, "phases A, B, C, amperes", (190, 214, 216)),
                                               (b2, (12, 6, 0), 0, 16, "torque, mN m", AMBER)):
            for v in marks:
                s.text(b.x - 4, b.b - 7 - int((v - lo) / (hi - lo) * (b.h - 1)), f"{v:g}", "small", anchor="ra")
            s.rect(Box(b.x + 3, b.y + 3, s.width(name, "small") + 6, 13), SCOPE)
            s.text(b.x + 6, b.y + 3, name, "small", colour)
        frames.append(s)
    film.save_gif(frames, OUT / "motor.gif", 80)
    print("motor", (OUT / "motor.gif").stat().st_size // 1024, "KB")


def spice_data():
    """One run of ngspice, kept in data/ so that the comparison can be drawn without the program."""
    from slayer.spice import run

    a = run(ex.NOMINAL, 40e-6)
    t = np.concatenate([np.arange(2e-6, 6e-6, 4e-9), np.arange(38e-6, 38.9e-6, 1e-9)])
    rows = np.stack([t * 1e6] + [np.interp(t, a[:, 0], a[:, k]) for k in (1, 2, 3)], 1)
    np.savetxt(ROOT / "data" / "ngspice.csv", rows,
               fmt=["%.3f", "%.1f", "%.2f", "%.2f"], delimiter=",", header="t_us,top_V,collector_V,base_V", comments="")


def charts():
    from wykres import GOLD as G
    from wykres import NAVY as N
    from wykres import RED as RR
    from wykres import TEAL as TT
    from wykres import okno, plt

    from slayer import photo

    # the photo along the tube, below it the calculated field
    im = Image.open(PHOTO).convert("RGB")
    s, rgb = photo.profile(np.asarray(im))
    u = (photo.FAR - photo.NEAR) / np.hypot(*(photo.FAR - photo.NEAR))
    corner = photo.NEAR - 60 * u - 75 * np.array([-u[1], u[0]])
    size = (2 * (int(s[-1]) + 90), 300)
    strip = im.transform(size, Image.AFFINE, (u[0] / 2, -u[1] / 2, corner[0], u[1] / 2, u[0] / 2, corner[1]),
                         resample=Image.BICUBIC)
    fig, ax = plt.subplots(3, 1, figsize=(8.2, 6.0), height_ratios=(1.62, 1.5, 1.5))
    ax[0].imshow(np.asarray(strip), extent=(-60, s[-1] + 30, -75, 75), aspect="auto", interpolation="lanczos")
    ax[0].set_yticks([])
    ax[0].grid(False)
    ax[0].set_title("The photo of June 2025, turned so that the tube lies flat. The coil is on the left")
    g = np.convolve(rgb[:, 1], np.ones(9) / 9, "same")
    ax[1].plot(s[6:-6], g[6:-6], color=TT)
    ax[1].set_ylabel("green, 0 to 255")
    ax[1].set_title("Brightness along the tube, read from the photo")
    lo, hi = photo.glow_end(np.asarray(im))
    f, v = solve(ex.NOMINAL.coil), R["start"]["as built"]["volts"]
    real = s / photo.WIDTH_NEAR + (1 / photo.WIDTH_FAR - 1 / photo.WIDTH_NEAR) * s * s / (2 * s[-1])
    for length, style in zip(photo.TUBE_LENGTHS, ("-", "--"), strict=True):
        d = real / real[-1] * length
        e = f.at(0 * d, f.top + 0.01 + d) * v / 1000
        ax[2].semilogy(s, e, style, color=N, label=f"tube of {length * 1000:.0f} mm")
    share = real / real[-1]
    for a in ax[1:]:
        a.axvspan(s[np.argmax(share >= lo)], s[np.argmax(share >= hi)], color=G, alpha=.45, lw=0)
        a.set_xlim(-60, s[-1] + 30)
    ax[2].set_ylabel("kV/m")
    ax[2].set_xlabel("position along the tube, pixels of the photo. Gold: here the light ends")
    ax[2].set_title("Field of the coil at the same places, calculated for 5 V")
    ax[2].legend()
    okno(fig, OUT / "glow.png", "glow.csv", "lamp", status=["photo: 2025", "field: simulation"])

    # own integrator and ngspice
    a = np.loadtxt(ROOT / "data" / "ngspice.csv", delimiter=",", skiprows=1)
    r = simulate(ex.NOMINAL, 40e-6, 1000, every=2)
    fig, ax = plt.subplots(2, 2, figsize=(8.2, 4.4), sharey="row")
    for k, (t0, t1) in enumerate(((2.0, 6.0), (38.0, 38.9))):
        m, q = (r.t * 1e6 >= t0) & (r.t * 1e6 <= t1), (a[:, 0] >= t0) & (a[:, 0] <= t1)
        for row, (own, col, name) in enumerate(((r.vtop / 1000, 1, "top, kV"), (r.vc, 2, "collector, V"))):
            div = 1000 if row == 0 else 1
            ax[row, k].plot(a[q, 0], a[q, col] / div, color=G, lw=4.5, label="ngspice")
            ax[row, k].plot(r.t[m] * 1e6, own[m], color=N, lw=1.1, label="this program")
            ax[row, 0].set_ylabel(name)
        ax[1, k].set_xlabel("time, us")
    ax[0, 0].set_title("The start")
    ax[0, 1].set_title("After 38 us")
    ax[0, 0].legend(loc="upper left")
    okno(fig, OUT / "ngspice.png", "ngspice.csv", "scope", status=["simulation", "the same circuit in two programs"])

    h = R["heat"]
    fig, ax = plt.subplots(1, 2, figsize=(8.2, 3.2))
    v = [x["vcc"] for x in h]
    ax[0].plot(v, [x["volts"] / 1000 for x in h], "o-", color=N)
    ax[0].set(xlabel="supply, V", ylabel="kV", title="Voltage at the top", ylim=(0, None))
    ax[1].plot(v, [x["transistor_W"] for x in h], "o-", color=RR)
    ax[1].axhline(ex.P_MAX, color=TT, ls="--")
    ax[1].text(6.2, ex.P_MAX + .25, f"allowed all the time: {ex.P_MAX} W", color=TT)
    ax[1].set(xlabel="supply, V", ylabel="W", title="Heat in the transistor", ylim=(0, None))
    okno(fig, OUT / "heat.png", "heat.csv", "chart", status=["simulation", "plastic case, no heat sink, 25 degrees"])


def main():
    for name in sys.argv[1:] or ("banner", "start", "ball", "motor", "charts"):
        globals()[name]()


if __name__ == "__main__":
    main()
