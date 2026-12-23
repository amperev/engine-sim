"""Independent RWTH pressure-trace benchmark. See README.md for units and attribution."""

import argparse
import csv
import itertools
import math
from bisect import bisect_left
from pathlib import Path

DATA = Path(__file__).resolve().parent / "data"
BORE, STROKE, ROD, COMPRESSION = 0.0719, 0.082, 0.137, 11.4
SWEPT = math.pi * BORE**2 * STROKE / 4
POINTS = (1, 10, 34, 41)
START, END = -120, 120  # degrees relative to firing TDC


def experiment(mp):
    if mp not in POINTS:
        raise ValueError(f"Choose a measurement point from {POINTS}")
    with (DATA / "published.csv").open(newline="") as f:
        row = next(r for r in csv.DictReader(f) if int(r["MP"]) == mp)
    with (DATA / "pressure.csv").open(newline="") as f:
        trace = [
            (float(r["Crank Angle [deg]"]), 1e5 * float(r[f"MP{mp} [bar]"]))
            for r in csv.DictReader(f)
        ]
    if len(trace) != 3600 or any(
        a != (i - 1800) / 5 or not math.isfinite(p) or p <= 0
        for i, (a, p) in enumerate(trace)
    ):
        raise ValueError(f"Invalid measured pressure trace for MP{mp}")
    return {k: float(v) for k, v in row.items()}, trace


def inputs(mp=1):
    """Geometry, measured operating conditions and initial pressure. No fitted terms."""
    row, trace = experiment(mp)
    rpm = row["Speed_mean_rpm"]
    return {
        "bore_m": BORE,
        "stroke_m": STROKE,
        "rod_m": ROD,
        "compression": COMPRESSION,
        "rpm": rpm,
        "air_kg": row["Air_mass_flow_mean_kg_h"] / (30 * rpm),
        "hydrogen_kg": row["H2_mass_flow_mean_kg_h"] / (30 * rpm),
        "spark_deg": -row["Spark_advance_mean_degBTDC"],
        "initial_pa": dict(trace)[START],
        "lambda_exhaust": row["Lambda_Spindt_mean_ratio"],
    }


def _volume(angle):
    theta = math.radians(angle)
    radius = STROKE / 2
    distance = (
        radius * (1 - math.cos(theta))
        + ROD
        - math.sqrt(ROD**2 - (radius * math.sin(theta)) ** 2)
    )
    return SWEPT * (1 / (COMPRESSION - 1) + distance / STROKE)


def _work(trace):
    """Gas work in J using absolute cylinder pressure and ordered volume increments."""
    pv = [(p, _volume(a)) for a, p in trace]
    return math.fsum((p + q) / 2 * (w - v) for (p, v), (q, w) in itertools.pairwise(pv))


def verify():
    """Check the reference integration against published gross and net IMEP."""
    for mp in POINTS:
        row, trace = experiment(mp)
        gross = [(a, p) for a, p in trace if -180 <= a <= 180]
        net = trace + [(360, trace[0][1])]
        for name, cycle in (("gross", gross), ("net", net)):
            actual = _work(cycle) / SWEPT / 1e5
            expected = row[f"IMEP_{name}_mean_bar"]
            print(
                f"MP{mp:<2} {name:5} IMEP {actual:.5f} bar   published {expected:.5f} bar"
            )
            if not math.isclose(actual, expected, rel_tol=0.002):
                raise ValueError(f"MP{mp} {name} reference IMEP outside 0.2% tolerance")


def compare(samples, mp=1):
    """Compare (angle_deg, pressure_pa) pairs on the measured grid without fitting."""
    pairs = [(float(a), float(p)) for a, p in samples]
    if len(pairs) < 2 or any(
        not math.isfinite(a) or not math.isfinite(p) or p <= 0 for a, p in pairs
    ):
        raise ValueError("Expected finite angles and positive absolute pressure in Pa")
    angles, pressures = zip(*pairs)
    if any(b <= a for a, b in itertools.pairwise(angles)):
        raise ValueError(
            "Expected increasing crank angles with no repeats or wraparound"
        )
    if angles[0] > START + 1e-8 or angles[-1] < END - 1e-8:
        raise ValueError(
            f"Prediction must cover [{START}, {END}] degrees about firing TDC"
        )

    def interpolate(a):
        i = min(max(1, bisect_left(angles, a)), len(angles) - 1)
        f = (a - angles[i - 1]) / (angles[i] - angles[i - 1])
        return pressures[i - 1] * (1 - f) + pressures[i] * f

    _, trace = experiment(mp)
    measured = [(a, p) for a, p in trace if START <= a <= END]
    predicted = [(a, interpolate(a)) for a, _ in measured]
    errors = [(q - p) / 1e5 for (_, p), (_, q) in zip(measured, predicted)]
    metrics = {
        "rmse_bar": math.sqrt(math.fsum(e * e for e in errors) / len(errors)),
        "bias_bar": math.fsum(errors) / len(errors),
    }
    for name, curve in (("measured", measured), ("predicted", predicted)):
        angle, pressure = max(curve, key=lambda x: x[1])
        metrics[f"{name}_peak_bar"] = pressure / 1e5
        metrics[f"{name}_peak_deg"] = angle
        metrics[f"{name}_work_j"] = _work(curve)
    return metrics


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "prediction", type=Path, nargs="?", help="CSV with angle_deg,pressure_pa"
    )
    parser.add_argument("--mp", type=int, choices=POINTS, default=1)
    args = parser.parse_args()
    try:
        verify()
        if args.prediction:
            with args.prediction.open(newline="") as f:
                result = compare(
                    ((r["angle_deg"], r["pressure_pa"]) for r in csv.DictReader(f)),
                    args.mp,
                )
            print(f"MP{args.mp}  {START} to {END} degrees")
            for key, value in result.items():
                print(f"{key:22} {value:12.6f}")
    except (OSError, KeyError, ValueError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
