"""Leave-one-seed-out descriptive influence from archived rounded M20 metrics.

No models are fitted or selected. The overlapping omissions are not independent
replications. The input file is read only; output is JSON or LaTeX on stdout.
"""
import argparse
import csv
import json
from pathlib import Path

import numpy as np

DATA = Path(__file__).resolve().parent / "data"
SEEDS = [11,23,37,53,101]


def analyze():
    with (DATA/"m20k_per_seed_test_metrics.csv").open() as handle:
        rows = list(csv.DictReader(handle))
    indexed = {(int(r["seed"]),r["model"],r["cohort"]):float(r["rmse"]) for r in rows}
    assert len(indexed) == 30
    differences = {}
    for cohort in ("primary","strict","all"):
        differences[cohort] = np.array([
            indexed[s,"CLEAN",cohort]-indexed[s,"B0",cohort] for s in SEEDS])
    records=[]
    for omitted in SEEDS:
        mask=np.array([s != omitted for s in SEEDS])
        records.append({"omitted_seed":omitted, "retained_pairs":int(mask.sum()),
                        "mean_rmse_change":{k:float(v[mask].mean()) for k,v in differences.items()}})
    return {"analysis":"Retrospective leave-one-seed-out influence; reg. minus baseline",
            "input_precision":"six decimal places",
            "primary_inference":"Five-pair predeclared cohort result is unchanged",
            "five_pair_mean_rmse_change":{k:float(v.mean()) for k,v in differences.items()},
            "omissions":records}


def latex(result):
    lines=[r"\begin{tabular}{@{}rrrr@{}}",r"\toprule",
           r"Omitted seed & $\Delta$ primary RMSE & $\Delta$ strict RMSE & $\Delta$ all-row RMSE\\",
           r"\midrule"]
    for record in result["omissions"]:
        values=record["mean_rmse_change"]
        lines.append(str(record["omitted_seed"])+" & "+
                     " & ".join("$"+format(values[k],"+.5f")+"$" for k in ("primary","strict","all"))+r"\\")
    lines += [r"\bottomrule",r"\end{tabular}"]
    return "\n".join(lines)


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--latex",action="store_true")
    args=parser.parse_args()
    result=analyze()
    print(latex(result) if args.latex else json.dumps(result,indent=2,allow_nan=False))
