# Governing AI Chat in Regulated Environments

*Edge-First Memory, Privacy Boundaries and Deterministic Safety for Insurance, Finance and Healthcare*

**Fan Di (Shane)** · Independent Researcher · Applied AI Architect and Technical Product, Finance, Insurance and Consulting · [LinkedIn](https://www.linkedin.com/in/shanefdi/)

A thesis written in the open. This repository is the public record of the work: every chapter, experiment and figure is versioned here, and each milestone is released as a PDF stamped with the commit it was built from.

> **Status: outline + abstract.** The abstract is written; the chapters are outlined and their prose is still to be written. The table below is generated from the sources.

## Progress

<!-- STATUS:START -->
| File | Chapter | Own words | Write | Experiment | Source | State |
|---|---|---:|---:|---:|---:|---|
| [`00-abstract.md`](thesis/chapters/00-abstract.md) | Abstract | 626 | 0 | 0 | 0 | drafted |
| [`00a-acknowledgements.md`](thesis/chapters/00a-acknowledgements.md) | Acknowledgements | 160 | 0 | 0 | 0 | drafted |
| [`01-introduction.md`](thesis/chapters/01-introduction.md) | Introduction | 2096 | 0 | 0 | 0 | drafted |
| [`02-background.md`](thesis/chapters/02-background.md) | Background and Related Work | 2250 | 0 | 0 | 0 | drafted |
| [`03-problem-statement.md`](thesis/chapters/03-problem-statement.md) | Problem Statement and Research Questions | 3310 | 0 | 0 | 0 | drafted |
| [`04-architecture.md`](thesis/chapters/04-architecture.md) | Proposed Architecture: Edge-First Compliant Chat Framework | 3034 | 0 | 0 | 0 | drafted |
| [`05-pii-governance.md`](thesis/chapters/05-pii-governance.md) | PII Governance at the Inference Boundary | 3056 | 0 | 0 | 0 | drafted |
| [`06-memory-context.md`](thesis/chapters/06-memory-context.md) | Memory and Context Management | 3201 | 0 | 0 | 0 | drafted |
| [`07-output-governance.md`](thesis/chapters/07-output-governance.md) | Output Governance: Accuracy, Safety and Evaluators | 4193 | 0 | 1 | 0 | in progress |
| [`08-auditability.md`](thesis/chapters/08-auditability.md) | Auditability and Compliance Evidence | 0 | 10 | 0 | 0 | not started |
| [`09-case-applications.md`](thesis/chapters/09-case-applications.md) | Case Applications | 0 | 3 | 0 | 0 | not started |
| [`10-experiments.md`](thesis/chapters/10-experiments.md) | Experimental Design and Evaluation | 16 | 0 | 7 | 3 | not started |
| [`11-threats-to-validity.md`](thesis/chapters/11-threats-to-validity.md) | Threats to Validity | 0 | 1 | 0 | 0 | not started |
| [`12-discussion.md`](thesis/chapters/12-discussion.md) | Discussion | 0 | 6 | 0 | 0 | not started |
| [`13-future-work.md`](thesis/chapters/13-future-work.md) | Future Work | 0 | 1 | 0 | 0 | not started |
| [`14-conclusion.md`](thesis/chapters/14-conclusion.md) | Conclusion | 0 | 1 | 0 | 0 | not started |
| [`99-references.md`](thesis/chapters/99-references.md) | References | 0 | 0 | 0 | 0 | drafted |
| [`a-deliverables.md`](thesis/appendices/a-deliverables.md) | Research Deliverables Checklist | 118 | 0 | 0 | 0 | drafted |
| [`b-tools.md`](thesis/appendices/b-tools.md) | Open-Source Tools Referenced | 49 | 0 | 0 | 1 | not started |
| | **Total** | **22109** | | | | **34 open markers** |
<!-- STATUS:END -->

*Own words* excludes guide blocks, comments and markers. Refresh with `make status` (the pre-commit hook does it for you).

## The thesis in one paragraph

LLM chat inside insurance, banking and healthcare apps runs into a conflict: conversational context makes answers better, but regulated sectors cannot keep that context on their servers. This thesis proposes an **edge-first** architecture — conversation history, memory and PII redaction live on the user's device; the backend stays stateless for conversational content and keeps only append-only, hash-based audit events — and studies the **threshold dilemma** in output governance: a 100% deterministic pass mark kills generative usefulness, a lower one admits risk. Experiments on synthetic regulated-domain conversations look for the knee point per risk tier.

## Reviewing

Feedback from practitioners and researchers is how this work gets checked: compliance, privacy, architecture, LLM evaluation, and insurance/banking/healthcare operations. See [CONTRIBUTING.md](CONTRIBUTING.md) for where review helps most and how to comment. No access is needed to open an issue.

## Repository layout

```
thesis/
  metadata.yaml        title, author, layout options
  chapters/            one Markdown file per chapter, built in file-name order
  appendices/          appendices, built after the references
  references.bib       BibTeX; cite with [@key]
  figures/             your diagrams and charts
experiments/           code, synthetic data and results (Chapter 10)
tools/                 build script, Pandoc filter, LaTeX header, status and lint scripts
.github/workflows/     CI: lint, status, PDF build, tagged releases
CONTRIBUTING.md        how to review and give feedback
AUTHORSHIP.md          how this repo serves as proof of authorship; AI-use disclosure
WRITING-LOG.md         milestone log
```

## Writing conventions

| You write | Draft PDF | Final PDF |
|---|---|---|
| `**[YOU WRITE]**` | red tag | build fails until removed |
| `**[EXPERIMENT REQUIRED]**` | purple tag | build fails until removed |
| `**[DATA / SOURCE NEEDED]**` | amber tag | build fails until removed |
| `::: guide` … `:::` | small grey "guide" text | removed |
| `[@gdpr2016]`, `[@presidio, p. 3]` | formatted citation | formatted citation |
| `# Title {#sec:id}` + `Chapter \ref{sec:id}` | numbered cross-reference | numbered cross-reference |

Write your prose **outside** the guide blocks; delete a guide block (and its marker) once the section covers it. Guide text never counts towards *own words*.

## Building the PDF

**Requirements** — macOS:

```sh
brew install pandoc
brew install --cask basictex          # small TeX with XeLaTeX (~100 MB download); open a new terminal after
sudo tlmgr update --self
sudo tlmgr install draftwatermark newunicodechar fancyhdr footnotehyper xurl booktabs \
  setspace parskip upquote microtype bookmark unicode-math lm lm-math
```

That package list is exactly what the build loads (checked with `xelatex -recorder`); `tlmgr` skips any already installed. If a build ever stops with `File 'something.sty' not found`, run `sudo tlmgr install something`.

No TeX at all? `make docx` needs only Pandoc, and every push to `main` publishes the PDF as a GitHub release (see *Releases*).

Linux: `apt install pandoc texlive-xetex texlive-latex-extra texlive-fonts-recommended lmodern`. Pandoc 2.11 or newer is needed for citations.

**Commands**

```sh
make pdf       # dist/thesis-draft.pdf  — watermark, guides, marker tags, commit stamp
make final     # dist/thesis-final.pdf  — no guides; refuses to build while markers remain
make docx      # dist/thesis-draft.docx — for reviewers who comment in Word
make status    # refresh the progress table above
make lint      # public-safety check
make hooks     # install the pre-commit hook (lint + status) — do this once
```

Every page footer carries `mode · git describe · build date`, so any PDF can be traced back to an exact commit.

## Releases

The PDF is released the way software is: every change produces a build, and milestones get a numbered release. `.github/workflows/release.yml` does it.

**On every push to `main`**, GitHub Actions runs the public-safety check and `make status`, then `make final`, and publishes a **Latest build** pre-release (tag `build-<date>-<commit>`) with:

| File | What it is |
|---|---|
| `thesis-<version>.pdf` | Final layout: the author's text only, guide blocks removed |
| `thesis-<version>-draft.pdf` | Draft layout: guide blocks, watermark and open markers, for reviewers |
| `SHA256SUMS.txt` | Fingerprints of both PDFs |

The release notes carry the progress table. Only the newest build release is kept; older ones are removed.

While open markers remain, `make final` refuses to build. The workflow then builds the final layout with the markers shown as tags and marks the release *pre-release*. Once no markers remain, the release is a full release.

**For a milestone**, tag the commit and push the tag. This produces a permanent release named after the tag:

```sh
git tag -s v0.3-architecture -m "Chapters 1-7 drafted"
git push origin v0.3-architecture
```

Suggested milestones: `v0.2-preregistration` (done) → `v0.3-architecture` → `v0.4-experiments` → `v0.5-results` → `v1.0-submission`.

To see locally what a release will contain: `tools/build.sh --final --allow-markers`.

## Licence

Thesis text and figures: © the author, all rights reserved (see [LICENSE.md](LICENSE.md)). Build tooling in `tools/`: MIT.
