"""Assemble the arXiv upload from the delivered package.

arXiv compiles what you upload and does not run BibTeX, so the upload is the
TeX inputs, the figures the sources actually include, and `paper.bbl`. The list
comes from `build_package_manifest.py`, not from a second list kept here, so a
new source file cannot be left out of the upload by being added in only one
place.

    python3 -I reproduce/build_arxiv_submission.py
    python3 -I reproduce/build_arxiv_submission.py --with-ancillary

`--with-ancillary` adds the records and analysis scripts under `anc/`, which
arXiv serves from the abstract page without compiling. That makes the entry
checkable on its own rather than by following a link; the default leaves them
out because the paper's availability statement names the repository.

The tarball is written to `work/`, which the package does not deliver.
"""
import argparse
import json
import sys
import tarfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from build_package_manifest import ROOT, delivered, figures  # noqa: E402

# Suffixes a LaTeX run reads. `.bib` is not read by the arXiv build, which uses
# the `.bbl`, but it ships so a reader can rerun BibTeX.
TEX_SUFFIXES = {".tex", ".sty", ".bst", ".bbl", ".bib"}


def upload_set():
    included = set(figures())
    for name in delivered():
        if Path(name).suffix in TEX_SUFFIXES and "/" not in name:
            included.add(name)
    # paper.pdf is the compiled article, not an input. Uploading it beside the
    # sources is how a listing ends up serving a PDF the sources no longer
    # produce, so it is deliberately left out.
    return sorted(included)


def ancillary_set():
    return sorted(name for name in delivered()
                  if name.startswith("reproduce/")
                  or name in {"README.md", "LICENSE", "NOTICE.md",
                              "DATA_SHA256.json", "VALIDATION.json",
                              "REVIEW_SCOPE.txt"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--with-ancillary", action="store_true")
    args = parser.parse_args()

    work = ROOT / "work"
    work.mkdir(exist_ok=True)
    target = work / "arxiv.tar.gz"
    main = upload_set()
    extra = ancillary_set() if args.with_ancillary else []

    with tarfile.open(target, "w:gz") as archive:
        for name in main:
            archive.add(ROOT / name, arcname=name)
        for name in extra:
            archive.add(ROOT / name, arcname=f"anc/{name}")

    print(json.dumps({
        "status": "WRITTEN",
        "tarball": str(target.relative_to(ROOT)),
        "bytes": target.stat().st_size,
        "sources": len(main),
        "ancillary": len(extra),
        "excluded": ["paper.pdf (arXiv builds its own)"],
    }, indent=2))
