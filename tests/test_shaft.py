import math

import numpy as np
import pytest

from enginesim.model import Engine
from enginesim.shaft import Shaft, integrate


def test_uniform_acceleration_and_speed_limit():
    t, n, stop = integrate([1000, 5000], [10, 10], 2000, 2, 3, 0, 2)
    assert not stop
    np.testing.assert_allclose(n, 2000 + 7 / 2 * t * 30 / math.pi)
    t, n, stop = integrate([1000, 5000], [10, 10], 2000, 2, 500, 0, 2)
    assert stop and n[-1] == pytest.approx(1000)
    assert t[-1] == pytest.approx(1000 * math.pi / 30 * 2 / 490)


def test_propeller_coast_down():
    t, n, stop = integrate([1000, 5000], [0, 0], 2000, 0.5, 0, 30, 2)
    assert not stop
    np.testing.assert_allclose(
        n, 2000 / (1 + 30 * t / (0.5 * 2000 * math.pi / 30)), rtol=1e-7
    )


def test_shaft_work_and_audio(tmp_path):
    s = Shaft(Engine(), 0.7, 85, 12)
    work = np.trapezoid((s.torque - s.load) * s.rpm * math.pi / 30, s.time)
    assert work == pytest.approx(s.energy[-1] - s.energy[0], rel=1e-6)
    assert not s.limited and s.rpm[-1] > s.rpm[0]
    assert s.cycles[-1] == pytest.approx(np.trapezoid(s.rpm / 120, s.time))
    sound = s.audio()
    assert len(sound) == 4 * 48000
    assert np.max(np.abs(sound)) == pytest.approx(0.8)
    s.csv(tmp_path / "test.csv")
    tab = np.loadtxt(tmp_path / "test.csv", delimiter=",", skiprows=1)
    np.testing.assert_allclose(tab[:, 1], s.rpm)
