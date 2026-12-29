"""Render the audit CSV with all observations, in launch order."""
import csv
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(__file__).resolve().parent / "study"
rows = list(csv.DictReader((root / "results.csv").open()))
fig, (left, right) = plt.subplots(
    1, 2, figsize=(11, 6), gridspec_kw={"width_ratios": [1.35, 1]}
)
ink = "#18334b"
teal = "#007768"
grey = "#63778a"
fig.subplots_adjust(left=0.235, right=0.95, top=0.78, bottom=0.16, wspace=0.21)
fig.text(
    0.04,
    0.932,
    "Q4T-001    /    DUAL TURING     •     QWEN4-35B-A3B     •     UD-Q3_K_XL",
    color=teal,
    fontsize=10,
    weight="bold",
)
fig.text(
    0.04,
    0.865,
    "Warm decode rate and host memory by launch",
    color=ink,
    fontsize=19,
    weight="bold",
)
names = dict(
    A="Auto-fit",
    B="Early experts",
    C="Tight auto-fit",
    D="Late experts",
    E="Late + release",
    F="Ten + release",
)
for ax, title in [(left, "Decode rate  (tokens/s)"), (right, "Available RAM  (GiB)")]:
    ax.set_title(title, loc="left", fontsize=12, color=ink, weight="bold", pad=12)
    ax.set_ylim(len(rows) - 0.5, -0.5)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels(
        [r["id"] + "    " + names[r["id"][0]] for r in rows] if ax == left else []
    )
    ax.set_axisbelow(True)
    ax.grid(axis="x", color="#dae1e6", lw=0.7)
    ax.tick_params(length=0, pad=7, colors=ink)
    ax.spines[:].set_visible(False)
    for i in range(0, len(rows), 2):
        ax.axhspan(i - 0.5, i + 0.5, color="#f1f5f7", zorder=-1)
left.set_xlim(25, 50)
left.axvline(40, color="#bb5422", ls="--", lw=1.4)
right.set_xlim(0, 16)
right.set_xticks([0, 4, 8, 12, 16])
for i, r in enumerate(rows):
    a, b = float(r["warm1"]), float(r["warm2"])
    m = float(r["mean_tps"])
    v = float(r["min_free_GiB"])
    left.plot([a, b], [i, i], "-o", lw=1.3, ms=5, color=grey, mfc="white")
    left.scatter(m, i, color=teal, marker="D", s=28, zorder=4)
    left.text(max(40, max(a, b)) + 0.6 if 37 < m < 40 else max(a,b) + 0.6, i, f"{m:.2f}", va="center", fontsize=9, color=ink)
    right.barh(i, v, height=0.36, color=teal if r["trim"] == "True" else grey)
    right.text(v + 0.22, i, f"{v:.2f}", va="center", fontsize=9, color=ink)
fig.text(
    0.04,
    0.045,
    "Circles show both warm requests. Diamonds show their mean. Dashed line marks 40 tokens/s. Bars show the sampled minimum.",
    color=ink,
    fontsize=9,
)
fig.savefig(root / "figure.png", dpi=160)

