# From cylinder pressure to shaft speed

Engine Lab computes a **four-stroke, single-zone air cycle**. Each cylinder
contains a well-mixed gas with one pressure and temperature. The operator
specifies geometry, port timing, reservoir conditions, heat release and
speed. The solver computes the trapped mass, pressure history, gas work and
exhaust flow. The optional shaft experiment uses a sequence of these steady
solutions to predict changes in speed under load.

A useful first check is to set released heat to zero on the road preset.
Compression still raises pressure. The cycle consumes net work because it
exchanges heat with the walls and has to pump gas through the ports.

## Crank angle and volume

The [native solver](../native/cycle.cpp) follows one cylinder from −360° to
+360°. Zero is firing top dead center (TDC). The piston reaches bottom dead
center (BDC) at −180° and +180°. Let `N` be speed in rpm, `B` bore, `S`
stroke, `L` connecting rod length and `C` compression ratio. Lengths are in
metres, pressure in absolute pascals and temperature in kelvin. The
[input layer](../src/enginesim/model.py) converts the editor's units.

For a rigid slider-crank with no pin offset, the piston travel from TDC
is the sum of crank throw and rod inclination effects. Use radians in
the trigonometric functions and degrees in the time conversion.

```text
r = S/2                       A = π B²/4
Vd = A S                      Vc = Vd/(C − 1)
x(θ) = r(1 − cos θ) + L − √(L² − r² sin² θ)
V(θ) = Vc + A x(θ)            Δt = Δθ_deg/(6 N)
```

The two terms in `x` matter even at mid-stroke. At 90° crank rotation the
rod is angled, so the piston has traveled more than half the stroke.

## Mass, energy and signs

The cylinder stores mass `m` and total internal energy `U`. Pressure follows
from the ideal gas law. The [open control-volume first law][reactor] gives
the update over one crank step.

```text
pV = m R T                       U = m u(T)
Δm = (ṁ_intake − ṁ_exhaust) Δt
ΔU = Q_release − Q_wall + H_net − W
W = p_mid ΔV                     H_net = h_upstream Δm
```

The last formula applies because at most one port is open. Incoming gas
carries the supplying reservoir's enthalpy. Outgoing gas carries cylinder
enthalpy. The same rule applies when flow reverses. The model neglects
bulk kinetic and potential energy inside the cylinder.

| Trace field | Positive direction | Sample meaning |
|---|---|---|
| `intake_kg_s` | Intake reservoir into cylinder | Mean rate over the next step |
| `exhaust_kg_s` | Cylinder into exhaust reservoir | Mean rate over the next step |
| `enthalpy_j` | Net transported enthalpy added to gas | Signed increment |
| `heat_j` | Prescribed heat added to gas | Increment |
| `wall_j` | Gas loses heat to wall | Signed increment |
| `work_j` | Gas does work on piston during expansion | Signed increment |

Pressure, volume, temperature, internal energy and mass are boundary values.
Ignore the last row's zero placeholders when averaging interval fields.
Enthalpy and internal energy use the NASA reference state, so their absolute
values can be negative. Energy differences control the update.

### Temperature-dependent gas properties

The gas remains 79% nitrogen and 21% oxygen by mole throughout the cycle.
The solver mixes [NASA9 coefficients][coefficients] by mole fraction.
The resulting specific gas constant is 288.1899 J/(kg K). With coefficient
indices starting at zero, the [polynomials][nasa9] are

```text
cp/R = a₀/T² + a₁/T + a₂ + a₃ T + a₄ T² + a₅ T³ + a₆ T⁴
h/R  = −a₀/T + a₁ ln T + a₂ T + a₃ T²/2 + a₄ T³/3 + a₅ T⁴/4 + a₆ T⁵/5 + a₇
u = h − RT                      cv = cp − R
```

The coefficients switch at 1,000 K. The ninth coefficient is for entropy,
which the cylinder update does not need. Given the updated specific energy
`U/m`, Newton iteration corrects temperature by `(U/m − u(T))/cv(T)`.
The solver accepts a correction below 10⁻⁶ K within ten iterations and
requires a recovered temperature from 200 to 6,000 K. The valid polynomial
range says little about the accuracy of frozen composition at flame
temperatures. Dissociation and combustion products can change both
heat capacity and molecular weight.

## Gas exchange

The intake opens at −360° and closes at `−180° + ivc`. The exhaust opens
at `180° − evo` and closes at +360°. There is no overlap. For fractional
progress `s` through an opening, the manual effective area is
`(CdA)_peak sin²(πs)`. The supplied peak area already includes the discharge
coefficient. Area is zero outside the opening. With the [configurable
head](head.md), lift follows the same squared sine. The solver computes
effective area from the smaller of curtain area and circular seat area at
each interval midpoint. At high lift, area can reach a plateau before the
cam reaches its maximum.

For either port, take the high-pressure side as upstream. Treat its state
as a stagnation condition and freeze `γ = cp/(cp − R)` at its temperature.
The [isentropic nozzle approximation][nozzle] gives mass flow magnitude

```text
q* = [2/(γ + 1)]^(γ/(γ − 1))
q  = max(p_down/p_up, q*)
z  = q^(1/γ)
|ṁ| = CdA p_up √[2γ (z² − q z) / ((γ − 1) R T_up)]
```

Below the critical pressure ratio, lowering downstream pressure further
leaves the mass flux unchanged. At equal pressure the flux vanishes.
The reservoirs retain fixed pressure and temperature even under reverse
flow. This excludes filling dynamics, manifold interaction and pressure
waves traveling back from the exhaust.

## Heat release and wall transfer

The standard run tracks fresh intake mass from the start of each cycle.
Intake backflow removes the same fresh fraction as in the mixed cylinder.
The retained fresh mass times the requested J/kg air sets the available
heat. For closed-cylinder experiments the caller supplies an energy in
joules instead.

With burn start `θs` and duration `D`, the [normalized Wiebe law][wiebe]
uses shape exponent 3 and coefficient 5.

```text
x = clamp((θ − θs)/D, 0, 1)
f(θ) = [1 − exp(−5 x³)]/[1 − exp(−5)]
Q_release = Q_available [f(θ + Δθ) − f(θ)]
```

Taking differences makes the increments sum to the specified heat when
the interval includes the whole burn. Heat release is an input. The solver
does not inject fuel mass, propagate a flame, calculate autoignition or
predict knock, misfire and emissions. Changing speed changes the physical
time available for a fixed burn angle.

Wall exchange uses the [Hohenberg correlation][heat] with instantaneous
volume in m³, **pressure in bar** and mean piston speed in m/s. The area
models two flat faces and the cylindrical side wall, including clearance.

```text
S_mean = 2 S N/60
h_wall = 130 V^(−0.06) p_bar^0.8 T^(−0.4) (S_mean + 1.4)^0.8
A_wall = 2 A + 4 V/B
Q_wall = h_wall A_wall (T − T_wall) Δt
```

Cold gas can gain heat from a warmer wall. Wall temperature is prescribed
and the heat-transfer coefficient is empirical. Its uncertainty can be
large outside the engines and conditions used to derive it.

## Integration and convergence

1. Compute the exact volume difference across the crank step. Predict a
   midpoint temperature from heat release, initial gas work and wall loss.
   Use the mean of the two endpoint volumes for midpoint pressure.
2. Estimate transported mass with cylinder pressure linearized about the
   predicted midpoint. The pressure slope with respect to transported mass
   is `R [T + (h_upstream − u)/cv] / (2 V)`. Bracket the flow between zero
   and the smaller magnitude of the explicit flow increment and the
   increment reaching pressure equality. Apply 26 bisections. This limits
   oscillation as pressure approaches equilibrium.
3. Correct midpoint temperature for flow enthalpy. Recompute pressure with
   the midpoint mass, then evaluate work, net transported enthalpy and wall
   heat. Update mass and energy and invert the gas law for temperature.
4. For periodic runs start at the exhaust reservoir state. Repeat the
   720° cycle until the larger relative change in mass or temperature
   between successive cycle boundaries is below 10⁻⁷. Report failure
   after 50 cycles. A closed experiment uses its own initial state and
   advances once with both ports shut.

The standard resolution is four steps per degree. Periodicity checks
agreement between cycles at a fixed resolution. Refine the step separately
when comparing work, pressure peaks or flow. The [Cantera check](../benchmarks/README.md#optional-check-against-cantera)
demonstrates second-order convergence for closed adiabatic compression.
That result does not establish the same rate at a port reversal.

## Torque, power and the shaft experiment

For `n` identical cylinders, shift each reference trace by that cylinder's
firing angle and sum the contributions. Fractional shifts linearly
interpolate neighboring periodic samples. The gas torque uses a constant
101,325 Pa crankcase pressure. Its contribution integrates to zero over
the full cycle because the piston returns to its starting volume.

```text
τ_gas = Σ_cylinders (p_mid − p_case) ΔV / Δθ_rad
W_total = n Σ_steps p_mid ΔV
IMEP = W_total/(n Vd)          τ_indicated = W_total/(4π)
P_indicated = W_total N/120    [W]
```

These are **net indicated** quantities, including gas exchange. To estimate
brake power one would also need mechanical losses and accessory loads.
With independent cylinders, firing order changes torque ripple and
exhaust timing while leaving mean work unchanged.

The [shaft model](../src/enginesim/shaft.py) samples mean torque and
exhaust flow at 13 speeds from half to twice the starting rpm, clipping to
100–18,000 rpm and merging duplicate endpoints. It interpolates mean torque
linearly with speed. With inertia `J`, constant resistance `τ₀`, and
quadratic resistance `τq` specified at starting speed `N₀`,

```text
ω = π N/30                       E_rot = J ω²/2
J dω/dt = τ_indicated(N) − τ₀ − τq (N/N₀)²
cycles = ∫ (N/120) dt
```

SciPy integrates the speed with adaptive RK45, a maximum time step of
0.01 s and a stop at the speed map boundary. The accumulated cycle count
drives audio phase. This is a quasi-steady approximation. It omits torque
ripple in the speed equation, starting, stall, turbo lag and shaft
flexibility. A quadratic load approximates a propeller under fixed
conditions. It does not compute thrust or vessel motion.

For a reproducible four-second load test run

```sh
uv run --no-sync engine-sim --preset road --inertia 0.7 --load 85 --propeller 12
```

At 3,000 rpm the example produces 167.41 N·m of indicated torque.
Initial resistance is 97 N·m, so the 0.7 kg·m² shaft accelerates at about
100.58 rad/s². As speed rises the resistance increases. The simulation
reaches 5,412.93 rpm after four seconds. These are model outputs for an
illustrative engine.

## What has been checked

- [Cycle tests](../tests/test_cycle.py) cover geometry, gas properties,
  choking, reverse flow, conservation, periodicity, work and refinement.
  [Shaft tests](../tests/test_shaft.py) include analytic acceleration,
  quadratic coast-down and the rotational energy balance.
- [Measured work tests](../tests/test_measurements.py) use native kinematics
  with measured pressures. The separate [forward comparison](../benchmarks/README.md#forward-pressure-comparison)
  predicts pressure under assumptions about trapped charge and heat release.
  At two near-stoichiometric hydrogen points the simulated pressure peak
  is roughly 46–47% too low. These data cover one engine near 2,000 rpm.
- The [acoustic model](acoustics.md) consumes the summed exhaust flow.
  Sound cannot establish cylinder pressure, shaft power or real sound
  level. The road, truck and marine examples lack matching dynamometer
  or microphone measurements.

## Equation sources

The linked implementations and equation documentation were checked directly.
The paper and technical report citations below identify the sources credited
by those implementations. Their full texts were not independently reviewed.

- McBride, Zehe and Gordon (2002), *NASA Glenn Coefficients for Calculating
  Thermodynamic Properties of Individual Species*, NASA/TP-2002-211556.
  See Cantera 3.2.0 [polynomials][nasa9], [air data][coefficients] and
  [control-volume conservation equations][reactor].
- Hohenberg (1979), [*Advanced Approaches for Heat Transfer Calculations*](https://doi.org/10.4271/790825),
  SAE 790825. The implementation follows [Combusta's published formula][heat].
- The [Modular 0D Framework][nozzle] documents slider-crank kinematics,
  compressible flow and the [normalized Wiebe formulation][wiebe]. It
  references Heywood, *Internal Combustion Engine Fundamentals* (1988),
  and NASA Glenn's mass-flow choking derivation.
- [Experimental data and attribution](../benchmarks/README.md#attribution-and-reuse)
  describe the four hydrogen test points, excerpt processing and reuse terms.

[reactor]: https://github.com/Cantera/cantera/blob/v3.2.0/doc/sphinx/reference/reactors/controlreactor.md
[nasa9]: https://github.com/Cantera/cantera/blob/v3.2.0/doc/sphinx/reference/thermo/species-thermo.md#the-nasa-9-coefficient-polynomial-parameterization
[coefficients]: https://github.com/Cantera/cantera/blob/v3.2.0/data/airNASA9.yaml
[nozzle]: https://github.com/1844514356zjc-dev/modular-0d-framework/blob/a55ab8a46b9b7c3bb11cafb783c244f628fb6624/README.md#exchange-areas-and-compressible-flow
[wiebe]: https://github.com/1844514356zjc-dev/modular-0d-framework/blob/a55ab8a46b9b7c3bb11cafb783c244f628fb6624/README.md#wiebe-and-wall-models
[heat]: https://github.com/alpztel/combusta/blob/15dc909823bf0e5f2f7118d435d4f115cf9479b2/docs/theory.md
