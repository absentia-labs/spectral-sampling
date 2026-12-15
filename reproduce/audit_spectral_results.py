"""Recompute M20 seed aggregates and retrospective contrasts from the released CSVs.

Run from any directory: python reproduce/audit_spectral_results.py
Requires Python 3.9+, NumPy and SciPy. Add --figure to regenerate the paper plot
(requires Matplotlib) and --json PATH to write the complete audit as JSON.
"""
import argparse
import csv
import hashlib
import json
from pathlib import Path

import numpy as np
from scipy.stats import binomtest, t

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
SEEDS = [11, 23, 37, 53, 101]
ARMS = ("B0", "CLEAN")


def load(name):
    with (DATA / name).open(newline="") as f:
        return list(csv.DictReader(f))


def summary(x):
    a = np.asarray(x, dtype=float)
    se = a.std(ddof=1) / np.sqrt(a.size)
    half = t.ppf(0.975, a.size - 1) * se
    return {
        "mean": float(a.mean()), "sd": float(a.std(ddof=1)),
        "t_interval": [float(a.mean() - half), float(a.mean() + half)],
        "t_p": float(2 * t.sf(abs(a.mean() / se), a.size - 1)),
    }


def analyze():
    names = ["m20i_paired_predictive.csv", "m20j_global_spectrum_5seed.csv",
             "m20k_per_seed_test_metrics.csv", "m20k_test_summary.csv"]
    data_digests = {name: hashlib.sha256((DATA/name).read_bytes()).hexdigest()
                    for name in names}
    val, geometry, test, reference = [load(name) for name in names]
    assert [int(r["seed"]) for r in val] == [int(r["seed"]) for r in geometry] == SEEDS
    result = {"inputs_sha256": data_digests, "seed_order": SEEDS}
    result["validation"] = {}
    for cohort in ("primary", "strict"):
        baseline = np.array([float(r[f"b0_{cohort}_rmse"]) for r in val])
        regularized = np.array([float(r[f"clean_{cohort}_rmse"]) for r in val])
        result["validation"][cohort] = summary(regularized - baseline)

    geometry_arrays = {}
    result["train_geometry"] = {}
    for metric in ("alpha_5_64", "top1", "pl_r2", "effective_rank", "participation_ratio"):
        matrix = np.array([[float(r[f"{arm}_{metric}"]) for arm in ("b0", "clean")]
                           for r in geometry])
        delta = matrix[:, 1] - matrix[:, 0]
        geometry_arrays[metric] = matrix
        result["train_geometry"][metric] = {
            "baseline": summary(matrix[:, 0])["mean"],
            "regularized": summary(matrix[:, 1])["mean"],
            "difference": summary(delta),
            "sd_by_arm": matrix.std(axis=0, ddof=1).tolist(),
        }
    alpha = geometry_arrays["alpha_5_64"]
    is_replication = np.asarray(SEEDS) != 53
    result["alpha_sd_reduction"] = float(1 - alpha[:, 1].std() / alpha[:, 0].std())
    replicate_sd = alpha[is_replication].std(axis=0, ddof=1)
    result["leave_calibration_seed_out"] = {
        "seeds": np.array(SEEDS)[is_replication].tolist(),
        "alpha_sd_by_arm": replicate_sd.tolist(),
        "alpha_sd_reduction": float(1 - replicate_sd[1] / replicate_sd[0]),
    }
    pooled = {(int(r["seed"]), r["model"], r["cohort"]): r for r in test}
    assert len(pooled) == len(test) == len(SEEDS) * len(ARMS) * 3
    rmse, counts = {}, {}
    result["test"] = {}
    for published in reference:
        cohort = published["cohort"]
        rows = {int(pooled[s, a, cohort]["rows"]) for s in SEEDS for a in ARMS}
        assert rows == {{"strict": 5400, "primary": 6398, "all": 10362}[cohort]}
        counts[cohort] = rows.pop()
        matrix = np.array([[float(pooled[s, a, cohort]["rmse"]) for a in ARMS] for s in SEEDS])
        rmse[cohort] = matrix
        delta = matrix[:, 1] - matrix[:, 0]
        desc = summary(delta)
        wins = int(np.sum(delta < 0))
        fields = ["b0_mean_rmse", "clean_mean_rmse", "delta_mean", "delta_sd",
                  "paired_t_ci_low", "paired_t_ci_high"]
        observed = [*matrix.mean(axis=0), desc["mean"], desc["sd"], *desc["t_interval"]]
        # Primary inputs and summary were rounded independently to six decimals.
        np.testing.assert_allclose(observed, [float(published[k]) for k in fields],
                                   atol=1.7e-6, rtol=0)
        np.testing.assert_allclose(desc["t_p"], float(published["paired_t_p"]),
                                   atol=1e-4, rtol=0)
        assert int(published["clean_wins"]) == wins
        assert abs(binomtest(wins, len(SEEDS)).pvalue - float(published["sign_p"])) < 1e-6
        result["test"][cohort] = {"rows": counts[cohort], "mean_by_arm": matrix.mean(axis=0).tolist(),
                                  "difference": desc, "wins": wins, "seed_deltas": delta.tolist()}

    # Row-MSE additivity. Square each seed's own RMSE before averaging over seeds.
    def complement(all_r, sub_r, n_all, n_sub):
        mse = (n_all * all_r**2 - n_sub * sub_r**2) / (n_all - n_sub)
        assert np.min(mse) > 0
        return np.sqrt(mse)

    n_all, n_pr = counts["all"], counts["primary"]
    outside = complement(rmse["all"], rmse["primary"], n_all, n_pr)
    rmse["outside"] = outside
    n_out = n_all - n_pr
    result["leave_calibration_seed_out"]["primary_delta"] = float(
        (rmse["primary"][:, 1]-rmse["primary"][:, 0])[is_replication].mean())
    result["leave_calibration_seed_out"]["all_delta"] = float(
        (rmse["all"][:, 1]-rmse["all"][:, 0])[is_replication].mean())
    difference = outside[:, 1] - outside[:, 0]
    # Worst-case RMSE error from rounding the two inputs to the nearest 1e-6.
    step = 0.5e-6
    low = complement(rmse["all"] - step, rmse["primary"] + step, n_all, n_pr)
    high = complement(rmse["all"] + step, rmse["primary"] - step, n_all, n_pr)
    lo_delta, hi_delta = low[:, 1] - high[:, 0], high[:, 1] - low[:, 0]
    result["retrospective_complement"] = {
        "rows": n_out, "mean_by_arm": outside.mean(axis=0).tolist(),
        "difference": summary(difference), "seed_deltas": difference.tolist(),
        "rounding_interval_for_mean_delta": [float(lo_delta.mean()), float(hi_delta.mean())],
    }
    gap = {c: (matrix[:, 1]**2 - matrix[:, 0]**2) for c, matrix in rmse.items()}
    weight = n_pr / n_all
    np.testing.assert_allclose(weight*gap["primary"] + (1-weight)*gap["outside"],
                               gap["all"], atol=1e-14, rtol=0)
    mean_mse = {c: float(x.mean()) for c, x in gap.items()}
    crossover = mean_mse["outside"] / (mean_mse["outside"] - mean_mse["primary"])
    result["observed_mixture"] = {
        "primary_weight": weight, "mean_delta_mse": mean_mse,
        "primary_weight_at_zero_delta_mse": crossover,
    }
    return result, alpha, rmse


def plot(alpha, rmse):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MultipleLocator
    plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8, "pdf.fonttype": 42,
                         "axes.spines.right": False, "axes.spines.top": False})
    fig, axes = plt.subplots(1, 2, figsize=(6.66, 2.22), layout="constrained",
                             gridspec_kw={"width_ratios": [0.95, 1.1]})
    base, reg = "#646870", "#146b77"
    ax = axes[0]
    for a,b in alpha:
        ax.plot([0,1], [a,b], color="#babdc1", lw=1.05, zorder=1)
    ax.scatter(np.zeros(5),alpha[:,0],color=base,s=17,zorder=2)
    ax.scatter(np.ones(5),alpha[:,1],color=reg,s=17,zorder=2)
    ax.set(xlim=(-0.30,1.30), ylim=(1.327,1.532), xticks=(0,1),
           xticklabels=("Baseline","Regularized"), ylabel="Fitted exponent (ranks 5–64)")
    ax.set_title("A   Training-state geometry", loc="left", fontweight="bold", fontsize=8.7)
    ax.yaxis.set_major_locator(MultipleLocator(0.05))
    ax=axes[1]
    primary=rmse["primary"][:,1]-rmse["primary"][:,0]
    outside=rmse["outside"][:,1]-rmse["outside"][:,0]
    y=np.arange(len(SEEDS))
    ax.axvline(0,color="#444444",lw=0.7,ls="--",zorder=0)
    for yi,p,q in zip(y, primary, outside):
        ax.plot([p,q],[yi,yi],color="#c2c4c7",lw=1.25,zorder=1)
    ax.scatter(primary,y,marker="o",s=17,color=reg,label="Primary",zorder=2)
    ax.scatter(outside,y,marker="s",s=16,facecolors="white",edgecolors="#8c4519",
               linewidths=1.1,label="Outside primary",zorder=2)
    ax.set(yticks=y,yticklabels=SEEDS,ylim=(4.4,-0.5),xlim=(-0.0145,0.031),
           ylabel="Seed",xlabel="RMSE difference (regularized − baseline)")
    ax.xaxis.set_major_locator(MultipleLocator(0.01))
    ax.legend(loc="upper left",bbox_to_anchor=(0,1.0),frameon=False,ncol=2,fontsize=6.4,
              borderaxespad=0,handletextpad=0.2,columnspacing=1.3)
    # Give the legend a dedicated row above the five seeds.
    ax.set_ylim(4.5,-1.2)
    ax.set_title("B   Locked-test prediction", loc="left", fontweight="bold", fontsize=8.7)
    for ax in axes:
        ax.tick_params(length=3,width=0.6,pad=2)
        for spine in ax.spines.values():
            spine.set_color("#7a7d80")
            spine.set_linewidth(0.6)
    target=ROOT.parent / "figures" / "spectral_seed_pairs.pdf"
    target.parent.mkdir(exist_ok=True)
    fig.savefig(target, bbox_inches="tight", pad_inches=0.025,
                metadata={"CreationDate": None,
                          "Title":"Paired seed effects on training spectra and held-out RMSE"})
    plt.close(fig)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--figure", action="store_true")
    args=parser.parse_args()
    results, alpha, rmse=analyze()
    formatted = json.dumps(results, indent=2) + "\n"
    if args.json:
        args.json.write_text(formatted, encoding="utf-8")
    else:
        print(formatted, end="")
    if args.figure:
        plot(alpha, rmse)
