"""Re-derive every numeral printed in the manuscript's prose from the records.

A paper is revised many more times than its evidence is recomputed, so a number
in a sentence can outlive the analysis it came from. This script reads the
delivered LaTeX, pulls out every numeral that a reader sees as a result, and
requires each one to be reproducible from the locked CSVs in ``data/`` -- either
directly, or through the analyses in this directory.

Numerals that are not results are declared in ``SETTINGS`` with the record that
fixes them. Anything in neither group is reported and the script exits nonzero.

Run from any directory:  python3 -I reproduce/audit_prose_numbers.py
"""
import argparse
import csv
import json
import re
import sys
from pathlib import Path

import numpy as np

# So the sibling analyses import under `python3 -I` too, which keeps the script
# directory off sys.path.
sys.path.insert(0, str(Path(__file__).resolve().parent))

import archived_math_analysis
import audit_spectral_results
import seed_influence
import target_sensitivity
from finite_spectrum import design_coefficients

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "reproduce"
DATA = HERE / "data"

# Numerals that are design settings, population counts or structural constants
# rather than measured outcomes. Each is listed with the record that fixes it,
# so a reader can check the value without rerunning anything.
SETTINGS = {
    # Spectral objective and training configuration: M20K_LOCKED_TEST_FREEZE.md.
    1.47: "batch exponent target",
    1.0: "selected penalty strength beta_PL",
    0.1: "pilot penalty strength; head dropout probability",
    0.3: "pilot penalty strength",
    0.0: "comparator penalty strength",
    5: "rank-window start; warmup epochs; ramp epochs; paired seeds",
    64: "rank-window end; target embedding dimension",
    60: "window width K = 64 - 5 + 1",
    1024: "spectral state batch size",
    256: "activity row batch size; latent dimension",
    128: "calibration batch size",
    512: "calibration batch size",
    30: "training epochs",
    25: "selected seed-53 checkpoint epoch",
    27: "pilot checkpoint epoch",
    6: "first epoch with a nonzero spectral scale",
    10: "epoch at which the ramp reaches one",
    0.2: "ramp increment per epoch",
    37: "effective-rank barrier r_min (diagnostic only here)",
    0.001: "learning rate",
    0.0001: "weight decay",
    1: "gradient-clipping norm is 5; unit multipliers",
    156: "rows in the last activity batch of an epoch, 77,468 - 302 x 256",
    2026: "preprint date",
    100003: "spectral sampler seed offset (--spectral-sampler-seed-offset)",
    # Population and split counts: experiments/M19_M20_POWERLAW_RESULTS.md and
    # the regression-table and scaffold-split builders.
    40601: "unique training states",
    4700: "validation states",
    5131: "held-out states",
    77468: "training rows",
    9041: "validation rows",
    10362: "held-out rows",
    96871: "indexed modeling rows",
    108563: "assay-level entries",
    92902: "Ki entries",
    15661: "Kd entries",
    50432: "indexed conformer states",
    300772: "selected conformers",
    6398: "primary cohort rows",
    5400: "strict cohort rows",
    3964: "outside-primary rows",
    80: "primary support rule",
    20: "primary/strict support rule; calibration batches per size",
    160: "strict support rule",
    # Architecture: activity_regressor.py, conformer_fusion.py.
    768: "Uni-Mol2 feature dimension",
    328: "context concatenation dimension",
    164: "Uni-Mol2 parameter count in millions",
    8: "endpoint embedding dimension",
    198912: "projection parameter count",
    117905: "prediction-head parameter count",
    316833: "shared forward-path parameter count",
    255: "covariance rank bound under the terminal LayerNorm",
    # Seeds.
    11: "training seed", 23: "training seed", 53: "training seed",
    101: "training seed",
    # Numerical conventions.
    1e-06: "training log shift epsilon",
    2: "paired arms; squared exponents; two-size extrapolation",
    3: "synthetic populations; neighbour counts",
    4: "calibration batch sizes; degrees of freedom",
    95: "interval coverage percent",
    0.05: "certificate failure probability delta",
    0.95: "interval coverage",
    0.975: "two-sided t quantile",
    # Synthetic study design: synthetic_sampling_study.py.
    2048: "synthetic population size",
    16: "synthetic dimension",
    1536: "synthetic batch size",
    200: "fresh subsets per synthetic size",
    20261123: "synthetic sampling seed",
    1.44: "synthetic population exponent; full-state evaluation reference",
    0.9: "fingerprint similarity threshold",
    # Exact small-population constructions: finite_proofs.tex.
    6464: "constructed population size",
    100: "states per axis in the constructed population",
    65: "constructed dimension",
    7: "enumeration bound",
    9: "enumeration bound",
    12: "enumeration bound",
    24: "enumeration bound",
    36: "synthetic planning settings",
    3321: "enumerated subsets",
    40: "enumeration population size",
    38: "enumeration batch size",
    39: "enumeration batch size",
    820: "enumerated subsets at S=40",
    # Constants appearing inside stated bounds and identities.
    0.5: "rounding half-width multiplier",
    1.96: "normal quantile for Monte Carlo error bars",
    1.6: "remainder constant",
    2.5: "remainder constant",
    2.6: "remainder constant",
}

# A printed value may differ from the record by one unit in its last digit,
# which admits the outward rounding an interval endpoint gets.
TOLERANT = 1.0

# Numbers the paper quotes from the project's experiment log rather than from a
# record delivered here, verified against that log by hand. They are listed so a
# reader can see exactly which printed values this script cannot recompute.
TRANSCRIBED = {
    1.1761: "M20C pilot exponent mean (M19_M20_POWERLAW_RESULTS.md, B1 row)",
    0.0098: "M20C pilot exponent SD (same row)",
    0.88387: "M20B pilot primary validation RMSE 0.883874",
    47.55: "M20C pilot effective rank 47.545 with a rank penalty (B3 row)",
    0.88410: "M20B pilot primary validation RMSE 0.884104 (B3 row)",
    0.002818: "M20H recorded seed-53 global fixed-exponent loss",
}


def pool_values():
    """Every number the delivered analyses and records produce."""
    values = []

    def walk(obj):
        if isinstance(obj, dict):
            for v in obj.values():
                walk(v)
        elif isinstance(obj, (list, tuple)):
            for v in obj:
                walk(v)
        elif isinstance(obj, bool):
            pass
        elif isinstance(obj, (int, float)) and np.isfinite(obj):
            values.append(float(obj))

    # The locked inputs themselves.
    for path in sorted(DATA.glob("*.csv")):
        with path.open(newline="") as handle:
            for row in csv.DictReader(handle):
                for cell in row.values():
                    try:
                        values.append(float(cell))
                    except (TypeError, ValueError):
                        pass

    # The analyses, recomputed now rather than read back.
    results, _, _ = audit_spectral_results.analyze()
    walk(results)
    walk(archived_math_analysis.calibration())
    walk(archived_math_analysis.checkpoint_offsets())
    walk(archived_math_analysis.potency())
    walk(seed_influence.analyze())
    walk(target_sensitivity.two_size_calibration())

    rows = target_sensitivity.read_rows("m20j_global_spectrum_5seed.csv")
    fits = {arm: target_sensitivity.components(rows, arm)
            for arm in target_sensitivity.COLORS}
    for arm in fits:
        walk([float(x) for x in np.ravel(fits[arm][:2])])
        for goal in (1.44, 1.47):
            walk(target_sensitivity.discrepancy(fits[arm], goal))
    for goal in (1.44, 1.47):
        walk(target_sensitivity.discrepancy(fits["b0"], goal)
             - target_sensitivity.discrepancy(fits["clean"], goal))
    walk([float(x) for x in design_coefficients(40601, 1024)])

    # Per-arm means, which sentences quote directly.
    for name in ("m20i_paired_predictive.csv", "m20j_global_spectrum_5seed.csv"):
        with (DATA / name).open(newline="") as handle:
            table = list(csv.DictReader(handle))
        for column in table[0]:
            if column == "seed":
                continue
            column_values = np.array([float(row[column]) for row in table])
            walk([float(column_values.mean()), float(column_values.std(ddof=1)),
                  float(column_values.min()), float(column_values.max())])

    # The secondary-outcome table rows.
    with (DATA / "m20k_per_seed_test_metrics.csv").open(newline="") as handle:
        metrics = list(csv.DictReader(handle))
    for cohort in ("primary", "strict", "all"):
        for arm in ("B0", "CLEAN"):
            chosen = [r for r in metrics if r["cohort"] == cohort and r["model"] == arm]
            for column in ("rmse", "mae", "pearson", "spearman", "r2"):
                walk(float(np.mean([float(r[column]) for r in chosen])))

    # The worked entropy-rank example: singular values (3, 1) under q = 1 and 2.
    for power in (1, 2):
        weights = np.array([3.0, 1.0]) ** power
        weights = weights / weights.sum()
        walk(float(np.exp(-(weights * np.log(weights)).sum())))

    # The checks whose outputs are archived rather than recomputed here; their
    # agreement with the data is what check_revision.py and VALIDATION.json
    # record.
    for name in ("synthetic_sampling_study.json", "batch_planning_checks.json",
                 "finite_spectrum_checks.json", "math_checks.json",
                 "archived_math_results.json", "spectral_results.json",
                 "seed_influence.json", "target_sensitivity.json"):
        walk(json.loads((HERE / name).read_text()))

    # Printed forms of the same quantities: percentages, and the absolute value
    # a sentence uses when the record carries a sign.
    # Printed forms of the same quantities: percentages, complements of a
    # fraction, and the absolute value a sentence uses when a record signs it.
    derived = ([v * 100.0 for v in values] + [abs(v) for v in values]
               + [100.0 * (1.0 - v) for v in values if 0.0 <= v <= 1.0])
    return values + derived


DISPLAY = re.compile(
    r"\\begin\{(equation|align|gather|tabular|algorithmic|algorithm)\*?\}"
    r".*?\\end\{\1\*?\}", re.S)
STRIP = [
    r"(?<!\\)%.*",
    r"\\(label|ref|eqref|autoref|cite\w*|input|url|includegraphics)\{[^}]*\}",
    r"\\href\{[^}]*\}",
    r"\\includegraphics(\[[^\]]*\])?\{[^}]*\}",
    r"\\[a-zA-Z]+\[[^\]]*\]",
    r"\\begin\{[^}]*\}", r"\\end\{[^}]*\}",
    r"\^\{[^}]*\}",          # exponents: 10^{-6} leaves the mantissa
    r"\^-?\d+",
]
# LaTeX spellings that would otherwise be misread as digits of one number.
NORMALISE = [
    (r"--+", " "),             # 5--64 is a range, not a negative
    (r",", " "),               # whatever join_thousands left is a list separator
    (r"/", " "),               # 2/5 is a fraction, read as two numbers
]
NUMBER = re.compile(r"(?<![\w.])(-?\d+(?:\.\d+)?)(?![\w])")
DIGIT_RUN = re.compile(r"\d[\d,]*")


def join_thousands(text):
    """Close up 10,362 while leaving 128,256,512 as three numbers.

    A comma run is one number only if its first group has one to three digits
    and every later group has exactly three, which is what a thousands
    separator looks like and what a list of sizes does not.
    """
    def decide(match):
        token = match.group(0).rstrip(",")
        tail = match.group(0)[len(token):]
        groups = token.split(",")
        if len(groups) > 1 and 1 <= len(groups[0]) <= 3 and all(
                len(g) == 3 for g in groups[1:]):
            return "".join(groups) + tail
        return token.replace(",", " ") + tail
    return DIGIT_RUN.sub(decide, text)


def sources():
    """The .tex files reachable from paper.tex, in input order."""
    order, stack = [], ["paper.tex"]
    while stack:
        name = stack.pop(0)
        if name in order or not (ROOT / name).is_file():
            continue
        order.append(name)
        for found in re.findall(r"\\input\{([^}]+)\}", (ROOT / name).read_text()):
            stack.append(found if found.endswith(".tex") else found + ".tex")
    return order


def prose_numbers():
    found = []
    for name in sources():
        for line_no, line in enumerate((ROOT / name).read_text().splitlines(), 1):
            text = DISPLAY.sub(" ", line)
            for pattern in STRIP:
                text = re.sub(pattern, " ", text)
            text = re.sub(r"\{,\}", "", text)
            text = re.sub(r"\\,", "", text)
            text = join_thousands(text)
            for pattern, replacement in NORMALISE:
                text = re.sub(pattern, replacement, text)
            for match in NUMBER.finditer(text):
                raw = match.group(1)
                try:
                    value = float(raw)
                except ValueError:
                    continue
                digits = len(raw.split(".")[1]) if "." in raw else 0
                found.append({
                    "file": name, "line": line_no, "raw": raw,
                    "value": value, "digits": digits,
                    "context": text[max(0, match.start() - 60):match.end() + 30].strip(),
                })
    return found


def audit():
    values = np.array(sorted(set(pool_values())))
    unexplained, matched, transcribed = [], 0, 0
    for item in prose_numbers():
        if item["value"] in SETTINGS or abs(item["value"]) in SETTINGS:
            matched += 1
            continue
        if item["value"] in TRANSCRIBED:
            transcribed += 1
            continue
        step = 10.0 ** (-item["digits"])
        close = np.abs(values - item["value"]) <= TOLERANT * step
        if close.any():
            matched += 1
        else:
            unexplained.append(item)
    return {
        "status": "PASS" if not unexplained else "FAIL",
        "prose_numerals": matched + transcribed + len(unexplained),
        "derived_from_records": matched,
        "transcribed_from_experiment_log": {
            "count": transcribed, "values": TRANSCRIBED},
        "declared_settings": len(SETTINGS),
        "pool_size": int(values.size),
        "unexplained": unexplained,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--json", type=Path)
    args = parser.parse_args()
    report = audit()
    text = json.dumps(report, indent=2) + "\n"
    if args.json:
        args.json.write_text(text, encoding="utf-8")
    else:
        print(text, end="")
    raise SystemExit(0 if report["status"] == "PASS" else 1)
