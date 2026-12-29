"""Fixed-workload results and the selected case study at a shared prefix."""
from pathlib import Path
import sys, csv, json, math
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

root = Path(sys.argv[1])
runs = list(csv.DictReader((root / "launches.csv").open()))
fig, (a, b) = plt.subplots(
    1, 2, figsize=(11.7, 5.4), gridspec_kw={"width_ratios": [1.1, 1]}
)
fig.subplots_adjust(left=0.090, right=0.96, top=0.72, bottom=0.23, wspace=0.35)
ink = "#18334b"
colors = {"P": "#65788d", "L": "#00796c"}
fig.text(
    0.045,
    0.92,
    "Q4T-003    /    QWEN4-35B-A3B     •     UD-Q3_K_XL     •     DUAL TURING",
    color=colors["L"],
    weight="bold",
    fontsize=10,
)
fig.text(
    0.045,
    0.832,
    "Fixed-token speed and a change in the next-token prediction",
    color=ink,
    weight="bold",
    fontsize=18,
)
labels = [r["launch"] for r in runs]
for ax, title in [
    (a, "Same 192 tokens  •  decode tokens/s"),
    (b, "Decoder step 65  •  reported probability"),
]:
    ax.set_title(title, loc="left", weight="bold", color=ink, pad=14, fontsize=12)
    ax.set_ylim(3.5, -0.5)
    ax.set_yticks(range(4), labels)
    ax.tick_params(length=0, pad=7, colors=ink)
    ax.spines[:].set_visible(False)
    ax.set_axisbelow(True)
    ax.grid(axis="x", lw=0.7, color="#dae1e6")
    for i in [0, 2]:
        ax.axhspan(i - 0.5, i + 0.5, color="#f2f6f8", zorder=-1)
values = []
for i, r in enumerate(runs):
    x, y, m = [float(r[k]) for k in ("fixed1", "fixed2", "tps")]
    c = colors[labels[i][0]]
    values.extend([x, y])
    a.plot([x, y], [i, i], "-o", color=c, mfc="white", ms=6, lw=2)
    a.scatter(m, i, marker="D", color=c, s=38, zorder=4)
    a.text(max(x, y) + 0.35, i, f"{m:.2f}", va="center", fontsize=10, color=ink)
    s = json.loads((root / labels[i] / "unpack.json").read_text())["response"][
        "choices"
    ][0]["logprobs"]["content"]
    if i == 0:
        prefix = [t["id"] for t in s[:64]]
    assert [t["id"] for t in s[:64]] == prefix
    p = {v["token"]: math.exp(v["logprob"]) for v in s[64]["top_logprobs"]}
    for token, d in [(" let", -0.15), (" const", 0.15)]:
        v = 100 * p[token]
        b.barh(
            i + d, v, height=0.21, color=c, alpha=1 if token == s[64]["token"] else 0.38
        )
        b.text(
            v + 1,
            i + d,
            f"{token.strip()}  {v:.1f}%",
            va="center",
            color=ink,
            fontsize=9,
        )
a.set_xlim(math.floor(min(values)) - 1, math.ceil(max(values)) + 2)
b.set_xlim(0, 80)
b.set_xticks([0, 20, 40, 60, 80], ["0", "20%", "40%", "60%", "80%"])
fig.text(0.05, 0.109, "P   Earlier blocks", color=colors["P"], weight="bold")
fig.text(0.20, 0.109, "L   Later blocks", color=colors["L"], weight="bold")
fig.text(
    0.35,
    0.109,
    "Circles show both repetitions. Diamonds show their mean. Dark bars mark selected tokens.",
    color=ink,
    fontsize=9,
)
fig.text(
    0.05,
    0.048,
    "The string decoder shared 64 generated tokens before the split. Only two alternatives are shown. The right panel uses unconstrained chat.",
    color=ink,
    fontsize=9,
)
fig.savefig(root / "figure.png", dpi=135)
