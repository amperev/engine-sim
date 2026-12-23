# Hydrogen spark timing and burn duration

**Evidence limit.** A second engine supplies public per-cycle timing estimates
at one speed and a narrow load range. That is enough to define observables.
It does not establish a delay or burn law over mixture and load for the
[RWTH comparison](../benchmarks/README.md). Keep the four RWTH points as
visible regression cases.

## Independent engine evidence

He et al.'s [classification project][study] describes a SwRI X15H, a 15 L,
six-cylinder, port-injected hydrogen spark-ignition engine at 1,200 rpm and
16.4–16.9 bar **brake** mean effective pressure across three spark settings.
Cylinder 5 has [pressure-derived metrics][fields]. The [results CSV][csv]
includes those metrics alongside the classification outputs. The
[export code][export] identifies which columns came from the test data.

For the baseline setting only (`Cond1_BL`, spark at −8.113° relative to
firing TDC), the 6,986 manually labelled normal cycles give the following
summary in crank degrees. Reproduce it with the pinned file below.

| Quantity | 25th percentile | Median | 75th percentile |
|---|---:|---:|---:|
| Spark to 2% mass fraction burned | 10.31 | 11.06 | 11.74 |
| 10–90% mass fraction burned | 23.44 | 24.40 | 25.32 |

```python
import csv, io, statistics, urllib.request

source = (
    "https://raw.githubusercontent.com/George0308/H2-Combustion-Classification/"
    "ef41db4e44209ddf1d1efbaecc8a1d9811a5aab2/"
    "PSHA_PAC-Net/05_results/psha/cluster_assignments.csv"
)
with urllib.request.urlopen(source, timeout=30) as response:
    rows = csv.DictReader(io.TextIOWrapper(response, encoding="utf-8"))
    normal = [
        r for r in rows if r["condition"] == "Cond1_BL" and r["manual_label"] == "0"
    ]
for key in ("CA2_minus_Ign", "MFB_10_90"):
    values = [float(r[key]) for r in normal]
    print(key, len(values), statistics.quantiles(values, n=4, method="inclusive"))
```

- [Preprocessing][prep] uses one spark setting per condition. Manual
  selection depends on CA2, peak pressure and knock. Borderline cycles
  were excluded. These quartiles describe a selected population.
- The public table lacks mixture strength, trapped charge and pressure
  traces. The sponsor owns the raw measurements and the repository
  provides no explicit reuse license for the table. Link to it and
  confirm rights before importing or redistributing any rows.
- **Reserve `Cond2_Ret` and `Cond3_Adv` together.** Their timing outcomes
  were left unexamined. Before inspection, freeze the model, input sources,
  cycle selection and error measures. Obtain missing operating inputs and
  confirm how mass fraction burned was estimated. These conditions can
  probe spark timing on one engine. A mixture and load test still needs
  independent sweeps with those variables reported.

## Match each definition before comparing

In the [normalized Wiebe law](physics.md#heat-release-and-wall-transfer)
the delay parameter one might add would shift **start of heat release**.
Even with start at spark, the 2% and 10% heat thresholds occur at 0.15891
and 0.27555 times the prescribed duration after spark. These follow by
solving the equation for a fraction `f` of released heat.

```text
(θ_f − θ_start) / D = [−ln(1 − f (1 − exp(−5))) / 5]^(1/3)
```

Setting the start delay equal to spark-to-CA2 would count early burn
twice. Comparing mass and heat fractions also requires an explicit
conversion assumption. For RWTH, the [published table](../benchmarks/data/published.csv)
gives CA10 relative to TDC and spark advance positive before TDC. Hence
spark-to-CA10 is CA10 **plus** spark advance. Neither threshold isolates
kernel formation. [Cantera's shock-tube example][shock] times the peak
OH mass fraction in a constant-volume reactor, a different ignition event.

## Why laminar speed alone cannot set duration

Lu and Yang's [planar hydrogen–air simulations][lu] give an independent
check. At [300 K and 1,013,250 Pa][state], φ = 0.6 and fixed normalized
length scale, the [five simulated cases][dns] span turbulence intensity
`u′/s_L⁰` from 2 to 20. Turbulent burning velocity `s_T/s_L⁰` rises from
7.36 to 30.31 ([axis definitions][axes]). These dimensionless ratios are
direct numerical simulation results. The [repository license][mit] is MIT.
The data contain no engine burn angles.

The [STEP authors' documentation][step] for the RWTH campaign separates
laminar speed, thermodiffusive corrections and turbulent speed. It tracks
unburned temperature, exhaust gas recirculation and turbulent velocity and
length scales. The [300 K, 1 atm calculation](../benchmarks/flame.py)
lacks that information and the evolving flame geometry. Dividing bore by
its speed cannot supply an engine burn duration. STEP uses a compiled
CONVERGE extension and shares the RWTH experiment, so it offers model
context only.

**Access.** The pinned repositories and files above were inspected.
Zenodo, DOI resolution, arXiv and research indexes returned HTTP 403 here.
The [Lu and Yang paper](https://doi.org/10.1016/j.proci.2020.06.162) and
[Golc et al. paper](https://doi.org/10.1016/j.proci.2026.106867) are
follow-up reading identified by the authors' repositories. Full texts
and the complete RWTH archive remain unchecked.

[study]: https://github.com/George0308/H2-Combustion-Classification/blob/ef41db4e44209ddf1d1efbaecc8a1d9811a5aab2/README.md
[fields]: https://github.com/George0308/H2-Combustion-Classification/blob/ef41db4e44209ddf1d1efbaecc8a1d9811a5aab2/PSHA_PAC-Net/01_raw_data/README.md
[csv]: https://github.com/George0308/H2-Combustion-Classification/blob/ef41db4e44209ddf1d1efbaecc8a1d9811a5aab2/PSHA_PAC-Net/05_results/psha/cluster_assignments.csv
[export]: https://github.com/George0308/H2-Combustion-Classification/blob/ef41db4e44209ddf1d1efbaecc8a1d9811a5aab2/PSHA_PAC-Net/04_model/psha/run_psha.py
[prep]: https://github.com/George0308/H2-Combustion-Classification/blob/ef41db4e44209ddf1d1efbaecc8a1d9811a5aab2/PSHA_PAC-Net/02_preprocessing/README.md
[shock]: https://github.com/Cantera/cantera/blob/v3.2.0/samples/python/reactors/non_ideal_shock_tube.py
[lu]: https://github.com/YYgroup/STmodel/blob/dc1282cd1b540258e02f6400bb0f38f43374f6ce/README.md
[state]: https://github.com/YYgroup/STmodel/blob/dc1282cd1b540258e02f6400bb0f38f43374f6ce/examples/hydrogen_Lu_2021/T-300_p-10_phi-0.6/T-300_p-10_phi-0.6.xml
[dns]: https://github.com/YYgroup/STmodel/blob/dc1282cd1b540258e02f6400bb0f38f43374f6ce/data/cases/Lu_2021.json
[axes]: https://github.com/YYgroup/STmodel/blob/dc1282cd1b540258e02f6400bb0f38f43374f6ce/examples/hydrogen_Lu_2021/run_model_st.py
[mit]: https://github.com/YYgroup/STmodel/blob/dc1282cd1b540258e02f6400bb0f38f43374f6ce/LICENSE
[step]: https://github.com/Hongchao92/STEP-model/blob/28a51e530c4d13066795fbc3606f67495b401ae9/README.md
