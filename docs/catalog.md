# Ten starting geometries

These examples let you compare piston motion and firing sequences under the
same conditions. Try the Supra and Skyline at 90° after firing TDC. Both have
an 86 mm bore and the same firing order. The Skyline's shorter stroke changes
piston travel and swept volume.

## Dimensions and variants

Bore, stroke and rod length are in mm. CR is the nominal geometric compression
ratio to one. The cc column is an **independent reference** for total swept
volume. The simulator calculates displacement from bore, stroke and cylinder
count. It never uses the reference cc as an input.

| Key | Engine and application | Layout | Bore × stroke | CR | Rod estimate | cc | CSV line |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: |
| `2jz` | Toyota 2JZ-GTE, Supra RZ A80 | inline 6 | 86 × 86 | 8.5 | 142 | 2997 | 28250 |
| `rb26` | Nissan RB26DETT, Skyline GT-R R34 | inline 6 | 86 × 73.7 | 8.5 | 121.5 | 2568 | 19835 |
| `k20` | Honda K20A2, European Civic Type R EP3 | inline 4 | 86 × 86 | 11 | 139 | 1998 | 12190 |
| `4g63` | Mitsubishi 4G63T, Lancer Evolution VIII | inline 4 | 85 × 88 | 8.8 | 150 | 1997 | 19442 |
| `ej257` | Subaru EJ257, 2008 US Impreza WRX STI | opposed 4, 180° | 99.5 × 79 | 8.2 | 130.5 | 2457 | 26835 |
| `s54` | BMW S54B32, E46 M3 | inline 6 | 87 × 91 | 11.5 | 139 | 3246 | 5207 |
| `ls3` | Chevrolet LS3, 2008 C6 Corvette | V8, 90° | 103.25 × 92 | 10.7 | 154.9 | 6162 | 6290 |
| `coyote` | Ford Coyote Gen 2, 2015 Mustang GT | V8, 90° | 92.2 × 92.7 | 11 | 150.7 | 4951 | 10922 |
| `f136` | Ferrari F136 FB, 458 Italia | V8, 90° | 94 × 81 | 12.5 | 142 | 4497 | 8782 |
| `vr6` | Volkswagen AAA, Golf Mk3 2.8 | VR6, 15° | 81 × 90.3 | 10 | 164 | 2792 | 29298 |

## Reading the phase editor

The [catalog](../src/enginesim/catalog.py) places each cylinder's firing TDC
at its zero-based position in the firing order multiplied by 720° / cylinder
count. The editor lists those angles **in assembly slot order**. Odd slots use
the positive half of the included bank angle, even slots the negative half.
Here are the cylinder numbers assigned to those slots, starting at slot 1.

| Keys | Firing order | Cylinder numbers in slot order |
| --- | --- | --- |
| `2jz`, `rb26`, `s54`, `vr6` | 1–5–3–6–2–4 | 1–2–3–4–5–6 |
| `k20`, `4g63` | 1–3–4–2 | 1–2–3–4 |
| `ej257` | 1–3–2–4 | 1–2–3–4 |
| `ls3` | 1–8–7–2–6–5–4–3 | 1–2–3–4–5–6–7–8 |
| `coyote` | 1–5–4–8–6–3–7–2 | 5–1–6–2–7–3–8–4 |
| `f136` | 1–8–3–6–4–5–2–7 | 8–1–7–2–6–3–5–4 |

For example, the Ford's first two slots are cylinders 5 and 1, so the phase
list starts with 90°, 0°. This interleaving aligns each V8 pair's crank
throws when viewed along the shaft. The Ford and Chevrolet show cross-plane
cranks. The Ferrari uses a representative flat-plane sequence and reverses
the second bank's numbering. Treat that mapping as provisional. The [assembly](assembly.md)
still has separate throws, schematic spacing and no bore offset or shared
VR6 head.

## What stays fixed

All ten use the [same road defaults](../src/enginesim/model.py), including
3,000 rpm, 1.00 bar absolute inlet, 1.05 bar absolute outlet and 2.3 MJ/kg
air released over 48°. **Even the turbocharged cars start unboosted.** Flow
areas, valve timing, heat transfer and the straight pipe also stay fixed.
There are no fitted performance curves, turbo maps, variable valve programs
or vehicle-specific recordings. Results are indicated gas work before
mechanical losses.

Every cylinder uses the same pressure and flow history, shifted in time.
Swapping two phases changes which piston fires but leaves the sum entering
the single pipe unchanged. A flat-plane and a cross-plane V8 would need
separate bank plumbing to capture the pulse grouping in their headers.

## Evidence and uncertainty

- The cc checks use the unchanged displacement figures at the lines above in
  [vehicle-makes-models, engines.csv](https://github.com/gor3a/vehicle-makes-models/blob/ad1d97654d7ac50b393bfeafad3b8b21f5f15657/data/csv/engines.csv),
  compiled by [gor3a](https://github.com/gor3a/vehicle-makes-models) from
  [autoevolution](https://www.autoevolution.com/) under
  [ODbL 1.0](https://opendatacommons.org/licenses/odbl/1-0/). Trim and market
  labels can differ. These rows establish a displacement comparison only.
  [Tests](../tests/test_catalog.py) allow 1 cc for published rounding or
  truncation. The largest discrepancy is the RB26 at 2568.65 vs 2568 cc.
- Bore and stroke cross-checks use the engineering examples in
  [EngineCalculator](https://github.com/GuilhermeCandiotto/EngineCalculator/tree/28eff862193838c3dcfb6f92f681ed8645c4224a/Data/Engines)
  (Japanese, European and American files), the
  [AAA layout](https://github.com/nicolas-found42/engine/blob/824842874326161821fc69207e7f8752953618bf/README.md)
  and the [458 geometry study](https://github.com/1210114-ops/f136-fb-simulator/blob/b760677d3259db88b7ca517287a097b11bc0cdc7/README.md).
  [Engine Bench's source notes](https://github.com/hadley8899/engine-bench/blob/ba9655bc1f55d6177a4ade30302d8c4959e67e8b/docs/PRESETS.md)
  identify Toyota RM502U, the Nissan R34 manual, Evo VIII specifications
  and Chevrolet LS3 specifications for dimensions and compression. No
  performance calibration from those projects is used.
- These are secondary references. Treat the other compression ratios as
  provisional variant assumptions and **all** rod lengths as approximate
  center-to-center distances. For example, [Enginebay](https://github.com/paveg/enginebay/tree/549b717831ca2b44cf6e0668620401e1d83cfd06/engines)
  lists 139 mm for a K20A where EngineCalculator lists 152 mm. This example
  uses 139 mm as a proxy for the European K20A2. The Ferrari rod is an
  estimate of 1.75 times stroke rounded to the nearest mm. Swept volume
  cannot verify rod length or compression.
- [rusEFI's firing-order table](https://github.com/rusefi/rusefi/blob/195071cc9cafd23dd9355a5a1f6617be90681f65/firmware/controllers/algo/firing_order.h)
  lists common inline, opposed, VR6, GM and Ferrari sequences. It distinguishes
  Ferrari flat-plane layouts from the wider Ferrari–Maserati family. The Ford
  uses the Coyote sequence, which differs from older Mustang engines. Verify
  variant-specific numbering against the applicable workshop manual before
  comparing any cylinder to measurements.
