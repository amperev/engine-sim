# RWTH cylinder pressure benchmark

Can a model given the measured charge, speed and spark angle predict the pressure
rise and expansion work of a real engine? This benchmark keeps the measurements
separate from the simulator. It runs offline with Python's standard library.

## Run the checks

From the repository root, first check the reference calculation.

```sh
python3 benchmarks/rwth.py
```

This integrates measured pressure over measured crank angles and calculated
volume. For each of four operating points, it checks gross and net indicated
mean effective pressure (IMEP) against the source table. The 0.2% relative
tolerance follows [Combusta's reference check](https://github.com/alpztel/combusta/blob/15dc909823bf0e5f2f7118d435d4f115cf9479b2/tests/test_43_measured_engine_data.py).
This checks the data, units, kinematics and quadrature within this script.
The simulator does **not** run in this check.

For a forward comparison, provide a single-cylinder prediction with CSV
columns `angle_deg,pressure_pa`. Use strictly increasing crank degrees relative
to firing top dead center (TDC), and absolute pressure in pascals. Include
both endpoints of the interval from −120° through +120°. For example, if your
prediction for measurement point 1 is in `predicted.csv`, run

```sh
python3 benchmarks/rwth.py predicted.csv --mp 1
```

You can also call `rwth.inputs(mp)` for the operating conditions and
`rwth.compare(samples, mp)` with an iterable of angle and pressure pairs.
The comparison linearly interpolates the prediction onto the measured 0.2°
grid. It reports pressure RMSE, signed bias (prediction minus measurement),
peak pressure, crank angle at peak and work over this window. There is no
gain adjustment, time shift, fit, smoothing or pass threshold. The short
window excludes much of gas exchange. Its work is **not** full-cycle work.

## Operating conditions

The RWTH four-stroke, single-cylinder engine used port-injected hydrogen.
The geometry below follows [the analysis of the published data](https://github.com/alpztel/combusta/blob/15dc909823bf0e5f2f7118d435d4f115cf9479b2/examples/open_engine_data.py).
The primary example is MP1, the first point in the excerpt. The other points
test a change in load or mixture strength with the same geometry.

| Quantity | MP1 |
|---|---:|
| Bore / stroke / connecting rod | 71.9 / 82 / 137 mm |
| Compression ratio | 11.4 |
| Engine speed | 1,998.40649 rpm |
| Air / hydrogen flow | 14.71854 / 0.20368 kg/h |
| Exhaust-based excess-air ratio | 2.43241 |
| Spark angle | 19° before firing TDC |
| Initial pressure at −120° | 1.3096 bar absolute |

For one cylinder, the number of cycles per hour is `30 × rpm`. Dividing
the two mass flows by this count gives 245.505 mg air and 3.39737 mg hydrogen
per cycle. For orientation, the latter carries about 407.7 J using a nominal
hydrogen lower heating value of 120 MJ/kg. The measured peak is 43.6062 bar
at +9.2° and the measured window work is 166.13 J. Reserve those quantities
and the burn angles in the source table for evaluation.

### Assumptions and limits

- The pressure at −120° initializes the forward comparison. Agreement at
  that one angle is by construction. The interval assumes both valves are
  closed. Valve positions, residual fraction, charge temperature, wall
  temperatures and ignition delay are absent from the excerpt. State any
  assumptions on these before comparing runs.
- Incoming mass per cycle may differ from trapped charge. The fuel and air
  flows also imply a different excess-air ratio than the exhaust measurement.
  Keep the measured quantities separate.
- The zero-offset slider-crank convention matches the published IMEP
  calculation. [Combusta's validation report](https://github.com/alpztel/combusta/blob/15dc909823bf0e5f2f7118d435d4f115cf9479b2/docs/validation.md)
  discusses a reported −7.6 mm offset with an ambiguous sign convention.
  Accounting for it can change IMEP by roughly 2%. This is a source of
  physical uncertainty even when agreement on integration is much closer.
- Pressure traces are cycle averages. A comparison says little about cycle
  variability, shaft friction, exhaust sound or other fuels. If these
  points are later used for calibration, choose separate measurements
  for validation.

## Reference calculation

With piston area `A`, crank radius `r`, rod length `L`, compression ratio
`C`, displacement `Vd = 2rA` and angle `θ` in radians, the calculation uses

```text
V(θ) = Vd/(C−1) + A [r(1−cos θ) + L − √(L² − r² sin² θ)]
W    = Σ ½(pᵢ + pᵢ₊₁)(Vᵢ₊₁ − Vᵢ)
IMEP = W/Vd
```

Gross IMEP spans −180° to +180°. Net IMEP spans −360° to +360°.
The last measured sample is +359.8°, so the first pressure is repeated
at +360° to close the full cycle.

## Optional check against Cantera

After building the simulator, run this from the repository root in a POSIX
shell. It compares the temperature at TDC against an isentropic state
calculated by Cantera. Both use the same NASA9 dry gas mixture by mole
fraction. There is no combustion, mass flow or wall heat transfer. This
isolates the integration of compression work and thermodynamic properties.

```sh
uv run --no-sync --with cantera==3.2.0 python - <<'PY'
import cantera as ct
from enginesim import _core
from enginesim.model import Engine

gas = ct.Solution("airNASA9.yaml")
gas.TPX = 300.0, 1e5, "N2:0.79, O2:0.21"
s0, v0 = gas.s, gas.v
for steps in (1, 4, 16):
    errors = []
    for ratio in (6, 8, 10, 12, 16, 18, 20):
        gas.SV = s0, v0 / ratio
        engine = Engine(compression=ratio, phases=(0,), heat_transfer=False)
        v_bdc = engine.displacement * 1e-3 * ratio / (ratio - 1)
        initial = dict(start=-180, end=180, pressure=1e5, mass=v_bdc / v0, heat=0)
        trace, _, _ = _core.run(engine.si(), steps, initial)
        errors.append(abs(trace[180 * steps, 3] / gas.T - 1))
    print(steps, max(errors))
PY
```

At 1, 4 and 16 steps per degree, the maximum relative temperature errors
across those seven compression ratios were 1.72 × 10⁻⁴, 1.09 × 10⁻⁵ and
6.82 × 10⁻⁷. A fourfold refinement reduced error by about a factor of 16,
consistent with second-order convergence on this problem.

## Forward pressure comparison

From the repository root after installation, run

```sh
uv run --no-sync python benchmarks/predict.py
```

[The predictor](predict.py) starts a closed cylinder at the measured pressure
at −120° and integrates to +120° with five steps per degree. It assumes
that the incoming air and hydrogen remain trapped, with no residual gas.
It treats their combined mass as dry air for thermodynamics. Initial
temperature follows from the ideal gas law. A single normalized Wiebe
curve releases the full nominal fuel energy (120 MJ/kg of hydrogen).
It starts at the reported spark angle, lasts 48° on every run and uses
the standard wall model at 450 K. No parameters were fitted to these traces.
See [the solver equations](../docs/physics.md) for details.

The table gives **measured → predicted** values. Pressure errors use the
whole comparison window. Peak angles are degrees after firing TDC.

| Point | Pressure RMSE (bar) | Bias (bar) | Peak (bar abs.) | Peak angle (°) | Window work (J) |
|---|---:|---:|---:|---:|---:|
| MP1 | 0.554 | −0.147 | 43.606 → 43.868 | 9.2 → 10.6 | 166.13 → 164.35 |
| MP10 | 5.271 | −1.204 | 41.218 → 22.476 | 11.4 → 28.0 | 170.15 → 174.75 |
| MP34 | 1.548 | −0.661 | 97.088 → 96.129 | 9.2 → 10.8 | 389.79 → 384.26 |
| MP41 | 9.835 | −2.325 | 76.473 → 40.149 | 17.2 → 34.6 | 381.79 → 359.24 |

![Measured and predicted cylinder pressures over the closed portion of four cycles](../docs/pressure.png)

**Work alone can hide large errors.** At MP10, calculated work is 2.7% high,
yet peak pressure is 45.5% low and 16.6° late. Doubling resolution to ten
steps per degree changed the RMSE by less than 0.00002 bar at every point.
The discrepancy persists at the finer step.

The [source table](data/published.csv) includes estimates of the crank
angles at 10% and 90% burn. The difference varies from about 8° to 31°.
These estimates depend on how the experimenters inferred heat release.
The model covers 10–90% in **23.52°** every time. That is the middle
portion of the 48° curve. The large spread motivated a separate check.

## Pressure error audit

The [sensitivity and compression report](../docs/pressure-audit.md) records
the input provenance, common perturbation set, energy residual, CA10/50/90
checks and the separate Cantera calculation. The baseline prediction above
is unchanged. See [additional combustion sources](../docs/combustion-sources.md)
for independent timing evidence, access limits and conditions kept in reserve.

```sh
uv run --no-sync python benchmarks/sensitivity.py --csv sensitivity.csv
uv run --no-project --python 3.12 --with cantera==3.2.0 python benchmarks/compression.py
```

## Follow-up on mixture strength

Does a change in hydrogen mixture strength affect the rate of flame
propagation even under controlled conditions? Run the optional
[flame calculation](flame.py) from the repository root.

```sh
uv run --no-project --with cantera==3.2.0 python benchmarks/flame.py
```

Cantera solves a freely propagating, one-dimensional premixed flame with
`h2o2.yaml`, H₂ and air (one mole O₂ per 3.76 moles N₂), at **300 K and
1 atm**. The equivalence ratio `φ = 1/λ` uses exhaust-derived λ. Only
mixture strength varies. For the solver method see Cantera's
[premixed flame example](https://github.com/Cantera/cantera/blob/v3.2.0/samples/python/onedim/adiabatic_flame.py).

| Point | φ | Published 10–90% span (°) | Calculated laminar speed (m/s) |
|---|---:|---:|---:|
| MP1 | 0.411 | 30.68 | 0.166 |
| MP10 | 0.956 | 8.07 | 2.209 |
| MP34 | 0.435 | 30.88 | 0.214 |
| MP41 | 0.991 | 10.13 | 2.313 |

The faster calculated flames occur at the two near-stoichiometric points
where the engine model peaks much too late. This supports testing a burn
law that responds to mixture strength. It cannot identify the cause on its
own. A compressed charge experiences different pressure, temperature,
residual dilution, flame geometry and turbulence. The flame speeds above
remain outside the cylinder solver. A useful next test would predict
ignition delay and burn duration from independent measurements, then
evaluate pressure and work on other speeds and loads.

## Attribution and reuse

**The two CSV files in `data/` are licensed separately under
[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/).**

Golc, D., Chu, H., Brand, B., Esposito, S., Lehmann, T., Howarth, T.,
Beeckmann, J., & Pitsch, H. (2026).
[*Characterization of thermodiffusive instabilities across various hydrogen
engine conditions based on numerical and experimental investigations*](https://doi.org/10.5281/zenodo.23660663)
[data set]. Zenodo.

The files were retrieved from the
[Combusta excerpts](https://github.com/alpztel/combusta/tree/15dc909823bf0e5f2f7118d435d4f115cf9479b2/tests/data/open_engines/rwth_hydrogen).
As [documented there](https://github.com/alpztel/combusta/blob/15dc909823bf0e5f2f7118d435d4f115cf9479b2/tests/data/open_engines/README.md),
Combusta selected MP1, MP10, MP34 and MP41, rounded mean pressure to
0.0001 bar, combined the traces and selected operating-point columns.
The CSVs here preserve those excerpts unchanged. The original authors and
Combusta have not endorsed this project.

Recreate the comparison figure from the repository root after installing the project with `uv run --no-sync --with matplotlib python benchmarks/plot.py`. The figure uses the four CC BY 4.0 measured curves credited above, with pressure converted to bar, cropped to the evaluation window and overlaid on simulator results.
