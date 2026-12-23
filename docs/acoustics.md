# How exhaust flow becomes sound

The input to [the acoustic model](../src/enginesim/acoustics.py) is the sum of phased, signed exhaust mass flows over one four-stroke cycle. A positive sample means gas leaves the engine. The model assumes a single straight circular pipe, a prescribed inlet flow, steady speed and a uniform mean gas temperature. Propagation is one-way with respect to the engine solver. Reflections change the sound without changing cylinder pressure or torque.

## A frequency-domain experiment

1. Sample one cycle uniformly on the half-open interval from 0° to 720°. A complex Fourier coefficient at index `n` describes a component at `f = n × rpm / 120` Hz. Use the time convention `exp(iωt)` with `ω = 2πf`. Identical cylinders evenly spaced in firing phase cancel orders outside multiples of the cylinder count. Uneven timing leaves other orders. The simulation does not insert tones at expected firing frequencies.
2. Approximate the exhaust as an ideal gas with `γ = 1.33`, `R = 287.05 J/(kg K)`, `Pr = 0.71` and `c = √(γRT)`. Estimate air viscosity with Sutherland's law and density at 101325 Pa. Use the kinematic viscosity `ν = μ/ρ`. These constants describe an approximate acoustic medium. Real exhaust composition and temperature vary.
3. For radius `a` and length `L` in metres, use the lowest-order viscothermal approximation to the propagation constant and the second-order unflanged pressure reflection. With `D` denoting one-way propagation and `B` pressure reflection at the pipe exit,

```text
α = (1 + (γ − 1)/√Pr) √(ων/2) / (a c)
D = exp(−L [iω/c + (1+i) α])
x = iωa/c
B = −(1 + 0.167 x) / (1 + 1.393 x + 0.457 x²)
```

4. Solve for outgoing flow. Forward and backward pressure waves contribute opposite signs to mass flow. For a unit forward wave at the inlet, inlet flow is proportional to `1 − B D²`, and outlet flow to `D(1 − B)`. Their ratio includes successive round trips. At a reference distance of one metre, use the compact free-space monopole approximation to convert the outlet flow to pressure. The arbitrary time origin omits free-space flight time.

```text
ṁ_out(ω) = ṁ_in(ω) D (1 − B) / (1 − B D²)
p(ω) = iω ṁ_out(ω) / (4π distance)
```

5. The derivative rejects DC. Apply a raised cosine over the last 20% of the available band. The band ends at the lowest of the input Nyquist frequency, 24 kHz and the first transverse mode `1.84118 c/(2πa)`. This cannot repair aliasing already in the input. A periodic cubic spline reads an oversampled inverse transform at 48 kHz. Four seconds contain an integer number of cycles when rpm is a multiple of 30. At other speeds the preview preserves the requested speed and its ends may differ in phase.

## Listening and verification

Use `pressure(...)` for relative amplitude analysis before playback gain. Its units are Pa under the approximations above. Use `render(...)` for listening and `wav_bytes(...)` for mono 16-bit WAV. Each preview scales its own peak to 0.8 full scale with a 20 µPa floor on the denominator to avoid amplifying numerical residue. Start at low playback volume. Comparing loudness across separately normalized WAVs cannot validate power or sound pressure level.

[Tests](../tests/test_acoustics.py) check reflection passivity, low-frequency end correction, the short-pipe monopole limit, linearity, pitch, cycle continuity, DC rejection, out-of-band rejection and WAV encoding. A closed–open tube gives a useful independent estimate of the first resonance, `c/[4(L + 0.6133a)]`. Boundary losses shift the peak slightly. These are mathematical checks. Experimental validation remains open.

The approximations degrade when the acoustic wavelength approaches the pipe diameter, the viscous boundary layer fills the duct, or flow speed and pressure fluctuations become large. A monopole is most defensible when `ωa/c ≪ 1`. A thin-wall air termination in still air also misses the jet and the temperature jump to ambient. A bare pipe can ring strongly. This model omits manifold junctions, mufflers, turbulent noise, nonlinear waves, engine block vibration, intake sound, microphone directivity and cycle variability.

For a physical comparison, record crank position, load, speed, geometry, temperatures and calibrated microphone pressure together. Hold out entire engines and operating points. Compare order amplitudes, phase, resonance frequencies and band energy before randomized level-matched listening. A discrepancy warrants a new physical hypothesis and another held-out check. An appealing sound alone cannot validate combustion.

### What the first presets sound like

The four steady-speed previews were auditioned and compared with the one-second magnitude spectra of the unscaled pressure signals. The road four and marine six have sustained, nearly single-note tones. The twin and truck have more audible harmonics. The 270° twin repeats every 720°, so a harmonic of the 35 Hz cycle rate can dominate over the 70 Hz average firing rate.

| Initial preset | rpm | Strongest component | Share of squared spectral magnitude | Change from 4 to 8 steps per degree |
|---|---:|---:|---:|---:|
| Road four | 3000 | 100 Hz | 91.4% | 0.017% |
| Road 270° twin | 4200 | 175 Hz | 58.6% | 0.022% |
| Truck six | 1500 | 75 Hz | 62.2% | 0.084% |
| Marine six | 720 | 36 Hz | 91.2% | 0.056% |

To reproduce, take `s = abs(np.fft.rfft(pressure(..., seconds=1)))` using `Run(engine, 4).flow` and then `Run(engine, 8).flow`. The peak bin is in Hz. Compute the share as `max(s)**2 / (s @ s)` on the first spectrum. The change is the Euclidean norm of the difference divided by the norm of the finer spectrum. This measures sensitivity to angular resolution. It cannot establish accuracy against a recording. A separate test asserts that the change stays below 1% across the presets without fitting to these peak frequencies or matching the clips by ear.

## Sources and reproducibility

* D. H. Keefe (1984), [Acoustical wave propagation in cylindrical ducts](https://doi.org/10.1121/1.390300). The lowest-order approximation keeps the leading boundary loss and phase terms with the plane-wave characteristic impedance.
* F. Silva et al. (2009), [Approximation formulae for the acoustic radiation impedance of a cylindrical pipe](https://doi.org/10.1016/j.jsv.2008.11.008). Convert normalized radiation impedance `z` to pressure reflection with `B = (z − 1)/(z + 1)`.
* The equations and coefficients were checked against the documentation embedded in [INRIA Openwind 0.12.4](https://pypi.org/project/openwind/0.12.4/), specifically `continuous/thermoviscous_models.py` (`LowestOrder`) and `continuous/radiation_silva.py` (`RadiationPade2ndOrder`, corrected sign convention). The article links are bibliographic references. Openwind is neither bundled nor required.
* [ESC-50](https://github.com/karolpiczak/ESC-50) contains 40 engine clips in [its metadata](https://github.com/karolpiczak/ESC-50/blob/master/meta/esc50.csv). They lack the synchronized operating conditions above and the dataset has noncommercial terms. No recordings are used here.

## Speed changes under load

The [shaft experiment](../src/enginesim/shaft.py) tabulates signed, phased mass flow at each speed. At a given output time it integrates rpm/120 to obtain accumulated cycles and interpolates flow across the neighbouring crank angles and speeds. The half-sample shift places interval averages at interval centers. A half-second extension at each end, with constant speed and outer windowing, reduces contamination from Fourier wraparound. A single fixed-time pipe filter is applied before trimming and peak scaling. Long-lived resonances may exceed this padding. The minimum input Nyquist frequency over the sweep limits the bandwidth. This is a quasi-steady approximation to the source, without manifold memory or cylinder variability. Independent phase and speed tests check the shaft dynamics.

The V8 was added after the initial listening comparison above. The same numerical refinement test includes this preset.

## Why an evenly firing V8 sounds so uniform here

In the LS3 example at 3,000 rpm the cycle frequency is 25 Hz. Four events
per bank occur at uneven intervals. The eight events together are uniformly
spaced. The first test summed their mass flows into one straight pipe, as
the desktop still does. A second experiment sent each bank to an identical
separate pipe. Each virtual probe hears just one bank, with equal distance
and no cross-talk. Use the same overall playback gain on both channels.

```sh
uv run --no-sync python benchmarks/banks.py --preset ls3 --wav banks.wav
```

The combined example sounded like a steady high note. An isolated bank
produced a lower, still tonal sound. The dominant bank component was 75 Hz
(84.60% of squared spectral magnitude). With both banks summed, it was
200 Hz (94.60%). Adding the two **unscaled pressure** traces reproduced
the single-pipe calculation to a relative L2 difference of 1.2 × 10⁻¹⁴.
Equal linear transfer functions preserve the cancellation of the 75 Hz
component. Merely splitting the signal into two equal paths cannot change
the coherent sum.

This is a diagnostic test of phase and linearity. The WAV channels are
isolated virtual probes. Real collectors, unequal path lengths, microphone
placement, nonlinear waves, backpressure and combustion variability need
independent geometry and measurements. No settings were adjusted to
reproduce a particular recording.
