from pathlib import Path

import numpy as np
import pytest

from slayer import photo
from slayer.experiments import GLOW, RANGES, spread

PICTURE = Path(__file__).parents[1] / "docs" / "diary" / "2025-06-03_tube_glows.jpg"


def test_length_of_the_light():
    image = pytest.importorskip("PIL.Image")
    lo, hi = photo.glow_length(np.asarray(image.open(PICTURE).convert("RGB")))
    assert (lo, hi) == pytest.approx(GLOW, abs=0.001)


def test_every_coil_of_the_range_starts():
    s = spread(12)
    assert s["started"] == s["coils"] == 12
    assert all(a <= b for a, b in RANGES.values())
