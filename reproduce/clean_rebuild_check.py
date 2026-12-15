"""Build the delivered sources in an empty directory and compare the result.

A paper that builds in the author's working tree can still fail for a reader,
because the working tree holds files the delivered set does not. This copies
only the delivered TeX inputs and figures somewhere empty, builds there, and
checks the result against the delivered PDF -- page count and bytes both.

    python3 reproduce/clean_rebuild_check.py
    python3 reproduce/clean_rebuild_check.py --install

The build is pinned to the preprint date through ``SOURCE_DATE_EPOCH``, so the
same sources give the same PDF and the digest comparison means something.

``--install`` copies the freshly built PDF back over ``paper.pdf``. It reads the
delivered PDF's page count and digest *before* overwriting, and reports which of
the two it compared against, so an install can never compare a file with itself.
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_package_manifest import ROOT, delivered  # noqa: E402

BUILD_INPUTS = {".tex", ".sty", ".bst", ".bbl", ".bib", ".pdf", ".png", ".jpg"}
ENGINES = [
    ["tectonic", "-X", "compile", "--keep-intermediates", "--keep-logs", "paper.tex"],
    ["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", "paper.tex"],
]


def source_date_epoch():
    """UTC midnight of the preprint date, for a reproducible build.

    Without this the engine stamps the PDF trailer's /ID from the wall clock, so
    the same sources give a different digest every run and the manifest's pin on
    paper.pdf records only which build shipped. Taking the value from
    ``\\preprintdate`` keeps one date in the package rather than two.
    """
    text = (ROOT / "paper.tex").read_text()
    found = re.search(r"\\newcommand\{\\preprintdate\}\{([^}]+)\}", text)
    if not found:
        return None
    try:
        when = datetime.datetime.strptime(found.group(1).strip(), "%d %B %Y")
    except ValueError:
        return None
    return str(int(when.replace(tzinfo=datetime.timezone.utc).timestamp()))


def pages(pdf):
    try:
        out = subprocess.run(["pdfinfo", str(pdf)], capture_output=True,
                             text=True, timeout=60)
    except (OSError, subprocess.SubprocessError):
        return None
    for line in out.stdout.splitlines():
        if line.startswith("Pages:"):
            return int(line.split(":")[1])
    return None


def run(install=False):
    inputs = [name for name in delivered()
              if Path(name).suffix in BUILD_INPUTS and name != "paper.pdf"]
    shipped = ROOT / "paper.pdf"
    before = pages(shipped) if shipped.is_file() else None
    before_digest = (hashlib.sha256(shipped.read_bytes()).hexdigest()
                     if shipped.is_file() else None)
    environment = dict(os.environ)
    epoch = source_date_epoch()
    if epoch:
        environment["SOURCE_DATE_EPOCH"] = epoch
    with tempfile.TemporaryDirectory(prefix="spectral-rebuild-") as tmp:
        work = Path(tmp)
        for name in inputs:
            target = work / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / name, target)
        for command in ENGINES:
            if shutil.which(command[0]) is None:
                continue
            finished = subprocess.run(command, cwd=work, capture_output=True,
                                      text=True, timeout=1800, env=environment)
            log = (work / "paper.log").read_text(errors="replace") \
                if (work / "paper.log").is_file() else ""
            built = work / "paper.pdf"
            if finished.returncode != 0 or not built.is_file():
                return {"status": "FAIL", "engine": command[0],
                        "returncode": finished.returncode,
                        "stderr_tail": finished.stderr[-2000:]}
            report = {
                "status": "PASS",
                "engine": command[0],
                "inputs_copied": len(inputs),
                "rebuilt_pages": pages(built),
                "delivered_pages": before,
                "compared_against": "the delivered paper.pdf as it stood before "
                                    "this run",
                "pages_match": before is None or pages(built) == before,
                "source_date_epoch": epoch,
                "rebuilt_sha256": hashlib.sha256(built.read_bytes()).hexdigest(),
                "delivered_sha256": before_digest,
                "undefined_references": len(re.findall(
                    r"Reference `[^']*' on page \d+ undefined", log)),
                "undefined_citations": len(re.findall(
                    r"Citation `[^']*' on page \d+ undefined", log)),
            }
            report["bytes_match"] = (before_digest is None
                                     or report["rebuilt_sha256"] == before_digest)
            # Without --install a change means the delivered PDF no longer matches
            # its sources. With --install the sources are the authority and the
            # new build is the point, so it is reported, not treated as a failure.
            if not install and not (report["pages_match"] and report["bytes_match"]):
                report["status"] = "FAIL"
            if install:
                shutil.copy2(built, ROOT / "paper.pdf")
                if (work / "paper.bbl").is_file():
                    shutil.copy2(work / "paper.bbl", ROOT / "paper.bbl")
                report["installed"] = True
            return report
    return {"status": "FAIL", "reason": "no TeX engine found (tectonic, latexmk)"}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--install", action="store_true",
                        help="copy the freshly built PDF over paper.pdf")
    args = parser.parse_args()
    result = run(install=args.install)
    print(json.dumps(result, indent=2))
    sys.exit(0 if result["status"] == "PASS" else 1)
