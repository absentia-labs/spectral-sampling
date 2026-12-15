"""Draw the two explicit equal-covariance populations in the main theorem."""
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from finite_spectrum import rank_weights


def panel(ax, counts, name):
    values = np.array([4., 1.])
    radii = np.sqrt(5 * values / counts)
    coordinates = []
    for j, n in enumerate(counts):
        for sign in (-1, 1):
            point = np.zeros(2)
            point[j] = sign * radii[j]
            coordinates.extend([point] * (n // 2))
            # Area codes multiplicity with shape as a redundant marker.
            ax.scatter(*point, s=20 * n / 2, marker="o" if n == 2 else "s",
                       facecolor="#00776E" if n == 2 else "#9B4E13",
                       edgecolor="white", linewidth=.55, zorder=3)
    states = np.array(coordinates)
    np.testing.assert_allclose(np.cov(states.T), np.diag(values))
    scores = []
    for i in range(len(states)):
        batch = np.delete(states, i, axis=0)
        eig = np.linalg.eigvalsh(np.cov(batch.T))[::-1]
        scores.append(-rank_weights(1, 2) @ np.log(eig))
    ax.axhline(0., color="#a8adb0", linewidth=.65)
    ax.axvline(0., color="#a8adb0", linewidth=.65)
    ax.set(xlim=(-3.65, 3.65), ylim=(-2.05, 2.05), aspect="equal")
    ax.set_xticks([-3, 0, 3]); ax.set_yticks([-1.5, 0, 1.5])
    ax.tick_params(labelsize=6.2, pad=1.3, width=.5, length=2)
    ax.spines[:].set_visible(False)
    ax.set_title(f"{name}   Mean slope {np.mean(scores):.3f}", pad=2,
                 loc="left", fontsize=7.3, fontweight="semibold")


def main():
    plt.rcParams.update({"font.family":"DejaVu Sans", "font.size":7, "pdf.fonttype":42})
    fig, axes = plt.subplots(1, 2, figsize=(3.22, 1.39))
    fig.subplots_adjust(left=.095, right=.995, bottom=.24, top=.83, wspace=.36)
    panel(axes[0], np.array([2,4]), "A")
    panel(axes[1], np.array([4,2]), "B")
    handles = [plt.Line2D([], [], ls="", marker="o", ms=4, color="#00776E", label="One state"),
               plt.Line2D([], [], ls="", marker="s", ms=5, color="#9B4E13", label="Two states")]
    fig.legend(handles=handles, loc="lower center", ncol=2, fontsize=6.8, frameon=False,
               borderaxespad=.15, handletextpad=.18, columnspacing=2.)
    path = Path(__file__).resolve().parents[1]/"figures"/"bias_example.pdf"
    fig.savefig(path, metadata={"CreationDate": None})
    plt.close(fig)


if __name__ == "__main__":
    main()
