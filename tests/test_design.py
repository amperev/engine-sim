import json
from dataclasses import replace

import numpy as np
import pytest

from enginesim.catalog import CATALOG
from enginesim.design import even_phases, resize, sequence
from enginesim.head import Head
from enginesim.model import Engine, Run


@pytest.mark.parametrize("dimension", ["bore", "stroke"])
@pytest.mark.parametrize(
    "engine", [Engine(), CATALOG["rb26"].engine, CATALOG["ls3"].engine]
)
def test_target(engine, dimension):
    result = resize(engine, 3.1, dimension)
    assert result.displacement == pytest.approx(3.1)
    assert replace(result, **{dimension: getattr(engine, dimension)}) == engine


@pytest.mark.parametrize("target", [0, -1, 1e10, float("nan")])
def test_unreachable_targets(target):
    with pytest.raises(ValueError):
        resize(Engine(), target, "stroke")


def test_order_round_trip():
    for n in range(1, 33):
        slots = tuple(range(n, 0, -1))
        assert sequence(Engine(phases=even_phases(slots))) == slots
    for order in [(), (1, 1), (2, 3), (0, 1)]:
        with pytest.raises(ValueError):
            even_phases(order)


def test_geometry_replaces_areas_for_entire_event():
    # Below seat saturation, sine-squared lift and manual peak CdA coincide.
    head = Head(intake_lift=8, exhaust_lift=7)
    manual = Engine(
        inlet_area=head.effective_area("intake"),
        outlet_area=head.effective_area("exhaust"),
    )
    a = Run(manual)
    b = Run(Engine(head=head))
    np.testing.assert_array_equal(a.pressure, b.pressure)
    # Same peak intake area, longer seat-limited interval. Sampled gas exchange changes.
    high = Run(Engine(head=replace(head, intake_lift=12)))
    assert high.engine.port_area("intake") == b.engine.port_area("intake")
    assert np.max(abs(high.pressure - b.pressure)) > 0.01
    assert high.closure < 1e-7
    d = high.data
    net = d["heat_j"] - d["wall_j"] + d["enthalpy_j"] - d["work_j"]
    np.testing.assert_allclose(np.diff(d["energy_j"]), net[:-1], atol=1e-10)
    np.testing.assert_allclose(
        np.diff(d["mass_kg"]),
        (d["intake_kg_s"] - d["exhaust_kg_s"])[:-1] / (24 * high.engine.rpm),
        atol=1e-16,
    )


def test_json_head_roundtrip_and_legacy(tmp_path):
    file = tmp_path / "test.json"
    e = Engine(head=Head(intake_count=1))
    e.save(file)
    assert Engine.load(file) == e
    file.write_text("{}")
    assert Engine.load(file) == Engine()
    for head in ({"intake_count": 0}, [], {"exhaust_diameter": 110}):
        file.write_text(json.dumps({"head": head}))
        with pytest.raises((TypeError, ValueError)):
            Engine.load(file)


def test_cli_catalog(tmp_path, monkeypatch, capsys):
    from enginesim.__main__ import main

    monkeypatch.setattr("sys.argv", ["engine-sim", "--list"])
    main()
    output = capsys.readouterr().out
    assert all(x.name in output for x in CATALOG.values())
    path = tmp_path / "ls3.json"
    monkeypatch.setattr(
        "sys.argv", ["engine-sim", "--preset", "ls3", "--save", str(path)]
    )
    main()
    assert Engine.load(path) == CATALOG["ls3"].engine
