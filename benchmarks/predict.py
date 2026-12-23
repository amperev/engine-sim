"""Forward pressure comparison with measured inputs. No optimization."""

if __package__:
    from . import rwth
else:
    import rwth

from enginesim import _core
from enginesim.model import Engine


def simulate(
    mp, resolution=5, *, duration=48.0, delay=0.0, heat_scale=1.0, heat_transfer=True
):
    """Unchanged 48° baseline by default. Optional inputs for the sensitivity audit."""
    x = rwth.inputs(mp)
    e = Engine(
        bore=x["bore_m"] * 1000,
        stroke=x["stroke_m"] * 1000,
        rod=x["rod_m"] * 1000,
        compression=x["compression"],
        rpm=x["rpm"],
        burn_start=x["spark_deg"] + delay,
        burn_duration=duration,
        heat_transfer=heat_transfer,
        phases=(0,),
    )
    initial = {
        "start": rwth.START,
        "end": rwth.END,
        "mass": x["air_kg"] + x["hydrogen_kg"],
        "pressure": x["initial_pa"],
        "heat": x["hydrogen_kg"] * 120e6 * heat_scale,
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
