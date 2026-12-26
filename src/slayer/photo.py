"""What the photo of 3 June 2025 says: how far along the tube the light reaches, and how far that is from the coil."""

from __future__ import annotations

import numpy as np

# ends of the axis of the glass in docs/diary/2025-06-03_tube_glows.jpg (pixels, x and y) and width of the tube there
NEAR, FAR = np.array([659.0, 1118.0]), np.array([77.0, 732.0])
WIDTH_NEAR, WIDTH_FAR = 50.0, 39.0
# tubes with 26 mm diameter are sold as 438 mm (15 W) and 590 mm (18 W), the photos do not decide which one it is
TUBE_LENGTHS = (0.438, 0.590)
TUBE_DIAMETER = 0.026


def profile(picture: np.ndarray, half: int = 12) -> tuple[np.ndarray, np.ndarray]:
    """Mean colour along the axis of the tube. Returns the position in pixels and RGB."""
    from scipy.ndimage import map_coordinates

    length = float(np.hypot(*(FAR - NEAR)))
    u = (FAR - NEAR) / length
    s, w = np.arange(0, length), np.arange(-half, half + 1)
    p = NEAR + s[:, None, None] * u + w[None, :, None] * np.array([-u[1], u[0]])
    a = np.asarray(picture, float)
    rgb = [map_coordinates(a[..., k], [p[..., 1], p[..., 0]], order=1).mean(1) for k in range(3)]
    return s, np.stack(rgb, 1)


def glow_end(picture: np.ndarray) -> tuple[float, float]:
    """Share of the length at which the green light has fallen by 25 % and by 75 % of the way from bright to dark."""
    s, rgb = profile(picture)
    g = np.convolve(rgb[:, 1], np.ones(9) / 9, "same")
    bright, dark = np.median(g[120:230]), np.median(g[450:650])
    level = (g - dark) / (bright - dark)
    past = np.arange(len(s)) > 150
    share = np.array([s[np.argmax(past & (level < x))] for x in (0.75, 0.25)])
    # the far end is smaller in the picture, so one pixel is more millimetres there
    def real(x):
        return x / WIDTH_NEAR + (1 / WIDTH_FAR - 1 / WIDTH_NEAR) * x * x / (2 * s[-1])

    return float(real(share[0]) / real(s[-1])), float(real(share[1]) / real(s[-1]))


def glow_length(picture: np.ndarray) -> tuple[float, float]:
    """Shortest and longest length of the lit part in metres, for both kinds of tube."""
    lo, hi = glow_end(picture)
    return lo * TUBE_LENGTHS[0], hi * TUBE_LENGTHS[1]
