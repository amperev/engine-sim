"""Check the named examples against the displacement records in docs/catalog.md."""

from dataclasses import replace

import numpy as np
import pytest

from enginesim.assembly import joints
from enginesim.catalog import CATALOG
from enginesim.model import Engine, Run

# Published cc, bank angle, firing sequence by one-based simulator slot.
REFERENCE = {
    "2jz": (2997, 0, "153624"),
    "rb26": (2568, 0, "153624"),
    "k20": (1998, 0, "1342"),
    "4g63": (1997, 0, "1342"),
    "ej257": (2457, 180, "1324"),
    "s54": (3246, 0, "153624"),
    "ls3": (6162, 90, "18726543"),
    "coyote": (4951, 90, "21873654"),
    "f136": (4497, 90, "21658743"),
    "vr6": (2792, 15, "153624"),
}


def test_catalog_coverage():
    assert CATALOG.keys() == REFERENCE.keys()
    assert len({example.name for example in CATALOG.values()}) == len(REFERENCE)


@pytest.mark.parametrize("slug", REFERENCE)
def test_geometry_and_firing(slug):
    cc, angle, sequence = REFERENCE[slug]
    e = CATALOG[slug].engine
    # Published figures can be truncated or rounded to whole cc.
    assert e.displacement * 1000 == pytest.approx(cc, abs=1)
    assert e.bank_angle == angle
    assert sorted(e.phases) == list(range(0, 720, 720 // len(sequence)))
    assert [e.phases.index(p) + 1 for p in sorted(e.phases)] == list(map(int, sequence))


@pytest.mark.parametrize("slug", REFERENCE)
def test_common_conditions_and_periodic_run(slug):
    e = CATALOG[slug].engine
    assert e == replace(
        Engine(),
        bore=e.bore,
        stroke=e.stroke,
        rod=e.rod,
        compression=e.compression,
        bank_angle=e.bank_angle,
        phases=e.phases,
    )
    run = Run(e)
    assert run.closure < 1e-7
    assert np.isfinite(run.gas_torque).all()
    assert np.isfinite(run.flow).all()


@pytest.mark.parametrize("slug", ["ls3", "coyote", "f136"])
def test_v8_pair_orientations(slug):
    # Adjacent slots have separate axial stations but parallel crank throws.
    pins = [pin[1:3, 3] for _, pin, _, _ in joints(CATALOG[slug].engine, 0)]
    np.testing.assert_allclose(pins[::2], pins[1::2], atol=1e-10)
