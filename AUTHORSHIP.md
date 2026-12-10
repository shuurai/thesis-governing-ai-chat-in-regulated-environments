# Authorship, provenance and AI use

This repository is meant to show, publicly and verifiably, how this thesis was written and when.

## What serves as evidence

| Evidence | How it is produced | How anyone can check it |
|---|---|---|
| Commit history | Small, frequent commits of the chapter sources | `git log --stat -- thesis/chapters/` |
| Signed commits and tags | Commits and milestone tags signed with the author's key | GitHub shows *Verified*; `git verify-tag v0.1-outline` |
| Server-side timestamps | GitHub records each push and release independently of the author's clock | Repository activity, release dates |
| Release fingerprints | CI publishes `SHA256SUMS.txt` beside every release | `sha256sum -c SHA256SUMS.txt` |
| Build stamp | Each PDF page footer names the tag/commit and build date | Compare the footer with the tag |
| *Optional* independent timestamp | `ots stamp SHA256SUMS.txt` (OpenTimestamps) anchors a release hash in the Bitcoin chain | `ots verify SHA256SUMS.txt.ots` |

### Turn on signing (once)

```sh
# SSH signing, using the key you already push with
git config --global gpg.format ssh
git config --global user.signingkey ~/.ssh/id_ed25519.pub
git config --global commit.gpgsign true
git config --global tag.gpgsign true
```

Then add the same public key on GitHub under *Settings → SSH and GPG keys* as a **Signing key**.

### Habits that make the record convincing

- Commit as you write (at least once per writing session) rather than in large drops.
- Write the commit message about the thinking: "Ch. 7: argue tier thresholds instead of a single pass mark".
- Never rewrite published history (`git push --force` on `main`). Correct with new commits.

## AI-use disclosure

Kept current as the thesis develops. Check your institution's rules on AI assistance and cite them here.

| Date | Tool | Used for | Not used for |
|---|---|---|---|
| 2026-12-07 | AI assistant (LLM) | The chapter outline in `thesis/chapters/` (shown in *guide* blocks) and the draft abstract (marked for rewriting) | Thesis prose outside guide blocks |
| 2026-12-07 | Claude (Anthropic) | Repository scaffolding and build tooling (`tools/`, CI) | Thesis prose |
| 2026-12-07 | — | The AI-assisted draft abstract was replaced by the author's own abstract (commit `88b69af`) | — |
| 2026-12-07 | Claude (Anthropic) | A draft of Chapter 1 (Introduction), written from the author's abstract and kept in guide blocks for the author to rewrite | Final thesis prose |
| 2026-12-07 | Claude (Anthropic) | A draft of Chapter 2 (Background and Related Work) and 19 references, each checked against its source; kept in guide blocks for the author to rewrite | Final thesis prose |
| 2026-12-09 | Claude (Anthropic) | A draft of Chapter 3 (Problem Statement and Research Questions), written from the author's Chapters 1 and 2; kept in guide blocks for the author to rewrite | Final thesis prose |
| 2026-12-09 | Claude (Anthropic) | Revised the guide outlines of Chapters 4–14 to match the author's Chapters 1–3 (outlines only, no thesis prose) | Thesis prose |
| 2026-12-09 | Claude (Anthropic) | Proposed the success criteria for H1–H4 (Chapter 3, *Success criteria*); reviewed and confirmed by the author before commit | The decision to adopt them |
| 2026-12-09 | Claude (Anthropic) | A draft of Chapter 4 (Architecture), written from the author's Chapters 1–3 and the author's implementation work; kept in guide blocks for the author to rewrite | Final thesis prose; the design itself |
| 2026-12-09 | Claude (Anthropic) | Figures 4.1 and 4.2 drawn in TikZ to the author's design and review (`thesis/figures/`) | The design shown |
| 2026-12-09 | Claude (Anthropic) | Wording for the two-contexts decision (edge and services context) in Chapters 1, 3 and 4, including P8 and R10, to the author's decision; figures updated | The decision itself; review of the wording is the author's |
| 2026-12-09 | Claude (Anthropic) | A draft of Chapter 5 (PII Governance), written from the author's Chapters 1–4, with six references checked against their sources; kept in guide blocks for the author to rewrite | Final thesis prose |
| 2026-12-09 | Claude (Anthropic) | A draft of Chapter 6 (Memory and Context Management), written from the author's Chapters 1–5; kept in guide blocks for the author to rewrite | Final thesis prose |
| 2026-12-09 | Claude (Anthropic) | A draft of Chapter 7 (Output Governance), written from the author's Chapters 1–6; kept in guide blocks for the author to rewrite | Final thesis prose |
| 2026-12-10 | Claude (Anthropic) | A draft of Chapter 8 (Auditability and Compliance Evidence), written from the author's Chapters 1–7; kept in guide blocks for the author to rewrite | Final thesis prose |
| 2026-12-10 | Claude (Anthropic) | A draft of Chapter 9 (Case Applications), written from the author's Chapters 1–8; kept in guide blocks for the author to rewrite | Final thesis prose; the account of the product and of the author's experience |
| 2026-12-10 | Claude (Anthropic) | A draft of Chapter 10 (methods only; results left for the experiments), the experiment plan in `docs/experiments-plan.md` and `.env.example` | Results; final thesis prose |
| 2026-12-07 | AI assistant (LLM) | A sourced draft of one paragraph in Chapter 1 (the two ways the compliance tension ends), plus four bibliography entries, for the author to rewrite | The rest of the thesis |

Guide blocks are removed from the final PDF, and the final build refuses to run while any `[YOU WRITE]` marker remains, so AI-drafted scaffolding cannot pass for finished text by accident.

## Confidentiality

This repository is **public**. The case study (Chapter 9) draws on the author's work at **The CareVoice Limited** on **CareVoiceOS Next** and **PATH**. The company has given permission for itself and these products to be named. That permission covers the names, not internal material, so:

- Describe architecture, principles and publicly shareable behaviour. Keep a record of the permission, and check with the company before a release that describes something new about the products.
- No customer, patient or employee data, internal identifiers, credentials, hostnames, internal document names or unreleased plans.
- Put such terms in `.private-terms` (gitignored); `make lint`, the pre-commit hook and CI refuse any file that contains one.
- Keep private working notes outside this repository.
