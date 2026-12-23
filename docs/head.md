# Poppet valves and effective port area

The [head model](../src/enginesim/head.py) describes one cylinder. Each
port has one or two identical valves that open together. A head can have
two, three or four valves in total. These defaults fit an 80 mm bore.

| Input per port | Intake | Exhaust | Accepted values |
|---|---:|---:|---|
| Valve count `n` | 2 | 2 | Integer 1 or 2 |
| Nominal diameter `D` | 32 mm | 28 mm | 1–1,200 mm, subject to fit |
| Maximum lift `L` | 9 mm | 8 mm | Positive and at most `D` |
| Discharge coefficient `Cd` | 0.68 | 0.68 | Positive and at most 1 |

These input limits bound a geometric experiment. The defaults are
illustrative and have no flow-bench calibration.

## From lift to flow

For fractional progress `s` through the valve event, the lift fraction is
`f = sin²(πs)`. Outside the event, `f = 0`. At lift `f L`, the idealized
opening around the valve is a cylindrical curtain. Unrolling it gives a
rectangle of width `π D` and height `f L`. The circular seat limits the
area at high lift. Applying a constant discharge coefficient gives

```text
A_curtain = π D L f                  per valve
A_seat    = π D²/4                   per valve
CdA(f)    = n Cd min(A_curtain, A_seat)
```

The model uses the same nominal diameter for both areas. It neglects
seat angle, stem blockage, valve shrouding and changes in discharge
coefficient with lift, pressure ratio and flow direction. The
[gas exchange equations](physics.md#gas-exchange) use effective area
in m². Multiply the result in mm² by 10⁻⁶ for that calculation.

The full-lift curtain-to-seat area ratio `r = 4 L/D` determines when the
seat limits flow. For `r ≤ 1`, area follows lift throughout the event.
For `r > 1`, area reaches its maximum at `f = 1/r` and stays there while
lift exceeds that threshold. The same rule expressed in terms of peak
effective area is `CdA(f) = CdA(1) min(1, max(1, r) f)`.

The default intake reaches the seat limit at 8 mm lift. Increasing
maximum lift from 8 to 9 mm keeps peak area at 1,093.78 mm² and raises
area at half lift from 546.89 to 615.25 mm². A change to peak flow area
alone would miss this difference.

```python
from enginesim.head import Head

head = Head(intake_lift=9)
head.validate(bore_mm=80)
print(head.throat_ratio("intake"))  # 1.125
print(round(head.effective_area("intake"), 2))  # 1093.78 mm²
print(round(head.effective_area("intake", 0.5), 2))  # 615.25 mm²
```

## Bore fit

The plan view uses local X along the shaft and Z across it. The intake
and exhaust rows sit on opposite sides of the bore axis along X.
`head.centers(port, bore_mm)` returns each row's `(x, z)` coordinates
in mm. A single valve sits at `z = 0`. For two valves of radius `a`,
the centers sit at `z = ±(a + g/2)`. The fixed gap `g = 1 mm` applies
between discs and between each disc and the wall.

For bore radius `R`, the wall limits each row to
`|x| ≤ √((R − a − g)² − z²)`. A row fails if `R − a − g < |z|`.
The nearest opposing discs have a Z separation equal to the difference
of the rows' absolute Z offsets. By Pythagoras, the minimum X separation
is `√((aᵢ + aₑ + g)² − (|zᵢ| − |zₑ|)²)`. If the two X limits sum to
less than this, the rows cannot fit. Otherwise both offsets scale in
proportion to their X limits, using half the extra available separation.

This checks circular discs on parallel axes in one plane. Other layouts
may fit a smaller bore. The 1 mm gap is an illustration, without an
allowance for thermal expansion, seat inserts, a spark plug, injector,
springs or coolant passages. The check cannot establish piston clearance
or mechanical feasibility.

[Tests](../tests/test_head.py) check both flow limits, the transition at
8 mm, disc clearances for all four count combinations and a two-valve
case that fits exactly at 63 mm bore.
