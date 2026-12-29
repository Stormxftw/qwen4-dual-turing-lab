import sys, csv
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

d = Path(sys.argv[1])


def rows(name):
    with (d / name).open() as f:
        return list(csv.DictReader(f))


fig, axes = plt.subplots(1, 2, figsize=(10, 4.6))
fig.subplots_adjust(left=0.11, right=0.96, bottom=0.22, top=0.71, wspace=0.34)
ink = "#19374c"
fig.text(
    0.045,
    0.91,
    "Q4T-007    /    QWEN4-35B-A3B     •     192 FORCED TOKENS     •     i7-9700K, SIX THREADS",
    color="#087a71",
    weight="bold",
    fontsize=10,
)
fig.text(
    0.045,
    0.8,
    "CPU replay with recorded expert routes",
    color=ink,
    weight="bold",
    fontsize=19,
)
for i, (ax, title, labels) in enumerate(
    zip(
        axes,
        ["Projection latency (µs)", "Relative output error vs BF16 (%)"],
        [["Run 1", "Run 2"], ["23 gate", "23 up", "24 gate", "24 up"]],
    )
):
    ax.set_title(title, loc="left", color=ink, pad=10, fontsize=12, weight="bold")
    for j, (key, color) in enumerate(zip(["iq3", "iq4"], ["#7851a3", "#057c72"])):
        values = (
            [float(r[key]) for r in rows("summary.csv")]
            if not i
            else [
                100 * float(r["relative"])
                for r in rows("accuracy.csv")
                if int(r["dtype"]) == 21 + j * 2
            ]
        )
        bars = ax.barh(
            np.arange(len(labels)) + 0.31 * (j - 0.5), values, 0.27, color=color
        )
        ax.bar_label(
            bars, fmt="%.2f" if i else "%.1f", padding=4, color=color, weight="bold"
        )
    ax.set_yticks(range(len(labels)), labels)
    ax.invert_yaxis()
    ax.set_xlim(0, 15 if i else 340)
    ax.spines[:].set_visible(False)
    ax.tick_params(length=0, colors=ink)
    ax.set_axisbelow(True)
    ax.grid(axis="x", color="#dfe6ec")
for x, s, c in [
    (0.045, "IQ3_S", "#7851a3"),
    (0.137, "IQ4_XS", "#057c72"),
    (
        0.24,
        "Lower is better. Each call computes one projection for eight selected experts.",
        ink,
    ),
]:
    fig.text(x, 0.065, s, color=c, weight="bold" if x < 0.2 else "normal", fontsize=10)
fig.savefig(d / "figure.png", dpi=110)
