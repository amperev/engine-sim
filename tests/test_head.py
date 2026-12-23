"""Independent dimensional and geometric checks for parallel poppet valves."""

import math
from dataclasses import FrozenInstanceError
from itertools import combinations

import pytest

from enginesim.head import Head


def test_curtain_limited_port():
    # One 24 mm valve, 5 mm of lift. Curtain stays below the 144π mm² seat.
    head = Head(exhaust_count=1, exhaust_diameter=24, exhaust_lift=5, exhaust_cd=0.5)
    assert head.throat_ratio("exhaust") == pytest.approx(5 / 6)
    assert head.effective_area("exhaust", 0) == 0
    assert head.effective_area("exhaust", 0.25) == pytest.approx(15 * math.pi)
    assert head.effective_area("exhaust") == pytest.approx(60 * math.pi)


def test_seat_restricts_only_the_high_lift_part_of_the_event():
    head = Head()
    peak = 2 * 0.68 * math.pi * 16**2
    assert head.throat_ratio("intake") == pytest.approx(9 / 8)
    assert head.effective_area("intake", 0.5) == pytest.approx(peak * 9 / 16)
    assert head.effective_area("intake", 8 / 9) == pytest.approx(peak)
    assert head.effective_area("intake") == pytest.approx(peak)
    assert head.effective_area("exhaust") == pytest.approx(2 * 0.68 * math.pi * 14**2)


@pytest.mark.parametrize("intakes,exhausts", [(1, 1), (1, 2), (2, 1), (2, 2)])
def test_disc_clearance_in_plan_view(intakes, exhausts):
    head = Head(intake_count=intakes, exhaust_count=exhausts)
    head.validate(80)
    discs = []
    for port, count, radius, sign in (
        ("intake", intakes, 16, -1),
        ("exhaust", exhausts, 14, 1),
    ):
        centers = head.centers(port, 80)
        assert len(centers) == count
        assert sum(z for _, z in centers) == 0
        for center in centers:
            assert center[0] * sign > 0
            assert math.hypot(*center) + radius <= 40 - 1
            discs.append((center, radius))
    for (a, ra), (b, rb) in combinations(discs, 2):
        assert math.dist(a, b) >= ra + rb + 1


def test_two_valve_fit_includes_edge_and_bridge_margins():
    head = Head(intake_count=1, exhaust_count=1)
    # 1 + 32 + 1 + 28 + 1 mm spans the bore exactly.
    head.validate(63)
    assert head.centers("intake", 63) == ((-14.5, 0),)
    assert head.centers("exhaust", 63) == ((16.5, 0),)
    with pytest.raises(ValueError, match="cannot fit"):
        head.validate(62.99)


def test_row_fit_and_combined_fit_are_distinct_checks():
    with pytest.raises(ValueError, match="intake row"):
        Head().validate(66)
    with pytest.raises(ValueError, match="Valve rows"):
        Head().validate(76)


@pytest.mark.parametrize(
    "name,value",
    [
        ("intake_count", True),
        ("intake_count", 2.0),
        ("intake_count", 0),
        ("exhaust_count", 3),
        ("intake_diameter", 0),
        ("exhaust_diameter", math.inf),
        ("exhaust_lift", 29),
        ("intake_lift", 0),
        ("exhaust_lift", math.nan),
        ("intake_cd", 0),
        ("intake_cd", 1.01),
        ("exhaust_cd", "0.5"),
    ],
)
def test_invalid_inputs_identify_the_field(name, value):
    with pytest.raises(ValueError, match=name):
        Head(**{name: value})


@pytest.mark.parametrize("bad", [math.nan, math.inf, True, "1", -1])
def test_invalid_arguments(bad):
    with pytest.raises(ValueError, match="Bore"):
        Head().validate(bad)
    with pytest.raises(ValueError, match="fraction"):
        Head().effective_area("intake", bad)


def test_head_is_immutable_and_rejects_unknown_ports_and_excess_lift_fraction():
    head = Head()
    with pytest.raises(FrozenInstanceError):
        head.intake_cd = 0.5
    with pytest.raises(ValueError, match="port"):
        head.throat_ratio("inlet")
    with pytest.raises(ValueError, match="port"):
        head.effective_area("outlet")
    with pytest.raises(ValueError, match="port"):
        head.centers("fuel", 86)
    with pytest.raises(ValueError, match="fraction"):
        head.effective_area("exhaust", 1.001)
