"""Find the smallest batch certified by Corollary 'A sufficient spectral batch size'.

One frozen, real vector per distinct state is required. This is a conservative
fixed-checkpoint estimation certificate, not a training or prediction guarantee.
NumPy only. No state arrays or molecular labels are included or changed.
"""
import argparse
import json
from math import sqrt
from pathlib import Path

import numpy as np

from finite_spectrum import (
    certificate, design_coefficients, lower_window_eigenvalue, moments, rank_weights,
)


def plan(states, eta, first=5, last=64, epsilon=1e-6, delta=.05,
         root_loss_error=None, chunk_size=2048):
    if not np.isfinite(eta) or eta <= 0:
        raise ValueError("The desired exponent error must be positive and finite.")
    if not np.isfinite(delta) or not 0 < delta < 1:
        raise ValueError("Failure probability must be strictly between zero and one.")
    if not np.isfinite(epsilon) or epsilon < 0:
        raise ValueError("The log shift must be nonnegative and finite.")
    if root_loss_error is not None and (
            not np.isfinite(root_loss_error) or root_loss_error <= 0):
        raise ValueError("The optional root-loss error must be positive and finite.")
    weights = rank_weights(first, last)
    covariance, one_energy, pair_energy = moments(states, chunk_size)
    if last > covariance.shape[0]:
        raise ValueError("The rank window exceeds the representation width.")
    size = len(states)
    tau = lower_window_eigenvalue(covariance, last) + epsilon
    scaled_eta = eta / np.linalg.norm(weights)
    # expm1 is accurate for small tolerances. Keep the floating-point fraction
    # below one, as required by the exact logarithmic modulus bound.
    fraction = min(float(-np.expm1(-scaled_eta)), np.nextafter(1., 0.))
    if root_loss_error is not None:
        scaled_loss = root_loss_error * sqrt(len(weights))
        fraction = min(fraction, float(-np.expm1(-scaled_loss)))
    threshold = delta * tau**2 * fraction**2
    output = {
        "scope": "Fixed checkpoint; uniform subsets without replacement; no potency guarantee",
        "states": size, "ranks": [first, last], "log_shift": epsilon,
        "desired_exponent_error": eta, "desired_root_loss_error": root_loss_error,
        "failure_probability": delta, "shifted_window_floor": tau,
        "state_energy": one_energy, "pair_energy": pair_energy,
        "maximum_allowed_covariance_mse": threshold, "smallest_certified_batch": None,
        "certificate": None, "previous_batch_covariance_mse": None,
    }
    if tau <= 0:
        output["status"] = "UNDEFINED_UNSHIFTED_WINDOW"
        return output

    def variance(batch):
        a, b = design_coefficients(size, batch)
        return a * one_energy + b * pair_energy

    lo, hi = 2, size
    while lo < hi:
        middle = (lo + hi) // 2
        if variance(middle) <= threshold:
            hi = middle
        else:
            lo = middle + 1
    output.update({
        "status": "CERTIFIED",
        "smallest_certified_batch": lo,
        "certificate": certificate(
            size, lo, first, last, epsilon, delta, covariance, one_energy, pair_energy),
        "previous_batch_covariance_mse": variance(lo - 1) if lo > 2 else None,
    })
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("states", type=Path)
    parser.add_argument("--exponent-error", type=float, required=True)
    parser.add_argument("--root-loss-error", type=float)
    parser.add_argument("--ranks", nargs=2, type=int, default=[5, 64])
    parser.add_argument("--epsilon", type=float, default=1e-6)
    parser.add_argument("--delta", type=float, default=.05)
    parser.add_argument("--chunk-size", type=int, default=2048)
    args = parser.parse_args()
    states = np.load(args.states, mmap_mode="r", allow_pickle=False)
    output = plan(states, args.exponent_error, *args.ranks, args.epsilon, args.delta,
                  args.root_loss_error, args.chunk_size)
    print(json.dumps(output, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
