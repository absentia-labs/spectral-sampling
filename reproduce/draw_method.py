"""Draw the M20 training and evaluation diagram. Requires matplotlib >=3.5."""
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

SOURCE = Path(__file__).resolve().parents[1]
WIDTH, HEIGHT = 6.75, 2.73
INK, MUTED = "#17232e", "#3d4a55"
RULE = "#c2c8cd"
TEAL, TEAL_TINT = "#006e70", "#ecf6f5"
RUST, RUST_TINT = "#96500f", "#fbf3e8"
BLUE, BLUE_TINT = "#304d71", "#f0f4f8"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "mathtext.fontset": "dejavusans",
    "font.size": 8, "pdf.fonttype": 42, "ps.fonttype": 42,
})

fig = plt.figure(figsize=(WIDTH, HEIGHT))
ax = fig.add_axes([0, 0, 1, 1])
ax.set_xlim(0, WIDTH)
ax.set_ylim(0, HEIGHT)
ax.axis("off")


def text(x, y, value, *, size=8, color=INK, weight="normal", align="left"):
    return ax.text(x, y, value, fontsize=size, color=color, weight=weight,
                   ha=align, va="center", linespacing=1.28)


def card(x, y, w, h, edge, face):
    ax.add_patch(FancyBboxPatch(
        (x, y), w, h, boxstyle="round,pad=0.002,rounding_size=0.045",
        facecolor=face, edgecolor=edge, linewidth=0.85,
    ))


def arrow(x0, x1, y, color):
    ax.add_patch(FancyArrowPatch((x0, y), (x1, y), arrowstyle="-|>",
                                 mutation_scale=8.5, lw=1.2, color=color,
                                 shrinkA=0, shrinkB=0))


def box_rows(x, y, title, detail, accent, fill):
    w, h = (1.89 if x < 1 else 2.05), .60
    card(x, y, w, h, accent, fill)
    text(x + .10, y + .45, title, size=8.2, color=accent, weight="bold")
    text(x + .10, y + .205, detail, size=7.55)


def section_heading(x, y, value):
    text(x, y, value, size=8.4, color=INK, weight="bold")


section_heading(.03, 2.59, "Separate training samplers")
section_heading(2.19, 2.59, "Shared molecular encoder")
section_heading(4.67, 2.59, "Loss for each batch")

box_rows(.03, 1.84, "Activity observations", "Rows from 77,468 measured\ntarget–state–endpoint records", TEAL, TEAL_TINT)
box_rows(.03, 1.08, "Uniform molecular states", "1,024 of 40,601 train states\nwithout replacement", RUST, RUST_TINT)

card(2.19, 1.08, 2.19, 1.36, BLUE, BLUE_TINT)
text(2.30, 2.26, "Frozen Uni-Mol2 cache", size=8.3, color=BLUE, weight="bold")
text(2.30, 2.065, "Up to 6 conformers, 768D each", size=7.7)
ax.plot([2.30, 4.25], [1.92, 1.92], color="#bbc8d5", lw=.6)
text(2.30, 1.76, "Learned projection", size=8.3, color=BLUE, weight="bold")
text(2.30, 1.54, "768 → 256 per conformer", size=7.7)
text(2.30, 1.31, "Masked conformer mean → $h_i$", size=7.7)

box_rows(4.67, 1.84, "Activity MSE", "Append target and endpoint\nto $h_i$, then predict pChEMBL", TEAL, TEAL_TINT)
box_rows(4.67, 1.08, "Spectral shape loss", "Covariance log-eigenvalues vs.\nline of slope −1.47 (ranks 5–64)", RUST, RUST_TINT)
for height, accent in [(2.14, TEAL), (1.38, RUST)]:
    arrow(1.93, 2.16, height, accent)
    arrow(4.40, 4.64, height, accent)

text(.03, .88, "Joint update", weight="bold", size=8)
text(.95, .88, "Activity MSE updates the head and projection. The ramped spectral loss updates the projection.", size=8)
ax.plot([.03, 6.72], [.70, .70], color=RULE, lw=.8)

section_heading(.03, .52, "Geometry at selected checkpoints")
section_heading(3.52, .52, "Prediction at selected checkpoints")
text(.03, .26, "Pool all 40,601 unique train states once per\ncheckpoint. Measure the population spectrum.", size=7.8)
text(3.52, .26, "Predict activities on the locked split. Compute\nRMSE within each prespecified cohort.", size=7.8)

target = SOURCE / "figures" / "method.pdf"
target.parent.mkdir(parents=True, exist_ok=True)
fig.savefig(target, facecolor="white",
            metadata={"CreationDate": None,
                      "Title": "Shared encoder and independent spectral sampler"})
plt.close(fig)
