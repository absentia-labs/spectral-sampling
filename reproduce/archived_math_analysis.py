"""Use archived positive-rank slopes and locked per-seed test metrics for the new theory diagnostics."""
import csv
import json
from pathlib import Path

import numpy as np

from finite_spectrum import rank_weights


ROOT = Path(__file__).resolve().parent
DATA = ROOT/"data"
TRAIN_STATES = 40601
GLOBAL_ALPHA = 1.437600792  # Original M20A/M20D record, B0 seed 53, all training states.
ROUND = 0.5e-6             # Six-decimal storage in the M20K per-seed CSV.


def rows(name):
    with (DATA/name).open() as handle:
        return list(csv.DictReader(handle))


def calibration():
    W = np.arange(5,65)
    weights = rank_weights(5,64)
    c = weights[weights > 0].sum()
    data = rows("m20d_batch_calibration.csv")
    stats = []
    prev = None
    for rec in data:
        b, n, alpha = int(rec["batch_size"]), int(rec["n_batches"]), float(rec["mean_alpha"])
        assert n == 20
        q = 1/b-1/TRAIN_STATES
        out = {"B":b, "mean_slope":alpha, "offset":alpha-GLOBAL_ALPHA,
               "low_rank_to_high_rank_distortion":float(np.exp((alpha-GLOBAL_ALPHA)/c))}
        if prev is not None:
            q0, a0 = prev
            estimate = (q0*alpha-q*a0)/(q0-q)
            out["two_size_estimate"] = estimate
            out["two_size_offset"] = estimate-GLOBAL_ALPHA
            # When bias is exactly linear in q, extrapolation removes it.
            alpha_check = (q0*(GLOBAL_ALPHA+31*q)-q*(GLOBAL_ALPHA+31*q0))/(q0-q)
            np.testing.assert_allclose(alpha_check,GLOBAL_ALPHA,atol=2e-14,rtol=0)
        prev = q,alpha
        stats.append(out)
    assert [r["B"] for r in stats] == [128,256,512,1024]
    # Check the rank-distortion identity on a perturbed positive ordered spectrum.
    lam = W.astype(float)**(-1.44)
    alt = lam*np.exp(.1*np.sin(np.log(W)))
    assert np.all(np.diff(alt)<0)
    bdiff = float(-weights @ np.log(alt) + weights @ np.log(lam))
    logratios = np.log(alt/lam)
    low = (-weights[weights<0] @ logratios[weights<0])/c
    high = (weights[weights>0] @ logratios[weights>0])/c
    np.testing.assert_allclose(bdiff,c*(low-high),atol=3e-15)
    return {"window_constant":float(c), "early_ranks":[int(W[weights<0][0]),int(W[weights<0][-1])],
            "late_ranks":[int(W[weights>0][0]),int(W[weights>0][-1])],"batches":stats}


def checkpoint_offsets():
    records = rows("m20gh_checkpoint_calibration.csv")
    result = {}
    for record in records:
        beta = record["beta"]
        measured = float(record["batch_mean_alpha"]) - float(record["global_alpha"])
        result[beta] = {"batch_size": 1024, "mean_offset": measured,
                        "batch_sd": float(record["batch_sd_alpha"])}
    assert set(result) == {"0.0", "0.1", "0.3", "1.0"}
    assert all(result[b]["mean_offset"] > result["0.0"]["mean_offset"] for b in ("0.1", "0.3", "1.0"))
    return result


def component_interval(rows_by_arm, vy_lo, vy_hi):
    # All archived Pearson correlations are positive, so squaring preserves endpoints.
    base, clean = rows_by_arm["B0"], rows_by_arm["CLEAN"]
    rb, rc = base[:,1], clean[:,1]
    lo = np.mean((rb-ROUND)**2-(rc+ROUND)**2)
    hi = np.mean((rb+ROUND)**2-(rc-ROUND)**2)
    corners = [v*t for v in (vy_lo,vy_hi) for t in (lo,hi)]
    residual = [min(corners),max(corners)]
    low_mse = np.mean((clean[:,0]-ROUND)**2-(base[:,0]+ROUND)**2)
    high_mse = np.mean((clean[:,0]+ROUND)**2-(base[:,0]-ROUND)**2)
    extra = [low_mse-residual[1],high_mse-residual[0]]
    return [float(x) for x in residual], [float(x) for x in extra]


def potency():
    raw = rows("m20k_per_seed_test_metrics.csv")
    result = {}
    for cohort in ("primary","strict","all"):
        by_arm = {}
        for arm in ("B0","CLEAN"):
            chosen = sorted((r for r in raw if r["model"]==arm and r["cohort"]==cohort),
                            key=lambda r:int(r["seed"]))
            assert [int(r["seed"]) for r in chosen] == [11,23,37,53,101]
            by_arm[arm] = np.array([[float(r[k]) for k in ("rmse","pearson","r2")] for r in chosen])
        glob = np.vstack(list(by_arm.values()))
        r, corr, r2 = glob.T
        assert np.min(corr) > ROUND and np.max(r2)+ROUND<1
        vy_lo = np.max((r-ROUND)**2 / (1-r2+ROUND))
        vy_hi = np.min((r+ROUND)**2 / (1-r2-ROUND))
        assert 0 < vy_lo <= vy_hi
        # Target variance is shared by all ten saved model scores for this cohort.
        vy = (vy_lo+vy_hi)/2
        seed_terms = {}
        for arm, (rmse,rho,_) in ((k,v.T) for k,v in by_arm.items()):
            association = vy*(1-rho**2)
            extra = rmse**2 - association
            assert np.min(extra) >= 0
            seed_terms[arm] = np.stack([association,extra,rmse**2],axis=1)
        change = seed_terms["CLEAN"]-seed_terms["B0"]
        np.testing.assert_allclose(change[:,:2].sum(axis=1),change[:,2],atol=3e-15,rtol=0)
        bounds = component_interval(by_arm,vy_lo,vy_hi)
        result[cohort] = {"target_variance_rounding_interval":[float(vy_lo),float(vy_hi)],
            "regularized_minus_baseline_mean":{"affine_residual":float(change[:,0].mean()),
              "affine_miscalibration":float(change[:,1].mean()),"mse":float(change[:,2].mean())},
            "mean_change_rounding_bounds":{"affine_residual":bounds[0],"affine_miscalibration":bounds[1]},
            "seeds_lower_affine_residual":int(np.sum(change[:,0] < 0))}
    # Direct least-squares/labeled-vector check of the reconstruction, independent of the archive.
    pred = np.array([.9,1.1,3.2,5.4,4.3,6.3])
    y = np.array([1.,2.,2.5,3.,4.5,5.])
    X = np.column_stack([np.ones(len(pred)),pred])
    fit = X @ np.linalg.lstsq(X,y,rcond=None)[0]
    rho = np.corrcoef(pred,y)[0,1]
    np.testing.assert_allclose(np.mean((y-fit)**2),np.var(y)*(1-rho**2))
    np.testing.assert_allclose(np.mean((fit-pred)**2),
                               (pred.mean()-y.mean())**2+(pred.std()-rho*y.std())**2)
    return result


if __name__ == "__main__":
    print(json.dumps({"training_state_calibration":calibration(),"same_seed_four_checkpoints":checkpoint_offsets(),
                      "locked_potency":potency()},
                     indent=2,allow_nan=False))
