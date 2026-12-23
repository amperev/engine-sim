"""Forward pressure comparison with measured inputs. No optimization."""

import rwth

from enginesim import _core
from enginesim.model import Engine


def simulate(mp, resolution=5):
    x = rwth.inputs(mp)
    e = Engine(
        bore=x["bore_m"] * 1000,
        stroke=x["stroke_m"] * 1000,
        rod=x["rod_m"] * 1000,
        compression=x["compression"],
        rpm=x["rpm"],
        burn_start=x["spark_deg"],
        phases=(0,),
    )
    initial = {
        "start": rwth.START,
        "end": rwth.END,
        "mass": x["air_kg"] + x["hydrogen_kg"],
        "pressure": x["initial_pa"],
        "heat": x["hydrogen_kg"] * 120e6,
    }
    trace, _, _ = _core.run(e.si(), resolution, initial)
    return trace


def predict(mp, resolution=5):
    trace = simulate(mp, resolution)
    return rwth.compare(zip(trace[:, 0], trace[:, 2]), mp)


if __name__ == "__main__":
    rwth.verify()
    for mp in rwth.POINTS:
        print(f"MP{mp}", {k: round(v, 3) for k, v in predict(mp).items()})
