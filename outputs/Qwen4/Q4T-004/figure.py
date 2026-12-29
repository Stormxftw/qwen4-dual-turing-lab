"""Plot both traversals in spatial order with individual observations."""
from pathlib import Path
import sys, csv
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as tick

root = Path(sys.argv[1])
with (root / "launches.csv").open() as f:
    rows = {r["launch"]: r for r in csv.DictReader(f)}
with (root / "contrasts.csv").open() as f:
    ratios = list(csv.DictReader(f))
ink = "#17334a"
colors = ["#067a70", "#8650a1"]
fig, (a, b) = plt.subplots(
    1, 2, figsize=(11.4, 5.6), gridspec_kw={"width_ratios": [1.05, 1]}
)
fig.subplots_adjust(left=0.08, right=0.96, top=0.735, bottom=0.245, wspace=0.38)
fig.text(
    0.045,
    0.925,
    "Q4T-004    /    QWEN4-35B-A3B    •    UD-Q3_K_XL    •    DUAL TURING",
    weight="bold",
    color=colors[0],
    fontsize=10,
)
fig.text(
    0.045,
    0.838,
    "Moving four CPU expert blocks across the format boundary",
    weight="bold",
    color=ink,
    fontsize=17,
)
for ax, title in [
    (a, "Fixed-token decode by placement"),
    (b, "Change from shifting four layers later"),
]:
    ax.set_title(title, loc="left", pad=15, color=ink, weight="bold", fontsize=11.5)
    ax.tick_params(length=0, pad=7, colors=ink, labelsize=9.5)
    ax.spines[:].set_visible(False)
    ax.set_axisbelow(True)
a.grid(axis="y", lw=0.7, color="#dae1e6")
a.axvline(1.5, color="#9dabb7", ls="--", lw=1)
a.set_xticks(range(4), ["A   16–19", "B   20–23", "C   24–27", "D   28–31"])
a.set_ylabel("Tokens/s", color=ink)
a.set_xlim(-0.35, 3.35)
a.text(0.5, -0.19, "IQ3_S", transform=a.get_xaxis_transform(), ha="center", color=ink)
a.text(2.5, -0.19, "IQ4_XS", transform=a.get_xaxis_transform(), ha="center", color=ink)
b.axhspan(0.5, 1.5, color="#eef3f6", zorder=-1)
b.axvline(0, color="#899ba8", lw=0.9)
b.set_yticks(range(3), ["A → B", "B → C", "C → D"])
b.set_ylim(2.55, -0.55)
b.xaxis.set_major_formatter(tick.PercentFormatter(xmax=100, decimals=0))
b.xaxis.set_major_locator(tick.MaxNLocator(nbins=6, integer=True))
bound = max(abs(float(r[k])) for r in ratios for k in ["AB", "BC", "CD"])
pad = max(bound * 0.15, 0.25)
b.set_xlim(
    min(0, min(float(r[k]) for r in ratios for k in ["AB", "BC", "CD"])) - 3 * pad,
    bound + 3 * pad,
)
for j, color in enumerate(colors):
    x = [i + (j - 0.5) * 0.14 for i in range(4)]
    vals = [rows[g + str(j + 1)] for g in "ABCD"]
    for p, r in zip(x, vals):
        a.plot(
            [p, p],
            [float(r["fixed1"]), float(r["fixed2"])],
            color=color,
            marker="o",
            ms=5,
            mfc="white",
            lw=1.2,
        )
    a.plot(
        x, [float(r["mean_tps"]) for r in vals], color=color, marker="D", ms=5, lw=1.6
    )
    for i, key in enumerate(["AB", "BC", "CD"]):
        v = float(ratios[j][key])
        y = i + (j - 0.5) * 0.34
        b.barh(y, v, height=0.23, color=color)
        b.text(
            v + (0.3 * pad if v >= 0 else -0.3 * pad),
            y,
            f"{v:+.2f}%",
            ha="left" if v >= 0 else "right",
            va="center",
            color=ink,
            fontsize=9.5,
        )
fig.text(0.05, 0.079, "Forward   A–D", color=colors[0], weight="bold")
fig.text(0.20, 0.079, "Reverse   D–A", color=colors[1], weight="bold")
fig.text(
    0.35,
    0.079,
    "Circles show the two requests per launch. Diamonds show their mean.",
    color=ink,
    fontsize=9,
)
fig.text(
    0.05,
    0.032,
    "Both traversals use the same later-versus-earlier comparison. Only B → C changes gate and up weight formats. Blocks 32–39 stay on CPU.",
    color=ink,
    fontsize=9,
)
fig.savefig(root / "figure.png", dpi=140)
