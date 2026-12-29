"""Render the two process medians separately, with the six-thread endpoint highlighted."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import csv, sys
from pathlib import Path
from statistics import mean

d = Path(sys.argv[1])
rows = list(csv.DictReader((d / "summary.csv").open()))
fig, axes = plt.subplots(1, 2, figsize=(11.4, 5.8))
fig.subplots_adjust(left=0.09, right=0.975, top=0.73, bottom=0.24, wspace=0.2)
ink = "#17334a"
colors = ["#7851a3", "#057c72"]
fig.text(
    0.05,
    0.92,
    "Q4T-006    /    INTEL CORE i7-9700K    •    QWEN4-35B-A3B    •    GGML CPU",
    weight="bold",
    color=colors[1],
    fontsize=10,
)
fig.text(
    0.05,
    0.83,
    "Same weights, two formats across eight active experts",
    color=ink,
    weight="bold",
    fontsize=18,
)
ns = [1, 2, 4, 6, 8]
for ax, reg, label in zip(
    axes,
    ["rotate", "repeat"],
    ["Rotating through 256 experts", "Reusing the same eight experts"],
):
    ax.set_title(label, loc="left", color=ink, weight="bold", fontsize=12, pad=12)
    ax.set_yscale("log")
    ax.set_ylim(75, 2050)
    ax.set_xlim(0.65, 8.4)
    ax.set_xticks(ns)
    ax.set_xlabel("CPU threads", color=ink, labelpad=6)
    ticks = [80, 125, 200, 320, 500, 800, 1250, 1800]
    ax.set_yticks(ticks, [str(n) for n in ticks])
    ax.tick_params(which="both", length=0, pad=5, colors=ink)
    ax.grid(axis="y", lw=0.75, color="#dae1e6")
    ax.spines[:].set_visible(False)
    ax.axvspan(5.65, 6.35, color="#eef2f6", zorder=-2)
    for field, col in zip(["iq3_us", "iq4_us"], colors):
        ys = []
        for n in ns:
            y = [
                float(r[field])
                for r in rows
                if int(r["threads"]) == n and r["regime"] == reg
            ]
            ys.append(mean(y))
            ax.plot(
                [n, n], y, marker="o", ls="-", color=col, mfc="white", ms=5, zorder=4
            )
            if n == 6:
                ax.annotate(
                    f"{mean(y):.0f} µs",
                    (n, max(y) if field == "iq3_us" else min(y)),
                    xytext=(0, 11 if field == "iq3_us" else -17),
                    textcoords="offset points",
                    ha="center",
                    color=col,
                    weight="bold",
                )
        ax.plot(ns, ys, color=col, lw=1.8)
axes[0].set_ylabel("Latency in µs  (log scale)", color=ink)
fig.text(0.05, 0.085, "IQ3_S", color=colors[0], weight="bold")
fig.text(0.135, 0.085, "IQ4_XS", color=colors[1], weight="bold")
fig.text(
    0.232,
    0.085,
    "Circles show the two process medians. Lines connect their means. Shading marks six threads.",
    color=ink,
    fontsize=9,
)
fig.text(
    0.05,
    0.036,
    "Lower is faster. Each call computes one gate or up projection for a single token using eight 2,048 × 512 weight slices.",
    color=ink,
    fontsize=9,
)
fig.savefig(d / "figure.png", dpi=140)


