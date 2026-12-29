"""Render measured data only, one point per timed response."""
import json, sys, csv
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from cases import TASKS

root = Path(sys.argv[1])
rows = list(csv.DictReader((root / "requests.csv").open()))
fig, (a, b) = plt.subplots(1, 2, figsize=(11, 5.6))
fig.subplots_adjust(left=0.15, right=0.96, top=0.745, bottom=0.205, wspace=0.33)
ink = "#18334b"
teal = "#007768"
grey = "#63778a"
fig.text(
    0.046,
    0.926,
    "Q4T-002   /   QWEN4-35B-A3B    •    UD-Q3_K_XL    •    DUAL TURING",
    weight="bold",
    color=teal,
    fontsize=10,
)
fig.text(
    0.046,
    0.843,
    "Five coding tasks across two matched pairs of launches",
    weight="bold",
    color=ink,
    fontsize=18,
)
for ax, title in [
    (a, "Decode rate by task  (tokens/s)"),
    (b, "Available host memory  (GiB)"),
]:
    ax.set_title(title, loc="left", color=ink, fontsize=12, weight="bold", pad=10)
    ax.tick_params(length=0, pad=6, colors=ink)
    ax.spines[:].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis="x" if ax == a else "y", lw=0.7, color="#dae1e6")
a.axvline(40, color="#ba622e", ls="--", lw=1.2)
for i, name in enumerate(TASKS):
    if i % 2 == 0:
        a.axhspan(i - 0.5, i + 0.5, color="#f4f7fa", zorder=-1)
    for pair, offset in [("1", -0.13), ("2", 0.13)]:
        x = [
            float(
                next(
                    r["tps"]
                    for r in rows
                    if r["launch"] == k + pair and r["task"] == name
                )
            )
            for k in "AE"
        ]
        a.plot(x, [i + offset] * 2, color="#b3bfc9", lw=1.4)
        for v, color in zip(x, [grey, teal]):
            a.scatter(
                v,
                i + offset,
                color=color,
                s=38,
                marker="o" if pair == "1" else "s",
                zorder=4,
            )
a.set_yticks(range(5), list(TASKS))
a.set_ylim(4.5, -0.5)
for label in ["A1", "A2", "E1", "E2"]:
    data = [
        json.loads(s) for s in (root / label / "memory.jsonl").read_text().splitlines()
    ]
    values = [
        r["host"]["available_physical_bytes"] / 2**30
        for r in data
        if r["phase"] in TASKS
    ]
    b.plot(
        range(1, len(values) + 1),
        values,
        color=grey if label[0] == "A" else teal,
        marker="o" if label[1] == "1" else "s",
        markersize=3,
        lw=1.3,
    )
b.set_ylim(0, 16)
b.set_xlabel("Sample number within timed tasks", color=ink)
fig.text(0.045, 0.087, "Stock A", color=grey, weight="bold")
fig.text(0.135, 0.087, "Tuned E", color=teal, weight="bold")
fig.text(
    0.235,
    0.087,
    "Circles indicate pair 1. Squares indicate pair 2. The dashed line marks 40 tokens/s.",
    color=ink,
    fontsize=9,
)
fig.text(
    0.045,
    0.035,
    "Each line at right follows one process. Samples are about one second apart. Task order reverses in the second pair.",
    color=ink,
    fontsize=9,
)
fig.savefig(root / "figure.png", dpi=145)
