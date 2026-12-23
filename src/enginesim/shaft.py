"""Cycle-averaged single-shaft experiment, independent from the Qt event loop."""

import math
from dataclasses import replace

import numpy as np
from scipy.integrate import cumulative_trapezoid, solve_ivp

from .acoustics import RATE, sweep_audio
from .model import Engine, Run


def integrate(rpm, torque, start, inertia, constant, quadratic, seconds):
    """Torque in N·m, inertia in kg m². Quadratic load is given at start rpm."""
    if (
        not all(
            math.isfinite(x) and x >= 0 for x in (inertia, constant, quadratic, seconds)
        )
        or inertia == 0
        or not 0 < seconds <= 30
    ):
        raise ValueError("Use positive inertia, nonnegative loads and 0–30 seconds")
    factor = 30 / math.pi

    def rhs(t, y):
        n = y[0]
        return [
            (np.interp(n, rpm, torque) - constant - quadratic * (n / start) ** 2)
            * factor
            / inertia
        ]

    def boundary(t, y):
        return min(y[0] - rpm[0], rpm[-1] - y[0])

    boundary.terminal = True
    boundary.direction = -1
    sol = solve_ivp(
        rhs,
        (0, seconds),
        [start],
        rtol=1e-8,
        atol=1e-8,
        events=boundary,
        dense_output=True,
        max_step=0.01,
    )
    if not sol.success or sol.t[-1] < 0.02:
        raise ValueError(
            "Shaft left the speed map too quickly. Check load and inertia."
        )
    t = np.linspace(0, sol.t[-1], math.ceil(sol.t[-1] * 2000) + 1)
    return t, sol.sol(t)[0], sol.status == 1


class Shaft:
    def __init__(
        self,
        engine: Engine,
        inertia,
        constant=0.0,
        quadratic=0.0,
        seconds=4.0,
        resolution=4,
    ):
        self.engine = engine
        grid = engine.rpm * np.linspace(0.5, 2, 13)
        self.speeds = np.unique(np.clip(grid, 100, 18000))
        points = [Run(replace(engine, rpm=float(n)), resolution) for n in self.speeds]
        torque = np.array([p.torque for p in points])
        self.flows = np.array([p.flow for p in points])
        self.time, self.rpm, self.limited = integrate(
            self.speeds, torque, engine.rpm, inertia, constant, quadratic, seconds
        )
        self.torque = np.interp(self.rpm, self.speeds, torque)
        self.load = constant + quadratic * (self.rpm / engine.rpm) ** 2
        self.cycles = cumulative_trapezoid(self.rpm / 120, self.time, initial=0)
        self.energy = 0.5 * inertia * (self.rpm * math.pi / 30) ** 2

    def audio(self):
        # A half-second of constant-speed pre-roll and tail protect against
        # circular convolution at the record boundaries. Integrate phase, never
        # multiply instantaneous speed by absolute time.
        e = self.engine
        pad = RATE // 2
        t = np.arange(-pad, round(self.time[-1] * RATE) + pad) / RATE
        n = np.interp(t, self.time, self.rpm)
        phase = np.interp(t, self.time, self.cycles)
        phase += (np.minimum(0, t) + np.maximum(0, t - self.time[-1])) * n / 120
        m = self.flows.shape[1]
        sample = (phase * m - 0.5) % m
        j = np.floor(sample).astype(int)
        k = np.searchsorted(self.speeds, n).clip(1, len(self.speeds) - 1)
        frac = (n - self.speeds[k - 1]) / (self.speeds[k] - self.speeds[k - 1])

        def at(i):
            return self.flows[i, j % m] * (1 - (sample - j)) + self.flows[
                i, (j + 1) % m
            ] * (sample - j)

        flow = at(k - 1) * (1 - frac) + at(k) * frac
        return sweep_audio(
            flow,
            pad,
            e.pipe_length,
            e.pipe_diameter / 2000,
            e.exhaust_k,
            m * self.rpm.min() / 240,
        )

    def csv(self, path):
        np.savetxt(
            path,
            np.column_stack(
                (self.time, self.rpm, self.torque, self.load, self.cycles, self.energy)
            ),
            delimiter=",",
            comments="",
            header="time_s,rpm,indicated_nm,load_nm,cycles,kinetic_j",
        )
