import math
from pathlib import Path

import pytest
from mdl_library import load_mdl


def test_paderborn_fault_frequencies():
    mdl = load_mdl(
        Path(__file__).resolve().parent.parent
        / "datasets" / "paderborn" / "paderborn_mdl.yaml"
    )

    bearing = mdl["bearing"]
    shaft = mdl["shaft"]

    frequency = shaft.speed_rpm / 60

    ratio = (
        bearing.ball_d_mm / bearing.pitch_d_mm
        * math.cos(math.radians(bearing.contact_deg or 0))
    )

    bpfo = bearing.n_balls / 2 * frequency * (1 - ratio)
    bpfi = bearing.n_balls / 2 * frequency * (1 + ratio)

    assert bpfo == pytest.approx(76.25, abs=0.2)
    assert bpfi == pytest.approx(123.3, abs=0.5)