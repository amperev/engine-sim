"""Use native kinematics on unmodified measured cylinder pressures."""

import csv
from pathlib import Path

import numpy as np
import pytest

from enginesim import _core
from enginesim.model import Engine

DATA = Path(__file__).resolve().parents[1] / "benchmarks" / "data"


@pytest.mark.parametrize("mp", [1, 10, 34, 41])
def test_work_from_measured_pressures(mp):
    with (DATA / "published.csv").open() as src:
        published = next(row for row in csv.DictReader(src) if int(row["MP"]) == mp)
    e = Engine(bore=71.9, stroke=82, rod=137, compression=11.4, phases=(0,))
    si = e.si()
    with (DATA / "pressure.csv").open() as src:
        samples = [
            (float(row["Crank Angle [deg]"]), float(row[f"MP{mp} [bar]"]))
            for row in csv.DictReader(src)
        ]
    samples.append((360, samples[0][1]))
    assert len(samples) == 3601
    v = np.array([_core.volume(si, a) for a, _ in samples])
    a, p = np.array(samples).T
    for window, name in [(180, "gross"), (360, "net")]:
        use = abs(a) <= window
        imep = np.trapezoid(p[use], v[use]) / np.ptp(v)
        assert imep == pytest.approx(
            float(published[f"IMEP_{name}_mean_bar"]), rel=0.002
        )
