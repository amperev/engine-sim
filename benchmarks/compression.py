"""Frozen-composition compression check with Cantera, independent of the C++ kernel.

Run with uv run --no-project --python 3.12 --with cantera==3.2.0 python benchmarks/compression.py
"""

import math

import cantera as ct

if __package__:
    from . import rwth
else:
    import rwth


def compression(mp, with_fuel):
    """Return initial temperature, measured and predicted pre-spark samples."""
    x = rwth.inputs(mp)
    _, measurements = rwth.experiment(mp)
    # Both controls share the species property file and the measured total mass.
    gas = ct.Solution("h2o2.yaml")
    gas.TPX = 300, ct.one_atm, "N2:0.79, O2:0.21"
    mass = x["air_kg"] + x["hydrogen_kg"]
    if with_fuel:
        masses = gas.Y * x["air_kg"]
        masses[gas.species_index("H2")] = x["hydrogen_kg"]
        gas.Y = masses / mass
    gas.DP = mass / rwth.volume(rwth.START), x["initial_pa"]
    temperature = gas.T
    initial_s = gas.entropy_mass
    composition = gas.Y
    trace = []
    for angle, measured in measurements:
        if rwth.START <= angle <= x["spark_deg"]:
            gas.SV = initial_s, rwth.volume(angle) / mass
            if not gas.min_temp <= gas.T <= gas.max_temp:
                raise ValueError(f"MP{mp} property range exceeded at {angle:g}°")
            if (
                abs(gas.entropy_mass - initial_s) > 1e-5
                or abs(gas.Y - composition).max() > 1e-12
            ):
                raise RuntimeError("Entropy or composition changed")
            trace.append((angle, measured, gas.P))
    if not math.isclose(trace[0][2], x["initial_pa"], rel_tol=1e-8):
        raise RuntimeError("Initial pressure changed")
    return temperature, trace


if __name__ == "__main__":
    print("mp,composition,initial_k,through_spark_rmse_bar,at_spark_error_bar")
    for mp in rwth.POINTS:
        for fuel in (False, True):
            temp, trace = compression(mp, fuel)
            errors = [(p - m) / 1e5 for _, m, p in trace]
            rms = math.sqrt(math.fsum(e * e for e in errors) / len(errors))
            print(
                f"{mp},{'H2-air' if fuel else 'air'},{temp:.3f},{rms:.4f},{errors[-1]:+.4f}"
            )
