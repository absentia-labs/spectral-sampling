"""Exact covariance sampling error and a fixed-checkpoint certificate for a molecular state array.

Input contains one pooled, finite, real-valued molecular vector per distinct state (NumPy .npy).
The row population and checkpoint are fixed, and each size-B subset is equally likely.
No model fitting or potency labels are needed. NumPy only.
"""
import argparse
import json
from math import comb, sqrt
from pathlib import Path

import numpy as np


def rank_weights(first, last):
    if not 1 <= first < last:
        raise ValueError("Choose at least two distinct positive consecutive ranks.")
    ranks = np.arange(first, last + 1)
    centered = np.log(ranks) - np.mean(np.log(ranks))
    return centered / (centered @ centered)


def design_coefficients(size, batch):
    if not (size >= 4 and 2 <= batch <= size):
        raise ValueError("The exact variance formula requires S >= 4 and 2 <= B <= S.")
    one = 4 * (size - batch) / (batch * (size - 1))
    two = ((size - batch) * (size - batch - 1)
           / (comb(batch, 2) * (size - 2) * (size - 3)))
    return one, two


def row_blocks(states, chunk_size):
    for start in range(0, len(states), chunk_size):
        block = np.asarray(states[start:start + chunk_size], dtype=np.float64)
        if not np.isfinite(block).all():
            raise ValueError("State vectors must be finite.")
        yield block


def moments(states, chunk_size=2048):
    if (states.ndim != 2 or len(states) < 4 or states.shape[1] < 1
            or not np.issubdtype(states.dtype, np.number) or np.iscomplexobj(states)
            or chunk_size < 1):
        raise ValueError("Supply at least four real-valued state vectors and a positive chunk size.")
    size, dim = states.shape
    mean = np.zeros(dim)
    for block in row_blocks(states, chunk_size):
        mean += block.sum(axis=0) / size
    second = np.zeros((dim, dim))
    radial_fourth = 0.
    for block in row_blocks(states, chunk_size):
        z = block - mean
        second += (z.T @ z) / size
        squared_lengths = np.einsum("ij,ij->i", z, z)
        radial_fourth += (squared_lengths @ squared_lengths) / size
    covariance = (size / (size - 1)) * second
    norm_second_sq = np.sum(second**2)
    scale = size / (2 * (size - 2))
    first_energy = scale**2 * (radial_fourth - norm_second_sq)
    kernel_square = (size / (size - 1)) * (
        .5 * radial_fourth + .5 * np.trace(second)**2 + norm_second_sq)
    pair_energy = (kernel_square - np.sum(covariance**2)
                   - 2 * (size - 2) / (size - 1) * first_energy)
    tolerance = 2e-12 * max(kernel_square, np.finfo(float).tiny)
    if min(first_energy, pair_energy) < -tolerance:
        raise ArithmeticError("Population moment cancellation exceeds floating-point tolerance.")
    return covariance, max(0., first_energy), max(0., pair_energy)


def lower_window_eigenvalue(covariance, last):
    return max(float(np.linalg.eigvalsh(covariance)[-last]), 0.)


def certificate(size, batch, first, last, epsilon, delta, covariance, first_energy, pair_energy):
    if not (0 < delta < 1) or not np.isfinite(epsilon) or epsilon < 0:
        raise ValueError("Require 0 < delta < 1 and a finite, nonnegative log shift.")
    if last > len(covariance):
        raise ValueError("Rank window exceeds the representation width.")
    weights = rank_weights(first, last)
    one, two = design_coefficients(size, batch)
    mean_square_error = one * first_energy + two * pair_energy
    radius = sqrt(mean_square_error / delta)
    width = len(weights)
    tau = lower_window_eigenvalue(covariance, last) + epsilon
    result = {"batch": batch, "states": size, "ranks": [first, last], "log_shift": epsilon,
              "failure_probability": delta, "mean_squared_covariance_error_F": mean_square_error,
              "state_variance_contribution": one * first_energy, "pair_variance_contribution": two * pair_energy,
              "expected_root_loss_additive_bound": None, "frobenius_radius": radius, "shifted_window_floor": tau,
              "rmse_exponent_bound": None, "local_bound_informative": radius < tau,
              "high_probability_exponent_error": None, "high_probability_root_loss_error": None}
    if epsilon > 0:
        result["expected_root_loss_additive_bound"] = sqrt(mean_square_error / width) / epsilon
        result["rmse_exponent_bound"] = sqrt(mean_square_error) * np.linalg.norm(weights) / epsilon
    if radius < tau:
        log_modulus = -np.log1p(-radius / tau)
        result["high_probability_exponent_error"] = np.linalg.norm(weights) * log_modulus
        result["high_probability_root_loss_error"] = log_modulus / sqrt(width)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("states", type=Path)
    parser.add_argument("--batch", type=int, nargs="+", default=[1024])
    parser.add_argument("--ranks", nargs=2, type=int, default=[5, 64])
    parser.add_argument("--epsilon", type=float, default=1e-6)
    parser.add_argument("--delta", type=float, default=.05)
    args = parser.parse_args()
    states = np.load(args.states, mmap_mode="r", allow_pickle=False)
    cov, first, pairs = moments(states)
    results = [certificate(len(states), b, *args.ranks, args.epsilon, args.delta, cov, first, pairs)
               for b in args.batch]
    print(json.dumps(results, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
