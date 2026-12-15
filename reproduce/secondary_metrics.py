"""Generate the six rows of the table of secondary test outcomes in the appendix."""
import csv
from pathlib import Path
from statistics import mean

root = Path(__file__).resolve().parent
with (root / "data/m20k_per_seed_test_metrics.csv").open() as file:
    rows = list(csv.DictReader(file))
print(r"""\begin{tabular}{llrrrr}
\toprule
Cohort & Arm & MAE & Pearson $r$ & Spearman $\rho$ & Predictive $R_y^2$\\
\midrule""")
for cohort in ("primary", "strict", "all"):
    for arm, name in (("B0", "Unregularized"), ("CLEAN", "Regularized")):
        selected = [r for r in rows if r["cohort"] == cohort and r["model"] == arm]
        assert sorted(int(r["seed"]) for r in selected) == [11, 23, 37, 53, 101]
        stats = [mean(float(r[k]) for r in selected) for k in ("mae","pearson","spearman","r2")]
        print(" & ".join([cohort.title(), name, *[f"{value:.5f}" for value in stats]]) + r"\\")
print(r"""\bottomrule
\end{tabular}""")
