"""Named starting geometries at a common operating point. See docs/catalog.md."""

from dataclasses import dataclass

from .model import Engine


@dataclass(frozen=True)
class Example:
    name: str
    variant: str
    engine: Engine


def _phases(order: tuple[int, ...], slots: tuple[int, ...] = ()) -> tuple[int, ...]:
    """Map an even firing order to the renderer's alternating cylinder slots."""
    interval = 720 // len(order)
    return tuple(order.index(c) * interval for c in slots or sorted(order))


_INLINE_FOUR = _phases((1, 3, 4, 2))
_INLINE_SIX = _phases((1, 5, 3, 6, 2, 4))

CATALOG: dict[str, Example] = {
    "2jz": Example(
        "Toyota 2JZ-GTE",
        "Supra RZ (A80)",
        Engine(bore=86, stroke=86, rod=142, compression=8.5, phases=_INLINE_SIX),
    ),
    "rb26": Example(
        "Nissan RB26DETT",
        "Skyline GT-R (R34)",
        Engine(bore=86, stroke=73.7, rod=121.5, compression=8.5, phases=_INLINE_SIX),
    ),
    "k20": Example(
        "Honda K20A2",
        "Civic Type R (EP3, Europe)",
        Engine(bore=86, stroke=86, rod=139, compression=11, phases=_INLINE_FOUR),
    ),
    "4g63": Example(
        "Mitsubishi 4G63T",
        "Lancer Evolution VIII",
        Engine(bore=85, stroke=88, rod=150, compression=8.8, phases=_INLINE_FOUR),
    ),
    "ej257": Example(
        "Subaru EJ257",
        "Impreza WRX STI (2008, US)",
        Engine(
            bore=99.5,
            stroke=79,
            rod=130.5,
            compression=8.2,
            bank_angle=180,
            phases=_phases((1, 3, 2, 4)),
        ),
    ),
    "s54": Example(
        "BMW S54B32",
        "M3 (E46)",
        Engine(bore=87, stroke=91, rod=139, compression=11.5, phases=_INLINE_SIX),
    ),
    "ls3": Example(
        "Chevrolet LS3",
        "Corvette (C6, 2008)",
        Engine(
            bore=103.25,
            stroke=92,
            rod=154.9,
            compression=10.7,
            bank_angle=90,
            phases=_phases((1, 8, 7, 2, 6, 5, 4, 3)),
        ),
    ),
    "coyote": Example(
        "Ford Coyote 5.0",
        "Mustang GT (2015, Gen 2)",
        Engine(
            bore=92.2,
            stroke=92.7,
            rod=150.7,
            compression=11,
            bank_angle=90,
            phases=_phases((1, 5, 4, 8, 6, 3, 7, 2), slots=(5, 1, 6, 2, 7, 3, 8, 4)),
        ),
    ),
    "f136": Example(
        "Ferrari F136 FB",
        "458 Italia",
        Engine(
            bore=94,
            stroke=81,
            rod=142,
            compression=12.5,
            bank_angle=90,
            phases=_phases((1, 8, 3, 6, 4, 5, 2, 7), slots=(8, 1, 7, 2, 6, 3, 5, 4)),
        ),
    ),
    "vr6": Example(
        "Volkswagen VR6",
        "Golf Mk3 2.8 (AAA)",
        Engine(
            bore=81,
            stroke=90.3,
            rod=164,
            compression=10,
            bank_angle=15,
            phases=_INLINE_SIX,
        ),
    ),
}
