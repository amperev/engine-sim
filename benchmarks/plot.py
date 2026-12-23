"""Regenerate the measured/predicted comparison image from the CSVs."""

import matplotlib
import numpy as np
import rwth
from predict import predict, simulate

matplotlib.use("Agg")
from matplotlib import pyplot as plt

fig, axes = plt.subplots(2, 2, figsize=(12, 7.65))
fig.subplots_adjust(
    left=0.078, right=0.98, bottom=0.155, top=0.805, hspace=0.44, wspace=0.16
)
fig.text(
    0.055,
    0.92,
    "Where does the pressure model hold up?",
    fontsize=22,
    weight="bold",
    color="#182535",
)
fig.text(
    0.055,
    0.87,
    "Hydrogen single-cylinder experiment   /   2,000 rpm   /   Same 48° burn duration for all four runs",
    fontsize=12,
    color="#42516a",
)
for ax, mp in zip(axes.flat, rwth.POINTS):
    x = rwth.inputs(mp)
    metrics = predict(mp)
    sim = simulate(mp)
    _, data = rwth.experiment(mp)
    angles, pressure = np.array(data).T
    ax.plot(angles, pressure / 1e5, label="Measured", color="#087878", lw=2.5)
    ax.plot(
        sim[:, 0], sim[:, 2] / 1e5, label="Predicted", color="#d75718", lw=2.2, ls="--"
    )
    ax.set_xlim(-120, 120)
    ax.set_xticks(range(-120, 121, 40))
    ax.set_ylim(0, 50 if mp < 30 else 105)
    ax.set_title(
        f"MP{mp}    /    λ = {x['lambda_exhaust']:.2f}",
        loc="left",
        weight="bold",
        fontsize=12,
    )
    ax.set_title(f"RMSE {metrics['rmse_bar']:.2f} bar", loc="right", fontsize=11)
    ax.grid(color="#e5eaf0")
    ax.set_axisbelow(True)
    for spine in ax.spines.values():
        spine.set_visible(False)
    ax.tick_params(length=0, pad=5, colors="#475464")
    if mp in (1, 34):
        ax.set_ylabel("Pressure (bar abs)")
    if mp > 30:
        ax.set_xlabel("Crank angle from firing TDC (°)")
fig.legend(
    *axes[0, 0].get_legend_handles_labels(),
    loc="upper right",
    bbox_to_anchor=(0.984, 0.969),
    frameon=False,
    fontsize=11,
)
fig.text(
    0.054,
    0.041,
    "Measured curves from Golc et al., CC BY 4.0, doi:10.5281/zenodo.23660663 via Combusta. Dashed curves use Engine Lab.",
    fontsize=10,
    color="#4d5869",
)
fig.savefig("docs/pressure.png", dpi=115)
