# What the license covers, and what it does not

`LICENSE` places this work under **CC BY 4.0**. That grant reaches only what the
authors wrote and may license: the paper (`paper.tex` and the section files it
inputs, `figures/`, `paper.pdf`), the scripts in `reproduce/`, this README and
notice, and the result records in `reproduce/data/`, which are aggregate
statistics computed from the authors' own training runs.

The items below are distributed here but belong to others, and the CC BY 4.0
grant does not extend to them. CC's own guidance asks a licensor to mark such
material; this file is that marking.

## LaTeX styles and bibliography style

| File | Holder and terms |
|---|---|
| `icml2027.sty` | ICML 2027 author kit. Distributed with the kit for preparing ICML submissions. |
| `icml2027.bst` | © 2010 Hal Daumé III; © 1993–2007 Patrick W. Daly. |
| `algorithm.sty`, `algorithmic.sty` | © 1994 Peter Williams. |
| `fancyhdr.sty` | © 1994–2025 Pieter van Oostrum, under the LaTeX Project Public License, version 1.3 or later. |

Each file carries its own notice in its header; those headers are the authority,
not this table. All five are **byte-identical to the official ICML 2027 author
kit**: `ICML2027_STYLE_DIGESTS.json` records the kit's digest for each, and
`reproduce/check_styles.py` re-checks them offline, or re-downloads the kit with
`--download`. The future-looking version date in `icml2027.sty` is simply how
ICML dates that file; it is the official one.

The paper is a preprint and does not appear in those proceedings; the style is
kept because the document was written against it. The kit may still be revised
before any deadline, so re-run `check_styles.py --download` before submitting to
ICML itself.

## Upstream data and models

No third-party measurements are redistributed here. `reproduce/data/` holds
per-seed and per-cohort summary statistics produced by the authors' runs, not
molecular structures, activity labels or predictions.

The study itself rests on material that keeps its own terms and should be
obtained from its source:

- **ChEMBL** activity measurements, release 37 (EMBL-EBI), under CC BY-SA 3.0.
- **ChEMBL3D** conformers, the KiltHub deposit `10.1184/R1/31428449` (Carnegie
  Mellon University), under the MIT License, curated from ChEMBL v34.
- **Uni-Mol2**, the released 164M-parameter model, under its own license.

Trained checkpoints, the indexed regression table, the conformer caches, the
split identifiers and the row-level test predictions are not redistributed. The
paper's reproducibility statement says what that leaves reproducible.
