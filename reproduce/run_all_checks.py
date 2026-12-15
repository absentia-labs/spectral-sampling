"""Run every check in this directory and write VALIDATION.json.

One command, so the recorded result cannot drift from what the scripts do.

    python3 -I reproduce/run_all_checks.py
"""
import json
import platform
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

# In order: identities and exact enumerations first, then the analyses that
# re-derive reported numbers, then the whole-package checks.
CHECKS = [
    ("check_math.py", []),
    ("verify_finite_spectrum.py", []),
    ("verify_batch_planning.py", []),
    ("audit_spectral_results.py", []),
    ("archived_math_analysis.py", []),
    ("seed_influence.py", []),
    ("synthetic_sampling_study.py", []),
    ("check_revision.py", []),
    # Offline, against ICML2027_STYLE_DIGESTS.json. --download re-fetches the
    # kit, and is for before an ICML submission, not for the routine suite.
    ("check_styles.py", []),
    ("audit_prose_numbers.py", []),
    ("build_package_manifest.py", ["--check"]),
    ("clean_rebuild_check.py", []),
]


def versions():
    found = {}
    for name in ("numpy", "scipy", "matplotlib"):
        try:
            found[name] = __import__(name).__version__
        except ImportError:
            found[name] = "absent"
    return found


if __name__ == "__main__":
    # The manifest is derived from the tree, so refresh it before the check
    # that compares the delivered copy with the tree.
    subprocess.run([sys.executable, str(HERE / "build_package_manifest.py")],
                   cwd=ROOT, capture_output=True, text=True, check=True)
    results = []
    for script, arguments in CHECKS:
        # Not -I: these scripts import their siblings, and isolated mode keeps
        # the script's own directory off sys.path.
        finished = subprocess.run([sys.executable, str(HERE / script), *arguments],
                                  cwd=ROOT, capture_output=True, text=True)
        entry = {"script": script, "exit_code": finished.returncode}
        if arguments:
            entry["arguments"] = arguments
        if finished.returncode != 0:
            entry["stderr_tail"] = finished.stderr[-800:]
        results.append(entry)
        print(f"{script:<30} exit {finished.returncode}")

    record = {
        "what": "Every check in reproduce/, run in order by run_all_checks.py.",
        "checks": results,
        "all_checks_passed": all(r["exit_code"] == 0 for r in results),
        "python": platform.python_version(),
        "library_versions": versions(),
        "scope": "Aggregate reanalysis, exact small-population enumeration and "
                 "synthetic sampling; no neural retraining. See REVIEW_SCOPE.txt.",
    }
    (ROOT / "VALIDATION.json").write_text(json.dumps(record, indent=2) + "\n",
                                          encoding="utf-8")
    print(json.dumps({"all_checks_passed": record["all_checks_passed"]}, indent=2))
    sys.exit(0 if record["all_checks_passed"] else 1)
