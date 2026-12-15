"""Exhaustive small-population tests of the spectral paper's sampling and perturbation results."""
from itertools import combinations
import json
from math import comb

import numpy as np

from finite_spectrum import certificate, design_coefficients, moments, rank_weights


def close(x, y, atol=2e-11):
    np.testing.assert_allclose(x, y, rtol=5e-10, atol=atol)


def cov(z):
    centered = z - z.mean(axis=0)
    return centered.T @ centered / (len(z) - 1)


def eigen_logs(C, first, last, eps):
    vals = np.linalg.eigvalsh(C)[::-1][first-1:last]
    return np.log(np.maximum(vals, 0) + eps)


def spectral_stats(C, first, last, eps, target):
    logs = eigen_logs(C, first, last, eps)
    centered_x = np.log(np.arange(first, last+1))
    centered_x -= centered_x.mean()
    slope = -rank_weights(first, last) @ logs
    root_loss = np.sqrt(np.mean((logs - logs.mean() + target*centered_x)**2))
    return slope, root_loss


def pair_projection(h):
    size = len(h)
    C = cov(h)
    diff = h[:, None] - h[None, :]
    kernels = .5 * diff[..., :, None] * diff[..., None, :]
    first = (kernels.sum(axis=1) - (size-1)*C)/(size-2)
    residual = kernels - C - first[:, None] - first[None, :]
    residual[np.arange(size), np.arange(size)] = 0.
    close(first.sum(axis=0), 0.)
    close(residual.sum(axis=1), 0.)
    iu = np.triu_indices(size, 1)
    return C, first, residual[iu]


def check_covariance_and_transfer():
    rng = np.random.default_rng(9513)
    all_subsets = 0
    windows_checked = 0
    largest_error = 0.
    for size in range(4, 11):
        h = rng.normal(size=(size, 4)) * np.array([2.1, .9, .7, .35])
        h[0] *= 2.3  # vary state leverage
        C, a, q = pair_projection(h)
        summary_C, v1, v2 = moments(h, chunk_size=3)
        close(C, summary_C)
        close(v1, np.mean(np.sum(a*a, axis=(1, 2))))
        close(v2, np.mean(np.sum(q*q, axis=(1, 2))))
        for B in range(2, size+1):
            sample_ids = np.array(list(combinations(range(size), B)))
            batches = np.array([cov(h[ix]) for ix in sample_ids])
            all_subsets += len(batches)
            e = batches - C
            close(e.mean(axis=0), 0.)
            one, two = design_coefficients(size, B)
            actual = np.mean(np.sum(e*e, axis=(1, 2)))
            expected = one*v1 + two*v2
            close(actual, expected)
            largest_error = max(largest_error, abs(actual-expected))
            # The order-two identity holds for scalar linear functionals of matrices as well.
            for j, k in ((0, 0), (1, 2), (3, 3)):
                close(np.mean(e[:, j, k]**2), one*np.mean(a[:, j, k]**2)+two*np.mean(q[:, j, k]**2))
            for eps in (.02, 50.):
                spec = certificate(size, B, 1, 3, eps, .12, C, v1, v2)
                base_slope, base_root = spectral_stats(C, 1, 3, eps, 1.44)
                paired = np.array([spectral_stats(m, 1, 3, eps, 1.44) for m in batches])
                rms_slope = np.sqrt(np.mean((paired[:, 0]-base_slope)**2))
                assert rms_slope <= spec['rmse_exponent_bound'] + 1e-10
                integrated_bound = np.sqrt(np.mean(paired[:, 1]**2)) + spec["expected_root_loss_additive_bound"]
                assert base_root <= integrated_bound + 1e-10
                if spec['local_bound_informative']:
                    windows_checked += 1
                    misses = ((np.abs(paired[:, 0] - base_slope) > spec['high_probability_exponent_error']+1e-10)
                              | (np.abs(paired[:, 1] - base_root) > spec['high_probability_root_loss_error']+1e-10))
                    assert misses.mean() <= .12 + 1e-10
    return {"subset_covariances_enumerated": all_subsets, "nonvacuous_local_checks": windows_checked,
            "largest_absolute_variance_identity_error": float(largest_error)}


def check_row_batch_correction():
    h = np.array([[1., .1], [-1.1, .2], [.4, .7], [1.3, -.6]])
    row_states = np.array([0, 0, 0, 1, 1, 2, 3])
    mult = np.bincount(row_states)
    size, n = len(h), len(row_states)
    tested = 0
    for b in range(2, n+1):
        avoid = lambda count: comb(n-int(count), b)/comb(n, b) if n-int(count)>=b else 0.
        weighted = []
        for ix in combinations(range(n), b):
            value = np.zeros((2, 2))
            for i, j in combinations(np.unique(row_states[list(ix)]), 2):
                pi = 1 - avoid(mult[i]) - avoid(mult[j]) + avoid(mult[i]+mult[j])
                delta = h[i]-h[j]
                value += np.outer(delta, delta)/(pi*size*(size-1))
            weighted.append(value)
            assert np.linalg.eigvalsh(value).min() >= -1e-13
        close(np.mean(weighted, axis=0), cov(h))
        tested += len(weighted)
    return tested


def check_sign_construction():
    means = []
    perturbed_means = []
    rng = np.random.default_rng(615)
    for n1, n2 in [(2, 4), (4, 2)]:
        parts = []
        for k, n, eig in [(0, n1, 4.), (1, n2, 1.)]:
            v = np.zeros(2)
            v[k] = np.sqrt(5 * eig / n)
            parts += [v, -v] * (n//2)
        h = np.array(parts)
        close(cov(h), np.diag([4., 1.]))
        exps = [spectral_stats(cov(h[list(ix)]), 1, 2, 0., 2.)[0]
                for ix in combinations(range(6), 5)]
        theoretical = 2+(n1*np.log(1-6/(5*n1))-n2*np.log(1-6/(5*n2)))/(6*np.log(2))
        close(np.mean(exps), theoretical)
        means.append(float(np.mean(exps)))
        # Distinct nearby state vectors, restored to exactly the prescribed covariance.
        perturbed = h + .001*rng.normal(size=h.shape)
        perturbed -= perturbed.mean(axis=0)
        e, u = np.linalg.eigh(cov(perturbed))
        inverse_root = (u/np.sqrt(e)) @ u.T
        restored = perturbed @ inverse_root @ np.diag([2., 1.])
        close(cov(restored), np.diag([4., 1.]))
        assert len(np.unique(restored, axis=0)) == 6
        full = spectral_stats(cov(restored), 1, 2, 1e-6, 2.)[0]
        means_shifted = [spectral_stats(cov(restored[list(ix)]), 1, 2, 1e-6, 2.)[0]
                         for ix in combinations(range(6), 5)]
        perturbed_means.append(float(np.mean(means_shifted)-full))
    close(np.mean(means), 2.)
    assert perturbed_means[0] < 0 < perturbed_means[1]
    # Exact 5–64 window with the paper's full-state exponent and no rank crossings.
    vals = np.arange(1., 66.)**-1.44
    weights = rank_weights(5, 64)
    alpha_W = []
    for rare in (5, 64):
        counts = np.full(65, 100)
        counts[rare-1] = 64
        S = int(sum(counts))
        factors = 1-S/((S-1)*counts)
        assert np.all(vals[:-1]*factors[:-1] > vals[1:])
        slopes = []
        for j in range(len(vals)):
            retained = vals.copy() * ((S-1)/(S-2))
            retained[j] *= factors[j]
            slopes.append(-weights @ np.log(retained[4:64]))
        alpha_W.append(float(np.average(slopes, weights=counts)))
        def g(n):
            return (n/S)*np.log(1-S/((S-1)*n))
        close(alpha_W[-1]-1.44, -weights[rare-5]*(g(64)-g(100)))
    assert alpha_W[0] < 1.44 < alpha_W[1]
    return {"two_rank_expected_slopes": means, "distinct_states_shifted_slope_bias": perturbed_means,
            "ranks_5_to_64_expected_slopes": alpha_W}


def check_curvature():
    rng = np.random.default_rng(5509)
    h = rng.normal(size=(9, 4))*np.array([2., 1.4, .8, .45])
    C, a, d = pair_projection(h)
    vals, U = np.linalg.eigh(C)
    vals, U = vals[::-1], U[:, ::-1]
    first, last, eps = 1, 3, .12
    w = rank_weights(first, last)
    max_quadratic_disagreement = 0.
    examples = []
    for B in (3, 5, 8):
        E = np.array([cov(h[list(ix)])-C for ix in combinations(range(len(h)), B)])
        v = (U.T @ E @ U)
        variances = np.mean(v*v, axis=0)
        one, two = design_coefficients(len(h), B)
        expected_variances = one*np.mean((U.T@a@U)**2, axis=0)+two*np.mean((U.T@d@U)**2, axis=0)
        close(variances, expected_variances)
        coefficient = 0.
        for k in range(last):
            gap_terms = sum(variances[j,k]/(vals[k]-vals[j]) for j in range(len(vals)) if j!=k)
            q = vals[k]+eps
            coefficient += w[k]*(variances[k,k]/(2*q*q) - gap_terms/q)
        def slope(t):
            ys = eigen_logs(C, first, last, eps) if t == 0 else np.mean(
                np.log(np.linalg.eigvalsh(C + t*E)[:, ::-1][:, first-1:last]+eps), axis=0)
            return -w@ys
        at_zero = slope(0)
        t = .002
        # Central second difference and Richardson cancellation of O(t^2) discretization.
        def curvature_fd(step):
            return (slope(step)+slope(-step)-2*at_zero)/(2*step**2)
        estimate = (4*curvature_fd(t/2)-curvature_fd(t))/3
        np.testing.assert_allclose(estimate, coefficient, atol=2e-9, rtol=5e-7)
        max_quadratic_disagreement = max(max_quadratic_disagreement, abs(estimate-coefficient))
        # Verify the explicit remainder on an interpolation satisfying both gap bounds.
        gaps = np.abs(vals[:last, None]-vals[None, :])
        gaps[np.arange(last), np.arange(last)] = np.inf
        gap = gaps.min()
        floor = vals[last-1] + eps
        norms = np.max(np.abs(np.linalg.eigvalsh(E)), axis=1)
        step = .9*min(gap/4, floor/2)/norms.max()
        remainder = abs(slope(step)-at_zero-step**2*coefficient)
        bound = (np.linalg.norm(w, ord=1)*np.mean((step*norms)**3)
                 * (16/(gap**2*floor) + 8/(gap*floor**2) + 8/(3*floor**3)))
        assert remainder <= bound+1e-12
        examples.append({"B":B, "quadratic_coefficient":float(coefficient),
                         "tested_step": float(step), "actual_remainder":float(remainder),
                         "third_order_bound":float(bound)})
    return {"max_central_difference_disagreement": float(max_quadratic_disagreement), "examples":examples}


def check_two_size_remainder():
    # Two ordinary leave-k-out sampling designs on the same actual finite array.
    # Limited influence of each row makes the proposition's pointwise condition hold.
    n = 20
    size = 2*n
    h = np.concatenate([np.tile([np.sqrt((size-1)*4/n), 0.], (n//2, 1)),
                        np.tile([-np.sqrt((size-1)*4/n), 0.], (n//2, 1)),
                        np.tile([0., np.sqrt((size-1)/n)], (n//2, 1)),
                        np.tile([0., -np.sqrt((size-1)/n)], (n//2, 1))])
    C, first, residual = pair_projection(h)
    vals = np.diag(C)
    eps = .1
    floor, gap = vals[1]+eps, vals[0]-vals[1]
    w = rank_weights(1,2)
    def local_coefficient(component):
        v = (component**2).mean(axis=0)
        q = vals + eps
        terms = []
        for k in range(2):
            j = 1-k
            terms.append(v[k,k]/(2*q[k]**2) - v[j,k]/(q[k]*(vals[k]-vals[j])))
        return w @ terms
    kappa_first = local_coefficient(first)
    kappa_pairs = local_coefficient(residual)
    global_slope = spectral_stats(C, 1, 2, eps, 2.)[0]
    results = []
    B1, B2 = size-2, size-1
    for batch in (B1, B2):
        # Enumerate the omitted set, and recompute centered covariance on each retained set.
        subsets = [cov(np.delete(h, list(ix), axis=0)) for ix in combinations(range(size), size-batch)]
        errors = np.array(subsets) - C
        norms = np.max(np.abs(np.linalg.eigvalsh(errors)), axis=1)
        assert norms.max() < min(gap/4, floor/2)
        mu = np.mean([spectral_stats(m, 1, 2, eps, 2.)[0] for m in subsets])
        one, two = design_coefficients(size, batch)
        rho = (np.abs(w).sum()*np.mean(norms**3)
               * (16/(gap**2*floor) + 8/(gap*floor**2) + 8/(3*floor**3)))
        assert abs(mu-global_slope-one*kappa_first-two*kappa_pairs) <= rho+1e-12
        results.append((1/batch-1/size, mu, two, rho))
    (q1, m1, b1, r1), (q2, m2, b2, r2) = results
    intercept = (q1*m2-q2*m1)/(q1-q2)
    pair_coef = -2*(size-B1)*(size-B2)/(size*(size-3)*(B1-1)*(B2-1))
    close((q1*b2-q2*b1)/(q1-q2), pair_coef, atol=2e-18)
    for size_check in range(5,24):
        for i,j in combinations(range(2,size_check), 2):
            qa, qb = 1/i-1/size_check, 1/j-1/size_check
            a_one, a_two = design_coefficients(size_check, i)
            b_one, b_two = design_coefficients(size_check, j)
            close((qa*b_one-qb*a_one)/(qa-qb), 0., atol=4e-15)
            closed = -2*(size_check-i)*(size_check-j)/(size_check*(size_check-3)*(i-1)*(j-1))
            close((qa*b_two-qb*a_two)/(qa-qb), closed, atol=4e-15)
    actual = abs(intercept-global_slope-pair_coef*kappa_pairs)
    bound = (q1*r2+q2*r1)/(q1-q2)
    assert actual <= bound + 1e-12
    return {"population_size":size, "batch_sizes":[B1,B2],
            "subsets_enumerated":comb(size,2)+size,
            "exact_pair_coefficient":float(pair_coef), "actual_remainder":float(actual),
            "remainder_upper_bound":float(bound)}


if __name__ == "__main__":
    print(json.dumps({"exact_design": check_covariance_and_transfer(),
                      "row_subsets_for_inverse_probability_estimator": check_row_batch_correction(),
                      "sign_construction":check_sign_construction(),
                      "bias_curvature":check_curvature(),
                      "two_size_remainder":check_two_size_remainder()}, indent=2, allow_nan=False))
