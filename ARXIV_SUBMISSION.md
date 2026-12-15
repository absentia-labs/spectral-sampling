# arXiv submission sheet

Every field of the submission form, ready to paste, plus the pre-flight checks
that were run against this package. Rules quoted here were read off arXiv's own
help pages; the URL is given for each. Anything that is a judgement rather than
a rule is marked as one.

**One thing is not verified.** See [The pdfLaTeX gap](#the-pdflatex-gap).

## Upload

Upload `work/arxiv.tar.gz`, built by `reproduce/build_arxiv_submission.py`.
30 files, ~170 kB.

**Select the `pdflatex` processor.** Not `latex`, not `tex`: those run the
DVI/dvips path, which cannot include the five PDF figures. arXiv retired AutoTeX
in April 2025; Submission 1.5 compiles with exactly the processor picked in the
UI and no longer infers it from the source
([submit_tex](https://info.arxiv.org/help/submit_tex.html)). Leave the TeX Live
version at the default, 2025.

Do not upload `paper.pdf`. arXiv deletes a `foo.pdf` sitting beside `foo.tex`
before compiling, treating it as a stale artifact, and a PDF built from TeX
source is not an accepted submission format at all
([submit_tex](https://info.arxiv.org/help/submit_tex.html)). The builder already
excludes it.

## Fields

### Title

```
Unbiased Covariance, Biased Spectrum: Sampling in Spectral Regularization
```

ASCII, mixed case, no macros. arXiv forbids all-caps titles and Unicode, and
asks that opaque macros be expanded
([prep](https://info.arxiv.org/help/prep.html#title-required)). The source holds
`\texorpdfstring{\\}{ }` after the colon to break the line on the title page;
that is a LaTeX concern and must not be pasted into the form.

### Authors

```
Fariborz Taherkhani, Rohola Zandie, Farhan Khodaee (Absentia Labs)
```

Firstname Lastname order, comma-separated, every author named, no `et al.`, no
degree suffixes. Affiliations go in parentheses, limited to a city and country
at most — no street addresses
([prep](https://info.arxiv.org/help/prep.html#information-fields)). All three
authors share one affiliation, so the numbered `(1)`/`(2)` form is unnecessary.

Drop the parenthesised affiliation if you would rather leave it off; it is not
required.

### Abstract

1200 characters, under arXiv's hard ceiling: *"abstracts longer than 1920
characters will not be accepted"*
([prep](https://info.arxiv.org/help/prep.html#abstract-required)).

Paste as a single paragraph. Do not add leading whitespace to any line and do
not leave blank lines — arXiv strips carriage returns *unless* they are followed
by leading whitespace, which is reserved for deliberate layout such as a table of
contents, and wraps the abstract to 80 characters for the email announcement.
Do not include the word "Abstract".

```
Spectral regularizers act on minibatches, but their intended target may be the covariance of an entire molecular library. Repeated activity measurements create unequal state inclusion probabilities, and even an unbiased covariance estimate can yield a biased spectral slope. We specialize finite-population covariance analysis to derive an exact sampling variance and sufficient bounds for log-rank slopes and losses, and construct populations with identical covariance but opposite slope biases. A local curvature expansion identifies the term canceled by two-size extrapolation; at one molecular checkpoint, this retrospective diagnostic reduces absolute slope discrepancy from 0.0300 to 0.0060. In a potency regressor with separate activity-row and uniform-state streams, five paired runs reduce the full-state exponent's standard deviation from 0.0668 to 0.0095, while primary scaffold-held-out RMSE changes from 0.9003 to 0.8953 (nominal paired 95% interval for the change: [-0.0116, 0.0016]) and all-row RMSE increases by 0.0018. These results support geometric control on one molecular split; they do not establish a predictive benefit or a training guarantee from the fixed-checkpoint theory.
```

This is the paper's abstract with two LaTeX-isms unwrapped: `95\%` became `95%`
and the math-mode interval `$[-0.0116,0.0016]$` became plain `[-0.0116, 0.0016]`.
Checked ASCII-clean — arXiv's metadata fields accept ASCII only, and pasting
from a PDF viewer is the documented cause of the "Bad character(s) in field"
error ([prep](https://info.arxiv.org/help/prep.html#bad-characters)).

The interval is given as plain text rather than `$...$` deliberately. arXiv
renders inline `$`-delimited TeX in the abstract through MathJax, but does not
expand user-defined macros, and anything MathJax cannot render falls back to its
literal source on the abstract page
([mathjax](https://info.arxiv.org/help/mathjax.html)). Plain brackets need no
rendering and cannot fail.

One caveat on the percent sign: arXiv's current help pages say nothing about how
a bare `%` in the abstract field is handled. The only arXiv statement on it is a
1992 changelog entry for the old abstract reformatter, implying `%` once started
a comment. That is 34 years stale and should not be relied on. If the Preview
step shows the sentence truncated at "95", replace `95%` with `95 percent`.

### Comments

```
25 pages, 5 figures. Preprint. Source, evidence records and verification suite: https://github.com/absentia-labs/spectral-sampling
```

arXiv asks for page and figure counts here and calls the field optional but
recommended. It rewrites URLs to a "this http URL" link, so leave no punctuation
flush against the URL — hence the sentence ends with the URL and no period
([prep](https://info.arxiv.org/help/prep.html#information-fields)).

Do not put a copyright statement here; arXiv says to put it on the article's
front page, which is where the paper's Code and Data Availability section already
carries the CC BY 4.0 notice.

### Report number, Journal reference, DOI

Leave all three empty.

- **Report-no** takes an institution-assigned publication number only, and
  Absentia Labs assigns none.
- **Journal-ref** is for work already published, needing volume, year and pages.
  A forthcoming or submitted-to note belongs in Comments instead.
- **DOI** is for a DOI resolving to another version, such as a journal copy. Do
  not enter the arXiv-assigned DOI.

### ACM class — optional, judgement

With `cs.LG` as primary, arXiv offers an ACM-class field (`cs` archives only;
`MSC-class` is `math` archives only, so it does not apply either way). Multiple
codes are separated by a semicolon and a space:

```
I.2.6; G.3; J.3
```

Learning; Probability and Statistics; Life and Medical Sciences. These are a
reasonable fit rather than an arXiv requirement — the field is optional and
leaving it blank costs nothing. With `stat.ML` as primary it may not be offered
at all.

## Categories

**Recommended: primary `cs.LG`, cross-list `stat.ML` and `q-bio.QM`.**

Three independent reviews of the category question were run, each told to argue
from a different basis — where the readers are, arXiv's own scope wording, and
what comparable papers actually did — and each was then handed to a separate
reviewer told to refute it. None was refuted. Two landed on `cs.LG` primary and
one on `stat.ML` primary, so this is a genuine judgement call and the runner-up
is recorded below rather than buried.

The case for `cs.LG`: arXiv's scope text reads *"Papers on all aspects of machine
learning research ... including also robustness, explanation, fairness, and
methodology"* and adds that *"cs.LG is also an appropriate primary category for
applications of machine learning methods"*
([taxonomy](https://arxiv.org/category_taxonomy)) — this paper is methodology for
an ML loss plus an ML application, which is both halves of that sentence. It is
also the modal choice for this exact paper shape: RankMe (arXiv:2210.02885),
MoleculeNet (arXiv:1703.00564) and Uni-Mol2 (arXiv:2406.14969, this paper's own
backbone) are all `cs.LG` primary. Two cross-lists is arXiv's stated ceiling:
*"It is rarely appropriate to add more than one or two cross-lists"*
([cross](https://info.arxiv.org/help/cross.html)).

**The runner-up, and why you might prefer it.** `stat.ML` primary has one
mechanical advantage: arXiv's ML Classification Guide states that *"Papers
categorized with stat.ML as primary are automatically cross-listed as cs.LG but
not vice versa"*, and that *"ML papers with statistical focus (new statistical
methodology/derivation) might be more appropriate for stat.ML"*
([blog, 5 Dec 2019](https://blog.arxiv.org/2019/12/05/)). This paper's core
*is* new statistical derivation — exact design variance, Horvitz–Thompson
inclusion weighting, Hoffman–Wielandt bounds, a bias-cancelling extrapolation —
so that carve-out fits, and `stat.ML` primary reaches both listings while
spending only one of the two cross-list slots. Choose it if you want the paper
read as estimation theory first.

Two things to know either way:

- **Categories are requests, not settings.** Moderators evaluate category as well
  as content, *"may reclassify already announced papers"*, and will remove
  cross-lists judged inappropriate
  ([moderation](https://info.arxiv.org/help/moderation/index.html)).
- **Cross-lists are not part of the initial form.** arXiv's help describes
  cross-listing as something done afterwards, through *"the cross-list facility
  on your user page"* ([cross](https://info.arxiv.org/help/cross.html)). Expect
  to set the primary at submission and add the cross-lists once it is announced.

`q-bio.QM` was the closest call to drop. It fits the ChEMBL half, but its scope
is *"contributions of value to biology"*, and the paper explicitly declines to
claim a predictive benefit — so it is offered as a cross-list, not a primary, and
is the one to cut if you would rather use a single cross-list.

### Endorsement

arXiv *"requires that users be endorsed before submitting their first paper to
arXiv or a new category"*, with at least one positive endorsement per endorsement
category ([endorsement](https://info.arxiv.org/help/endorsement.html)).
Endorsement is scoped by domain, generally a whole high-level subject area, so
`cs` and `stat` are separate domains.

This bears directly on the choice above: if the companion paper was posted under
a `cs` primary, `cs.LG` needs no new endorsement while `stat.ML` primary would.
One review also reported an arXiv policy change dated 21 January 2026 under which
an institutional email address is no longer sufficient on its own for a new
author. That report was not independently confirmed against arXiv's help pages
and should be treated as a flag to check, not as established.

## Licence

**Select `CC BY 4.0: Creative Commons Attribution`.** That is arXiv's exact label
on its licence page. The string "Creative Commons Attribution 4.0 International"
is Creative Commons' own name for the licence and does not appear in arXiv's
wording ([license](https://info.arxiv.org/help/license/index.html)).

This matches `LICENSE` and `NOTICE.md` in this package, and the notice the paper
prints in its Code and Data Availability section.

**The choice cannot be undone.** arXiv states it twice: *"The license chosen is
irrevocable and cannot be changed"*, and the licence *"chosen for each version is
irrevocable"*. The only route to a different licence is to apply it to a **new
version** — *"different versions of the work can have different licenses"*.

Two consequences worth knowing before clicking:

- CC BY 4.0 *"allows reusers to distribute, remix, adapt, and build upon the
  material in any medium or format, so long as attribution is given"*, including
  commercially. The default arXiv perpetual non-exclusive licence instead *"gives
  limited rights to arXiv to distribute the article, and also limits re-use of
  any type from other entities or individuals"*. Both leave copyright with the
  authors.
- Metadata is CC0 regardless: the submission agreement applies *"a Creative
  Commons CC0 1.0 Universal Public Domain Dedication"* to title, authors and
  abstract
  ([submission agreement](https://info.arxiv.org/help/policies/submission_agreement.html)).

arXiv also notes that many publishers accept a CC BY preprint but advises
checking with the journal directly — worth doing before posting if this is headed
anywhere specific.

## Pre-flight checks run against this package

Each was checked against the rule on arXiv's page, not from memory.

| Check | Rule | Result |
|---|---|---|
| No `paper.pdf` in the upload | a `foo.pdf` beside `foo.tex` is deleted pre-compile | pass — builder excludes it |
| `.bbl` basename matches the main file | *"the name of the .bbl file must match the name of the main .tex file"* | pass — `paper.tex` / `paper.bbl` |
| `.bib` present | without a `.bbl`, a missing `.bib` blocks submission | pass — `related.bib` ships too |
| Styles bundled | arXiv ships stock TeX Live only and dropped publisher styles in Submission 1.5 | pass — 4 `.sty` + 1 `.bst` included |
| No `psfig.sty` | *"You may not include your own psfig.sty"* | pass — absent |
| All `.tex` at root | subdirectories are read-only; `\include` from one fails | pass — flat, and `\input` throughout, no `\include` |
| Filename charset | only `a-z A-Z 0-9 _ + - . , =` accepted | pass |
| No hidden files | dotfiles *"will be deleted upon announcement"* but work in Preview | pass — `.gitignore` is not in the tarball |
| `\usepackage` inside a group | newly fails on TeX Live 2025 | pass — none in the bundled styles |
| `anc/` holds no `.tex` | *"TeX files should not be included in the ancillary file directory"* | pass — 40 records, 0 `.tex` |
| Appendix after references | no arXiv rule against it; the known `ps2pdf` pdfmarks failure is DVI-path only | pass — not on the pdflatex path |

**The bundled styles are certified.** `ICML2027_STYLE_DIGESTS.json` records the
official ICML 2027 kit's digest for each of the five, downloaded 2026-12-15, and
`reproduce/check_styles.py` re-checks them — all five are byte-identical to the
kit. So the usual "verify the style against the official kit before submitting"
caveat does not apply here. It is irrelevant to arXiv either way, which neither
knows nor cares which conference style a preprint uses; it matters only if this
is later submitted to ICML itself.

Figures are five PDFs totalling 112 kB, the largest 27 kB gzipped -- inside
arXiv's guidance that *"almost all figures can easily be reduced to less than
50kB each (gzipped)"*, and far below the 34-megapixel image warning introduced in
February 2026. arXiv publishes no byte cap for the upload as a whole, only a
documented automatic rejection with no stated figure.

## The pdfLaTeX gap

Every delivered byte in this package was produced and checked with Tectonic
(XeTeX). **No pdfLaTeX was available where it was assembled, so the engine arXiv
will actually run has not been exercised.**

Nothing in the sources is engine-specific, and T1 encoding is set explicitly so
both engines take the same Times text. But line breaking is computed from font
metrics, and those differ between engines, so pagination can move.

What to do: at the **Preview** step, check the page count. 25 pages, with the
statements and references beginning on page 8 and the appendices on page 12, is
what `BUILD_VERIFICATION.json` pins for the Tectonic build. A different count in
Preview is an engine difference, not a changed document — but read the first page
and the figures before announcing, because that is the last point at which
anything can be fixed.

## Ancillary files — optional

`reproduce/build_arxiv_submission.py --with-ancillary` adds the verification
suite and the locked records under `anc/`: 41 files, no `.tex` (arXiv rejects
`.tex` there). It takes the tarball from 174,234 to 237,466 bytes — 63 kB, which
is the whole cost of making the evidence outlive any repository.

Worth knowing before choosing: ancillary files are *"stored with a particular
version of an article and thus cannot be changed independently"*, are surfaced as
extra links on the abstract page, and are included in the downloadable source
tarball — not a private side channel
([ancillary_files](https://info.arxiv.org/help/ancillary_files.html)). Full text
placed there is not indexed in search.

The plain tarball is the safer default, since the repository linked in
Comments already serves all of it and can be corrected after the fact, which
`anc/` cannot. Weigh that against the repository being the thing that can
disappear: `anc/` is the only copy that outlives it. At 0.9 MB this package is
small enough that freezing it into v1 costs almost nothing, so prefer `anc/`
here if you want the evidence to survive independently of GitHub.
