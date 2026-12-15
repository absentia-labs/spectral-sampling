# Unbiased Covariance, Biased Spectrum: Sampling in Spectral Regularization

Source, evidence records and verification scripts for the preprint. Read
`paper.pdf`; everything else here exists so its numbers can be rechecked.

A spectral regularizer sees a minibatch, but what it is meant to shape is the
covariance of a whole molecular library. Those are not the same object, and the
gap between them is not noise that averages away: activity measurements repeat
unevenly across molecules, so states enter a batch with unequal probability, and
an unbiased covariance estimate can still produce a biased log-rank slope. The
paper treats the regularizer as a finite-population estimator and asks what that
costs.

- **The bias is real, and it is not a variance problem.** Specializing
  finite-population covariance analysis gives the exact sampling variance of the
  batch covariance and sufficient bounds for the slope and loss built on it. Two
  populations are constructed with *identical* covariance and opposite slope
  biases, so no amount of averaging distinguishes them: what differs is the
  inclusion pattern, not the target.
- **The leading bias term is identifiable and removable.** A local curvature
  expansion names the term that two-size extrapolation cancels. At one molecular
  checkpoint the retrospective diagnostic cuts absolute slope discrepancy from
  0.0300 to 0.0060.
- **Geometric control transfers; predictive benefit is not claimed.** Five paired
  runs with a uniform unique-state stream alongside the activity-row stream
  reduce the full-state exponent's standard deviation from 0.0668 to 0.0095.
  Primary scaffold-held-out RMSE moves from 0.9003 to 0.8953, nominal paired 95%
  interval \[-0.0116, 0.0016], and all-row RMSE rises by 0.0018. The paper
  reports this as control over the measured geometry on one split, not as a
  predictive result and not as a training guarantee from fixed-checkpoint theory.

## Layout

| Path | What it holds |
|---|---|
| `paper.tex` | the manuscript's entry point; the `\input` files beside it are its sections and appendices |
| `figures/` | the five figures, all built by scripts in `reproduce/` |
| `reproduce/data/` | the six M20 CSVs the main results come from, preserved byte for byte |
| `reproduce/*.json` | the delivered analyses: each verification script's own output |
| `reproduce/` | the verification suite, the figure and table generators, and the packaging scripts |
| `related.bib`, `*.sty`, `*.bst` | bibliography and the supplied ICML 2027 style |
| `LICENSE`, `NOTICE.md` | CC BY 4.0, and the material it does not cover |
| `REVIEW_SCOPE.txt` | what the checks cover, what they do not, and the open author tasks |
| `ARXIV_SUBMISSION.md` | every arXiv form field, the category and licence decisions, and the pre-flight checks |
| `ICML2027_STYLE_DIGESTS.json` | the official ICML 2027 kit's digest for each bundled style file |

`paper.pdf` is 25 pages: the main text ends on page 8, the statements and the
references both begin on page 8, and the appendices begin on page 12.
`BUILD_VERIFICATION.json` records those page numbers alongside the PDF's digest,
found by reading the headings back out of the built document, so this sentence
cannot outlive the document it describes: `build_package_manifest.py --check`
fails once a rebuild moves one of them.

`MANIFEST_SHA256.json` pins a digest for every delivered file.
`build_package_manifest.py` derives both records from this tree and is the single
definition of what the package delivers.

Author-facing material is retained in the repository and **not delivered**:
`REVISION_NOTES.md`, `FINAL_REVISION_NOTES.md`, `LITERATURE_REVIEW.md` and
`SOURCE_MANIFEST_SHA256.json`. They carry superseded titles and dated internal
assessments. The manifest names each one.

## Build

```bash
tectonic -X compile --keep-logs --keep-intermediates paper.tex
```

`make` runs `latexmk -pdf -interaction=nonstopmode -halt-on-error paper.tex`
instead, and Overleaf builds it with `paper.tex` selected. T1 font encoding is
set explicitly so XeTeX and pdfLaTeX both give the intended Times text.

Every delivered byte here was produced and checked with Tectonic (XeTeX). The
pdfLaTeX path is not verified: no pdfLaTeX was available where this package was
assembled. The sources carry nothing engine-specific, but line breaking is a
font-metric computation, so a pdfLaTeX build may paginate differently. That
matters for arXiv, which runs pdfLaTeX — see below.

Build in a directory holding the delivered files and nothing else, and use
`reproduce/clean_rebuild_check.py` to confirm that it still works that way: it
copies the delivered inputs somewhere empty, builds there, and compares both the
page count and the bytes with the shipped PDF. Its `--install` is how the shipped
PDF is made, and it reads the old page count and digest before overwriting so an
install never compares a file with itself.

The delivered `paper.pdf` rebuilds byte for byte, which is why the digest the
manifest pins on it means anything. Two things make that true. The preprint
footer carries a fixed date, `\preprintdate` in `paper.tex`, rather than
`\today`; bump it when posting a new version. And the build runs with
`SOURCE_DATE_EPOCH` set to UTC midnight of that same date, which the check
derives from `\preprintdate` so the package holds one date and not two.
Without it the engine stamps the PDF trailer's `/ID` from the wall clock and
every run gives a different digest. To reproduce the delivered bytes by hand:

```bash
SOURCE_DATE_EPOCH=$(date -u -d '15 December 2026' +%s) \
  tectonic -X compile --keep-logs --keep-intermediates paper.tex
```

The bundled ICML 2027 style files are byte-identical to the official author
kit. `ICML2027_STYLE_DIGESTS.json` records the kit's digest for each of the five,
and `reproduce/check_styles.py` re-checks them — offline against that record, or
against a fresh download with `--download`. Note that the archive's own digest is
not the evidence and has already moved once without any style file changing: the
kit was repacked on 2026-12-09, gaining a `.DS_Store`. The five file digests are
what the check compares.

The paper is a preprint and does not appear in those proceedings; the style is
kept because the document was written against it. The kit may be revised before
any deadline, so re-run `check_styles.py --download` before submitting to ICML
itself.

## arXiv

```bash
python3 -I reproduce/build_arxiv_submission.py                   # work/arxiv.tar.gz
python3 -I reproduce/build_arxiv_submission.py --with-ancillary  # records too, under anc/
```

The tarball is the delivered set filtered to what a LaTeX run reads, taken from
`MANIFEST_SHA256.json` rather than from a second list, so a new source file
cannot be left out by being added in only one place. It holds 30 sources.
`paper.pdf` is deliberately not among them: arXiv builds its own, and uploading
one beside the sources is how a listing ends up serving a PDF the sources no
longer produce.

**Select the `pdflatex` processor when submitting.** The figures are PDF, so the
DVI path (`latex`, `tex`) cannot include them. arXiv retired AutoTeX in April
2025: Submission 1.5 compiles with exactly the processor chosen in the
submission UI and no longer infers it from the source, and arXiv's current
guidance is not to set `\pdfoutput` at all. Earlier revisions of this package
set it; that advice now appears only on arXiv's Legacy Submission System page.

Extracted into an empty directory and compiled with the same
`SOURCE_DATE_EPOCH`, the tarball gives back the delivered `paper.pdf` byte for
byte under Tectonic. It has not been built with pdfLaTeX, which is what arXiv
will run, so check the page count on arXiv's own Preview step before announcing:
a different pagination there is an engine difference, not a changed document.
`ARXIV_SUBMISSION.md` lists every form field and the rest of the pre-flight
checks.

`LICENSE` is not in the upload, because the tarball holds compile inputs only;
set the licence on arXiv's own submission form to CC BY 4.0 so the posting
matches this repository.

## Verify

Analysis needs Python 3.10+ with the packages in `requirements.txt`. Each script
prints a JSON verdict and exits nonzero on any failure.

```bash
python3 reproduce/run_all_checks.py    # all of the below, in order, into VALIDATION.json
```

```bash
python3 reproduce/check_math.py                 # the loss decomposition and its reconstruction
python3 reproduce/verify_finite_spectrum.py     # inclusion weights and the exact sampling variance
python3 reproduce/verify_batch_planning.py      # the batch-size and coverage arithmetic
python3 reproduce/audit_spectral_results.py     # table entries against reproduce/data/
python3 reproduce/archived_math_analysis.py     # the two-size extrapolation and calibration
python3 reproduce/seed_influence.py             # per-seed statistics and the appendix rows
python3 reproduce/synthetic_sampling_study.py   # identical covariance, opposite slope bias
python3 reproduce/check_revision.py             # citations resolve, cross-references close, CSVs intact
python3 reproduce/check_styles.py               # bundled styles against the official ICML 2027 kit
python3 reproduce/audit_prose_numbers.py        # every number in the prose
python3 reproduce/build_package_manifest.py --check   # the two records still describe this tree
python3 reproduce/clean_rebuild_check.py        # the delivered files rebuild the delivered PDF
```

Run them with `python3`, not `python3 -I`: several import their siblings, and
isolated mode keeps the script's own directory off `sys.path`.
`run_all_checks.py` refreshes the manifest before checking it, so a tree edited
since the last manifest write does not fail on that alone.

`audit_prose_numbers.py` is the one to run first if a number in the text looks
wrong. It re-derives all 767 numerals in the prose: 761 from the CSVs in
`reproduce/data/`, the delivered JSON analyses and 87 declared design constants,
under stated conventions for percentages, complements and absolute differences.
The other 6 are transcribed from the experiment log for pilot configurations
this package does not deliver, and the script names each one, its value and
where it came from, so a transcription cannot hide among derived numbers.

Regenerate the figures from the delivered records (Matplotlib required):

```bash
python3 reproduce/draw_method.py                       # figures/method.pdf
python3 reproduce/draw_bias_example.py                 # figures/bias_example.pdf
python3 reproduce/target_sensitivity.py                # figures/target_sensitivity.pdf
python3 reproduce/audit_spectral_results.py --figure   # figures/spectral_seed_pairs.pdf
python3 reproduce/synthetic_sampling_study.py --figure # figures/sampling_support.pdf
```

All five reproduce the delivered files byte for byte. The generators suppress
the PDF creation timestamp, so the output does not depend on when you run
them — but it does depend on the Matplotlib version,
because the tight bounding box is computed from font metrics that move between
releases. The delivered figures were built with **Matplotlib 3.10.8**; on another
version expect a figure that is visually the same and a few points different in
size, which is a version difference and not a changed figure.

`secondary_metrics.py` and `seed_influence.py --latex` print the LaTeX table
rows in `secondary_rows.tex` and `seed_influence_rows.tex`. `finite_spectrum.py`
and `plan_spectral_batch.py` are the library functions behind the two
verification scripts and also run standalone on a supplied state array; see
`--help`.

## What verification does and does not cover

These scripts recheck the finite-population identities, the exact small-population
enumeration, the controlled same-covariance construction, the delivered bytes and
the arithmetic of every sentence. They do **not** retrain anything. This package
reproduces no neural fitting, re-evaluates nothing from row-level test
predictions, reconstructs no split boundaries, and audits no pretraining
exposure. Digests document internal consistency; they are not evidence of
chronology or of the absence of prior test exposure. The reported interval on the
primary RMSE change is a nominal paired interval over five seeds on one
scaffold-held-out split, reported as such in the paper.

`REVIEW_SCOPE.txt` states this boundary in full, including the open author tasks
the checks cannot close: style certification, the absent launch script for the
M20 runs, and the calibration code that is not in the experiment repository.

## License

CC BY 4.0, in `LICENSE`. The grant covers the paper, the scripts and the result
records in `reproduce/data/`, which are aggregate statistics from the authors'
own runs. It does not cover the bundled LaTeX styles and bibliography style,
which carry their own notices. No third-party measurements are redistributed
here; the study rests on ChEMBL activities, the ChEMBL3D conformer deposit and
the released Uni-Mol2 model, each of which keeps its own terms and should be
obtained from its source. `NOTICE.md` lists each exclusion and where its terms
come from.
