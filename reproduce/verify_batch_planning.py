"""Exhaustively check the new batch certificate, including the joint loss event.

This uses synthetic fixed populations only. It is not a molecular experiment.
"""
import itertools
import json

import numpy as np

from finite_spectrum import design_coefficients, moments, rank_weights
from plan_spectral_batch import plan


def spectral_stats(states, epsilon, first, last, target):
    cov = np.cov(states, rowvar=False, ddof=1)
    eigenvalues = np.maximum(np.linalg.eigvalsh(cov)[::-1], 0.)
    y = np.log(eigenvalues[first-1:last] + epsilon)
    x = np.log(np.arange(first, last+1))
    slope = -rank_weights(first, last) @ y
    residual = y + target * x
    root_loss = np.sqrt(np.mean((residual - residual.mean())**2))
    return slope, root_loss


def run():
    rng = np.random.default_rng(20261123)
    populations = [
        rng.normal(size=(8, 3)),
        np.vstack([np.eye(3), -np.eye(3), 2*np.eye(3), -2*np.eye(3)]),
    ]
    plans = 0
    subset_checks = 0
    batch_choices = set()
    sharper_choices = 0
    pointwise_modulus_checks = 0
    for states in populations:
        S = len(states)
        covariance, nu1, nu2 = moments(states, chunk_size=3)
        variances = np.array([np.dot(design_coefficients(S,b), [nu1,nu2])
                              for b in range(2, S+1)])
        assert np.all(np.diff(variances) <= 1e-12)
        for epsilon, eta, delta in itertools.product([.1,2.,10.], [.03,.5,2.], [.2,.6]):
            zeta = .2 if eta == .5 else None
            result = plan(states, eta, 1, 3, epsilon, delta, zeta, chunk_size=3)
            threshold = result["maximum_allowed_covariance_mse"]
            tau = np.linalg.eigvalsh(covariance)[0] + epsilon
            x = np.log(np.arange(1,4)); x -= x.mean()
            c_alpha = eta * np.linalg.norm(x)
            r_limit = -np.expm1(-c_alpha)
            old_limit = c_alpha / (1+c_alpha)
            if zeta is not None:
                r_limit = min(r_limit, -np.expm1(-zeta*np.sqrt(3)))
                old_limit = min(old_limit, zeta*np.sqrt(3)/(1+zeta*np.sqrt(3)))
            np.testing.assert_allclose(threshold, delta*tau*tau*r_limit*r_limit,
                                       rtol=2e-14,atol=1e-18)
            expected = next(b for b in range(2,S+1) if variances[b-2] <= threshold)
            old_batch = next(b for b in range(2,S+1)
                             if variances[b-2] <= delta*tau*tau*old_limit*old_limit)
            B = result["smallest_certified_batch"]
            assert B == expected
            assert B <= old_batch
            sharper_choices += B < old_batch
            batch_choices.add(B)
            full_alpha, full_root = spectral_stats(states, epsilon, 1, 3, 1.47)
            errors = []
            for subset in itertools.combinations(range(S), B):
                selected = states[list(subset)]
                alpha, root = spectral_stats(selected, epsilon, 1, 3, 1.47)
                errors.append((abs(alpha-full_alpha), abs(root-full_root)))
                sample_cov = np.cov(selected,rowvar=False,ddof=1)
                actual_radius = np.linalg.norm(sample_cov-covariance)
                if actual_radius < tau:
                    y_sample = np.log(np.maximum(np.linalg.eigvalsh(sample_cov),0)+epsilon)
                    y_full = np.log(np.linalg.eigvalsh(covariance)+epsilon)
                    modulus = -np.log1p(-actual_radius/tau)
                    assert np.linalg.norm(y_sample-y_full) <= modulus+1e-12
                    pointwise_modulus_checks += 1
            errors = np.array(errors)
            bad = errors[:,0] > eta + 1e-12
            if zeta is not None:
                bad |= errors[:,1] > zeta + 1e-12
            assert bad.mean() <= delta + 1e-12
            plans += 1
            subset_checks += len(errors)
    constant = np.ones((6,3))
    assert plan(constant,.1,1,3,1e-6)["smallest_certified_batch"] == 2
    assert plan(constant,.1,1,3,0)["status"] == "UNDEFINED_UNSHIFTED_WINDOW"
    q1,q2 = .1,.04
    cov = np.array([[.3,.12],[.12,.2]])
    weights = np.array([-q2,q1])/(q1-q2)
    direct = weights @ cov @ weights
    identity = (q1*q1*cov[1,1]+q2*q2*cov[0,0]-2*q1*q2*cov[0,1])/(q1-q2)**2
    np.testing.assert_allclose(direct,identity,rtol=2e-15)
    return {"status":"PASS","synthetic_plans":plans,"enumerated_subsets":subset_checks,
            "selected_batch_sizes":sorted(batch_choices),
            "strictly_smaller_batches_than_derivative_bound":int(sharper_choices),
            "pointwise_log_modulus_checks":pointwise_modulus_checks,
            "checks":["smallest certified integer","monotone exact variance",
                      "joint slope and root-loss event","constant and undefined windows",
                      "two-size extrapolation variance identity",
                      "independent closed-form threshold","sharper logarithmic modulus"],
            "molecular_certificate_evaluated":False}


if __name__ == "__main__":
    print(json.dumps(run(),indent=2))
