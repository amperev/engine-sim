# Why the hydrogen pressure traces disagree

**Keep the 48° baseline visible.** At two near-stoichiometric points the
simulated peak arrives over 16° late. Halving the prescribed burn duration
helps those points and hurts the lean ones. The experiment below tests
the effect of assumptions. It supplies no calibrated replacement.

All four [RWTH points](../benchmarks/README.md) were already visible before
this study. Use them for regression and hypothesis generation. The
[dataset attribution and CC BY 4.0 terms](../benchmarks/README.md#attribution-and-reuse)
apply to the measurements and derived comparisons.

## Evidence and inputs

| Role | Quantities |
|---|---|
| Published operating-point inputs | Mean speed, inlet air and H₂ flow, spark timing and mean pressure at −120°. That pressure fixes the initial state. |
| Geometry from a secondary analysis | 71.9 mm bore, 82 mm stroke, 137 mm rod, 11.4 compression ratio, zero offset. [Offset uncertainty](../benchmarks/README.md#assumptions-and-limits) remains open. |
| Derived | Incoming mass per cycle equals flow in kg/h divided by 30 times rpm. Volume comes from the slider-crank. The ideal gas law sets initial temperature. |
| Assumed | Both valves closed, all incoming mass retained, zero residuals, all mass treated as dry air in the kernel, 120 MJ/kg H₂ released, a normalized cubic Wiebe curve starting at spark, duration 48°, Hohenberg wall transfer and a 450 K wall. |
| Scoring only | Pressure after initialization, peak pressure and angle, pressure-volume work and published POST burn angles. Lambda from the exhaust describes the cases. It does not change the baseline heat-release law. |

The benchmark uses the [same native solver](../native/cycle.cpp) as the
desktop, with a closed-cylinder initial condition. No combustion model
parameters were estimated from the measured curves. A [test](../tests/test_sensitivity.py)
perturbs the measured burn angles and all post-initialization pressures,
then checks that forward predictions stay identical.

## Separate compression and burn errors

Reproduce the 28 calculations from the repository root.

```sh
uv run --no-sync python benchmarks/sensitivity.py --csv sensitivity.csv
```

[The audit](../benchmarks/sensitivity.py) compares pressure at fixed 0.2°
measurement angles over −120° to +120° relative to firing TDC. The
through-spark interval includes spark, the other interval excludes it.
RMSE is in bar. The intervals have different lengths. Timing columns are
crank degrees with reported estimates first and baseline predictions second.

| Point | Exhaust λ | Through spark | After spark | Spark to CA10 | CA10 to CA90 |
|---|---:|---:|---:|---:|---:|
| MP1 | 2.432 | 0.214 | 0.705 | 14.08 → 13.23 | 30.68 → 23.52 |
| MP10 | 1.046 | 0.672 | 7.396 | 4.82 → 13.23 | 8.07 → 23.52 |
| MP34 | 2.298 | 0.618 | 1.966 | 13.18 → 13.23 | 30.88 → 23.52 |
| MP41 | 1.009 | 1.216 | 14.157 | 4.69 → 13.23 | 10.13 → 23.52 |

CA10 and CA90 denote the angles at 10% and 90% progress. For simulation
we integrate interval heat release and interpolate fractional crossings.
Experimental POST estimates can depend on wall loss and pressure processing.
Spark to CA10 includes early flame growth. It cannot identify a pure ignition
delay. At MP41 the baseline already reaches CA10 about 8.5° late, so simply
adding a positive delay to the unchanged curve moves CA10 farther away.

## Vary one assumption at a time

Every column below gives whole-window pressure RMSE in bar. All changes
are relative to the same baseline. No case uses the published burn timings
as inputs.

| Run | MP1 | MP10 | MP34 | MP41 |
|---|---:|---:|---:|---:|
| Baseline | 0.554 | 5.271 | 1.548 | 9.835 |
| 24° duration | 5.277 | 2.269 | 11.216 | 4.184 |
| 60° duration | 2.037 | 6.046 | 5.191 | 11.259 |
| Start 3° after spark | 1.356 | 5.907 | 3.650 | 11.004 |
| Release 90% of nominal energy | 0.851 | 5.368 | 2.482 | 10.022 |
| No wall transfer | 1.551 | 4.871 | 2.367 | 9.107 |
| Half the integration step | 0.554 | 5.271 | 1.548 | 9.835 |

The absolute closed-system residual `ΔU − Σ(Qrelease − Qwall − Wgas)`
stayed below 2 × 10⁻¹² J in this run. The test tolerance is 10⁻⁸ J.
This checks the energy bookkeeping. Doubling angular resolution changes
pressure RMSE by under 0.00002 bar. Numerical refinement alone cannot
explain the observed discrepancy.

## Independent compression experiment

```sh
uv run --no-project --python 3.12 --with cantera==3.2.0 python benchmarks/compression.py
```

[This experiment](../benchmarks/compression.py) uses Cantera's
[H₂/O₂ species properties](https://github.com/Cantera/cantera/blob/v3.2.0/data/h2o2.yaml)
for both controls, with fixed composition and no combustion. It uses the
independent Python volume equation and starts from the same measured
pressure, volume and total mass. The air control assigns the whole mass
to 79% N₂ and 21% O₂ by mole. The second control replaces the fuel's
share of mass with H₂. For an ideal mixture,

```text
T₀ = p₀ V₀ / [Rᵤ (m_air / M_air + m_H₂ / M_H₂)]
```

At every measured angle through spark, Cantera solves for the state at
constant initial specific entropy and the current specific volume. The
script checks temperature limits, composition and entropy. This comparison
has no wall heat transfer, so use the paired columns within this table.
Temperatures are inferred values in kelvin. Pressure RMSE is in bar.

| Point | Initial air T | Initial H₂-air T | Air RMSE | H₂-air RMSE |
|---|---:|---:|---:|---:|
| MP1 | 549.0 | 464.6 | 0.068 | 0.215 |
| MP10 | 745.3 | 512.3 | 0.055 | 0.542 |
| MP34 | 463.0 | 396.5 | 0.306 | 0.101 |
| MP41 | 727.0 | 502.4 | 0.332 | 1.567 |

The assumed composition changes initial temperature by 66–233 K.
Only MP34 improves in the paired pressure comparison. An apparently
small pressure residual can coexist with an implausible initial state.
Trapped mass, residual fraction and heat loss remain confounded. The
evidence does not justify selecting a gas model by whichever column wins.

## Next independent test

Read the [independent engine and combustion source review](combustion-sources.md).
Keep its two non-baseline spark conditions sealed. Their missing mixture
and charge information currently precludes an independent pressure test.
Before testing a proposed burn law, record a fixed version, measured
inputs, angle convention, heat-loss assumptions and scoring code. Reserve
an entire unseen load and another geometry with known charge and ignition
inputs. Compare pressure RMSE on a common crank grid, CA10/50/90,
peak angle and window work against both the frozen baseline and the new
prediction. Report every case. If data remain incomplete, seek motored
pressure and valve timing before inferring trapped charge.
