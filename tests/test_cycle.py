import math
from dataclasses import replace

import numpy as np
import pytest

from enginesim import _core
from enginesim.model import PRESETS, Engine, Run, phased

R = 8314.46261815324 / (0.79 * 28.014 + 0.21 * 31.998)


@pytest.mark.parametrize(
    "temp,cp,h",
    [(300, 1011.41984271, 1871.04355004), (2200, 1271.52635983, 2221229.883084)],
)
def test_nasa9_vs_cantera(temp, cp, h):
    assert _core.cp(temp) == pytest.approx(cp, rel=1e-9)
    assert _core.enthalpy(temp) == pytest.approx(h, rel=1e-9)
    assert (
        _core.enthalpy(temp + 0.01) - _core.enthalpy(temp - 0.01)
    ) / 0.02 == pytest.approx(cp)


def test_geometry_and_rod_obliquity():
    engine = Engine(bore=90, stroke=100, rod=160, compression=12, phases=(0,))
    si = engine.si()
    swept = math.pi * 0.045**2 * 0.1
    assert _core.volume(si, 0) == pytest.approx(swept / 11)
    assert _core.volume(si, 180) == pytest.approx(12 * swept / 11)
    assert _core.volume(si, 90) > swept * (0.5 + 1 / 11)
    assert _core.volume(si, 90) == pytest.approx(_core.volume(si, -90))
    assert engine.displacement == pytest.approx(swept * 1000)


def test_sonic_limit():
    choked = _core.flux(1e5, 1e4, 300)
    assert choked == pytest.approx(233, rel=0.01)
    assert _core.flux(1e5, 5e4, 300) == choked
    assert 0 < _core.flux(1e5, 9e4, 300) < choked
    assert _core.flux(1e5, 1e5, 300) == 0


@pytest.mark.parametrize(
    "ratio,temp,p", [(10, 727.60942516, 2425364.7505), (18, 894.59557855, 5367573.4713)]
)
def test_isentropic_compression_vs_cantera(ratio, temp, p):
    e = Engine(compression=ratio, phases=(0,), heat_transfer=False)
    v = e.displacement * 1e-3 * ratio / (ratio - 1)
    initial = {
        "start": -180,
        "end": 180,
        "mass": 1e5 * v / (R * 300),
        "pressure": 1e5,
        "heat": 0,
    }
    errors = []
    for steps in (1, 4, 16):
        q, _, _ = _core.run(e.si(), steps, initial)
        peak = q[180 * steps]
        errors.append(abs(peak[3] - temp))
        assert abs(q[:, 8].sum()) < 0.05
        assert np.ptp(q[:, 4]) == 0
    assert peak[2] == pytest.approx(p, rel=1e-6)
    assert errors[-1] / temp < 1e-6
    assert 12 < errors[0] / errors[1] < 20
    assert 12 < errors[1] / errors[2] < 20


@pytest.mark.parametrize("e", PRESETS.values())
def test_periodicity_and_conservation(e):
    r = Run(e)
    t = r.data
    dt = 1 / (4 * 6 * e.rpm)
    assert r.closure < 1e-7 and r.cycles > 1
    np.testing.assert_allclose(
        np.diff(t["mass_kg"]),
        dt * (t["intake_kg_s"] - t["exhaust_kg_s"])[:-1],
        atol=1e-16,
    )
    change = t["heat_j"] - t["wall_j"] + t["enthalpy_j"] - t["work_j"]
    np.testing.assert_allclose(np.diff(t["energy_j"]), change[:-1], atol=1e-10)
    np.testing.assert_allclose(
        t["mass_kg"] * R * t["temperature_k"],
        t["volume_m3"] * t["pressure_pa"],
        rtol=1e-12,
    )
    # Independent endpoint quadrature, instead of internal midpoint pressure.
    w = np.trapezoid(t["pressure_pa"], t["volume_m3"]) * len(e.phases)
    assert w == pytest.approx(r.work, rel=5e-5)
    assert r.gas_torque.mean() == pytest.approx(r.torque)
    assert 1000 * r.power == pytest.approx(r.torque * e.rpm * math.pi / 30)
    assert r.work > 0
    assert Run(e, 8).work == pytest.approx(r.work, rel=2e-4)


def test_motored_and_reverse_flow():
    r = Run(Engine(heat=0))
    assert r.torque < 0
    assert r.data["exhaust_kg_s"].min() < 0
    assert r.data["intake_kg_s"].min() < 0
    assert not r.data["heat_j"].any()


def test_prescribed_burn_and_adiabatic_switch():
    e = Engine(heat_transfer=False)
    s = {"start": -120, "end": 120, "mass": 0.0005, "pressure": 1.2e5, "heat": 650}
    data, _, _ = _core.run(e.si(), 4, s)
    assert data[:, 9].sum() == pytest.approx(s["heat"])
    assert not data[:, 10].any()
    assert np.all(data[data[:, 0] < e.burn_start, 9] == 0)
    assert np.all(data[data[:, 0] >= e.burn_start + e.burn_duration, 9] == 0)


def test_fractional_phasing_and_acoustic_decoupling():
    assert np.allclose(phased(np.array([1.0, 0, 0, 0]), (90,)), [0.5, 0.5, 0, 0])
    e = Engine(phases=(0, 197.3, 435))
    a, b = Run(e), Run(replace(e, pipe_length=2.4))
    assert a.torque == b.torque
    assert a.flow.sum() == pytest.approx(3 * a.data["exhaust_kg_s"].sum())
    assert np.linalg.norm(a.audio() - b.audio()) > 1


@pytest.mark.parametrize(
    "bad",
    [
        {"phases": []},
        {"phases": [-1]},
        {"phases": [720]},
        {"rpm": 0},
        {"bore": math.nan},
        {"stroke": 100, "rod": 50},
        {"heat": -1},
        {"burn_duration": 140, "evo": 90},
        {"rpm": True},
    ],
)
def test_invalid_inputs(bad):
    with pytest.raises(ValueError):
        Engine(**bad)


def test_exports(tmp_path):
    e = Engine(phases=(0, 270), heat_transfer=False)
    e.save(tmp_path / "build.json")
    assert Engine.load(tmp_path / "build.json") == e
    r = Run(e)
    r.csv(tmp_path / "trace.csv")
    csv = np.genfromtxt(tmp_path / "trace.csv", names=True, delimiter=",")
    assert csv.shape == (2881,)
    assert csv["total_gas_torque_nm"][:-1].mean() == pytest.approx(r.torque)
    assert csv["angle_deg"][-1] == 360
