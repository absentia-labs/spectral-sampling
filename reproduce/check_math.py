"""Verify the spectral identities and reconstruct the global discrepancy from the archived CSV."""
import argparse
import csv
import json
from collections import Counter
from itertools import combinations, product
from math import comb
from pathlib import Path

import numpy as np


HERE = Path(__file__).resolve().parent
RANKS = np.arange(5, 65)
TARGET = 1.44


def check_close(actual, expected, *, atol=1e-12):
    np.testing.assert_allclose(actual, expected, rtol=1e-11, atol=atol)


def covariance(states):
    centered = states - states.mean(axis=0)
    return centered.T @ centered / (len(states) - 1)


def loss_components(eigenvalues, ranks, target, epsilon=0.0):
    x = np.log(ranks.astype(float))
    x -= x.mean()
    y = np.log(eigenvalues[ranks - 1] + epsilon)
    y -= y.mean()
    exponent = -(y @ x) / (x @ x)
    residual = np.mean((y + exponent * x) ** 2)
    mismatch = np.mean(x ** 2) * (target - exponent) ** 2
    loss = np.mean((y + target * x) ** 2)
    check_close(loss, residual + mismatch)
    # Exact component gradients with respect to the window's log eigenvalues.
    grad_residual = 2 * (y + exponent * x) / len(x)
    grad_mismatch = 2 * (target - exponent) * x / len(x)
    check_close(grad_residual @ grad_mismatch, 0.0)
    check_close(grad_residual + grad_mismatch, 2 * (y + target * x) / len(x))
    return loss, exponent, residual


def check_sampling():
    row_states = (0, 0, 1, 2)
    row_pairs = list(combinations(range(len(row_states)), 2))
    distinct_samples = [set(row_states[j] for j in pair) for pair in row_pairs]
    distinct_counts = Counter(tuple(sorted(s)) for s in distinct_samples if len(s) == 2)
    check_close([distinct_counts[p] / sum(distinct_counts.values())
                 for p in combinations(range(3), 2)], [.4, .4, .2])
    for state in range(3):
        q_empirical = sum(state in sample for sample in distinct_samples) / len(row_pairs)
        q_formula = 1 - comb(4 - row_states.count(state), 2) / comb(4, 2)
        check_close(q_empirical, q_formula)

    states = np.array([[3, 0], [2, 2], [1, -3], [-1, 0], [0, 4], [-3, 2]], dtype=float)
    batches = list(combinations(range(len(states)), 4))
    batch_covs = np.array([covariance(states[list(idx)]) for idx in batches])
    check_close(batch_covs.mean(axis=0), covariance(states))
    ranks = np.arange(1, 3)
    target = 1.1
    diagnostics = np.array([loss_components(np.linalg.eigvalsh(c)[::-1], ranks, target)
                            for c in batch_covs])
    losses, slopes, residuals = diagnostics.T
    v_x = np.var(np.log(ranks))
    check_close(losses.mean(), residuals.mean() + v_x * (
        slopes.var() + (target - slopes.mean()) ** 2))
    global_slope = loss_components(np.linalg.eigvalsh(covariance(states))[::-1], ranks, target)[1]
    if abs(slopes.mean() - global_slope) < 1e-5:
        raise AssertionError("Synthetic case must distinguish mean batch and global slope")
    return {"unique_batches_enumerated": len(batches),
            "finite_example_batch_minus_global_slope": float(slopes.mean() - global_slope)}


def check_gradient_and_limits():
    rng = np.random.default_rng(119)
    states = rng.normal(size=(15, 6))
    perturbation = rng.normal(size=states.shape)
    ranks = np.arange(2, 6)
    target = 1.47
    epsilon = 1e-6

    def penalty(values):
        eigenvalues = np.linalg.eigvalsh(covariance(values))[::-1]
        return loss_components(eigenvalues, ranks, target, epsilon)[0]

    eigenvalues, vectors = np.linalg.eigh(covariance(states))
    eig = eigenvalues[::-1][ranks - 1]
    u = vectors[:, ::-1][:, ranks - 1]
    terms = np.log(eig + epsilon) + target * np.log(ranks)
    grad_eig = 2 * (terms - np.mean(terms)) / (len(ranks) * (eig + epsilon))
    grad_cov = (u * grad_eig) @ u.T
    grad_states = 2 * (states - states.mean(axis=0)) @ grad_cov / (len(states) - 1)
    step = 1e-5
    finite_difference = (penalty(states + step * perturbation)
                         - penalty(states - step * perturbation)) / (2 * step)
    analytic = np.sum(grad_states * perturbation)
    check_close(finite_difference, analytic, atol=1e-8)

    # Terminal LayerNorm with affine gain/bias followed by masked conformer means.
    conformers = rng.normal(size=(30, 5, 6))
    normalized = conformers - conformers.mean(axis=2, keepdims=True)
    normalized /= np.sqrt(np.mean(normalized ** 2, axis=2, keepdims=True) + 1e-5)
    gains = np.array([2., -1., 3., 5., -3., .5])
    embeddings = normalized * gains + rng.normal(size=6)
    mask = rng.random((30, 5)) > .5
    mask[:, 0] = True
    pooled = np.sum(embeddings * mask[:, :, None], axis=1) / mask.sum(axis=1)[:, None]
    check_close(covariance(pooled) @ (1 / gains), np.zeros_like(gains))

    spectrum = 2 * np.arange(1, 66, dtype=float) ** (-target) - epsilon
    spectrum[-1] = 0.0
    for leading in (2, 1e3, 1e9):
        spectrum[0] = leading
        loss, _, _ = loss_components(spectrum, RANKS, target, epsilon)
        check_close(loss, 0.0)
    if spectrum[0] / sum(spectrum) < 0.99999:
        raise AssertionError("Leading share must approach one")

    # Exhaust all input sign patterns. X0 determines Y; X1 is a nuisance.
    signs = np.array(list(product((-1., 1.), repeat=4)))
    y = signs[:, 0]
    scale = np.sqrt([3., 2., 1.])
    aligned = signs[:, [0, 2, 3]] * scale
    independent = signs[:, [1, 2, 3]] * scale
    check_close(covariance(aligned), covariance(independent))
    risks = []
    for features in (aligned, independent):
        _, groups = np.unique(features, axis=0, return_inverse=True)
        group_means = np.bincount(groups, weights=y) / np.bincount(groups)
        risks.append(np.mean((y - group_means[groups]) ** 2))
    check_close(risks, [0., 1.])
    return {"gradient_directional_error": float(abs(finite_difference - analytic)),
            "label_example_risks": [float(r) for r in risks]}


def reconstruct(path):
    with path.open(newline="") as file:
        rows = list(csv.DictReader(file))
    if sorted(int(row["seed"]) for row in rows) != [11, 23, 37, 53, 101]:
        raise ValueError("Expected the five archived paired checkpoints")
    v_x = np.var(np.log(RANKS))
    summary = {}
    by_seed = []
    for method in ("b0", "clean"):
        values = []
        for row in rows:
            slope = float(row[f"{method}_alpha_5_64"])
            r2 = float(row[f"{method}_pl_r2"])
            if not 0 < r2 <= 1:
                raise ValueError("This reconstruction requires a positive fitted R2")
            q = v_x * slope ** 2 * (1 - r2) / r2
            mismatch = v_x * (slope - TARGET) ** 2
            values.append((q, mismatch, q + mismatch))
            by_seed.append({"seed": int(row["seed"]), "method": method,
                            "residual": q, "slope_mismatch": mismatch, "total": q + mismatch})
            if method == "clean" and int(row["seed"]) == 53:
                archived_global = q + v_x * (slope - 1.47) ** 2
                # Archive reports a rounded global fixed-slope loss of 0.002818.
                check_close(archived_global, .002818, atol=1e-6)
                reconstructed_global = float(archived_global)
        summary[method] = dict(zip(("residual", "slope_mismatch", "total"),
                                   map(float, np.mean(values, axis=0))))
    a, b = summary["b0"], summary["clean"]
    fraction = (a["residual"] - b["residual"]) / (a["total"] - b["total"])
    check_close(round(fraction * 100, 1), 86.4)
    return {"population_reference": TARGET, "log_rank_variance": v_x, "per_arm_means": summary,
            "residual_fraction_of_mean_drop": fraction,
            "seed53_reconstructed_global_loss": reconstructed_global,
            "per_checkpoint": by_seed}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--geometry-csv", type=Path,
                        default=HERE / "data" / "m20j_global_spectrum_5seed.csv")
    args = parser.parse_args()
    print(json.dumps({"sampling_checks": check_sampling(),
                      "analytic_checks": check_gradient_and_limits(),
                      "checkpoint_reconstruction": reconstruct(args.geometry_csv)}, indent=2))
