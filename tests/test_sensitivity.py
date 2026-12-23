"""The measured outputs used for scoring must never become burn-law inputs."""

import csv
import io
import math

import numpy as np
import pytest

from benchmarks import predict, rwth, sensitivity


@pytest.fixture(scope="module")
def cases():
    return {(row["mp"], row["case"]): row for row in sensitivity.audit()}


def quantile(fraction):
    """Inverse of normalized Wiebe progress, expressed as fraction of duration."""
    return (-math.log1p(fraction * math.expm1(-5)) / 5) ** (1 / 3)


@pytest.mark.parametrize("mp", rwth.POINTS)
def test_burn_inputs_and_resolution(cases, mp):
    base = cases[mp, "baseline"]
    assert base["rmse_bar"] == pytest.approx(predict.predict(mp)["rmse_bar"], abs=1e-10)
    assert abs(cases[mp, "half_step"]["rmse_bar"] - base["rmse_bar"]) < 2e-5
    assert base["initial_air_model_k"] > base["initial_h2_air_check_k"] > 300
    for name, options in sensitivity.CASES.items():
        row = cases[mp, name]
        duration = options.get("duration", 48)
        start = rwth.inputs(mp)["spark_deg"] + options.get("delay", 0)
        assert row["ca50_deg"] == pytest.approx(
            start + duration * quantile(0.5), abs=0.002
        )
        assert row["ca10_90_deg"] == pytest.approx(
            duration * (quantile(0.9) - quantile(0.1)), abs=0.004
        )
        assert abs(row["balance_j"]) < 1e-8


def test_measured_burn_angles_excluded_from_model(monkeypatch):
    original = rwth.experiment
    before = predict.simulate(1)

    def altered(mp):
        row, data = original(mp)
        for k in row:
            if k.startswith("POST_"):
                row[k] += 50
        # Also change the pressure after initialization, leaving inputs identical.
        return row, [(a, p * 1.1 if a > rwth.START else p) for a, p in data]

    monkeypatch.setattr(rwth, "experiment", altered)
    np.testing.assert_array_equal(predict.simulate(1), before)


def test_energy_and_csv(cases):
    stream = io.StringIO()
    sensitivity.write(stream, list(cases.values()))
    stream.seek(0)
    rows = list(csv.DictReader(stream))
    assert len(rows) == len(rwth.POINTS) * len(sensitivity.CASES)
    assert all(float(r["rmse_bar"]) > 0 for r in rows)
    for heat in (np.array([0.0, 0.0]), np.array([-1.0, 2.0, 0.0])):
        with pytest.raises(ValueError):
            sensitivity.heat_angles(np.arange(len(heat)), heat)
