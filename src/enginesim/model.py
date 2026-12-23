"""User-facing inputs, SI boundary, trace assembly and export."""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from . import _core, acoustics
from .head import Head

# Groups, labels, units, inclusive bounds and editor increments.
FIELDS = {
    "Operating point": {
        "rpm": ("Speed", "rpm", 100, 18000, 30),
        "heat": ("Released heat", "MJ/kg air", 0, 3.2, 0.05),
        "burn_start": ("Burn start", "° ATDC", -60, 50, 1),
        "burn_duration": ("Burn duration", "°", 5, 140, 1),
        "wall_k": ("Wall", "K", 250, 900, 5),
    },
    "Geometry": {
        "bore": ("Bore", "mm", 20, 1200, 1),
        "stroke": ("Stroke", "mm", 10, 3500, 1),
        "rod": ("Connecting rod", "mm", 10, 7000, 1),
        "bank_angle": ("Bank angle", "°", 0, 180, 5),
        "compression": ("Compression", ": 1", 2, 35, 0.1),
    },
    "Gas exchange": {
        "intake_bar": ("Inlet absolute", "bar", 0.2, 6, 0.05),
        "intake_k": ("Inlet", "K", 220, 700, 5),
        "exhaust_bar": ("Outlet absolute", "bar", 0.5, 6, 0.05),
        "exhaust_k": ("Outlet / pipe", "K", 250, 1600, 10),
        "inlet_area": ("Inlet CdA", "mm²", 1, 500000, 10),
        "outlet_area": ("Outlet CdA", "mm²", 1, 500000, 10),
        "ivc": ("Intake closes", "° ABDC", 0, 90, 1),
        "evo": ("Exhaust opens", "° BBDC", 0, 90, 1),
    },
    "Acoustics": {
        "pipe_length": ("Length", "m", 0.05, 30, 0.05),
        "pipe_diameter": ("Inner diameter", "mm", 5, 1500, 1),
    },
}


@dataclass(frozen=True)
class Engine:
    rpm: float = 3000
    heat: float = 2.3
    burn_start: float = -15
    burn_duration: float = 48
    wall_k: float = 450
    bore: float = 86
    stroke: float = 86
    rod: float = 143
    bank_angle: float = 0
    compression: float = 10.5
    intake_bar: float = 1
    intake_k: float = 305
    exhaust_bar: float = 1.05
    exhaust_k: float = 770
    inlet_area: float = 850
    outlet_area: float = 650
    ivc: float = 35
    evo: float = 45
    pipe_length: float = 1.5
    pipe_diameter: float = 60
    phases: tuple[float, ...] = (0, 540, 180, 360)
    heat_transfer: bool = True
    head: Head | None = None

    def __post_init__(self):
        for group in FIELDS.values():
            for key, (_, unit, low, high, _) in group.items():
                v = getattr(self, key)
                if type(v) not in (float, int) or not low <= v <= high:
                    raise ValueError(f"{key} must be in [{low}, {high}] {unit}")
        if self.head is not None:
            if not isinstance(self.head, Head):
                raise TypeError("Expected a Head or null")
            self.head.validate(self.bore)
        if type(self.heat_transfer) is not bool:
            raise ValueError("heat_transfer must be true or false")
        if self.rod <= self.stroke / 2:
            raise ValueError("Rod length must exceed half the stroke")
        if self.burn_start + self.burn_duration > 180 - self.evo:
            raise ValueError("Burn must finish before exhaust opens")
        if (
            not isinstance(self.phases, (list, tuple))
            or not 1 <= len(self.phases) <= 32
        ):
            raise ValueError("Specify 1–32 cylinder phases")
        if any(type(x) not in (int, float) or not 0 <= x < 720 for x in self.phases):
            raise ValueError("TDC phases must be in [0, 720) degrees")
        object.__setattr__(self, "phases", tuple(self.phases))

    @property
    def displacement(self):
        """Whole engine displacement, litres."""
        return math.pi * self.bore**2 * self.stroke * len(self.phases) / 4e6

    def port_area(self, port):
        """Peak effective flow area (mm²). Manual areas are retained when the head is active."""
        if self.head is not None:
            return self.head.effective_area(port)
        return {"intake": self.inlet_area, "exhaust": self.outlet_area}[port]

    def si(self):
        return {
            "bore": self.bore / 1000,
            "stroke": self.stroke / 1000,
            "rod": self.rod / 1000,
            "rpm": self.rpm,
            "compression": self.compression,
            "intake_pa": self.intake_bar * 1e5,
            "intake_k": self.intake_k,
            "exhaust_pa": self.exhaust_bar * 1e5,
            "exhaust_k": self.exhaust_k,
            "inlet_area": self.port_area("intake") * 1e-6,
            "intake_ratio": self.head.throat_ratio("intake") if self.head else 1.0,
            "outlet_area": self.port_area("exhaust") * 1e-6,
            "exhaust_ratio": self.head.throat_ratio("exhaust") if self.head else 1.0,
            "intake_close": self.ivc - 180,
            "exhaust_open": 180 - self.evo,
            "heat_per_kg": self.heat * 1e6,
            "burn_start": self.burn_start,
            "burn_duration": self.burn_duration,
            "wall_k": self.wall_k,
            "heat_transfer": self.heat_transfer,
        }

    def save(self, path):
        Path(path).write_text(
            json.dumps(asdict(self), indent=2) + "\n", encoding="utf8"
        )

    @classmethod
    def load(cls, path):
        data = json.loads(Path(path).read_text(encoding="utf8"))
        if not isinstance(data, dict):
            raise TypeError("Expected a JSON object with engine settings")
        if data.get("head") is not None:
            if not isinstance(data["head"], dict):
                raise TypeError("Head settings must be a JSON object")
            data["head"] = Head(**data["head"])
        return cls(**data)


PRESETS = {
    "Road · Inline 4": Engine(),
    "Road · 270° twin": Engine(
        bore=80,
        stroke=68,
        rod=124,
        compression=11.5,
        rpm=4200,
        phases=(0, 270),
        pipe_length=0.85,
        pipe_diameter=48,
    ),
    "Road · 90° V8": Engine(
        bore=94,
        stroke=90,
        rod=152,
        compression=11,
        rpm=2400,
        bank_angle=90,
        phases=(0, 450, 270, 360, 630, 180, 540, 90),
        pipe_diameter=80,
    ),
    "Truck · Inline 6": Engine(
        bore=130,
        stroke=160,
        rod=255,
        compression=16.5,
        rpm=1500,
        intake_bar=2.0,
        exhaust_bar=1.6,
        intake_k=330,
        heat=1.7,
        burn_start=-8,
        burn_duration=65,
        inlet_area=1700,
        outlet_area=1500,
        phases=(0, 480, 240, 600, 120, 360),
        pipe_length=3.2,
        pipe_diameter=110,
    ),
    "Marine · Inline 6": Engine(
        bore=320,
        stroke=400,
        rod=800,
        compression=15,
        rpm=720,
        intake_bar=2.6,
        intake_k=330,
        exhaust_bar=2.2,
        exhaust_k=680,
        heat=1.5,
        burn_start=-6,
        burn_duration=58,
        inlet_area=10000,
        outlet_area=8600,
        phases=(0, 480, 240, 600, 120, 360),
        pipe_length=6.0,
        pipe_diameter=340,
    ),
}

COLUMNS = (
    "angle_deg",
    "volume_m3",
    "pressure_pa",
    "temperature_k",
    "mass_kg",
    "energy_j",
    "intake_kg_s",
    "exhaust_kg_s",
    "work_j",
    "heat_j",
    "wall_j",
    "enthalpy_j",
)


def phased(values, phases):
    """Sum periodic signals with fractional sample delays. No duplicated endpoint."""
    result = np.zeros_like(values, dtype=float)
    for phase in phases:
        shift = phase * len(values) / 720
        whole = int(shift)
        frac = shift - whole
        result += (
            np.roll(values, whole) * (1 - frac) + np.roll(values, whole + 1) * frac
        )
    return result


class Run:
    def __init__(self, engine: Engine, resolution=4):
        self.engine = engine
        trace, self.cycles, self.closure = _core.run(engine.si(), resolution, None)
        self.data = dict(zip(COLUMNS, trace.T, strict=True))
        self.angle = self.data["angle_deg"]
        self.pressure = self.data["pressure_pa"] / 1e5
        self.volume = self.data["volume_m3"] * 1e6
        self.work = self.data["work_j"].sum() * len(engine.phases)
        self.torque = self.work / (4 * math.pi)
        self.power = self.work * engine.rpm / 120000
        self.imep = self.work / (100 * engine.displacement)
        self.flow = phased(self.data["exhaust_kg_s"][:-1], engine.phases)
        # Gas torque above a constant crankcase pressure. Interval averages.
        dv = np.diff(self.data["volume_m3"])
        gas_work = self.data["work_j"][:-1] - 101325 * dv
        self.gas_torque = phased(gas_work, engine.phases) * len(dv) / (4 * math.pi)

    def audio(self, seconds=4):
        e = self.engine
        return acoustics.render(
            self.flow,
            e.rpm,
            e.pipe_length,
            e.pipe_diameter / 2000,
            e.exhaust_k,
            seconds,
        )

    def csv(self, path):
        cols = dict(self.data)
        cols["total_exhaust_kg_s"] = np.r_[self.flow, 0]
        cols["total_gas_torque_nm"] = np.r_[self.gas_torque, 0]
        np.savetxt(
            path,
            np.column_stack(list(cols.values())),
            delimiter=",",
            header=",".join(cols),
            comments="",
            fmt="%.12g",
        )
