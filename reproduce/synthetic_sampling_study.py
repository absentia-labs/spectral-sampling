"""Controlled finite-population illustration: same covariance, different state support.

This is a new synthetic diagnostic, not a molecular training experiment.
One RNG seed and the populations, rank window, sizes, and repetitions are fixed
below. Original experimental data files are neither read nor modified.
"""
import argparse
import json
from pathlib import Path

import numpy as np

from finite_spectrum import design_coefficients, moments, rank_weights
from plan_spectral_batch import plan

ROOT = Path(__file__).resolve().parents[1]
S, D, DRAWS, SEED = 2048, 16, 200, 20261123
SIZES = [64,128,256,512,1024,1536,2048]
FIRST, LAST, EPSILON, DELTA, ETA = 5,16,1e-6,.05,.1


def state_array(counts, eigenvalues):
    assert sum(counts) == S and all(n > 0 and n % 2 == 0 for n in counts)
    parts=[]
    for j,n in enumerate(counts):
        axis=np.zeros(D)
        axis[j]=np.sqrt((S-1)*eigenvalues[j]/n)
        parts.extend([np.tile(axis,(n//2,1)), np.tile(-axis,(n//2,1))])
    return np.vstack(parts)


def study():
    eigenvalues=np.arange(1,D+1,dtype=float)**(-1.44)
    designs={"balanced":[128]*D,
             "rare_leading":[8]+[136]*(D-1),
             "rare_tail":[136]*(D-1)+[8]}
    children=np.random.SeedSequence(SEED).spawn(len(designs))
    weights=rank_weights(FIRST,LAST)
    records=[]
    for (name,counts),child in zip(designs.items(),children):
        rng=np.random.default_rng(child)
        H=state_array(counts,eigenvalues)
        C,nu1,nu2=moments(H)
        np.testing.assert_allclose(C,np.diag(eigenvalues),rtol=2e-12,atol=2e-14)
        alpha_full=float(-weights @ np.log(eigenvalues[FIRST-1:LAST]+EPSILON))
        selected=plan(H,ETA,FIRST,LAST,EPSILON,DELTA)
        result={"population":name,"axis_counts":counts,
                "full_slope":alpha_full,"state_energy":nu1,"pair_energy":nu2,
                "certified_batch":selected["smallest_certified_batch"],"batches":[]}
        for B in SIZES:
            slopes=[]
            covariance_errors=[]
            draws=1 if B==S else DRAWS
            for _ in range(draws):
                sub=H if B==S else H[rng.choice(S,size=B,replace=False)]
                centered=sub-sub.mean(axis=0)
                cov=centered.T @ centered/(B-1)
                lam=np.maximum(np.linalg.eigvalsh(cov)[::-1],0.)
                slopes.append(float(-weights @ np.log(lam[FIRST-1:LAST]+EPSILON)))
                covariance_errors.append(float(np.sum((cov-C)**2)))
            slopes=np.array(slopes)
            errors=np.array(covariance_errors)
            exact_variance=float(np.dot(design_coefficients(S,B),[nu1,nu2]))
            result["batches"].append({
                "batch":B,"draws":draws,
                "mean_slope":float(slopes.mean()),
                "mean_bias":float(slopes.mean()-alpha_full),
                "bias_mc_standard_error":float(slopes.std(ddof=1)/np.sqrt(draws)) if draws>1 else 0.,
                "slope_rmse":float(np.sqrt(np.mean((slopes-alpha_full)**2))),
                "exponent_error_exceeds_eta_fraction":float(np.mean(np.abs(slopes-alpha_full)>ETA)),
                "empirical_covariance_mse":float(errors.mean()),
                "covariance_mse_mc_standard_error":float(errors.std(ddof=1)/np.sqrt(draws)) if draws>1 else 0.,
                "exact_covariance_mse":exact_variance,
            })
        records.append(result)
    return {"scope":"Synthetic fixed populations only","seed":SEED,"states":S,"dimension":D,
            "window":[FIRST,LAST],"log_shift":EPSILON,"desired_exponent_error":ETA,
            "failure_probability":DELTA,"draws_per_nonfull_size":DRAWS,
            "eigenvalues":eigenvalues.tolist(),"populations":records}


def plot(data):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    plt.rcParams.update({"font.family":"DejaVu Sans","font.size":9,
                         "pdf.fonttype":42,"ps.fonttype":42})
    colors=["#24617C","#A74F1E","#6A4C93"]
    names={"balanced":"Balanced axes","rare_leading":"Rare leading axis","rare_tail":"Rare tail axis"}
    fig,axes=plt.subplots(1,2,figsize=(7.0,2.7),layout="constrained")
    for pop,color in zip(data["populations"],colors):
        x=np.array([r["batch"] for r in pop["batches"]])
        bias=np.array([r["mean_bias"] for r in pop["batches"]])
        se=np.array([r["bias_mc_standard_error"] for r in pop["batches"]])
        axes[0].errorbar(x,bias,yerr=1.96*se,marker="o",ms=3,lw=1.1,
                        capsize=2,color=color,label=names[pop["population"]])
        # Exclude B=S from the log-variance panel, since the exact variance is zero.
        exact=[r["exact_covariance_mse"] for r in pop["batches"][:-1]]
        observed=[r["empirical_covariance_mse"] for r in pop["batches"][:-1]]
        axes[1].plot(x[:-1],exact,color=color,lw=1.2)
        axes[1].scatter(x[:-1],observed,color=color,s=15,facecolors="none",linewidths=.9)
    axes[0].axhline(0,color="#777777",ls=":",lw=.8)
    axes[0].set(title="A   Same covariance, different slope bias",
                xlabel="Distinct states per batch",ylabel="Mean batch slope − full slope")
    axes[1].set(title="B   Exact variance and sampled batches",
                xlabel="Distinct states per batch",ylabel="Mean squared covariance error")
    axes[0].legend(frameon=False,fontsize=7.5,loc="upper right")
    for ax in axes:
        ax.set_xscale("log",base=2)
        ticks=[64,256,1024,2048] if ax==axes[0] else [64,256,1024]
        ax.set_xticks(ticks,labels=[str(t) for t in ticks])
        ax.spines[["top","right"]].set_visible(False)
        ax.grid(axis="y",color="#e2e2e2",lw=.5)
    axes[1].set_yscale("log")
    fig.savefig(ROOT/"figures"/"sampling_support.pdf",
                metadata={"CreationDate": None,
                          "Title":"Same-covariance finite-population sampling study",
                          "Author":"","Creator":"synthetic_sampling_study.py"})
    plt.close(fig)


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--figure",action="store_true")
    args=p.parse_args()
    result=study()
    if args.figure:
        plot(result)
    print(json.dumps(result,indent=2,allow_nan=False))
