"""Reconstruct full-state fixed-slope loss as a function of its evaluation target.
The ten historical checkpoints are held fixed. No counterfactual training is implied.
"""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from archived_math_analysis import GLOBAL_ALPHA, calibration as two_size_calibration

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
COLORS = {"b0": "#48435C", "clean": "#00776E"}
WIDTH = 6.65


def read_rows(name):
    with (DATA / name).open() as handle:
        return list(csv.DictReader(handle))


def components(rows, arm):
    x = np.log(np.arange(5, 65))
    variance = np.var(x)
    slopes = np.array([float(row[f"{arm}_alpha_5_64"]) for row in rows])
    fits = np.array([float(row[f"{arm}_pl_r2"]) for row in rows])
    residual = variance * slopes**2 * (1 - fits) / fits
    return slopes, residual, variance


def discrepancy(components_by_arm, target):
    slopes, residual, variance = components_by_arm
    return (residual + variance * (slopes - target)**2).mean()


def main():
    rows = read_rows("m20j_global_spectrum_5seed.csv")
    calibration = read_rows("m20d_batch_calibration.csv")
    fits = {arm: components(rows, arm) for arm in COLORS}
    gain = lambda target: discrepancy(fits["b0"], target) - discrepancy(fits["clean"], target)
    slope = 2 * fits["b0"][2] * (fits["clean"][0].mean() - fits["b0"][0].mean())
    intercept = gain(0.0)
    grid = np.linspace(1.30, 1.57, 200)
    np.testing.assert_allclose([gain(t) for t in grid], intercept + slope * grid, atol=1e-14)
    resid_gain = fits["b0"][1].mean() - fits["clean"][1].mean()
    values = {str(t): {"global_loss_gain": gain(t), "straightness_fraction": resid_gain / gain(t)}
              for t in (1.44, 1.47)}
    np.testing.assert_allclose(values["1.44"]["straightness_fraction"], 0.864237, atol=1e-6)
    print(json.dumps(values, indent=2))

    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8,
                         "pdf.fonttype": 42, "axes.spines.top": False, "axes.spines.right": False})
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(WIDTH, 2.48))
    fig.subplots_adjust(left=.095, right=.99, bottom=.22, top=.82, wspace=.46)
    ax1.set_title("A   Batch-size calibration", loc="left", fontsize=9, fontweight="bold")
    ax1.plot(range(4), [float(r["mean_alpha"]) for r in calibration],
             color=COLORS["b0"], marker="o", lw=1.4, markersize=4, label="Batch mean")
    intercepts = [x["two_size_estimate"] for x in two_size_calibration()["batches"][1:]]
    ax1.plot(range(1, 4), intercepts, color="#9B4E13", marker="^", lw=.8,
             markersize=4.2, label="Two-size estimate")
    ax1.axhline(GLOBAL_ALPHA, color=COLORS["clean"], linestyle="--", linewidth=1,
                label="All 40,601 states")
    ax1.set_xticks(range(4), [r["batch_size"] for r in calibration])
    ax1.set(ylabel="Fitted exponent", xlabel="States in spectral batch", ylim=(1.38, 1.79))
    ax1.legend(frameon=False, fontsize=6.7, loc="upper right", borderpad=.1, handlelength=1.5)
    ax2.set_title("B   Fixed-checkpoint sensitivity", loc="left", fontsize=9, fontweight="bold")
    names = {"b0": "Unregularized", "clean": "Regularized"}
    for arm in COLORS:
        ax2.plot(grid, [discrepancy(fits[arm], t) for t in grid],
                 color=COLORS[arm], label=names[arm], lw=1.6)
    for t in (1.44, 1.47):
        ax2.axvline(t, color="#777777", lw=.6, ls=":")
    ax2.set(xlabel="Exponent used to evaluate fixed states", ylabel="Mean spectral discrepancy",
            xlim=(grid[0], grid[-1]), ylim=(0, .025))
    ax2.set_xticks([1.30, 1.37, 1.44, 1.50, 1.57])
    ax2.set_yticks([0, .01, .02])
    ax2.legend(frameon=False, fontsize=7, loc="upper center", borderpad=.2, handlelength=1.5)
    for ax in (ax1, ax2):
        ax.grid(axis="y", color="#dadada", linewidth=.55, zorder=0)
        ax.tick_params(labelsize=7, width=.65)
    # The last tick sits on the right spine, so half its label falls outside the
    # figure box and the delivered PDF read "1.5". bbox_inches keeps it.
    fig.savefig(HERE.parent / "figures" / "target_sensitivity.pdf",
                bbox_inches="tight", pad_inches=0.02, metadata={"CreationDate": None})
    plt.close(fig)


if __name__ == "__main__":
    main()
