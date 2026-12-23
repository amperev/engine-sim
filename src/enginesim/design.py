"""Dimension calculations shared between the editor and scripted experiments."""

import math
from dataclasses import replace

from .model import Engine


def resize(engine: Engine, liters: float, solve_for: str) -> Engine:
    """Change one dimension to obtain the requested swept volume."""
    if not math.isfinite(liters) or liters <= 0:
        raise ValueError("Enter a positive displacement in litres")
    factor = 4e6 * liters / (math.pi * len(engine.phases))
    if solve_for == "bore":
        return replace(engine, bore=math.sqrt(factor / engine.stroke))
    if solve_for == "stroke":
        return replace(engine, stroke=factor / engine.bore**2)
    raise ValueError("Choose bore or stroke")


def even_phases(order):
    if not 1 <= len(order) <= 32 or sorted(order) != list(range(1, len(order) + 1)):
        raise ValueError("List each cylinder number once, starting from 1")
    result = [0.0] * len(order)
    for slot, cylinder in enumerate(order):
        result[cylinder - 1] = 720 * slot / len(order)
    return tuple(result)


def sequence(engine):
    return tuple(
        i + 1 for i, _ in sorted(enumerate(engine.phases), key=lambda pair: pair[1])
    )
