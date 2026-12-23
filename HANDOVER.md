# Engine Lab handover

**Start a fresh session from this checkpoint.** Any coding assistant can use the full source folder and the [next-run prompt](tools/next_run.md). Paste the following if you need a short prompt.

> Read AGENTS.md and HANDOVER.md in this existing checkout. Check Git status and preserve local edits. Open docs/research.md and review the linked evidence. Look up additional primary research where needed. Reproduce the baseline, then tackle the first open milestone below. Research and test the physics independently. Record unresolved errors and update the handover. Keep changes local.

The project started from an empty remote. Use the main branch at https://github.com/amperev/engine-sim as the shared baseline. If the checkout lacks pyproject.toml or uv.lock, restore those and the rest of the project from the complete source archive first. No recurring Cloud wake is armed. For an awake local machine see [continuation](docs/continuation.md). Never assume the quota has refreshed.

## Reproduce

Run from the repository root. In Codex Linux that is /workspace/engine-sim. On another machine see the [installation instructions](README.md#run-locally).

```sh
export CC=gcc CXX=g++ UV_SYSTEM_CERTS=true
export UV_CACHE_DIR=/workspace/.uv-cache XDG_CACHE_HOME=/workspace/.cache
uv sync --locked
.venv/bin/engine-sim --headless
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/python benchmarks/predict.py
.venv/bin/engine-sim --preset 2jz --sweep rpm 1500 6000 13
.venv/bin/python benchmarks/banks.py --preset ls3
```

For the GUI run `.venv/bin/engine-sim` from a graphical terminal. Try a catalog engine, orbit the assembly, pin a run, enable the head, change lift, undo, run a speed sweep and select a point. See [workbench](docs/workbench.png) and [sweep](docs/sweep.png). In this Linux environment use Mesa EGL. Test WAV output separately if no Qt audio device is available.

## Verified baseline

- 147 tests passed on Linux with GCC, Python 3.12, Qt 6 and Mesa. Ruff checks passed. Includes conservation, step refinement, geometry, rendering, controls, sweeps, acoustic phase, serialization, shaft integration and the timer with a simulated clock and stand-in CLI. Windows and macOS builds, hardware audio and an actual five-hour scheduled agent run remain untested.
- [Pressure benchmark](benchmarks/README.md) checks four RWTH hydrogen points. Measured-pressure work integration agrees within 0.2%. Predictions remain inaccurate. For MP41 the peak is 40.149 bar predicted versus 76.473 measured, with 9.835 bar trace RMSE. MP10 is also poor. Keep these results visible.
- [Audio](docs/acoustics.md) remains tonal. At 3,000 rpm the LS3 starting geometry gives 75 Hz at isolated bank probes and 200 Hz after summation. The equal-path linear experiment closes to about 1.2e-14 relative error. This is a cancellation check. There is no measured LS3 recording or factory performance calibration.
- Five generic builds plus [ten named examples](docs/catalog.md) use a single uniform cylinder model with phase offsets. Named examples have secondary source records, estimates and unboosted conditions. The editor supports 1–32 cylinders, arbitrary phases, dimension solving, [valve area and bore fit](docs/head.md), undo and [parameter studies](src/enginesim/study.py). The [3D mechanism](docs/assembly.md) uses individual throws. Secondary parts are schematic. It cannot certify clearances or balance.
- The C++20 kernel and bindings live in native/. See [physics](docs/physics.md), [stack and roadmap](docs/plan.md), [NASA and engineering tools](docs/industry.md) and [community research](docs/landscape.md). Model inputs are in src/enginesim/model.py. Keep the Qt interface, camera, audio and validation code separate from the numerical kernel.

## Next bounded milestones

1. **First task for the next run** — audit the hydrogen prediction errors. Record which inputs to the current benchmark are measured, prescribed or inferred. Identify independent sources for burn duration and ignition delay over mixture and load. Define a blinded holdout before comparing any new prediction. The four published cases are already visible. Retain them as regression cases. If no independent data is available, document the gap and test sensitivity instead of fitting these traces.
2. Build a conservative two-volume gas exchange test. Check equal and opposite mass and total energy transfer, equilibrium and step refinement before connecting cylinders to a shared plenum. Preserve the fixed-reservoir baseline.
3. Add configurable bank routing, collectors and 1D exhaust pipes after the control volumes pass. Check independent pulse travel time, mass balance and measured spectra. Listen for defects without tuning by ear.
4. Add shared crank journals and bank stagger with multibody cross-checks, then validated friction and inertia. Later add separate two-stroke, rotary, turbine and electric models. Keep hardware accuracy claims limited to independent evidence.

Stop at a tested milestone before context fills. Update these results and the first open task. The owner prefers deliberate progress and continuity over feature count.
