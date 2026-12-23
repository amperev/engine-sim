"""Check world coordinates against the native slider-crank for the whole cycle."""

import math

import numpy as np
import pytest

from enginesim import _core
from enginesim.assembly import (
    COPPER,
    CYAN,
    assembly,
    joints,
    mesh,
    roof,
    valve_fraction,
    valves,
)
from enginesim.head import Head
from enginesim.model import PRESETS, Engine, Run
from enginesim.view3d import camera, floor_transform


@pytest.mark.parametrize(
    "e", [*PRESETS.values(), Engine(bank_angle=180, phases=(0, 270.32, 360, 615))]
)
def test_rigid_joints_and_swept_volume(e):
    for angle in range(-360, 361, 5):
        for i, (bank, pin, wrist, rod) in enumerate(joints(e, angle)):
            base = bank[:3, 3]
            crank = pin[:3, 3]
            piston = wrist[:3, 3]
            assert np.linalg.norm(crank - base) == pytest.approx(e.stroke / 2)
            assert np.linalg.norm(piston - crank) == pytest.approx(e.rod)
            assert np.linalg.norm(rod[:3, 3] - crank) < 1e-10
            assert np.linalg.norm((rod @ [0, e.rod, 0, 1])[:3] - piston) < 1e-10
            axis = bank[:3, 1]
            assert np.linalg.norm(np.cross(piston - base, axis)) < 1e-10
            down = e.stroke / 2 + e.rod - (piston - base) @ axis
            v = (
                math.pi
                * (e.bore / 2) ** 2
                * (down + e.stroke / (e.compression - 1))
                * 1e-9
            )
            assert _core.volume(e.si(), angle - e.phases[i]) == pytest.approx(
                v, rel=1e-10
            )


def test_valve_events():
    assert valve_fraction(-360, -360, -135) == 0
    assert valve_fraction(-247.5, -360, -135) == pytest.approx(1)
    assert valve_fraction(0, -360, -135) == 0
    assert valve_fraction(130, 135, 360) == 0
    assert valve_fraction(247.5, 135, 360) == pytest.approx(1)


@pytest.mark.parametrize(
    "angle,port,color", [(-252.5, "intake", CYAN), (247.5, "exhaust", COPPER)]
)
def test_rendered_discs_follow_head_in_bank_space(angle, port, color):
    head = Head(intake_lift=14, exhaust_count=1)
    e = Engine(head=head, bank_angle=90, phases=(0,))
    bank, *_ = next(joints(e, angle))
    radius = getattr(head, port + "_diameter") / 2
    lift = getattr(head, port + "_lift")
    discs = []
    for batch in assembly(Run(e), angle).values():
        for instance in batch:
            if instance[-3:] != color:
                continue
            model = np.array(instance[:16]).reshape(4, 4).T
            if not math.isclose(np.linalg.norm(model[:3, 0]), radius):
                continue
            x, y, z, _ = np.linalg.inv(bank) @ model @ [0, -0.5, 0, 1]
            assert y == pytest.approx(roof(e) - lift)
            discs.append((x, z))
    np.testing.assert_allclose(discs, head.centers(port, e.bore), atol=1e-10)


def test_manual_area_uses_one_schematic_pair():
    e = Engine(head=None)
    intake, exhaust = valves(e, -252.5)
    assert intake[0] == "intake" and intake[-1] == pytest.approx(0.12 * e.bore)
    assert exhaust[0] == "exhaust" and exhaust[-1] == 0


@pytest.mark.parametrize(
    "e", [*PRESETS.values(), Engine(head=Head(), bank_angle=180, phases=(0, 270, 480))]
)
def test_camera_contains_meshes_at_home_and_oblique_angles(e):
    run = Run(e)
    for yaw, pitch, angle, aspect, sleeves in [
        (-0.42, 0.26, 16, 850 / 480, True),
        (1.52, -0.39, -105, 1, False),
        (-0.83, 0.92, 251, 0.8, True),
    ]:
        view, scale = camera(e, yaw, pitch, 1, aspect, (0, 0), sleeves)
        batches = assembly(run, angle, sleeves)
        assert ("spring" in batches) == sleeves
        for kind, batch in batches.items():
            poses = np.array(batch)[:, :16].reshape(-1, 4, 4).transpose(0, 2, 1)
            transforms = view @ poses
            points = mesh(kind)[:, :3].T
            projected = transforms[:, :3, :3] @ points + transforms[:, :3, 3:]
            assert np.max(np.abs(projected) * np.abs(scale)[None, :, None]) < 1, kind


def test_floor_grid_tracks_pan_and_zoom():
    e = Engine()
    view, scale = camera(e, 0.38, 0.52, 1.7, 1.6, (0.16, -0.08))
    point = np.array([120, -0.87 * e.bore, -32, 1])
    ndc = (view @ point)[:3] * scale
    hit = floor_transform(e, view, scale) @ [ndc[0], ndc[1], 1]
    np.testing.assert_allclose(hit[:2] * e.bore, point[[0, 2]])


@pytest.mark.parametrize("kind", ["round", "small", "hex", "spring"])
def test_meshes_face_outward_at_both_detail_levels(kind):
    for compact in (False, True):
        faces = mesh(kind, compact).reshape(-1, 3, 6)
        a, b, c = faces[:, :, :3].transpose(1, 0, 2)
        area = np.cross(b - a, c - a)
        normals = faces[:, :, 3:].mean(axis=1)
        assert np.all((area * normals).sum(axis=1) > 0)
