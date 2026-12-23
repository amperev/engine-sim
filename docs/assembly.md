# What the 3D assembly represents

The [assembly generator](../src/enginesim/assembly.py) places each part from the engine settings and crank angle. The [renderer](../src/enginesim/view3d.py) draws indexed, instanced triangle meshes with an orthographic camera. The inspection clock advances in crank degrees. Orbit, zoom, pan and the liner toggle affect only the view. On machines without OpenGL 3.3 the app can fall back to the Sections view.

## Constraints and units

The shaft lies along X in a world measured in millimetres. Each cylinder tilts about X by half the included bank angle. The tilt alternates in sign by cylinder. For a local crank angle α equal to global angle minus firing phase, crank radius r and rod length L, the joint coordinates in the local YZ plane are

```text
crankpin = (r cos α, r sin α)
wrist    = (r cos α + √(L² − r² sin² α), 0)
```

Angles are converted to radians before evaluating sine and cosine. The rod joins the two points. The piston translates along the bank axis. The liner has a bore equal to the configured bore and an equivalent flat clearance above the piston at top dead centre of S/(C−1), where S is stroke and C is compression ratio.

The [assembly tests](../tests/test_assembly.py) measure joint separation and reconstruct chamber volume from wrist travel and clearance. They compare that volume with the native calculation every 5° across 720°. They also check the positions of the rendered valve faces and the camera framing for inline, V and 180° layouts.

## Reading the model

- With the liners visible, cyan marks intake valves and amber marks exhaust valves. A configured head supplies each disc's centre, diameter and maximum lift. Travel follows the squared-sine cam profile, even when the effective flow area reaches its seat limit before full lift. With manual port areas, one illustrative valve per port follows the same schedule. Its size and lift are schematic.
- An amber crown band marks the interval from burn start to exhaust opening when released heat is positive. Crown tint during that interval varies with pressure relative to peak cycle pressure. Each cylinder samples the same pressure trace at its own phase offset. The cylinder gas model is spatially uniform.
- The camera fits the swept envelopes of the rotating assembly and individual banks. Framing stays fixed through the cycle. A ground grid tracks the camera and changes spacing with zoom. The grid is a visual aid. Studio reflections, screen-space contact shading and a soft shadow beneath the shaft help separate nearby parts.

## Limits

The crankshaft has one throw per cylinder on a pitch of 1.19 bores for inspection. The V8 example shows alternating banks and firing phases. Shared journals, real bank staggering, bearing reactions and balance would require a configurable crankshaft model.

The supports, springs, counterweights, fasteners, flywheel, piston details and pulley are illustrative. Secondary parts can overlap for unusual proportions. The simulator does not derive structural inertia, fatigue, wear, vibration or collision clearance from these meshes. See [industry examples](industry.md) for possible multibody and flow comparisons.
