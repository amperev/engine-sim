"""Parallel poppet valves for one cylinder. Dimensions in mm, areas in mm²."""

import math
from dataclasses import dataclass

_GAP = 1.0  # Minimum disc-to-disc and disc-to-wall distance in plan view.


@dataclass(frozen=True)
class Head:
    """One row of identical valves per port. Call validate for a specific bore."""

    intake_count: int = 2
    intake_diameter: float = 32
    intake_lift: float = 9
    intake_cd: float = 0.68
    exhaust_count: int = 2
    exhaust_diameter: float = 28
    exhaust_lift: float = 8
    exhaust_cd: float = 0.68

    def __post_init__(self):
        for port in ("intake", "exhaust"):
            count, diameter, lift, cd = self._valves(port)
            if type(count) is not int or count not in (1, 2):
                raise ValueError(f"{port}_count must be an integer, 1 or 2")
            if type(diameter) not in (int, float) or not 1 <= diameter <= 1200:
                raise ValueError(f"{port}_diameter must be in [1, 1200] mm")
            if type(lift) not in (int, float) or not 0 < lift <= diameter:
                raise ValueError(f"{port}_lift must be in (0, {diameter:g}] mm")
            if type(cd) not in (int, float) or not 0 < cd <= 1:
                raise ValueError(f"{port}_cd must be in (0, 1]")

    def _valves(self, port):
        if port == "intake":
            return (
                self.intake_count,
                self.intake_diameter,
                self.intake_lift,
                self.intake_cd,
            )
        if port == "exhaust":
            return (
                self.exhaust_count,
                self.exhaust_diameter,
                self.exhaust_lift,
                self.exhaust_cd,
            )
        raise ValueError("port must be 'intake' or 'exhaust'")

    def effective_area(self, port: str, fraction: float = 1) -> float:
        """Total CdA for the port in mm² at a fraction of maximum lift."""
        count, diameter, lift, cd = self._valves(port)
        if type(fraction) not in (int, float) or not 0 <= fraction <= 1:
            raise ValueError("Lift fraction must be in [0, 1]")
        return count * cd * math.pi * diameter * min(lift * fraction, diameter / 4)

    def throat_ratio(self, port: str) -> float:
        """Full-lift curtain area divided by idealized circular seat area."""
        _, diameter, lift, _ = self._valves(port)
        return 4 * lift / diameter

    def validate(self, bore_mm: float) -> None:
        """Raise ValueError if the two rows of valve discs do not fit the bore."""
        self._layout(bore_mm)

    def centers(self, port: str, bore_mm: float) -> tuple[tuple[float, float], ...]:
        """Disc centers (x, z) in mm relative to the bore axis, intake at −x."""
        self._valves(port)
        x, z = self._layout(bore_mm)[port]
        return ((x, -z), (x, z)) if z else ((x, 0.0),)

    def _layout(self, bore_mm):
        if type(bore_mm) not in (int, float) or not 0 < bore_mm <= 1200:
            raise ValueError("Bore must be in (0, 1200] mm")

        def row(port):
            count, diameter, _, _ = self._valves(port)
            radius = diameter / 2
            z = radius + _GAP / 2 if count == 2 else 0.0
            limit = bore_mm / 2 - _GAP - radius
            if limit < z:
                raise ValueError(f"{port} row cannot fit a {bore_mm:g} mm bore")
            return math.sqrt(limit**2 - z**2), z

        xi, zi = row("intake")
        xe, ze = row("exhaust")
        # The closest opposing pair is on the same side of the x axis.
        separation = (self.intake_diameter + self.exhaust_diameter) / 2 + _GAP
        required = math.sqrt(separation**2 - (zi - ze) ** 2)
        if xi + xe < required:
            raise ValueError(
                f"Valve rows cannot fit a {bore_mm:g} mm bore with {_GAP:g} mm gaps. "
                "Reduce valve diameters or counts."
            )
        # Place both rows halfway between their minimum spread and the wall limit.
        scale = (1 + required / (xi + xe)) / 2
        return {"intake": (-xi * scale, zi), "exhaust": (xe * scale, ze)}
