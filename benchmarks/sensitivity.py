"""Audit fixed assumptions with a shared, uncalibrated perturbation set."""

import argparse
import csv
import math
import sys
from pathlib import Path

import numpy as np

from enginesim.model import COLUMNS

if __package__:
    from . import predict, rwth
else:
    import predict
    import rwth

# Apply every case to every point. The published burn angles enter scoring only.
CASES = {
    "baseline": {},
    "half_duration": {"duration": 24.0},
    "longer_duration": {"duration": 60.0},
    "delay_3deg": {"delay": 3.0},
    "less_energy": {"heat_scale": 0.90},
    "adiabatic": {"heat_transfer": False},
    "half_step": {"resolution": 10},
}


def heat_angles(angle, increments):
    """CA10, CA50 and CA90 from integrated interval heat on boundary angles."""
    released = np.r_[0.0, np.cumsum(increments[:-1])]
    if not np.isfinite(released).all() or released[-1] <= 0 or np.any(increments < 0):
        raise ValueError("Expected nonnegative increments and finite positive heat")
    return np.interp([0.1, 0.5, 0.9], released / released[-1], angle)


def inlet_check(x, volume):
    """Counterfactual T if the same pV contains the specified H2 and air masses."""
    air_kg_per_kmol = 0.79 * 28.014 + 0.21 * 31.998
    amount = x["air_kg"] / air_kg_per_kmol + x["hydrogen_kg"] / 2.016
    return x["initial_pa"] * volume / (8314.46261815324 * amount)


def evaluate(mp, case):
    a = predict.simulate(mp, **CASES[case])
    d = dict(zip(COLUMNS, a.T, strict=True))
    angle, p = d["angle_deg"], d["pressure_pa"]
    x = rwth.inputs(mp)
    published, measured = rwth.experiment(mp)
    score = rwth.compare(zip(angle, p), mp)
    # Only compare the fixed measurement grid, including in the half-step run.
    sample = np.array([(t, m) for t, m in measured if rwth.START <= t <= rwth.END])
    errors = (np.interp(sample[:, 0], angle, p) - sample[:, 1]) / 1e5
    before = sample[:, 0] <= x["spark_deg"]
    ca10, ca50, ca90 = heat_angles(angle, d["heat_j"])
    source10, source50, source90 = (
        published[f"POST_CA{pct}_mean_degCA_aTDC"] for pct in (10, 50, 90)
    )
    energy_change = d["energy_j"][-1] - d["energy_j"][0]
    balance = energy_change - math.fsum(d["heat_j"] - d["wall_j"] - d["work_j"])
    return dict(
        mp=mp,
        case=case,
        rmse_bar=score["rmse_bar"],
        through_spark_rmse_bar=np.sqrt(np.mean(errors[before] ** 2)),
        after_spark_rmse_bar=np.sqrt(np.mean(errors[~before] ** 2)),
        peak_error_bar=score["predicted_peak_bar"] - score["measured_peak_bar"],
        peak_error_deg=score["predicted_peak_deg"] - score["measured_peak_deg"],
        work_error_j=score["predicted_work_j"] - score["measured_work_j"],
        spark_to_ca10_deg=ca10 - x["spark_deg"],
        reported_spark_to_ca10_deg=source10 - x["spark_deg"],
        ca50_deg=ca50,
        reported_ca50_deg=source50,
        ca10_90_deg=ca90 - ca10,
        reported_ca10_90_deg=source90 - source10,
        initial_air_model_k=d["temperature_k"][0],
        initial_h2_air_check_k=inlet_check(x, d["volume_m3"][0]),
        balance_j=balance,
    )


def audit():
    rows = [evaluate(mp, case) for mp in rwth.POINTS for case in CASES]
    for row in rows:
        numbers = [v for k, v in row.items() if k != "case"]
        if not all(map(math.isfinite, numbers)) or abs(row["balance_j"]) > 1e-8:
            raise RuntimeError(
                f"Check energy and finite data for MP{row['mp']} {row['case']}"
            )
    return rows


def write(out, rows):
    writer = csv.DictWriter(out, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    for row in rows:
        writer.writerow({k: v if k == "case" else f"{v:.10g}" for k, v in row.items()})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--csv", type=Path, help="default is standard output")
    args = parser.parse_args()
    rows = audit()
    if args.csv:
        with args.csv.open("w", encoding="utf8", newline="") as stream:
            write(stream, rows)
    else:
        write(sys.stdout, rows)


if __name__ == "__main__":
    main()
