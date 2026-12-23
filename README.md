# Engine Lab

Build a 3D four-stroke piston engine, inspect a cycle and hear the exhaust flow through a straight pipe. This is an early, open-source desktop simulator for experiments. You can trace the numbers on screen back to a solver, export the underlying data and compare predictions with measurements.

![Engine Lab workbench showing a four-cylinder assembly and the pressure trace](docs/workbench.png)

## Run locally

Install [uv](https://docs.astral.sh/uv/), Python 3.11–3.13 and a C++20 compiler. On Windows use MSVC Build Tools with the C++ workload. On macOS install Xcode Command Line Tools. On Linux use GCC or Clang, Python development headers and the Qt platform libraries for your display. On Debian, Qt's XCB plugin needs libxcb-cursor0 and libxkbcommon-x11-0 among others. The tested environment uses Linux x86-64, GCC 14, Python 3.12 PySide6 6.10 and ModernGL. For 3D use OpenGL 3.3 or newer. Linux uses EGL (Mesa's libegl-mesa0 and libgl1-mesa-dri work without a dedicated GPU). The Sections view remains available if context creation fails.

From the repository root, run

```sh
uv sync --locked
uv run --no-sync engine-sim
```

Use `CC=gcc CXX=g++ uv sync --locked` on Linux if Python expects a missing clang++. Run sync again after native source changes. Python sources install in editable mode. A display is only needed for the GUI. For headless use, start with `uv run --no-sync engine-sim --headless`. On the prepared cloud desktop, run `/workspace/engine-sim/.venv/bin/engine-sim` in its graphical terminal.

## Inspect the 3D assembly

Drag to orbit, right-drag to pan and scroll to zoom. Double-click to reset. With the viewport focused, use arrows, +/− and Home. Hide the plot for more space. Toggle liners and valves to see the crank train. Intake valves are teal and exhaust valves orange. The orange crown identifies a cylinder during the prescribed burn and hot expansion. Select **Sections** for a side-by-side stroke diagram.

Under **Cylinder block**, change bank angle between 0° (inline) and 180° (opposed). Cylinders alternate banks in list order. The model uses individual throws along one shaft. Bank angle changes the assembly, with identical single-cylinder thermodynamics for a given phase. [Geometry and limitations](docs/assembly.md) explain what is dimensionally constrained.

## Design an engine

Choose **New** to start with one cylinder, or select any of the 15 examples. Hover over the tools on the left for their names.

- **Cylinder block** sets cylinder count, dimensions, compression and bank angle. To build a 2.4 L four at fixed bore, set the target to 2.4 L, choose **Stroke**, then **Solve dimension**. The calculated stroke is about 103.29 mm at 86 mm bore. The editor rejects designs with a rod no longer than the crank radius.
- **Firing order** takes assembly slots in firing order for evenly spaced events, or individual angular offsets for uneven firing. Consult the [catalog and cylinder numbering](docs/catalog.md) before using factory numbers.
- **Cylinder head** accepts one or two valves per port, diameter, maximum lift and discharge coefficient. Enable the calculation to replace both manual flow areas. [Geometry and equations](docs/head.md) cover the seat-area limit, plan-view check and missing piston-clearance analysis. The 3D valve motion and gas-flow calculation use the same lift schedule.
- **Sweep** varies one input at a time. Choose speed, geometry, combustion or timing inputs and run 2–41 separate steady calculations. Select a result on the plot or in the table, export the results as CSV or apply the chosen point. Ctrl+Z and Ctrl+Shift+Z traverse valid builds. A failed solve keeps the previous results on screen and disables exports until corrected.

![A speed sweep with indicated gas torque and selectable operating points](docs/sweep.png)

Sweeps hold all other input settings fixed, including prescribed burn duration in degrees when changing speed. Each sampled point uses the cycle solver. Straight lines only connect samples. Mean piston speed is twice stroke in metres times rpm divided by 60. Changes to bore or stroke hold the compression ratio fixed, so clearance volume changes as well. This experiment has no throttle controller, friction, boost map or mechanical speed limit.

## First experiment

1. Choose the 2.0 L road four. Pin the run, select **Combustion** and change **Released heat** from 2.30 to 0 MJ/kg and inspect the pressure and torque changes. Zero heat models motoring. The cyan trace preserves the original run.
2. Scrub the crank angle or start slow motion. Zero degrees is firing top dead center. Use the plot tabs for pressure–volume, gas torque or exhaust flow. The animation is deliberately slowed for inspection. Audio uses the simulated speed.
3. Under **Cylinder block**, choose the dimensions and cylinder count. Enter the firing top dead center of each cylinder in degrees. In **Firing order**, for a four-cylinder firing 1–3–4–2, enter `0, 540, 180, 360`. Use **Gas exchange** for absolute reservoir pressures, temperatures, peak effective flow areas and timing.
4. Adjust **Exhaust pipe** length. Listen at low volume or export a mono 48 kHz WAV. A single straight pipe filters the predicted exhaust flow. Only playback gain is normalized. The model has no measured engine samples, muffler, intake noise or structural vibration.
5. Use **Shaft load test** to apply inertia, constant resistance and a quadratic propeller load. Adjust these example values for your system. The resulting speed history, CSV and WAV belong to the load test. The main window retains its steady run.

Save the engine as JSON to repeat a run. Missing JSON fields take the road defaults. [Input definitions](src/enginesim/model.py) give bounds and units. The presets are illustrative designs for a road four, a 270° twin, a 90° V8, a truck six and a medium-speed marine six. The [ten additional named examples](docs/catalog.md) include 2JZ-GTE, RB26DETT, K20A2, 4G63T, EJ257, S54B32, LS3, Coyote, F136 FB and VR6. These are approximate starting geometries at a shared, unboosted operating point. They have no factory performance or sound calibration.

## Scripts and exports

```sh
uv run --no-sync engine-sim --list
uv run --no-sync engine-sim --preset 2jz --sweep rpm 1500 6000 13 --csv sweep.csv
uv run --no-sync python benchmarks/banks.py --preset ls3 --wav banks.wav
uv run --no-sync engine-sim --preset twin --csv twin.csv --wav twin.wav --save twin.json
uv run --no-sync engine-sim --engine twin.json --resolution 8 --headless
uv run --no-sync engine-sim --preset road --inertia 0.7 --load 85 --propeller 12 --wav sweep.wav --csv shaft.csv
uv run --no-sync python -m pytest -q
uv run --no-sync python benchmarks/predict.py
```

The sweep CSV uses the [input key and units](src/enginesim/model.py) in its first column. Run with a saved JSON build to preserve the other settings.

The steady CSV uses one reference cylinder, with crank angle from −360° to +360°. State columns are boundary values. Intake and exhaust rates are interval means, positive into and out of the cylinder respectively. Work, released heat, wall loss and net enthalpy in joules are increments over the following interval. The final boundary has zero placeholders in interval columns. Only columns starting with `total_` sum the phased cylinders. The shaft CSV uses seconds and includes speed, indicated torque, resisting torque, accumulated four-stroke cycles and rotational kinetic energy.

## How accurate is it?

Power and torque are **indicated** gas values before mechanical losses. The solver uses a homogeneous air model, prescribed heat release and fixed-pressure reservoirs. Identical cylinders share a cycle with different phases. Turbo dynamics, coupled manifolds, chemical combustion, emissions, friction maps, starting and complete vehicles remain open work. Two-stroke, rotary, turbine and electric engines will require distinct components. High speeds or unusual geometries can exceed physical limits well before the numerical solver fails. Do not use this prototype for hardware sizing or safety limits.

[Measured data and reproduction steps](benchmarks/README.md) separate integration checks from prediction. The fixed-duration burn misses peak pressure badly near stoichiometric hydrogen conditions. The current evidence covers only selected operating points on one measured engine.

The [pressure audit](docs/pressure-audit.md) compares 28 runs and a separate Cantera compression calculation. Halving the burn duration helped at two mixture conditions and hurt the other two. See [combustion sources and reserved cases](docs/combustion-sources.md) before changing the law.

![Measured versus predicted hydrogen cylinder pressure at four operating points](docs/pressure.png)

- [Research index and open questions](docs/research.md)
- [Model, papers and numerical assumptions](docs/physics.md)
- [Exhaust acoustics, listening results and verification](docs/acoustics.md)
- [NASA, commercial tools and 3D research](docs/industry.md)
- [Open simulators, professional software, Steam games and community feedback](docs/landscape.md)
- [Stack decision and roadmap](docs/plan.md)

## Contributing and reuse

Start with [AGENTS.md](AGENTS.md), the latest [handover](HANDOVER.md) and the [continuation guide](docs/continuation.md). The optional five-hour launcher requires an awake host. Installation starts no background jobs.

For physics changes, include the source equation, units, domain of validity, conservation or analytical test, and at least one comparison on a case outside any fit. Keep measurements, timing shifts and fitted parameters traceable. Report regressions and retain failed comparisons.

Original software is under the [MIT license](LICENSE). NASA polynomial coefficients are sourced through Cantera, whose [notice](LICENSE-Cantera.txt) is included. The measured CSVs and measured curves in the comparison figure carry the [separate CC BY 4.0 attribution](benchmarks/README.md#attribution-and-reuse). Qt and other dependencies retain their own licenses. The project distributes source and links to the installed Qt libraries dynamically.
