# Research guide for the next contributor

Start with the evidence for the system you are changing. Reopen the cited papers, datasets or upstream source, check assumptions against the current implementation, and find further primary references wherever evidence is missing or conflicting. Record access limitations. Keep permanent links, versions, units, validation domain and licenses with each result.

| Question | Read first | What still needs independent evidence |
|---|---|---|
| What is worth building? | [Development plan](plan.md) and [open-source projects, commercial tools, Steam and community discussions](landscape.md) | Interview builders, check current releases and review vendor documentation. Community posts illustrate individual experiences. |
| What can we learn from NASA and industry? | [NASA T-MATS, CEA, pyCycle, engineering studies, OpenFOAM and multibody solvers](industry.md) | Reproduce benchmark cases under matched boundary conditions. Commercial tools were studied through public examples. |
| How do the equations reach the code? | [Physics, equations and sources](physics.md), [valves](head.md) and [C++ kernel](../native/cycle.cpp) | Validate effective flows on a flow bench and heat release against measured conditions. |
| How close are the predictions? | [RWTH hydrogen experiment, attribution, limitations and Cantera results](../benchmarks/README.md) and [pressure comparison](pressure.png) | Retain all four visible points as regression cases. Select unseen loads and an independent geometry before evaluating a changed combustion law. |
| Which assumptions matter for hydrogen? | [Pressure error audit](pressure-audit.md) and [SwRI timing evidence, definitions and independent simulations](combustion-sources.md) | Source trapped mass, residual fraction, motored pressure and valve timing. Keep the two reserved SwRI conditions unseen. |
| What can the user build? | [Ten starting geometries and provenance](catalog.md), [3D constraints](assembly.md) and [editor guide](../README.md#design-an-engine) | Verify production dimensions against manuals, real journal arrangements, turbo hardware and tolerances. |
| What is audible and why? | [Acoustics papers, tests and listening notes](acoustics.md) and [separate-bank experiment](../benchmarks/banks.py) | Acquire licensed, synchronized in-cylinder, crank, load and microphone data. Keep subjective listening outside calibration. |

## Research handoff

1. Read [the current handover](../HANDOVER.md) and open the relevant sources above before proposing equations. Identify which properties are measured, assumed, derived or fitted.
2. Search for independent evidence if coverage is poor. Prefer an original paper, public data repository, standard or manufacturer manual. A citation in a project README is a lead until checked. If the network blocks a source, keep that limitation visible and do the reproducible checks you can.
3. Write down an acceptance test, baseline and held-out cases first. Keep numerical correctness separate from physical accuracy. Include failures. Do not infer engine performance from the visual model or an advertised spec.
4. Commit new research notes and reproducible experiments alongside relevant changes when authorized. Update this index and HANDOVER.md. Respect third-party licenses. Link to sources instead of redistributing restricted papers, assets or software.
