# A desktop engine laboratory

**Design decision before implementation.** Start with a reproducible experiment. Given a geometry, operating point and valve schedule, compute the cylinder history, integrate gas work and propagate the resulting exhaust flow to a listener. Let a builder change one input at a time, save the exact setup and inspect the consequences. Benchmarks, UI and sound must share the same solver.

## Stack selection

| Candidate | Strength | Cost for this project |
|---|---|---|
| Python alone + SciPy | Fastest path to reference ODEs and experiments | Many scalar, state-dependent integration steps per frame. Interpreter overhead makes interactive sweeps harder. |
| Rust + egui | Memory safety, portable binaries, low audio latency | More work integrating Qt accessibility and existing Python, Cantera and engineering analysis tools. A viable alternative for a standalone player. |
| Godot or a game engine | Excellent 3D scene tools, input and packaging | A second time step and a separate bridge to scientific tooling. A render frame cannot define an integration step. |
| **C++20 + pybind11 + Python/Qt 6** | Native numerical kernel, independent of renderer. Python drives validation, array processing, plots, exports and native widgets. Qt provides keyboard input and buffered audio. | Compiler and larger Qt downloads. Requires careful units at the binding and separate packaging on each desktop OS. |

Choose the last option. Keep the C++ physics independent of Qt and Python. Distribute buildable source first, test wheels on each platform before promising installers. Use dynamic Qt libraries and respect Qt redistribution obligations. Use SI internally. Keep presets as inputs without fitted output curves. Expose indicated metrics separately from any future brake or drivetrain quantities.

**3D decision.** Use ModernGL instanced meshes and depth testing inside Qt. The same scene runs in a desktop widget or an offscreen Linux EGL context for regression tests. Keep autorotation, camera and playback separate from the solver. The first build includes rigid kinematics, a cycle-averaged load experiment and acoustic rendering. The next mechanics milestone needs actual inertias, constraints and shared fluid connections.

### Reconsidering Rust

No Rust comparison was timed. The choice rests on the cost of replacing the tested kernel and its pybind11 interface. Rust can expose the same array-oriented boundary with PyO3. Its ownership model is attractive for a future real-time audio thread. Before rewriting, benchmark both implementations on the same saved builds, CPU, precision and tolerances. Measure pressure and energy residuals, cycle throughput, tail latency, package size and the cost of moving data across the Python boundary. Prefer the implementation that meets the numerical and desktop requirements with less maintenance.

### Where OpenFOAM fits

[OpenFOAM](https://openfoam.org/) is a free, open-source computational fluid dynamics toolkit. It solves field equations over a mesh. For example, an offline port study can hold valve lift fixed, impose measured pressures and estimate discharge coefficient from mass flow. Repeat across lifts and pressure ratios, check mesh convergence, then compare to a physical flow bench. A validated table could replace constant Cd. The interactive cylinder model assumes one uniform state, so it cannot resolve local jets or turbulence. The desktop app has no OpenFOAM dependency. See the [industry review](industry.md) for example cases.

## Milestones and acceptance tests

1. **Four-stroke laboratory.** Slider-crank, bidirectional compressible reservoirs, variable heat capacity, wall transfer, prescribed finite heat release. Iterate to periodic convergence. Check geometry, mass, energy, step refinement, motored operation and work from measured data. Compare a predicted trace to measurements without fitting. Add native cycle inspection, configurable firing phases, CSV and pressure-derived exhaust listening tests.
2. **Coupled engines.** Connect independent cylinder volumes to shared plenums, valves, shafts and loads via conservative mass, enthalpy and torque ports. Solve shaft acceleration from inertia, friction and load. Check coast-down, starting, measured speed transients, equal/opposite port flows and instantaneous shaft work. Establish a real-time deadline and profile before adding a live audio thread.
3. **Gas dynamics.** Finite-volume 1D compressible pipes, area changes, junctions, heat exchange, turbo maps, scavenging and two-stroke ports. Check against shock tubes, duct impedance data, compressor maps, then measured boost, pulse timing and spectra. Model two-stroke marine engines separately from medium-speed four-strokes.
4. **Combustion and validation.** Compare single-zone output with independent Cantera calculations. Add variable composition, delay, multi-zone heat release and knock only with appropriate data. Pre-register calibration engines, reserve separate holdouts and publish residuals across loads and fuels. Pair synchronized tachometer, microphone, pressure and dynamometer measurements. Use listening to find bugs and blind A/Bs to assess perception. Do not fit physics by ear.
5. **Other machines.** Share energy accounting and shaft ports, specialize chamber kinematics for opposed pistons and rotaries, add continuous-flow turbomachinery and separate electrical/magnetic solvers. Verify each against relevant measured maps before calling it supported. Later attach vehicle resistance, gears and propeller torque laws to the same shaft interface.
