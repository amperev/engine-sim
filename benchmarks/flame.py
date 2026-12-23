"""Independent hypothesis check after observing large peak timing errors.

Run with uv run --no-project --with cantera==3.2.0 python benchmarks/flame.py
"""

import cantera as ct
import rwth


def speed(phi):
    gas = ct.Solution("h2o2.yaml")
    gas.TP = 300.0, ct.one_atm
    gas.set_equivalence_ratio(phi, "H2", "O2:1,N2:3.76")
    flame = ct.FreeFlame(gas, width=0.03)
    flame.set_refine_criteria(ratio=3, slope=0.06, curve=0.12)
    flame.solve(loglevel=0, auto=True)
    return flame.velocity[0]


if __name__ == "__main__":
    for mp in rwth.POINTS:
        phi = 1 / rwth.inputs(mp)["lambda_exhaust"]
        print(
            f"MP{mp}: phi={phi:.3f}, 1 atm, 300 K, laminar speed={speed(phi):.3f} m/s",
            flush=True,
        )
