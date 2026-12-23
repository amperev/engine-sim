"""One-variable studies. Recompute a converged cycle at every sampled point."""

from dataclasses import replace

import numpy as np

from .model import FIELDS, Engine, Run

PARAMETERS = {
    key: spec
    for group in FIELDS.values()
    for key, spec in group.items()
    if key
    in (
        "rpm",
        "bore",
        "stroke",
        "rod",
        "compression",
        "burn_start",
        "burn_duration",
        "heat",
        "intake_bar",
        "ivc",
        "evo",
    )
}
METRICS = ("Power · kW", "Torque · N·m", "IMEP · bar", "Peak · bar abs", "Piston · m/s")


class Study:
    """Steady indicated quantities with unchanged boundary assumptions."""

    def __init__(
        self,
        engine: Engine,
        key: str,
        low: float,
        high: float,
        count: int,
        resolution: int = 4,
    ):
        if key not in PARAMETERS:
            raise ValueError("Choose one of " + ", ".join(PARAMETERS))
        _, _, lo, hi, _ = PARAMETERS[key]
        if not lo <= low < high <= hi:
            raise ValueError(f"Use increasing {key} limits within [{lo:g}, {hi:g}]")
        if type(count) is not int or not 2 <= count <= 41:
            raise ValueError("Sample 2 to 41 points")
        self.key = key
        self.engines = []
        rows = []
        for x in np.linspace(low, high, count):
            try:
                e = replace(engine, **{key: float(x)})
                r = Run(e, resolution)
            except (ValueError, RuntimeError) as exc:
                raise ValueError(f"{key} = {x:g} • {exc}") from exc
            self.engines.append(e)
            rows.append(
                (
                    x,
                    r.power,
                    r.torque,
                    r.imep,
                    r.pressure.max(),
                    2 * e.stroke * 1e-3 * e.rpm / 60,
                )
            )
        self.table = np.array(rows)

    def csv(self, path):
        np.savetxt(
            path,
            self.table,
            fmt="%.15g",
            delimiter=",",
            comments="",
            header=f"{self.key},indicated_kw,indicated_nm,imep_bar,peak_bar_abs,mean_piston_m_s",
        )
