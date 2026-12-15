"""Check citation coverage, referenced assets, preserved data, and new derived outputs.

The bibliography checks are structural. Source-verification scope is documented
in REVIEW_SCOPE.txt; this script does not verify a paper's claims
by checking that its URL exists.
"""
import hashlib
import json
import re
from pathlib import Path

import numpy as np

from seed_influence import analyze, latex
from finite_spectrum import design_coefficients

ROOT=Path(__file__).resolve().parents[1]


def check():
    text="\n".join(p.read_text() for p in sorted(ROOT.glob("*.tex")))
    bib=(ROOT/"related.bib").read_text()
    entries=re.findall(r"(?m)^@\w+\{([^,]+),",bib)
    assert len(set(entries)) == len(entries), "Duplicate bibliography keys"
    cited={k.strip() for group in re.findall(r"\\cite\w*\{([^}]+)\}",text)
           for k in group.split(",")}
    assert cited == set(entries), {"missing":sorted(cited-set(entries)),
                                  "uncited":sorted(set(entries)-cited)}
    labels=re.findall(r"\\label\{([^}]+)\}",text)
    assert len(labels) == len(set(labels)), "Duplicate labels"
    referred=set(re.findall(r"\\(?:eqref|ref|autoref)\{([^}]+)\}",text))
    assert referred <= set(labels), "Undefined cross-reference labels"
    for name in re.findall(r"\\input\{([^}]+)\}",text):
        assert (ROOT/(name if name.endswith(".tex") else name+".tex")).is_file(),name
    figures=re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}",text)
    for name in figures:
        assert (ROOT/name).is_file(),name
    assert set(p.name for p in (ROOT/"figures").glob("*")) == {Path(n).name for n in figures}
    influence=analyze()
    saved=json.loads((ROOT/"reproduce"/"seed_influence.json").read_text())
    assert saved == influence
    assert (ROOT/"seed_influence_rows.tex").read_text().strip() == latex(influence)
    data=json.loads((ROOT/"reproduce"/"synthetic_sampling_study.json").read_text())
    full_slopes=[p["full_slope"] for p in data["populations"]]
    np.testing.assert_allclose(full_slopes,full_slopes[0],atol=1e-14,rtol=0)
    for population in data["populations"]:
        assert sum(population["axis_counts"]) == data["states"]
        for row in population["batches"]:
            expected=np.dot(design_coefficients(data["states"],row["batch"]),
                            [population["state_energy"],population["pair_energy"]])
            np.testing.assert_allclose(row["exact_covariance_mse"],expected,rtol=2e-14,atol=1e-15)
        assert population["batches"][-1]["slope_rmse"] < 1e-12
    baseline=json.loads((ROOT/"DATA_SHA256.json").read_text())
    preserved=[]
    for relative,expected in baseline["files"].items():
        actual=hashlib.sha256((ROOT/relative).read_bytes()).hexdigest()
        assert actual == expected, relative
        preserved.append(relative)
    return {"status":"PASS","bibliography_entries":len(entries),
            "unique_cited_entries":len(cited),"referenced_figures":len(set(figures)),
            "all_cross_references_resolve":True,"preserved_original_data_files":len(preserved),
            "seed_influence_matches":True,"synthetic_covariance_variance_consistent":True,
            "source_verification_scope":"See REVIEW_SCOPE.txt"}


if __name__ == "__main__":
    print(json.dumps(check(),indent=2))
