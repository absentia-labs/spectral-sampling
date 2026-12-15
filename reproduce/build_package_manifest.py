"""Define what this package delivers, and pin it.

This file is the single definition of the delivered set. ``MANIFEST_SHA256.json``
(a digest per delivered file) and ``BUILD_VERIFICATION.json`` (what the delivered
PDF is) are both derived from it, so a source file cannot be delivered by one
list and missed by another, and ``build_arxiv_submission.py`` filters this same
set rather than keeping a second copy of it.

    python3 -I reproduce/build_package_manifest.py          # rewrite both files
    python3 -I reproduce/build_package_manifest.py --check  # fail if stale
"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# Written for the authors, not for a reader of the paper: dated internal
# assessments and superseded titles. Kept in the repository, left out of the
# delivered set and out of the arXiv upload.
AUTHOR_ONLY = {
    "FINAL_REVISION_NOTES.md",
    "REVISION_NOTES.md",
    "LITERATURE_REVIEW.md",
    "SOURCE_MANIFEST_SHA256.json",
}

# Derived from the delivered set itself, so they cannot carry their own digests.
SELF = {"MANIFEST_SHA256.json", "BUILD_VERIFICATION.json"}

SKIP_DIRS = {".git", "work", "__pycache__"}
SKIP_SUFFIXES = {".aux", ".log", ".blg", ".out", ".fls", ".fdb_latexmk", ".synctex.gz"}


def sources():
    """The .tex files a build of paper.tex actually reads, in input order."""
    order, stack = [], ["paper.tex"]
    while stack:
        name = stack.pop(0)
        if name in order or not (ROOT / name).is_file():
            continue
        order.append(name)
        for found in re.findall(r"\\input\{([^}]+)\}", (ROOT / name).read_text()):
            stack.append(found if found.endswith(".tex") else found + ".tex")
    return order


def figures():
    """The figures those sources include. A rendering nothing includes is not
    part of the paper and is not delivered."""
    text = "\n".join((ROOT / name).read_text() for name in sources())
    return sorted({m for m in re.findall(
        r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", text)})


def delivered():
    wanted = set(sources()) | set(figures()) | SELF | {
        "paper.bbl", "paper.pdf", "related.bib", "README.md", "LICENSE",
        "NOTICE.md", "Makefile", "requirements.txt", "DATA_SHA256.json",
        "VALIDATION.json", "REVIEW_SCOPE.txt", ".gitignore",
        "ARXIV_SUBMISSION.md", "ICML2027_STYLE_DIGESTS.json",
    }
    for path in ROOT.rglob("*"):
        if not path.is_file():
            continue
        relative = path.relative_to(ROOT)
        if set(relative.parts) & SKIP_DIRS or path.suffix in SKIP_SUFFIXES:
            continue
        name = relative.as_posix()
        if name in AUTHOR_ONLY:
            continue
        if path.suffix in {".sty", ".bst"} and len(relative.parts) == 1:
            wanted.add(name)
        if relative.parts[0] == "reproduce":
            wanted.add(name)
    missing = sorted(n for n in wanted if not (ROOT / n).is_file())
    if missing:
        raise SystemExit(f"declared but absent: {missing}")
    return sorted(wanted)


def digest(path):
    return hashlib.sha256((ROOT / path).read_bytes()).hexdigest()


# Where each part of the document begins, found by the text that opens it.
# README.md states these page numbers, so recording them here is what keeps the
# sentence from outliving the document: --check fails once a rebuild moves one.
# Each pattern matches the heading that opens the part, anchored to its own line
# so a citation of the same words in running text cannot stand in for it.
PARTS = {
    "statements_begin": r"^Impact Statement$",
    "references_begin": r"^References$",
    "appendices_begin": r"^A\. Derivations for Finite-State Spectral",
}


def pdf_structure():
    """What the delivered PDF is: pages, and where its parts begin."""
    pdf = ROOT / "paper.pdf"
    if not pdf.is_file():
        return {"present": False}
    info = {"present": True, "sha256": digest("paper.pdf"),
            "bytes": pdf.stat().st_size}
    try:
        out = subprocess.run(["pdfinfo", str(pdf)], capture_output=True,
                             text=True, timeout=60)
        for line in out.stdout.splitlines():
            key, _, value = line.partition(":")
            if key.strip() in {"Pages", "Title", "Subject"}:
                info[key.strip().lower()] = value.strip()
    except (OSError, subprocess.SubprocessError):
        info["pages"] = "pdfinfo unavailable"
    found = {}
    for page in range(1, int(info.get("pages", 0) or 0) + 1):
        try:
            text = subprocess.run(
                ["pdftotext", "-f", str(page), "-l", str(page), str(pdf), "-"],
                capture_output=True, text=True, timeout=60).stdout
        except (OSError, subprocess.SubprocessError):
            return info
        for part, pattern in PARTS.items():
            if part not in found and re.search(pattern, text, re.MULTILINE):
                found[part] = page
    info.update({part: found.get(part) for part in PARTS})
    return info


def build_report():
    return {
        "what": "Digests of every delivered file, and what the delivered PDF is.",
        "generator": "reproduce/build_package_manifest.py",
        "author_only_not_delivered": sorted(AUTHOR_ONLY),
        "delivered_files": len(delivered()),
        "pdf": pdf_structure(),
    }


def manifest():
    return {
        "what": "SHA-256 of each delivered file. The two derived files are listed "
                "without a digest because they are written from this set.",
        "generator": "reproduce/build_package_manifest.py",
        "author_only_not_delivered": sorted(AUTHOR_ONLY),
        "files": {name: (None if name in SELF else digest(name))
                  for name in delivered()},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true",
                        help="compare with the delivered copies instead of rewriting")
    args = parser.parse_args()
    pairs = [("MANIFEST_SHA256.json", manifest()),
             ("BUILD_VERIFICATION.json", build_report())]
    if args.check:
        stale = []
        for name, value in pairs:
            current = json.loads((ROOT / name).read_text()) if (ROOT / name).is_file() else None
            if current != value:
                stale.append(name)
        print(json.dumps({"status": "PASS" if not stale else "STALE",
                          "stale": stale,
                          "delivered_files": len(delivered())}, indent=2))
        sys.exit(0 if not stale else 1)
    for name, value in pairs:
        (ROOT / name).write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"status": "WRITTEN", "delivered_files": len(delivered())},
                     indent=2))
