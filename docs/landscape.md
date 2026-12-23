# What engine builders and engineers need

**Recommendation.** Let someone change one design variable, rerun the same operating point and explain the difference using a plot, an energy balance and a recording. Preserve the previous run for comparison. The strongest reason to open the source is that anyone can follow a displayed number back to the model that produced it.

This review draws on the linked project documentation, examples, source files and issue threads. We did not benchmark these products. The Steam store and commercial vendor sites were outside the available network access. Steam links are leads, with separately sourced evidence where available. Prices, current releases, ratings and market share remain unverified.

For a closer look at how these methods fit together, see [NASA, industry research and 3D workflows](industry.md).

## Free and open projects

| Project and evidence | What it does | Design implication |
| --- | --- | --- |
| [Ange Yaghi’s original Engine Simulator](https://github.com/ange-yaghi/engine-sim#what-is-this) | Interactive throttle, clutch, dyno, RPM hold, engine script reload and audio controls. Its author explicitly limits accuracy claims to a game. | Keep the short edit–run–listen loop. Explain the limits of every measurement. |
| [Engine Simulator Community Edition](https://github.com/Engine-Simulator/engine-sim-community-edition#project-status) | Free Windows distribution. Its maintainer describes this repository as distribution only and the edition as no longer actively maintained. | Keep examples, editable models, build instructions and corresponding source together for each release. |
| [DasEtwas/enginesound](https://github.com/DasEtwas/enginesound#features) | Rust synth with pipe reflections, intake/exhaust/vibration mixing, real-time sliders, headless WAV export and warmup. | Render from the same physical state used by the plots. Keep the raw signal alongside any listening mix. |
| [Cantera’s diesel example](https://github.com/Cantera/cantera/blob/main/samples/python/reactors/ic_engine.py) | Moving wall, valves, gaseous n-dodecane injection, reactor chemistry and integrated work. Its own header warns about simplifications. | Reproduce a matched case offline to compare assumptions. Agreement between two codes alone cannot establish real-world accuracy. |
| [CMT–UPV OpenWAM](https://github.com/CMT-UPV/OpenWAM/tree/master/Source) | One-dimensional gas dynamics with separate pipes, boundaries, engine and turbocompressor modules. | When runner length changes, check pressure-wave return time and cylinder filling together. A delay in the audio output alone cannot model scavenging. |
| [OpenModelica](https://github.com/OpenModelica/OpenModelica#openmodelica-environment) and the [Modelica Standard Library V6](https://github.com/modelica/ModelicaStandardLibrary/blob/master/Modelica/Mechanics/MultiBody/Examples/Loops/EngineV6.mo) | The graphical environment can compose physical components. The V6 example exposes crank offsets, cylinder inclination, speed, raw torque and filtered torque. | Give each cylinder explicit phase and geometry. Keep display smoothing separate from mechanical integration. |
| [OpenFOAM 8 coldEngineFoam](https://github.com/OpenFOAM/OpenFOAM-8/blob/master/applications/solvers/combustion/coldEngineFoam/coldEngineFoam.C) | A specific CFD solver for unburned engine flow with a moving mesh. | Use offline cases for selected port-flow questions. A full three-dimensional solve is a poor fit for every interactive edit. |
| [FASTSim](https://github.com/NatLabRockies/fastsim) and [SINTEF FEEMS](https://github.com/SINTEF/FEEMS) | FASTSim runs passenger and heavy-duty vehicle drive cycles. FEEMS models marine machinery, propulsion, fuel and energy balances. | Expose shaft power and fuel rate to separate vehicle, generator and propeller models. Validate energy over a duty cycle as well as work over a crank cycle. |
| [OpenMDAO pyCycle](https://github.com/OpenMDAO/pyCycle#pycycle) and [ThermoPower](https://github.com/casella/ThermoPower) | Gas turbine cycle modeling and dynamic thermal-system components respectively. | For turbines and steam plants, connect flows and shafts without assuming every prime mover has pistons or a firing order. |

## Professional and commercial workflows

| Evidence | What it establishes | Useful benchmark |
| --- | --- | --- |
| [GT-POWER / GT-SUITE course project](https://github.com/sakabir/si-engine-p1-hybrid-ecms) | An academic use case requiring a GT-SUITE license, with a four-cylinder spark-ignition model and sweeps over speed, air–fuel ratio, spark and load. | Export pressure against volume and crank angle, indicated and brake mean effective pressures, volumetric efficiency and brake-specific fuel consumption. Only report brake quantities when mechanical losses are modeled. |
| [MathWorks Simscape hybrid example](https://github.com/mathworks/Simscape-Hybrid-Electric-Vehicle-Model) | A public example using commercial MATLAB, Simulink and Simscape products. Components have separate test setups before vehicle integration. | Test the engine and controller independently, then compare whole-vehicle tracking on a prescribed cycle. |
| [NASA TTECTrA](https://github.com/nasa/TTECTrA#introduction) | NASA documents a turbine-engine transient control design workflow using MATLAB, Simulink and Control System Toolbox. The tool itself has open source code. | Check time to reach commanded speed, actuator limits and overshoot during transients. A steady torque curve misses these effects. |
| [BeamNG.tech and BeamNGpy](https://github.com/BeamNG/BeamNGpy#features) | The vendor documents an engineering branch of its vehicle simulator with a Python control API, repeatable trajectories, gear selection and sensors. | Make scenarios reproducible without manual driving and separate simulated values from modeled sensor noise. |

These examples establish specific uses. They do not rank commercial tools. Further vendor leads for engine gas exchange and spray combustion include [AVL](https://www.avl.com/) and [CONVERGE](https://convergecfd.com/).

## Steam references

| Game to examine | Evidence and takeaway |
| --- | --- |
| [Automation – The Car Company Tycoon Game](https://store.steampowered.com/app/293760/) | The [official exporter SDK](https://github.com/AutomationStaff/ExporterSDK) and a [community CSV exporter](https://github.com/EndfinityDev/csvExporter) document a way to take builds into external tools. Make export straightforward enough that users can compare many variants in a spreadsheet. |
| [BeamNG.drive](https://store.steampowered.com/app/284160/) | [BeamNG’s own description](https://github.com/BeamNG/BeamNGpy) distinguishes the driving game from its engineering fork. In a future driving mode, let users feel gearing and engine braking. API features above refer specifically to BeamNG.tech. |
| [Engine Simulator](https://store.steampowered.com/app/2381500/) | [Community discussion](https://github.com/ange-yaghi/engine-sim/issues/446) links this listing. The maintainer distinguishes the successor from the free edition. Verify its available features before designing comparisons. |
| [Steam Engine Simulator](https://store.steampowered.com/app/2381620/) | A separate title to examine for boiler, valve and flywheel interactions. Check whether a learner can trace the path from supplied heat to shaft work. |

## Community evidence

These are self-selected GitHub reports from two closely related projects. They reveal concrete tasks and frustrations. They cannot estimate how common each problem is or stand in for Steam reviews.

| What people reported | How to test a proposed improvement |
| --- | --- |
| [Linux requests and enthusiasm for unusual builds](https://github.com/Engine-Simulator/engine-sim-community-edition/issues/6), plus [disagreement about needing Steam](https://github.com/ange-yaghi/engine-sim/issues/446) | Give a new user a source archive and one unusual example. Can they run and modify it offline on their OS? |
| [A class struggled to locate the air–fuel ratio setting](https://github.com/ange-yaghi/engine-sim/issues/459). Another user asked [how to change a cam profile](https://github.com/Engine-Simulator/engine-sim-community-edition/issues/86). | For every editable setting, show units, valid range, definition and which outputs it can affect. Distinguish imposed targets from solved values. |
| [Unlabeled axes](https://github.com/ange-yaghi/engine-sim/issues/453) and [requests for unit choices](https://github.com/Engine-Simulator/engine-sim-community-edition/issues/91) | Verify that a saved plot or CSV makes sense outside the app. State absolute or gauge pressure, angle reference, units and sign convention. |
| [A blind user liked the simulation but needed screen-reader access](https://github.com/Engine-Simulator/engine-sim-community-edition/issues/83) | Run an example, edit a dimension and read peak pressure using the keyboard and a screen reader. Include text values for graphical displays. |
| [Choppy sound with more than five cylinders](https://github.com/ange-yaghi/engine-sim/issues/451) and [crackling on a particular output device](https://github.com/Engine-Simulator/engine-sim-community-edition/issues/102) | Compare offline WAV and live playback across cylinder counts, sample rates and output devices. Log missed buffer deadlines separately from physical solver errors. The reports alone cannot establish the cause. |

## A fair comparison experiment

1. Freeze the geometry, valve events, fuel, inlet and outlet conditions, load, speed and measurement positions. Record the model version and numerical step size. Describe missing inputs as uncertainties.
2. Compare cylinder pressure against crank angle and integrated work against independent measurements. Keep at least one speed, load and geometry out of calibration. Publish poor matches alongside good ones.
3. For evenly spaced four-stroke firing, expect an event rate of cylinder count × RPM / 120 Hz. At 3,000 RPM a four-cylinder produces 100 events per second. The strongest spectral peak can be a harmonic. For uneven firing, check the complete event sequence.
4. Compare recordings at matched speed and microphone position. Preserve unprocessed audio for measurement. Randomize and loudness-match copies for listening trials only. If perceived realism improves while the pressure or work errors grow, investigate the acoustic model and measurement chain before changing combustion parameters.
