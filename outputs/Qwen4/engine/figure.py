import csv
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

rows = list(csv.DictReader(open("comparison.csv")))
labels = [
    "Custom CPU path",
    "Turing reference",
    "Lab launcher",
    "N-gram lookup",
    "MTP 2 · 13 blocks",
    "MTP 2 · draft on CPU¹",
    "MTP 1 · draft on CPU¹",
    "MTP 3 · draft on CPU¹",
    "MTP 2 · custom CPU",
]
fig, ax = plt.subplots(figsize=(10.8, 5.9))
fig.subplots_adjust(left=0.265, right=0.82, top=0.78, bottom=0.22)
ink = "#18344a"
fig.text(
    0.04,
    0.92,
    "QWEN4-35B-A3B    /    DUAL TURING    /    SIX GREEDY CODING REQUESTS",
    color="#13796c",
    weight="bold",
)
fig.text(
    0.04,
    0.84,
    "Only the slower runs passed every functional test",
    color=ink,
    fontsize=18,
    weight="bold",
)
ax.axvline(50, ls="--", color="#748897", lw=1)
for i, r in enumerate(rows):
    color = (
        "#087965"
        if r["exact"] == "6"
        else "#b94625"
        if r["passed"] != "52"
        else "#6e61a4"
    )
    x = float(r["mean"])
    ax.hlines(i, float(r["minimum"]), float(r["maximum"]), color=color, lw=3)
    ax.scatter(x, i, color=color, s=62, edgecolor="white", zorder=3)
    ax.text(
        75,
        i,
        f"{x:5.2f}    {r['exact']}/6    {r['passed']}/52",
        color=color,
        va="center",
        family="monospace",
        weight="bold",
    )
ax.text(75, -0.86, " Mean    Exact   Tests", color=ink, fontsize=9, weight="bold")
ax.set_xlim(28, 74)
ax.set_xticks([30, 40, 50, 60, 70])
ax.set_yticks(range(len(rows)), labels)
ax.set_ylim(len(rows) - 0.5, -0.5)
ax.spines[:].set_visible(False)
ax.tick_params(length=0, pad=6, colors=ink)
ax.grid(axis="x", alpha=0.18)
fig.text(
    0.04,
    0.093,
    "Dots show mean decode tokens/s. Lines span the six requests. The dashed line marks 50 tokens/s.",
    color=ink,
)
fig.text(
    0.04,
    0.045,
    "¹ Only block 40’s routed experts moved to CPU alongside blocks 24–34. MTP numbers are draft token limits.",
    fontsize=9,
    color=ink,
)
fig.savefig("comparison.png", dpi=110)
